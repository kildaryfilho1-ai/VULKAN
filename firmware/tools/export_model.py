#!/usr/bin/env python3
"""
VULCAN ZERO™ — Exportador do modelo embarcado (Python -> header C)
===================================================================

Treina uma rede neural COMPACTA (MLP) sobre as MESMAS features do pacote
`ai/vz_neurothermal`, consistente com o reference em Python, e a exporta para
um header C puro (`include/vz_model.h`) que roda no ESP32-S3 em microssegundos,
sem dependências externas.

Também gera `test/test_vectors.csv` — janelas reais do dataset + features
esperadas + probabilidade esperada — para verificar no PC que a inferência em
C bate com a do Python (paridade ponta a ponta).

Por que MLP e não o GradientBoosting do reference:
  - GB não embarca de forma limpa; um MLP de 1 camada vira poucos arrays float,
    é determinístico, roda em µs e é trivial de auditar/verificar.
  - É a "Rede Neural VZ-NeuroThermal" da arquitetura (camada 5).
  - A Fase 4 evolui para autoencoder+LSTM via TensorFlow Lite Micro; a interface
    de features/severidade é a mesma.

Uso:
    VZ_AI_SRC=/caminho/para/ai/src python export_model.py
    (por padrão procura ../../ai/src)
"""

from __future__ import annotations

import os
import sys
import datetime
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))


def _locate_ai_src():
    cands = [os.environ.get("VZ_AI_SRC"),
             os.path.join(HERE, "..", "..", "ai", "src")]
    for c in cands:
        if c and os.path.isdir(os.path.join(c, "vz_neurothermal")):
            return os.path.abspath(c)
    raise SystemExit("Pacote ai/vz_neurothermal não encontrado. Defina VZ_AI_SRC.")


sys.path.insert(0, _locate_ai_src())

from sklearn.neural_network import MLPClassifier
from sklearn.preprocessing import StandardScaler

from vz_neurothermal import physics as ph
from vz_neurothermal import features as feat
from vz_neurothermal import evaluate as ev
from vz_neurothermal.synthetic import VulcanDataGenerator
from vz_neurothermal.model import SEVERITY_THRESHOLDS

SEED = 42
WINDOW, STRIDE_TRAIN, STRIDE_EVAL = 30, 5, 2
CONFIRM_S = 10
N_HIDDEN = 24

OUT_HEADER = os.path.join(HERE, "..", "esp32_sensor_node", "include", "vz_model.h")
OUT_TESTS = os.path.join(HERE, "..", "esp32_sensor_node", "test", "test_vectors.csv")


class EmbeddedModel:
    """Scaler + MLP com a mesma interface (predict_proba) p/ reusar evaluate."""

    def __init__(self, scaler, mlp):
        self.scaler = scaler
        self.mlp = mlp

    def predict_proba(self, F):
        return self.mlp.predict_proba(self.scaler.transform(F))[:, 1]


def forward_numpy(x, mean, scale, W1, b1, W2, b2):
    """Reimplementação manual do forward (para provar a paridade com sklearn)."""
    xs = (x - mean) / scale
    h = np.maximum(xs @ W1 + b1, 0.0)            # ReLU
    z = h @ W2 + b2
    return 1.0 / (1.0 + np.exp(-z))               # sigmoid


