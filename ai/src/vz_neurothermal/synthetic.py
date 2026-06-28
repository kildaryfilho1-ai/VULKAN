"""
VZ-NeuroThermal — Gerador de dataset sintético proprietário
============================================================

Gera séries temporais multissensor (9 canais) de células de lítio em:
  - operação NORMAL (sem falha), e
  - 6 cenários de FALHA que evoluem para thermal runaway, cada um com sua
    assinatura precursora característica antes da ignição.

Cada amostra (timestep) recebe um rótulo:
  0 = normal
  1 = pré-falha (janela precursora acionável — ANTES da ignição)

Este é o ATIVO central do projeto: a doc de engenharia destaca que o dataset
não existe pronto no mercado. Na Fase 2–3, em bancada (UFC/SENAI), estas
distribuições paramétricas são calibradas/substituídas por medições reais de
ensaios de abuso térmico. A interface (formato dos dados) permanece idêntica.

Autor: PlanetaNet Telecom — Projeto VULCAN ZERO™
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

import numpy as np
import pandas as pd

from . import physics as ph


@dataclass
class SequenceMeta:
    """Metadados de uma sequência gerada."""
    seq_id: int
    label: str                 # "normal" ou nome do cenário de falha
    is_failure: bool
    t_ignition: Optional[float]         # segundo da ignição (None se normal)
    t_precursor_onset: Optional[float]  # início da janela precursora
    duration_s: float


@dataclass
class VulcanDataset:
    """Dataset completo: tensor de sensores + rótulos + metadados."""
    X: np.ndarray              # (n_seq, n_steps, n_channels)
    y: np.ndarray              # (n_seq, n_steps)  rótulo por timestep (0/1)
    channels: list = field(default_factory=lambda: list(ph.SENSOR_CHANNELS))
    meta: list = field(default_factory=list)   # list[SequenceMeta]
    dt: float = 1.0 / ph.SAMPLE_RATE_HZ

    def to_long_dataframe(self) -> pd.DataFrame:
        """Versão "longa" (tidy) para inspeção/exportação em CSV/Parquet."""
        n_seq, n_steps, n_ch = self.X.shape
        seq_idx = np.repeat(np.arange(n_seq), n_steps)
        step_idx = np.tile(np.arange(n_steps), n_seq)
        df = pd.DataFrame({"seq_id": seq_idx, "t_s": step_idx * self.dt})
        flat = self.X.reshape(n_seq * n_steps, n_ch)
        for k, ch in enumerate(self.channels):
            df[ch] = flat[:, k]
        df["label_prefalha"] = self.y.reshape(-1)
        cenario = np.array([self.meta[s].label for s in range(n_seq)])
        df["cenario"] = cenario[seq_idx]
        return df


class VulcanDataGenerator:
    """
    Gera o dataset VZ-NeuroThermal de forma reprodutível.

    Parâmetros
    ----------
    n_steps : int
        Número de amostras por sequência (a 1 Hz -> segundos).
    seed : int
        Semente para reprodutibilidade (demo determinística).
    """

    def __init__(self, n_steps: int = 600, seed: int = 42):
        self.n_steps = n_steps
        self.rng = np.random.default_rng(seed)
        self.dt = 1.0 / ph.SAMPLE_RATE_HZ
        self.t = np.arange(n_steps) * self.dt

    # ---------------- operação normal (linha de base) ----------------
    def _baseline(self) -> dict:
        """Sinais de operação normal saudável (com variação realista)."""
        t = self.t
        rng = self.rng
        n = self.n_steps

        # perfil de carga/descarga (corrente) com variação suave
        load = 0.8 + 0.6 * np.sin(2 * np.pi * t / rng.uniform(180, 360)) \
            + ph.pink_noise(n, 0.15, rng)
        current = load * rng.uniform(1.5, 3.0)        # A

        # temperatura: ambiente + aquecimento por carga (I^2 R) + deriva lenta
        amb = ph.AMBIENT_TEMP_C + rng.uniform(-3, 8)
        temp = amb + 2.5 * np.abs(load) + ph.pink_noise(n, 0.4, rng)

        # tensão: nominal com variação de SOC e quedas sob carga
        soc_drift = np.linspace(rng.uniform(-0.15, 0.0), rng.uniform(0.0, 0.1), n)
        voltage = ph.NOMINAL_VOLTAGE_V + 0.25 * soc_drift \
            - 0.04 * (current - current.mean()) + ph.pink_noise(n, 0.012, rng)
        voltage = np.clip(voltage, ph.V_CUTOFF_V, ph.V_FULL_V)

        # resistência interna: saudável, leve deriva
        res = ph.BASE_INTERNAL_RES_MOHM + rng.uniform(-4, 6) \
            + ph.pink_noise(n, 0.5, rng)

        gas = ph.BASE_GAS_PPM + np.abs(ph.pink_noise(n, 1.5, rng))
        co = ph.BASE_CO_PPM + np.abs(ph.pink_noise(n, 0.3, rng))
        smoke = np.abs(ph.pink_noise(n, 0.4, rng)) * 0.5
        pressure = ph.BASE_PRESSURE_KPA + ph.pink_noise(n, 0.3, rng)
        humidity = ph.BASE_HUMIDITY_PCT + ph.pink_noise(n, 1.2, rng)
        vibration = np.abs(ph.BASE_VIBRATION_G + ph.pink_noise(n, 0.01, rng))

        return {
            "temperatura_c": temp,
            "tensao_v": voltage,
            "corrente_a": current,
            "resistencia_interna_mohm": res,
            "gas_voc_ppm": gas,
            "co_ppm": co,
            "fumaca_rel": smoke,
            "pressao_kpa": pressure,
            "vibracao_g": vibration,
        }

    # ---------------- transientes benignos (operação real) ----------------
    def _inject_benign(self, sig: dict):
        """
        Adiciona transientes BENIGNOS que NÃO são falha: pico de temperatura
        por carga rápida, lombada (vibração), respiro de gás que se dissipa,
        queda de tensão sob pico de corrente. São o principal risco de FALSO
        POSITIVO — o modelo precisa aprender a NÃO disparar nesses casos.

        Característica-chave: são curtos e NÃO correlacionados entre múltiplos
        sensores de forma sustentada (diferente da assinatura de pré-falha).
        """
        t = self.t
        rng = self.rng
        n_events = rng.integers(1, 4)
        for _ in range(n_events):
            kind = rng.choice(["temp", "vib", "gas", "corrente", "stress"],
                              p=[0.21, 0.17, 0.17, 0.17, 0.28])
            tc = rng.uniform(0.1, 0.9) * (self.n_steps * self.dt)
            if kind == "stress":
                # ESTRESSE TÉRMICO CORRELACIONADO BENIGNO (o confusor mais
                # difícil): carga rápida em dia quente sobe temperatura + gás +
                # pressão JUNTOS e depois RECUPERA. Parece um precursor inicial,
                # mas não é runaway. É o que mais gera risco de falso positivo.
                w = rng.uniform(45, 85)
                bump = np.exp(-((t - tc) ** 2) / (2 * w ** 2))
                sig["temperatura_c"] += bump * rng.uniform(16, 34)
                sig["gas_voc_ppm"] += bump * rng.uniform(30, 85)
                sig["pressao_kpa"] += bump * rng.uniform(3, 9)
                sig["resistencia_interna_mohm"] += bump * rng.uniform(4, 12)
                sig["co_ppm"] += bump * rng.uniform(2, 10)
                continue
            width = rng.uniform(8, 30)
            bump = np.exp(-((t - tc) ** 2) / (2 * width ** 2))
            if kind == "temp":      # aquecimento por carga rápida, depois recupera
                sig["temperatura_c"] += bump * rng.uniform(8, 22)
            elif kind == "vib":     # lombada / impacto leve
                sig["vibracao_g"] += bump * rng.uniform(0.3, 0.9)
            elif kind == "gas":     # respiro/odor que se dissipa (sem venting real)
                sig["gas_voc_ppm"] += bump * rng.uniform(15, 50)
            else:                   # pico de corrente -> queda momentânea de tensão
                sig["corrente_a"] += bump * rng.uniform(2, 5)
                sig["tensao_v"] -= bump * rng.uniform(0.08, 0.20)
        sig["tensao_v"] = np.clip(sig["tensao_v"], ph.V_CUTOFF_V, ph.V_FULL_V)

    # ---------------- injeção de assinatura de falha ----------------
    def _inject_failure(self, sig: dict, scenario: str):
        """
        Aplica a assinatura precursora + ignição de um cenário sobre a
        linha de base. Retorna (t_ignition, t_precursor_onset).
        """
        t = self.t
        rng = self.rng
        n = self.n_steps

        # ignição em algum ponto na metade final da sequência
        t_ig = rng.uniform(0.55, 0.85) * (n * self.dt)
        # janela precursora: quanto tempo antes da ignição os sinais aparecem
        # curto-circuito é súbito; envelhecimento é lento
        precursor_window = {
            "sobrecarga": rng.uniform(120, 240),
            "sobreaquecimento": rng.uniform(90, 200),
            "curto_interno": rng.uniform(25, 60),       # súbito
            "sub_descarga": rng.uniform(100, 220),
            "abuso_mecanico": rng.uniform(40, 110),
            "envelhecimento": rng.uniform(200, 380),    # lento
        }[scenario]
        t_on = max(t_ig - precursor_window, 2.0)

        # rampas comuns à maioria dos modos (intensidades variam bastante;
        # casos fracos ficam sutis perto do onset -> detecção precoce é difícil)
        gas_peak = rng.uniform(120, 1000)
        sig["gas_voc_ppm"] += ph.smooth_ramp(t, t_on, t_ig, 0, gas_peak, 5)
        sig["co_ppm"] += ph.smooth_ramp(t, t_on + 5, t_ig, 0, rng.uniform(12, 140), 5)
        # pressão sobe (expansão/swelling + venting)
        sig["pressao_kpa"] += ph.smooth_ramp(t, t_on, t_ig, 0, rng.uniform(5, 35), 4)
        # resistência interna sobe na degradação
        sig["resistencia_interna_mohm"] += ph.smooth_ramp(
            t, t_on, t_ig, 0, rng.uniform(8, 60), 4)

        # --- assinaturas específicas por cenário ---
        if scenario == "sobrecarga":
            # sobretensão antes do venting + leve subida térmica
            sig["tensao_v"] += ph.smooth_ramp(t, t_on, t_ig, 0, rng.uniform(0.25, 0.6), 5)
            sig["temperatura_c"] += ph.smooth_ramp(t, t_on, t_ig, 0, rng.uniform(20, 45), 4)

        elif scenario == "sobreaquecimento":
            # calor externo: temperatura sobe primeiro (causa, não efeito)
            sig["temperatura_c"] += ph.smooth_ramp(t, t_on - 30, t_ig, 0, rng.uniform(60, 110), 4)

        elif scenario == "curto_interno":
            # queda súbita de tensão + spike de resistência + temp rápida
            drop = rng.uniform(0.4, 1.1)
            sig["tensao_v"] -= ph.smooth_ramp(t, t_ig - 15, t_ig, 0, drop, 10)
            sig["resistencia_interna_mohm"] += ph.smooth_ramp(t, t_ig - 12, t_ig, 0, rng.uniform(40, 120), 9)
            sig["temperatura_c"] += ph.smooth_ramp(t, t_on, t_ig, 0, rng.uniform(30, 60), 7)

        elif scenario == "sub_descarga":
            # tensão despenca abaixo do corte
            sig["tensao_v"] -= ph.smooth_ramp(t, t_on, t_ig, 0, rng.uniform(0.6, 1.3), 4)
            sig["temperatura_c"] += ph.smooth_ramp(t, t_on + 20, t_ig, 0, rng.uniform(15, 35), 4)

        elif scenario == "abuso_mecanico":
            # spike de vibração precede o dano interno
            vib_spike_t = t_on + rng.uniform(0, 15)
            sig["vibracao_g"] += np.exp(-((t - vib_spike_t) ** 2) / (2 * 4.0 ** 2)) * rng.uniform(0.6, 1.5)
            sig["tensao_v"] -= ph.smooth_ramp(t, t_on + 15, t_ig, 0, rng.uniform(0.2, 0.5), 5)
            sig["temperatura_c"] += ph.smooth_ramp(t, t_on + 10, t_ig, 0, rng.uniform(25, 55), 5)

        elif scenario == "envelhecimento":
            # deriva lenta de resistência ao longo de toda a sequência
            sig["resistencia_interna_mohm"] += np.linspace(0, rng.uniform(25, 60), n)
            sig["temperatura_c"] += ph.smooth_ramp(t, t_on, t_ig, 0, rng.uniform(20, 40), 3)
            sig["tensao_v"] -= ph.smooth_ramp(t, t_on, t_ig, 0, rng.uniform(0.15, 0.35), 3)

        # --- ignição (runaway) pós t_ig: temperatura dispara, tensão colapsa ---
        sig["temperatura_c"] = np.maximum(
            sig["temperatura_c"],
            ph.exp_runaway(t, t_ig, ph.AMBIENT_TEMP_C, ph.PEAK_RUNAWAY_C, tau=rng.uniform(20, 40)))
        # fumaça e gás saturam na ignição
        sig["fumaca_rel"] += ph.smooth_ramp(t, t_ig - 3, t_ig + 20, 0, rng.uniform(60, 100), 6)
        sig["gas_voc_ppm"] += ph.smooth_ramp(t, t_ig, t_ig + 15, 0, rng.uniform(500, 2000), 6)
        # colapso de tensão pós-ignição
        sig["tensao_v"] -= ph.smooth_ramp(t, t_ig, t_ig + 25, 0, rng.uniform(1.5, 2.5), 5)

        # saneamento de faixas físicas
        sig["tensao_v"] = np.clip(sig["tensao_v"], 0.0, 5.0)
        sig["temperatura_c"] = np.clip(sig["temperatura_c"], -10, ph.PEAK_RUNAWAY_C + 50)
        for key in ("gas_voc_ppm", "co_ppm", "fumaca_rel", "pressao_kpa",
                    "resistencia_interna_mohm", "vibracao_g"):
            sig[key] = np.clip(sig[key], 0.0, None)

        return t_ig, t_on

    # ---------------- API pública ----------------
    def generate(self, n_normal: int = 120, n_per_failure: int = 30,
                 frac_stressed: float = 0.45) -> VulcanDataset:
        """
        Gera o dataset completo.

        n_normal       : nº de sequências normais
        n_per_failure  : nº de sequências por cenário de falha (x6)
        frac_stressed  : fração das normais com transientes benignos
                         (estresse operacional real — risco de falso positivo)
        """
        X_list, y_list, meta = [], [], []
        seq_id = 0

        # --- normais (parte delas "estressadas" com transientes benignos) ---
        n_stressed = int(round(n_normal * frac_stressed))
        for k in range(n_normal):
            sig = self._baseline()
            if k < n_stressed:
                self._inject_benign(sig)
            arr = np.stack([sig[c] for c in ph.SENSOR_CHANNELS], axis=1)
            X_list.append(arr)
            y_list.append(np.zeros(self.n_steps, dtype=int))
            tag = "normal_estressado" if k < n_stressed else "normal"
            meta.append(SequenceMeta(seq_id, tag, False, None, None,
                                     self.n_steps * self.dt))
            seq_id += 1

        # --- falhas ---
        for scenario in ph.FAILURE_SCENARIOS:
            for _ in range(n_per_failure):
                sig = self._baseline()
                t_ig, t_on = self._inject_failure(sig, scenario)
                arr = np.stack([sig[c] for c in ph.SENSOR_CHANNELS], axis=1)
                # rótulo: 1 a partir do início da janela precursora
                label = (self.t >= t_on).astype(int)
                X_list.append(arr)
                y_list.append(label)
                meta.append(SequenceMeta(seq_id, scenario, True, t_ig, t_on,
                                         self.n_steps * self.dt))
                seq_id += 1

        X = np.stack(X_list, axis=0)
        y = np.stack(y_list, axis=0)
        return VulcanDataset(X=X, y=y, channels=list(ph.SENSOR_CHANNELS),
                             meta=meta, dt=self.dt)
