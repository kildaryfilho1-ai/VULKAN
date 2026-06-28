"""
VZ-NeuroThermal — Modelo de detecção preditiva (VZ-IA-01)
==========================================================

Modelo de borda que recebe o vetor de features de uma janela e devolve a
PROBABILIDADE DE PRÉ-FALHA p ∈ [0, 1]. Essa probabilidade é então mapeada
para um dos 5 NÍVEIS DE SEVERIDADE.

Escolha de arquitetura (Fase 1 — protótipo que roda hoje):
  Gradient Boosting sobre features de janela. É leve, treina em segundos,
  é altamente explicável (importância de variáveis -> mostra QUAIS sinais
  preveem a falha) e roda offline. Serve como BASELINE validado.

Roadmap (doc de engenharia): a versão de produção evolui para o stack
autoencoder + LSTM + classificador exportado em TensorFlow Lite Micro para
rodar no ESP32-S3 / Jetson. A interface desta classe (fit / predict_proba /
predict_severity) é mantida para troca transparente do "miolo".

Autor: PlanetaNet Telecom — Projeto VULCAN ZERO™
"""

from __future__ import annotations

import pickle
from pathlib import Path

import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from . import physics as ph

# limiares de probabilidade -> 5 níveis de severidade
SEVERITY_THRESHOLDS = [0.15, 0.40, 0.65, 0.85]


def prob_to_severity(p) -> np.ndarray:
    """Mapeia probabilidade(s) de pré-falha para nível de severidade 0..4.

    Sempre retorna array 1-D (aceita escalar ou vetor).
    """
    p = np.atleast_1d(np.asarray(p, dtype=float))
    return np.digitize(p, SEVERITY_THRESHOLDS).astype(int)


class VZNeuroThermalDetector:
    """Detector preditivo de pré-falha térmica (VZ-IA-01)."""

    def __init__(self, feature_names=None, random_state: int = 42):
        self.feature_names = feature_names
        self.random_state = random_state
        self.pipeline = Pipeline([
            ("scaler", StandardScaler()),
            ("clf", HistGradientBoostingClassifier(
                max_iter=300,
                learning_rate=0.08,
                max_depth=6,
                l2_regularization=1.0,
                early_stopping=True,
                validation_fraction=0.15,
                random_state=random_state,
            )),
        ])
        self.is_fitted = False

    # ----------------------------------------------------------------
    def fit(self, F: np.ndarray, L: np.ndarray, sample_weight=None):
        self.pipeline.fit(F, L, clf__sample_weight=sample_weight)
        self.is_fitted = True
        return self

    def predict_proba(self, F: np.ndarray) -> np.ndarray:
        """Probabilidade de pré-falha (classe 1)."""
        return self.pipeline.predict_proba(F)[:, 1]

    def predict_severity(self, F: np.ndarray) -> np.ndarray:
        return prob_to_severity(self.predict_proba(F))

    # ----------------------------------------------------------------
    def permutation_importance_proxy(self, F, L, n_repeats: int = 5, max_samples: int = 4000):
        """
        Importância de variáveis via permutação (explicabilidade).
        Mede a queda de AUC ao embaralhar cada feature.
        """
        from sklearn.metrics import roc_auc_score
        rng = np.random.default_rng(self.random_state)
        if max_samples and F.shape[0] > max_samples:
            sel = rng.choice(F.shape[0], max_samples, replace=False)
            F, L = F[sel], L[sel]
        base = roc_auc_score(L, self.predict_proba(F))
        importances = np.zeros(F.shape[1])
        for j in range(F.shape[1]):
            drops = []
            for _ in range(n_repeats):
                Fp = F.copy()
                rng.shuffle(Fp[:, j])
                drops.append(base - roc_auc_score(L, self.predict_proba(Fp)))
            importances[j] = np.mean(drops)
        return importances

    # ----------------------------------------------------------------
    def save(self, path: str):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        with open(path, "wb") as f:
            pickle.dump({
                "pipeline": self.pipeline,
                "feature_names": self.feature_names,
                "is_fitted": self.is_fitted,
                "severity_thresholds": SEVERITY_THRESHOLDS,
            }, f)

    @classmethod
    def load(cls, path: str) -> "VZNeuroThermalDetector":
        with open(path, "rb") as f:
            data = pickle.load(f)
        obj = cls(feature_names=data.get("feature_names"))
        obj