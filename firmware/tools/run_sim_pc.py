#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
VULCAN ZERO(TM) - Simulacao do firmware no PC (Python puro)
============================================================

Roda EXATAMENTE a logica do no de borda (mesma rede neural do chip, lida do
arquivo include/vz_model.h), sem precisar de placa, sem PlatformIO e sem
bibliotecas externas (so a biblioteca padrao do Python).

Serve para VER a deteccao acontecer e demonstrar ao vivo:
  - injeta um thermal runaway aos 90 s (ignicao aos 240 s);
  - a rede neural na borda eleva a severidade e dispara o alarme;
  - a supressao so dispara com fusao multissensorial confirmada,
    ANTES da ignicao.

Uso (na pasta do projeto):
    python firmware/tools/run_sim_pc.py
"""

import os
import re
import math
import random

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_HEADER = os.path.join(HERE, "..", "esp32_sensor_node", "include", "vz_model.h")

# parametros (espelham config.h)
SAMPLE_PERIOD_S = 1
CONFIRM_SECONDS = 10
ALARM_SEVERITY = 2
T_HARD_C = 80.0
GAS_HARD_PPM = 250.0
INJECT_AT_S = 90
IGNITION_S = INJECT_AT_S + 150
SEED = 42

# ordem canonica dos 9 canais
CH_TEMP, CH_TENSAO, CH_CORR, CH_RES, CH_GAS, CH_CO, CH_FUMACA, CH_PRES, CH_VIB = range(9)
SEV_NAMES = ["NORMAL", "VIGILANCIA", "ATENCAO", "CRITICO", "EMERGENCIA"]


# --------------------------------------------------------------------------
# 1) carrega os pesos do mesmo header C usado no firmware
# --------------------------------------------------------------------------
def load_model(path):
    txt = open(path, "r", encoding="utf-8", errors="ignore").read()

    def scalar(name):
        m = re.search(name + r"\s*=\s*([-\d.eE+]+)f?\s*;", txt)
        return float(m.group(1))

    def define(name):
        m = re.search(r"#define\s+" + name + r"\s+(\d+)", txt)
        return int(m.group(1))

    def array(name):
        m = re.search(name + r"\s*\[[^\]]*\]\s*=\s*\{(.*?)\}", txt, re.S)
        vals = re.findall(r"[-\d.][\d.eE+\-]*", m.group(1))
        return [float(v) for v in vals]

    return {
        "n_feat": define("VZ_N_FEATURES"),
        "n_hidden": define("VZ_N_HIDDEN"),
        "n_ch": define("VZ_N_CHANNELS"),
        "window": define("VZ_WINDOW"),
        "bias_out": scalar("VZ_BIAS_OUT"),
        "thr": array("VZ_SEV_THRESHOLDS"),
        "mean": array("VZ_SCALER_MEAN"),
        "scale": array("VZ_SCALER_SCALE"),
        "W1": array("VZ_W1"),   # row-major (n_feat x n_hidden)
        "b1": array("VZ_B1"),
        "W2": array("VZ_W2"),
    }


# --------------------------------------------------------------------------
# 2) extracao de features (identica ao firmware / Python de treino)
# --------------------------------------------------------------------------
def extract_features(window, n_ch):
    W = len(window)
    x_mean = (W - 1) / 2.0
    denom = sum((t - x_mean) ** 2 for t in range(W)) + 1e-9
    out = []
    for c in range(n_ch):
        col = [window[t][c] for t in range(W)]
        mean = sum(col) / W
        var = sum((v - mean) ** 2 for v in col) / W
        slope = sum((t - x_mean) * (col[t] - mean) for t in range(W)) / denom
        out += [mean, math.sqrt(var), min(col), max(col), col[-1], slope]
    return out


# --------------------------------------------------------------------------
# 3) inferencia (scaler -> Dense ReLU -> Dense sigmoid)
# --------------------------------------------------------------------------
def infer(feats, M):
    nf, nh = M["n_feat"], M["n_hidden"]
    xs = [(feats[i] - M["mean"][i]) / M["scale"][i] for i in range(nf)]
    h = []
    for j in range(nh):
        acc = M["b1"][j]
        for i in range(nf):
            acc += xs[i] * M["W1"][i * nh + j]
        h.append(acc if acc > 0.0 else 0.0)   # ReLU
    z = M["bias_out"] + sum(h[j] * M["W2"][j] for j in range(nh))
    return 1.0 / (1.0 + math.exp(-z))          # sigmoid


def severity(p, thr):
    s = 0
    for k in range(4):
        if p >= thr[k]:
            s = k + 1
    return s


# --------------------------------------------------------------------------
# 4) simulador de sensores (espelha sensors.cpp, modo simulacao)
# --------------------------------------------------------------------------
def smooth_ramp(t, t0, t1, hi):
    if t <= t0:
        return 0.0
    if t >= t1:
        return hi
    u = (t - t0) / (t1 - t0)
    return hi * (u * u * (3.0 - 2.0 * u))


def noise(scale):
    return (random.random() * 2.0 - 1.0) * scale


def read_sensors(t):
    load = 0.8 + 0.5 * math.sin(2.0 * math.pi * t / 240.0)
    f = [0.0] * 9
    f[CH_TEMP] = 30.0 + 2.5 * abs(load) + noise(0.4)
    f[CH_TENSAO] = 3.70 + noise(0.02)
    f[CH_CORR] = 2.0 * load + noise(0.1)
    f[CH_RES] = 28.0 + noise(0.6)
    f[CH_GAS] = 8.0 + abs(noise(1.5))
    f[CH_CO] = 1.0 + abs(noise(0.3))
    f[CH_FUMACA] = abs(noise(0.4))
    f[CH_PRES] = 101.3 + noise(0.3)
    f[CH_VIB] = abs(0.02 + noise(0.01))
    # falha injetada (sobreaquecimento)
    if t >= INJECT_AT_S:
        f[CH_TEMP] += smooth_ramp(t, INJECT_AT_S, IGNITION_S, 95.0)
        f[CH_GAS] += smooth_ramp(t, INJECT_AT_S, IGNITION_S, 650.0)
        f[CH_CO] += smooth_ramp(t, INJECT_AT_S + 5, IGNITION_S, 90.0)
        f[CH_PRES] += smooth_ramp(t, INJECT_AT_S, IGNITION_S, 25.0)
        f[CH_RES] += smooth_ramp(t, INJECT_AT_S, IGNITION_S, 40.0)
    if t >= IGNITION_S:
        dt = t - IGNITION_S
        f[CH_TEMP] = 130.0 + 700.0 * (1.0 - math.exp(-dt / 30.0))
        f[CH_TENSAO] = 3.7 - 2.2 * (1.0 - math.exp(-dt / 20.0))
        f[CH_FUMACA] += 90.0
        f[CH_GAS] += 1200.0
    return f


# --------------------------------------------------------------------------
# 5) loop principal (espelha main.cpp)
# --------------------------------------------------------------------------
def main():
    import sys
    path = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_HEADER
    if not os.path.exists(path):
        print("ERRO: nao achei vz_model.h em", path)
        print("Rode a partir da pasta do projeto, ou passe o caminho como argumento.")
        return 2
    M = load_model(path)
    random.seed(SEED)
    confirm_needed = CONFIRM_SECONDS * 1000 // (SAMPLE_PERIOD_S * 1000)

    print("=" * 60)
    print(" VULCAN ZERO(TM) :: simulacao do firmware no PC")
    print(" rede neural: %d features -> %d hidden (lida de vz_model.h)" % (M["n_feat"], M["n_hidden"]))
    print(" injecao de falha em t=%ds | ignicao (simulada) em t=%ds" % (INJECT_AT_S, IGNITION_S))
    print("=" * 60 + "\n")

    win = []
    crit_streak = 0
    last_sev = -1
    alarm_t = supr_t = None

    for t in range(260):
        frame = read_sensors(t)
        win.append(frame)
        if len(win) > M["window"]:
            win.pop(0)
        if len(win) < M["window"]:
            continue

        feats = extract_features(win, M["n_ch"])
        p = infer(feats, M)
        sev = severity(p, M["thr"])

        # decisao de borda + fusao multissensorial
        alarme = sev >= ALARM_SEVERITY
        corrobora = (frame[CH_TEMP] >= T_HARD_C) or (frame[CH_GAS] >= GAS_HARD_PPM)
        crit_streak = crit_streak + 1 if (sev >= 4 and corrobora) else 0

        if sev != last_sev:
            print(" t=%3ds  sev=%-11s risco=%.3f  T=%4.0fC  gas=%5.0fppm"
                  % (t, SEV_NAMES[sev], p, frame[CH_TEMP], frame[CH_GAS]))
            last_sev = sev
        if alarme and alarm_t is None:
            alarm_t = t
        if supr_t is None and crit_streak >= confirm_needed:
            supr_t = t
            print("\n >>> SUPRESSAO SETORIZADA DISPARADA + CELULA ISOLADA (t=%ds) <<<\n" % t)

    print("-" * 60)
    if alarm_t is not None:
        print(" 1o ALARME ...... t=%ds  (%ds ANTES da ignicao)" % (alarm_t, IGNITION_S - alarm_t))
    if supr_t is not None:
        print(" SUPRESSAO ...... t=%ds  (%ds ANTES da ignicao)" % (supr_t, IGNITION_S - supr_t))
    ok = supr_t is not None and supr_t < IGNITION_S
    print(" RESULTADO ...... %s" % (">>> OK: supressao ANTES da ignicao" if ok else "verificar"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
