"""
VZ-NeuroThermal — Avaliação e métricas
=======================================

Calcula as métricas que PROVAM que o sistema funciona, no nível que importa
para segurança (nível de EVENTO, não só de janela):

  - Recall de detecção : % das falhas detectadas ANTES da ignição
  - Falso positivo     : % de sequências normais que gerariam disparo
  - Lead-time          : antecedência média (s) entre o alarme e a ignição
  - ROC AUC            : separabilidade do modelo (nível de janela)
  - Matriz de confusão : nível de janela

Também produz a "prova visual" para a banca: o gráfico de um evento real com
o risco subindo ANTES da ignição.

Autor: PlanetaNet Telecom — Projeto VULCAN ZERO™
"""

from __future__ import annotations

import numpy as np
from sklearn.metrics import roc_auc_score, confusion_matrix

from . import physics as ph
from . import features as feat
from .model import prob_to_severity


def evaluate_sequence(seq, detector, window=30, stride=2,
                      alarm_severity=2, confirm_n=3, dt=1.0):
    """Avalia uma sequência: retorna risco, severidade, tempos e alarmes."""
    feats, end_idx = feat.extract_sequence(seq, window, stride)
    p = detector.predict_proba(feats)
    sev = prob_to_severity(p)
    t_eval = end_idx * dt

    # 1º alarme acionável (ATENCAO+)
    alarm_mask = sev >= alarm_severity
    t_alarme = float(t_eval[alarm_mask][0]) if alarm_mask.any() else None

    # disparo de supressão: confirm_n leituras EMERGENCIA consecutivas
    t_supressao = None
    streak = 0
    for ti, sv in zip(t_eval, sev):
        streak = streak + 1 if sv >= 4 else 0
        if streak >= confirm_n:
            t_supressao = float(ti)
            break

    return {"risco": p, "severidade": sev, "t_eval": t_eval,
            "t_alarme": t_alarme, "t_supressao": t_supressao}


def event_level_metrics(dataset, detector, seq_indices, window=30, stride=2,
                        alarm_severity=2, confirm_n=3):
    """Métricas agregadas a nível de evento sobre um conjunto de sequências."""
    dt = dataset.dt
    n_fail = n_detect = n_fail_supressed = 0
    n_normal = n_false_alarm = n_false_supress = 0
    lead_times, detect_delays = [], []

    for s in seq_indices:
        m = dataset.meta[s]
        r = evaluate_sequence(dataset.X[s], detector, window, stride,
                              alarm_severity, confirm_n, dt)
        if m.is_failure:
            n_fail += 1
            # detectado se houve alarme ANTES da ignição
            if r["t_alarme"] is not None and r["t_alarme"] <= m.t_ignition:
                n_detect += 1
                lead_times.append(m.t_ignition - r["t_alarme"])
                detect_delays.append(max(r["t_alarme"] - m.t_precursor_onset, 0.0))
            if r["t_supressao"] is not None and r["t_supressao"] <= m.t_ignition + 30:
                n_fail_supressed += 1
        else:
            n_normal += 1
            if r["t_alarme"] is not None:
                n_false_alarm += 1
            if r["t_supressao"] is not None:
                n_false_supress += 1

    return {
        "n_falhas": n_fail,
        "n_normais": n_normal,
        "recall_deteccao": n_detect / max(n_fail, 1),
        "recall_supressao": n_fail_supressed / max(n_fail, 1),
        "falso_positivo_alarme": n_false_alarm / max(n_normal, 1),
        "falso_positivo_supressao": n_false_supress / max(n_normal, 1),
        "lead_time_medio_s": float(np.mean(lead_times)) if lead_times else 0.0,
        "lead_time_mediano_s": float(np.median(lead_times)) if lead_times else 0.0,
        "lead_time_min_s": float(np.min(lead_times)) if lead_times else 0.0,
        "lead_time_p90_s": float(np.percentile(lead_times, 90)) if lead_times else 0.0,
        "tempo_resposta_medio_s": float(np.mean(detect_delays)) if detect_delays else 0.0,
        "lead_times": lead_times,
    }


def window_level_metrics(detector, F, L, threshold=0.5):
    """ROC AUC e matriz de confusão no nível de janela."""
    p = detector.predict_proba(F)
    auc = roc_auc_score(L, p)
    pred = (p >= threshold).astype(int)
    cm = confusion_matrix(L, pred)
    tn, fp, fn, tp = cm.ravel()
    return {
        "roc_auc": float(auc),
        "matriz_confusao": cm.tolist(),
        "precision": float(tp / max(tp + fp, 1)),
        "recall_janela": float(tp / max(tp + fn, 1)),
        "especificidade": float(tn / max(tn + fp, 1)),
    }
