#!/usr/bin/env python3
"""
VULCAN ZERO™ — VZ-NeuroThermal AI · DEMO PONTA A PONTA
=======================================================

Um único comando que executa o pipeline completo da IA de borda:

  1. Gera o dataset sintético proprietário (normal + 6 cenários de falha)
  2. Extrai features de janela e treina o detector VZ-IA-01
  3. Avalia no conjunto de teste (recall, falso positivo, lead-time, AUC)
  4. Simula o Edge AI em um evento real (decisão + disparo de supressão)
  5. Gera a "prova visual" para a banca (gráficos em ai/outputs/)

Uso:
    python run_demo.py

Saídas (em ai/outputs/):
    metricas.json              - todas as métricas
    deteccao_evento.png        - prova visual: risco sobe ANTES da ignição
    dashboard.png              - painel-resumo para apresentação
    matriz_confusao.png        - matriz de confusão
    importancia_sensores.png   - quais sinais mais preveem a falha
    modelo_vz_ia_01.pkl        - modelo treinado
    amostra_dataset.csv        - amostra do dataset gerado

Autor: PlanetaNet Telecom — Projeto VULCAN ZERO™
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np

# permite rodar a partir da pasta ai/ sem instalar o pacote
sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch

from vz_neurothermal import physics as ph
from vz_neurothermal import features as feat
from vz_neurothermal.synthetic import VulcanDataGenerator
from vz_neurothermal.model import VZNeuroThermalDetector, SEVERITY_THRESHOLDS, prob_to_severity
from vz_neurothermal.edge_runtime import VulcanEdgeRuntime
from vz_neurothermal import evaluate as ev

# ---------------------------------------------------------------------------
# Configuração
# ---------------------------------------------------------------------------
OUT = Path(__file__).resolve().parent / "outputs"
OUT.mkdir(parents=True, exist_ok=True)
SEED = 42
WINDOW, STRIDE_TRAIN, STRIDE_EVAL = 30, 5, 2
CONFIRM_S = 10  # segundos de EMERGÊNCIA sustentada p/ disparar supressão

# Paleta da marca VULCAN ZERO
C_BG = "#080808"; C_PANEL = "#141414"; C_BLUE = "#1a8fff"
C_TEXT = "#f0ede8"; C_MUTED = "#888888"; C_GRID = "#222222"
SEV_COLORS = ["#2e7d32", "#9e9d24", "#f9a825", "#ef6c00", "#d50000"]


def style_axes(ax):
    ax.set_facecolor(C_PANEL)
    for spine in ax.spines.values():
        spine.set_color(C_GRID)
    ax.tick_params(colors=C_MUTED, labelsize=8)
    ax.grid(True, color=C_GRID, linewidth=0.5, alpha=0.6)
    ax.xaxis.label.set_color(C_TEXT); ax.yaxis.label.set_color(C_TEXT)


# ---------------------------------------------------------------------------
def main():
    t0 = time.time()
    print("=" * 64)
    print("  VULCAN ZERO™ — VZ-NeuroThermal AI · pipeline de demonstração")
    print("=" * 64)

    # 1) DATASET --------------------------------------------------------
    print("\n[1/5] Gerando dataset sintético proprietário...")
    gen = VulcanDataGenerator(n_steps=600, seed=SEED)
    ds = gen.generate(n_normal=140, n_per_failure=28)  # 140 + 6*28 = 308 seq
    n_seq = ds.X.shape[0]
    print(f"      {n_seq} sequências x {ds.X.shape[1]} s x {ds.X.shape[2]} sensores")
    print(f"      cenários: normal + {', '.join(ph.FAILURE_SCENARIOS)}")
    ds.to_long_dataframe().iloc[::20].to_csv(OUT / "amostra_dataset.csv", index=False)

    # split por sequência (estratificado por cenário)
    rng = np.random.default_rng(SEED)
    idx_by_label = {}
    for s in range(n_seq):
        idx_by_label.setdefault(ds.meta[s].label, []).append(s)
    train_idx, test_idx = [], []
    for label, idxs in idx_by_label.items():
        idxs = np.array(idxs); rng.shuffle(idxs)
        cut = int(0.7 * len(idxs))
        train_idx += list(idxs[:cut]); test_idx += list(idxs[cut:])
    train_idx, test_idx = np.array(train_idx), np.array(test_idx)
    print(f"      treino: {len(train_idx)} seq | teste: {len(test_idx)} seq")

    # 2) FEATURES + TREINO ---------------------------------------------
    print("\n[2/5] Extraindo features e treinando o detector VZ-IA-01...")
    F_tr, L_tr, _ = feat.build_dataset(ds.X[train_idx], ds.y[train_idx], WINDOW, STRIDE_TRAIN)
    F_te, L_te, _ = feat.build_dataset(ds.X[test_idx], ds.y[test_idx], WINDOW, STRIDE_TRAIN)
    # pesos balanceados (pré-falha é minoria)
    w = np.where(L_tr == 1, (L_tr == 0).sum() / max((L_tr == 1).sum(), 1), 1.0)
    det = VZNeuroThermalDetector(feature_names=feat.feature_names(), random_state=SEED)
    det.fit(F_tr, L_tr, sample_weight=w)
    det.save(OUT / "modelo_vz_ia_01.pkl")
    print(f"      treino: {len(F_tr)} janelas | features: {F_tr.shape[1]}")

    # 3) MÉTRICAS -------------------------------------------------------
    print("\n[3/5] Avaliando no conjunto de teste...")
    wm = ev.window_level_metrics(det, F_te, L_te, threshold=0.5)
    em = ev.event_level_metrics(ds, det, test_idx, WINDOW, STRIDE_EVAL,
                                alarm_severity=2, confirm_n=CONFIRM_S // STRIDE_EVAL)
    metrics = {
        "modelo": "VZ-IA-01 (HistGradientBoosting · baseline Fase 1)",
        "n_sequencias": int(n_seq),
        "n_falhas_teste": em["n_falhas"],
        "n_normais_teste": em["n_normais"],
        "janela_s": WINDOW,
        "roc_auc": wm["roc_auc"],
        "recall_deteccao_antes_ignicao": em["recall_deteccao"],
        "recall_supressao_antes_ignicao": em["recall_supressao"],
        "falso_positivo_alarme": em["falso_positivo_alarme"],
        "falso_positivo_supressao": em["falso_positivo_supressao"],
        "lead_time_medio_s": em["lead_time_medio_s"],
        "lead_time_mediano_s": em["lead_time_mediano_s"],
        "lead_time_min_s": em["lead_time_min_s"],
        "lead_time_p90_s": em["lead_time_p90_s"],
        "tempo_resposta_medio_s": em["tempo_resposta_medio_s"],
        "matriz_confusao": wm["matriz_confusao"],
        "precision_janela": wm["precision"],
        "especificidade_janela": wm["especificidade"],
    }
    (OUT / "metricas.json").write_text(json.dumps(metrics, indent=2, ensure_ascii=False))
    metrics["_lead_times"] = em["lead_times"]  # para o histograma (não vai no json)
    print(f"      ROC AUC ................. {wm['roc_auc']:.4f}")
    print(f"      Recall (deteccao) ....... {em['recall_deteccao']*100:.1f}%")
    print(f"      Falso positivo (disparo)  {em['falso_positivo_supressao']*100:.2f}%  | falso alarme {em['falso_positivo_alarme']*100:.2f}%")
    print(f"      Lead-time medio ......... {em['lead_time_medio_s']:.0f} s antes da ignicao")

    # 4) DEMO EDGE AI ---------------------------------------------------
    print("\n[4/5] Simulando o Edge AI em um evento real...")
    demo_seq_idx = pick_demo_event(ds, test_idx)
    runtime = VulcanEdgeRuntime(det, window=WINDOW, stride=1, confirm_n=CONFIRM_S, alarm_severity=2)
    res = runtime.run(ds.X[demo_seq_idx], dt=ds.dt, verbose=True)
    m = ds.meta[demo_seq_idx]
    print(f"      Cenário simulado: {m.label.upper()} | ignição em t={m.t_ignition:.0f}s")
    if res.t_alarme is not None:
        print(f"      → 1º alarme acionável em t={res.t_alarme:.0f}s "
              f"({m.t_ignition - res.t_alarme:.0f}s ANTES da ignição)")
    if res.t_supressao is not None:
        print(f"      → SUPRESSÃO disparada em t={res.t_supressao:.0f}s "
              f"({m.t_ignition - res.t_supressao:.0f}s antes da ignição)")

    # 5) GRÁFICOS -------------------------------------------------------
    print("\n[5/5] Gerando provas visuais em ai/outputs/...")
    plot_event(ds, demo_seq_idx, det, OUT / "deteccao_evento.png", res)
    plot_confusion(wm["matriz_confusao"], OUT / "matriz_confusao.png")
    plot_importance(det, F_te, L_te, OUT / "importancia_sensores.png")
    plot_dashboard(ds, demo_seq_idx, det, metrics, OUT / "dashboard.png", res)
    print("      OK: deteccao_evento.png, dashboard.png, matriz_confusao.png, importancia_sensores.png")

    print("\n" + "=" * 64)
    print(f"  CONCLUÍDO em {time.time()-t0:.1f}s — saídas em: {OUT}")
    print("=" * 64)


def pick_demo_event(ds, test_idx):
    """Escolhe um evento de falha didático (precursor claro) para a demo."""
    pref = ["sobreaquecimento", "sobrecarga", "envelhecimento"]
    for label in pref:
        for s in test_idx:
            if ds.meta[s].label == label:
                return s
    # fallback: primeira falha
    for s in test_idx:
        if ds.meta[s].is_failure:
            return s
    return test_idx[0]


# ---------------------------------------------------------------------------
# Gráficos
# ---------------------------------------------------------------------------
def _risk_curve(ds, s, det):
    feats, end_idx = feat.extract_sequence(ds.X[s], WINDOW, 1)
    p = det.predict_proba(feats)
    return end_idx * ds.dt, p


def plot_event(ds, s, det, path, res):
    """Prova visual: sensores + risco subindo ANTES da ignição."""
    m = ds.meta[s]
    seq = ds.X[s]
    t = np.arange(seq.shape[0]) * ds.dt
    ch = {c: i for i, c in enumerate(ds.channels)}
    tr, pr = _risk_curve(ds, s, det)

    fig, (a1, a2) = plt.subplots(2, 1, figsize=(11, 7.2), sharex=True,
                                 gridspec_kw={"height_ratios": [1.1, 1]})
    fig.patch.set_facecolor(C_BG)

    # --- painel 1: sinais sensoriais ---
    style_axes(a1)
    a1.plot(t, seq[:, ch["temperatura_c"]], color="#ff5630", lw=1.8, label="Temperatura (°C)")
    a1.set_ylabel("Temperatura (°C)")
    a1b = a1.twinx(); a1b.set_facecolor("none")
    a1b.plot(t, seq[:, ch["gas_voc_ppm"]], color="#ffd54f", lw=1.4, label="Gás VOC (ppm)")
    a1b.tick_params(colors=C_MUTED, labelsize=8); a1b.set_ylabel("Gás VOC (ppm)", color="#ffd54f")
    a1.set_title(f"VULCAN ZERO™ — Detecção de pré-falha · cenário: {m.label.upper()}",
                 color=C_TEXT, fontsize=12, fontweight="bold", loc="left", pad=10)
    # marcações
    a1.axvline(m.t_precursor_onset, color=C_MUTED, ls=":", lw=1)
    a1.axvline(m.t_ignition, color="#ff1744", ls="--", lw=1.5)
    a1.text(m.t_ignition, a1.get_ylim()[1]*0.95, "  IGNIÇÃO", color="#ff1744",
            fontsize=9, fontweight="bold", va="top")
    a1.text(m.t_precursor_onset, a1.get_ylim()[1]*0.62, " precursor", color=C_MUTED, fontsize=8)
    l1, lab1 = a1.get_legend_handles_labels(); l2, lab2 = a1b.get_legend_handles_labels()
    a1.legend(l1 + l2, lab1 + lab2, loc="upper left", facecolor=C_PANEL,
              edgecolor=C_GRID, labelcolor=C_TEXT, fontsize=8)

    # --- painel 2: risco + faixas de severidade ---
    style_axes(a2)
    bands = [0] + SEVERITY_THRESHOLDS + [1.0]
    for i in range(5):
        a2.axhspan(bands[i], bands[i+1], color=SEV_COLORS[i], alpha=0.10)
    a2.plot(tr, pr, color=C_BLUE, lw=2.2, label="Risco (IA)")
    a2.axvline(m.t_ignition, color="#ff1744", ls="--", lw=1.5)
    a2.set_ylim(0, 1); a2.set_ylabel("Risco de pré-falha"); a2.set_xlabel("Tempo (s)")

    # alarme e supressão (resultado do Edge AI reaproveitado)
    if res.t_alarme is not None:
        a2.axvline(res.t_alarme, color="#ffd54f", ls="-", lw=1.2)
        # seta de lead-time
        y = 0.5
        arr = FancyArrowPatch((res.t_alarme, y), (m.t_ignition, y),
                              arrowstyle="<->", color=C_TEXT, lw=1.3, mutation_scale=12)
        a2.add_patch(arr)
        a2.text((res.t_alarme + m.t_ignition)/2, y+0.05,
                f"LEAD-TIME ≈ {m.t_ignition - res.t_alarme:.0f}s",
                color=C_TEXT, fontsize=9, ha="center", fontweight="bold")
    if res.t_supressao is not None:
        a2.axvline(res.t_supressao, color="#d50000", ls="-", lw=1.2)
        a2.text(res.t_supressao, 0.92, " SUPRESSÃO", color="#ff5252", fontsize=8, fontweight="bold")
    a2.legend(loc="upper left", facecolor=C_PANEL, edgecolor=C_GRID, labelcolor=C_TEXT, fontsize=8)

    fig.tight_layout()
    fig.savefig(path, dpi=140, facecolor=C_BG)
    plt.close(fig)


def plot_confusion(cm, path):
    cm = np.array(cm)
    fig, ax = plt.subplots(figsize=(4.6, 4.2)); fig.patch.set_facecolor(C_BG)
    style_axes(ax); ax.grid(False)
    im = ax.imshow(cm, cmap="Blues")
    labels = ["Normal", "Pré-falha"]
    ax.set_xticks([0, 1]); ax.set_yticks([0, 1])
    ax.set_xticklabels(labels); ax.set_yticklabels(labels)
    ax.set_xlabel("Previsto"); ax.set_ylabel("Real")
    ax.set_title("Matriz de Confusão (janela)", color=C_TEXT, fontsize=11, fontweight="bold")
    total = cm.sum()
    for i in range(2):
        for j in range(2):
            ax.text(j, i, f"{cm[i,j]:,}\n{cm[i,j]/total*100:.1f}%",
                    ha="center", va="center", fontsize=10,
                    color="white" if cm[i, j] > cm.max()/2 else C_TEXT, fontweight="bold")
    fig.tight_layout(); fig.savefig(path, dpi=140, facecolor=C_BG); plt.close(fig)


def plot_importance(det, F, L, path, top=12):
    imp = det.permutation_importance_proxy(F, L, n_repeats=4)
    names = det.feature_names
    order = np.argsort(imp)[::-1][:top]
    fig, ax = plt.subplots(figsize=(8.5, 5)); fig.patch.set_facecolor(C_BG)
    style_axes(ax); ax.grid(True, axis="x", color=C_GRID, alpha=0.5)
    y = np.arange(len(order))[::-1]
    ax.barh(y, imp[order], color=C_BLUE, alpha=0.85)
    ax.set_yticks(y); ax.set_yticklabels([names[i].replace("__", " · ") for i in order], fontsize=8)
    ax.set_xlabel("Importância (queda de AUC ao permutar)")
    ax.set_title("Quais sinais mais preveem a falha (explicabilidade)",
                 color=C_TEXT, fontsize=11, fontweight="bold", loc="left")
    fig.tight_layout(); fig.savefig(path, dpi=140, facecolor=C_BG); plt.close(fig)


def plot_dashboard(ds, s, det, metrics, path, res):
    """Painel-resumo para a apresentação ao reitor."""
    m = ds.meta[s]; seq = ds.X[s]
    t = np.arange(seq.shape[0]) * ds.dt
    ch = {c: i for i, c in enumerate(ds.channels)}
    tr, pr = _risk_curve(ds, s, det)

    fig = plt.figure(figsize=(13, 7.4)); fig.patch.set_facecolor(C_BG)
    gs = fig.add_gridspec(2, 3, height_ratios=[1, 1], width_ratios=[1.4, 1, 1],
                          hspace=0.42, wspace=0.32, left=0.06, right=0.97, top=0.86, bottom=0.10)

    fig.text(0.06, 0.95, "VULCAN ZERO™", color=C_BLUE, fontsize=20, fontweight="bold")
    fig.text(0.06, 0.915, "VZ-NeuroThermal AI · Painel de Validação (Protótipo Fase 1)",
             color=C_TEXT, fontsize=11)
    fig.text(0.97, 0.95, "THE END OF FIRE", color=C_MUTED, fontsize=9,
             ha="right", style="italic")

    # painel grande: evento + risco
    ax = fig.add_subplot(gs[0, :2]); style_axes(ax)
    ax.plot(t, seq[:, ch["temperatura_c"]] / seq[:, ch["temperatura_c"]].max(),
            color="#ff5630", lw=1.4, label="Temperatura (norm.)")
    ax.plot(t, seq[:, ch["gas_voc_ppm"]] / max(seq[:, ch["gas_voc_ppm"]].max(), 1),
            color="#ffd54f", lw=1.2, label="Gás VOC (norm.)")
    ax.plot(tr, pr, color=C_BLUE, lw=2.4, label="Risco (IA)")
    ax.axvline(m.t_ignition, color="#ff1744", ls="--", lw=1.4)
    ax.text(m.t_ignition, 1.02, "IGNIÇÃO", color="#ff1744", fontsize=8, fontweight="bold", ha="center")
    if res.t_alarme is not None:
        ax.axvline(res.t_alarme, color="#ffd54f", lw=1)
        ax.text(res.t_alarme, 0.5, f" alarme\n {m.t_ignition-res.t_alarme:.0f}s antes",
                color=C_TEXT, fontsize=7.5)
    ax.set_ylim(0, 1.08); ax.set_xlabel("Tempo (s)")
    ax.set_title(f"Detecção preditiva · cenário {m.label.upper()}", color=C_TEXT,
                 fontsize=10, fontweight="bold", loc="left")
    ax.legend(loc="center left", facecolor=C_PANEL, edgecolor=C_GRID, labelcolor=C_TEXT, fontsize=7.5)

    # KPIs (canto superior direito)
    axk = fig.add_subplot(gs[0, 2]); axk.axis("off"); axk.set_facecolor(C_BG)
    kpis = [
        ("RECALL · ANTES DA IGNIÇÃO", f"{metrics['recall_deteccao_antes_ignicao']*100:.0f}%", "#2e7d32"),
        ("LEAD-TIME MÉDIO", f"{metrics['lead_time_medio_s']:.0f}s", "#ffd54f"),
        ("ROC AUC", f"{metrics['roc_auc']:.4f}", C_BLUE),
        ("FALSO ALARME (NORMAL)", f"{metrics['falso_positivo_alarme']*100:.1f}%", "#ff5630"),
    ]
    for i, (lbl, val, col) in enumerate(kpis):
        yy = 0.92 - i * 0.245
        axk.text(0.0, yy, val, color=col, fontsize=23, fontweight="bold", transform=axk.transAxes)
        axk.text(0.0, yy - 0.075, lbl, color=C_MUTED, fontsize=8, transform=axk.transAxes)

    # lead-time histograma
    ax2 = fig.add_subplot(gs[1, 0]); style_axes(ax2)
    lt = metrics.get("_lead_times", [])
    if lt:
        ax2.hist(lt, bins=12, color=C_BLUE, alpha=0.85, edgecolor=C_BG)
        ax2.axvline(np.mean(lt), color="#ffd54f", ls="--", lw=1.3)
        ax2.text(np.mean(lt), ax2.get_ylim()[1]*0.9, f" média {np.mean(lt):.0f}s",
                 color="#ffd54f", fontsize=8)
    ax2.set_title("Antecedência (lead-time) por evento", color=C_TEXT, fontsize=9.5,
                  fontweight="bold", loc="left")
    ax2.set_xlabel("Segundos antes da ignição"); ax2.set_ylabel("Nº de eventos")

    # matriz de confusão
    ax3 = fig.add_subplot(gs[1, 1]); style_axes(ax3); ax3.grid(False)
    cm = np.array(metrics["matriz_confusao"])
    ax3.imshow(cm, cmap="Blues"); ax3.set_xticks([0, 1]); ax3.set_yticks([0, 1])
    ax3.set_xticklabels(["Normal", "Pré-falha"], fontsize=7.5)
    ax3.set_yticklabels(["Normal", "Pré-falha"], fontsize=7.5)
    ax3.set_title("Matriz de confusão", color=C_TEXT, fontsize=9.5, fontweight="bold", loc="left")
    tot = cm.sum()
    for i in range(2):
        for j in range(2):
            ax3.text(j, i, f"{cm[i,j]/tot*100:.1f}%", ha="center", va="center",
                     fontsize=9, color="white" if cm[i,j] > cm.max()/2 else C_TEXT, fontweight="bold")

    # severidade ao longo do evento
    ax4 = fig.add_subplot(gs[1, 2]); style_axes(ax4)
    sev = prob_to_severity(pr)
    ax4.step(tr, sev, color=C_BLUE, lw=1.8, where="post")
    ax4.axvline(m.t_ignition, color="#ff1744", ls="--", lw=1.2)
    ax4.set_yticks(range(5)); ax4.set_yticklabels(ph.SEVERITY_LEVELS, fontsize=6.8)
    ax4.set_ylim(-0.3, 4.3); ax4.set_xlabel("Tempo (s)")
    ax4.set_title("Escalada de severidade", color=C_TEXT, fontsize=9.5, fontweight="bold", loc="left")

    fig.text(0.06, 0.025, f"Disparo indevido de supressão: {metrics['falso_positivo_supressao']*100:.1f}% no teste ({metrics['n_normais_teste']} normais) · debounce {CONFIRM_S}s  |  recall de janela {metrics['recall_supressao_antes_ignicao']*100:.0f}% · protótipo Fase 1 (TRL 4) — métricas em dados sintéticos, a validar em bancada", color=C_MUTED, fontsize=7.5)
    fig.savefig(path, dpi=140, facecolor=C_BG); plt.close(fig)


if __name__ == "__main__":
    main()
