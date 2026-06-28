# 🧠 VZ-NeuroThermal AI — IA de Borda do VULCAN ZERO™

Detecção **preditiva** de *thermal runaway* em baterias de lítio: o modelo lê a telemetria multissensor e estima, em tempo real e **offline**, a probabilidade de pré-falha — disparando alarme e supressão setorizada **antes da ignição**.

> Software **VZ-IA-01** — registro em andamento no INPI. Protótipo Fase 1 (TRL 4).

---

## Como rodar

```bash
pip install -r requirements.txt
python run_demo.py
```

Saídas geradas em `outputs/`:

| Arquivo | Conteúdo |
|---|---|
| `dashboard.png` | Painel-resumo para apresentação (KPIs + gráficos) |
| `deteccao_evento.png` | Prova visual: o risco sobe **antes** da ignição |
| `matriz_confusao.png` | Matriz de confusão (nível de janela) |
| `importancia_sensores.png` | Quais sinais mais preveem a falha (explicabilidade) |
| `metricas.json` | Todas as métricas numéricas |
| `modelo_vz_ia_01.pkl` | Modelo treinado (serializado) |
| `amostra_dataset.csv` | Amostra do dataset sintético gerado |

---

## Como funciona (pipeline)

```
   [1] Gerador físico        [2] Features de janela      [3] Detector VZ-IA-01
   de dados sintéticos  ──▶  (média, desvio, tendência ──▶  (Gradient Boosting)
   (9 sensores, 6 falhas)     dT/dt, dGás/dt, ...)          → P(pré-falha) ∈ [0,1]
                                                                    │
                                                                    ▼
                                            [5] Runtime de Borda  ◀── [4] 5 níveis de
                                            (debounce + atuação)       severidade
```

### Os 9 canais sensoriais
temperatura · tensão · corrente · resistência interna · gás (VOC) · CO · fumaça · pressão · vibração

### Os 6 cenários de falha modelados
`sobrecarga` · `sobreaquecimento` · `curto_interno` · `sub_descarga` · `abuso_mecanico` · `envelhecimento`

### Os 5 níveis de severidade
`NORMAL` → `VIGILANCIA` → `ATENCAO` → `CRITICO` → `EMERGENCIA` (dispara supressão)

---

## Estrutura do código

```
src/vz_neurothermal/
├── physics.py        Constantes e primitivas de sinal do thermal runaway
├── synthetic.py      Gerador do dataset proprietário (normal + 6 falhas + confusores benignos)
├── features.py       Extração de features por janela deslizante
├── model.py          Detector VZ-IA-01 + mapeamento de severidade
├── edge_runtime.py   Simulação do Edge AI (inferência online + decisão de atuação)
└── evaluate.py       Métricas (recall, falso positivo, lead-time) e suporte aos gráficos
run_demo.py           Orquestra tudo em um comando
```

---

## Por que estes números são honestos

- **O dataset não existe pronto no mercado** (a própria análise de engenharia reconhece isso). Aqui ele é **gerado fisicamente** — e é o ativo central a ser calibrado com medições reais de bancada nas Fases 2–3.
- O gerador inclui **confusores benignos** (carga rápida em dia quente, lombadas, respiros de gás) que imitam um precursor inicial. Por isso o falso alarme **não é zero** — é ~4,7%, realista.
- A **supressão** só dispara após confirmação sustentada (debounce de 10 s) → 0 disparos indevidos no teste, comportamento esperado de um sistema de segurança.
- Métricas **a nível de evento** (detectou a falha antes da ignição?) e não só de janela.

## Roadmap técnico da IA

| Fase | Evolução |
|---|---|
| **Agora (Fase 1)** | Baseline Gradient Boosting sobre features de janela — leve, explicável, roda offline |
| **Fase 3** | Substituir dados sintéticos por dataset real de bancada (UFC/SENAI) |
| **Fase 4** | Stack de produção: autoencoder + LSTM + classificador (a doc de engenharia) |
| **Fase 4–5** | Exportar para **TensorFlow Lite Micro** e rodar no ESP32-S3 / Jetson Nano |

A interface da classe `VZNeuroThermalDetector` (`fit` / `predict_proba` / `predict_severity`) é mantida para troca transparente do "miolo" do modelo.
