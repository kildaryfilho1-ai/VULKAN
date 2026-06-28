"""
VZ-NeuroThermal — Extração de features por janela deslizante
=============================================================

Converte as séries temporais brutas (9 sensores) em vetores de features que
o classificador consome. Para cada instante t, observa-se a janela dos
últimos `window` segundos e extrai-se, por canal:

  - média, desvio-padrão, mínimo, máximo
  - último valor (estado atual)
  - inclinação (tendência linear -> taxa de variação, ex.: dT/dt)

A taxa de variação é decisiva: o que distingue uma falha incipiente de ruído
normal não é só o valor absoluto, mas a ACELERAÇÃO dos precursores
(dT/dt, dGás/dt, dResistência/dt).

Este é exatamente o cálculo que roda na borda (ESP32 / Jetson) em
microssegundos — aqui vetorizado em NumPy para treino.

Autor: PlanetaNet Telecom — Projeto VULCAN ZERO™
"""

from __future__ import annotations

import numpy as np

from . import physics as ph

# estatísticas extraídas por canal
_STATS = ["media", "std", "min", "max", "ultimo", "inclinacao"]


def feature_names(channels=None) -> list:
    """Nomes das features na ordem em que são geradas."""
    channels = channels or ph.SENSOR_CHANNELS
    names = []
    for ch in channels:
        for st in _STATS:
            names.append(f"{ch}__{st}")
    return names


def _window_features(win: np.ndarray) -> np.ndarray:
    """
    Extrai features de uma janela (w, n_channels) -> vetor (n_channels*6,).
    """
    w = win.shape[0]
    # tendência linear (inclinação) via mínimos quadrados, vetorizada por canal
    x = np.arange(w)
    x_mean = x.mean()
    denom = ((x - x_mean) ** 2).sum() + 1e-9
    col_mean = win.mean(axis=0)
    slope = ((x - x_mean)[:, None] * (win - col_mean)).sum(axis=0) / denom

    feats = np.stack([
        col_mean,
        win.std(axis=0),
        win.min(axis=0),
        win.max(axis=0),
        win[-1],
        slope,
    ], axis=1)  # (n_channels, 6)
    return feats.reshape(-1)


def extract_sequence(seq: np.ndarray, window: int = 30, stride: int = 5):
    """
    Extrai features de UMA sequência (n_steps, n_channels).

    Retorna
    -------
    feats : (n_windows, n_features)
    end_idx : (n_windows,)  índice do último timestep de cada janela
    """
    n_steps = seq.shape[0]
    feats, end_idx = [], []
    for end in range(window, n_steps + 1, stride):
        win = seq[end - window:end]
        feats.append(_window_features(win))
        end_idx.append(end - 1)
    return np.asarray(feats), np.asarray(end_idx)


def build_dataset(X: np.ndarray, y: np.ndarray, window: int = 30, stride: int = 5):
    """
    Constrói a matriz de treino (features) a partir do tensor de sequências.

    O rótulo de cada janela é o rótulo do seu ÚLTIMO timestep (estado atual).

    Retorna
    -------
    F : (n_amostras, n_features)
    L : (n_amostras,)            rótulo 0/1
    seq_of : (n_amostras,)       a qual sequência cada janela pertence
    """
    F, L, seq_of = [], [], []
    for s in range(X.shape[0]):
        feats, end_idx = extract_sequence(X[s], window, stride)
        F.append(feats)
        L.append(y[s][end_idx])
        seq_of.append(np.full(len(end_idx), s))
    return (np.concatenate(F, axis=0),
            np.concatenate(L, axis=0),
            np.concatenate(seq_of, axis=0))