def main():
    print("=" * 60)
    print("  VULCAN ZERO — Exportador do modelo embarcado (MLP -> C)")
    print("=" * 60)

    # 1) dataset + split (idêntico ao run_demo p/ métricas comparáveis)
    gen = VulcanDataGenerator(n_steps=600, seed=SEED)
    ds = gen.generate(n_normal=140, n_per_failure=28)
    rng = np.random.default_rng(SEED)
    idx_by_label = {}
    for s in range(ds.X.shape[0]):
        idx_by_label.setdefault(ds.meta[s].label, []).append(s)
    train_idx, test_idx = [], []
    for label, idxs in idx_by_label.items():
        idxs = np.array(idxs); rng.shuffle(idxs)
        cut = int(0.7 * len(idxs))
        train_idx += list(idxs[:cut]); test_idx += list(idxs[cut:])
    train_idx, test_idx = np.array(train_idx), np.array(test_idx)

    F_tr, L_tr, _ = feat.build_dataset(ds.X[train_idx], ds.y[train_idx], WINDOW, STRIDE_TRAIN)
    F_te, L_te, _ = feat.build_dataset(ds.X[test_idx], ds.y[test_idx], WINDOW, STRIDE_TRAIN)
    print(f"  treino: {F_tr.shape[0]} janelas | features: {F_tr.shape[1]} | hidden: {N_HIDDEN}")

    # 2) treina scaler + MLP (pesos balanceados via reamostragem por peso)
    scaler = StandardScaler().fit(F_tr)
    w = np.where(L_tr == 1, (L_tr == 0).sum() / max((L_tr == 1).sum(), 1), 1.0)
    mlp = MLPClassifier(hidden_layer_sizes=(N_HIDDEN,), activation="relu",
                        alpha=3e-2, max_iter=800, random_state=SEED,
                        early_stopping=True, n_iter_no_change=20)
    # sklearn MLP não aceita sample_weight; reamostra para balancear classes
    pos = np.where(L_tr == 1)[0]; neg = np.where(L_tr == 0)[0]
    reps = max(int(len(neg) / max(len(pos), 1)) - 1, 0)
    idx_bal = np.concatenate([np.arange(len(L_tr))] + [pos] * reps)
    rng.shuffle(idx_bal)
    mlp.fit(scaler.transform(F_tr[idx_bal]), L_tr[idx_bal])

    model = EmbeddedModel(scaler, mlp)

    # 3) métricas (mesma régua do reference)
    wm = ev.window_level_metrics(model, F_te, L_te, threshold=0.5)
    em = ev.event_level_metrics(ds, model, test_idx, WINDOW, STRIDE_EVAL,
                                alarm_severity=2, confirm_n=CONFIRM_S // STRIDE_EVAL)
    print(f"  [MLP embarcado] ROC AUC ............ {wm['roc_auc']:.4f}")
    print(f"  [MLP embarcado] Recall (detecção) .. {em['recall_deteccao']*100:.1f}%")
    print(f"  [MLP embarcado] Falso alarme ....... {em['falso_positivo_alarme']*100:.2f}%")
    print(f"  [MLP embarcado] Disparo indevido ... {em['falso_positivo_supressao']*100:.2f}%")
    print(f"  [MLP embarcado] Lead-time médio .... {em['lead_time_medio_s']:.0f} s")

    # 4) extrai pesos
    mean = scaler.mean_.astype(np.float64)
    scale = scaler.scale_.astype(np.float64)
    W1 = mlp.coefs_[0].astype(np.float64)        # (n_feat, n_hidden)
    b1 = mlp.intercepts_[0].astype(np.float64)   # (n_hidden,)
    W2 = mlp.coefs_[1][:, 0].astype(np.float64)  # (n_hidden,)
    b2 = float(mlp.intercepts_[1][0])
    n_feat = W1.shape[0]

    # 5) PROVA DE PARIDADE: forward manual vs sklearn (deve bater ~1e-9)
    probe = scaler.transform(F_te[:200])
    p_sklearn = mlp.predict_proba(probe)[:, 1]
    p_manual = forward_numpy(F_te[:200], mean, scale, W1, b1, W2, b2)
    max_err = float(np.max(np.abs(p_sklearn - p_manual)))
    print(f"  paridade forward manual vs sklearn: erro máx = {max_err:.2e}")
    assert max_err < 1e-6, "forward manual divergiu do sklearn!"

    # 6) escreve o header C
    _write_header(OUT_HEADER, mean, scale, W1, b1, W2, b2, n_feat, em, wm)
    print(f"  -> header escrito: {os.path.relpath(OUT_HEADER, HERE)}")

    # 7) escreve vetores de teste (janelas reais + features + prob esperada)
    _write_test_vectors(OUT_TESTS, ds, test_idx, model)
    print(f"  -> vetores de teste: {os.path.relpath(OUT_TESTS, HERE)}")
    print("OK.")


def _c_array(name, arr, per_line=6):
    arr = np.asarray(arr).ravel()
    s = f"static const float {name}[{arr.size}] = {{\n"
    for i in range(0, arr.size, per_line):
        chunk = ", ".join(f"{v:.8e}f" for v in arr[i:i + per_line])
        s += "    " + chunk + ",\n"
    return s + "};\n\n"


def _write_header(path, mean, scale, W1, b1, W2, b2, n_feat, em, wm):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    n_hidden = b1.size
    ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    lines = []
    lines.append("// ====================================================================")
    lines.append("// VULCAN ZERO(TM) - VZ-NeuroThermal :: modelo embarcado (GERADO)")
    lines.append("// NAO EDITAR A MAO. Regenerar com: firmware/tools/export_model.py")
    lines.append(f"// Gerado em: {ts}")
    lines.append("// Arquitetura: StandardScaler -> Dense(%d, ReLU) -> Dense(1, sigmoid)" % n_hidden)
    lines.append(f"// Metricas (teste sintetico): AUC={wm['roc_auc']:.4f} "
                 f"recall={em['recall_deteccao']*100:.0f}%% "
                 f"falso_alarme={em['falso_positivo_alarme']*100:.1f}%% "
                 f"lead={em['lead_time_medio_s']:.0f}s")
    lines.append("// ====================================================================")
    lines.append("#ifndef VZ_MODEL_H")
    lines.append("#define VZ_MODEL_H")
    lines.append("")
    lines.append(f"#define VZ_N_FEATURES {n_feat}")
    lines.append(f"#define VZ_N_HIDDEN   {n_hidden}")
    lines.append(f"#define VZ_N_CHANNELS {len(ph.SENSOR_CHANNELS)}")
    lines.append(f"#define VZ_WINDOW     {WINDOW}")
    lines.append(f"static const float VZ_BIAS_OUT = {b2:.8e}f;")
    lines.append("")
    lines.append("// limiares de severidade (prob -> 0..4)")
    th = ", ".join(f"{t:.4f}f" for t in SEVERITY_THRESHOLDS)
    lines.append(f"static const float VZ_SEV_THRESHOLDS[4] = {{ {th} }};")
    lines.append("")
    header = "\n".join(lines)
    body = ""
    body += _c_array("VZ_SCALER_MEAN", mean)
    body += _c_array("VZ_SCALER_SCALE", scale)
    body += _c_array("VZ_W1", W1)   # row-major (n_feat x n_hidden)
    body += _c_array("VZ_B1", b1)
    body += _c_array("VZ_W2", W2)   # (n_hidden,)
    footer = "#endif // VZ_MODEL_H\n"
    with open(path, "w") as f:
        f.write(header + "\n" + body + footer)


def _write_test_vectors(path, ds, test_idx, model, n_vectors=40):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    rng = np.random.default_rng(123)
    n_ch = len(ds.channels)
    rows = []
    # coleta janelas variadas (normais e de falha) do conjunto de teste
    picks = []
    for s in test_idx:
        ends = list(range(WINDOW, ds.X.shape[1] + 1, 25))
        for e in ends:
            picks.append((s, e))
    rng.shuffle(picks)
    picks = picks[:n_vectors]
    for s, e in picks:
        win = ds.X[s][e - WINDOW:e]                 # (WINDOW, n_ch)
        f_vec = feat._window_features(win)          # (n_feat,)
        p = float(model.predict_proba(f_vec[None, :])[0])
        flat_win = win.reshape(-1)                  # time-major: t0c0..t0c8, t1c0..
        rows.append(np.concatenate([flat_win, f_vec, [p]]))
    arr = np.asarray(rows)
    header = (",".join([f"w{t}_{c}" for t in range(WINDOW) for c in range(n_ch)])
              + "," + ",".join([f"f{i}" for i in range(arr.shape[1] - WINDOW * n_ch - 1)])
              + ",p_expected")
    np.savetxt(path, arr, delimiter=",", header=header, comments="", fmt="%.8e")


if __name__ == "__main__":
    main()
