# 02 · Design da IA — VZ-NeuroThermal (VZ-IA-01)

Documento de engenharia da IA de borda. Para rodar, ver [`../ai/README.md`](../ai/README.md).

## Objetivo

Estimar, em tempo real e **offline**, a probabilidade de **pré-falha térmica** a partir da telemetria multissensor, disparando alarme e supressão **antes da ignição** — com alto recall e baixíssimo disparo indevido.

## Base científica

O *thermal runaway* é precedido por **sinais precursores mensuráveis** minutos a horas antes da ignição:
- *venting* de gases (VOC / CO) pela decomposição do eletrólito;
- micro-variação e deriva de tensão;
- aumento da resistência interna;
- expansão da célula (pressão / *swelling*);
- aceleração da taxa de variação de temperatura (**dT/dt**).

A IA aprende a reconhecer a **combinação sustentada** desses sinais — e a distingui-la de transientes benignos (carga rápida, lombada, respiro de gás) que não evoluem para falha.

## Pipeline

### 1. Dataset proprietário (gerado fisicamente)
Como o dado real não existe pronto, o módulo `synthetic.py` gera séries temporais de **9 sensores** a 1 Hz, em operação normal e em **6 cenários de falha**, com janela precursora e ignição parametrizadas. Inclui **confusores benignos** (inclusive estresse térmico correlacionado) para tornar o problema realista. Na Fase 3, este gerador é calibrado/substituído por medições de bancada (UFC/SENAI) — mantendo o mesmo formato de dados.

### 2. Features por janela
Para cada instante, observa-se a janela dos últimos 30 s e extrai-se por canal: média, desvio, mínimo, máximo, último valor e **inclinação** (tendência → dT/dt, dGás/dt, ...). A taxa de variação é decisiva: distingue falha incipiente de ruído.

### 3. Modelo (Fase 1 — baseline)
`HistGradientBoosting` sobre as features de janela. Escolhido por ser **leve, rápido de treinar, explicável** (importância de variáveis) e executável offline. Saída: probabilidade de pré-falha `p ∈ [0,1]`.

### 4. Severidade (5 níveis)
`p` é mapeado em `NORMAL → VIGILANCIA → ATENCAO → CRITICO → EMERGENCIA`. Apenas `EMERGENCIA` confirmada dispara supressão.

### 5. Runtime de borda (`edge_runtime.py`)
Processa a telemetria amostra a amostra, mantém buffer rolante, calcula severidade e aplica **debounce**: a supressão só é acionada após N segundos de `EMERGENCIA` sustentada (fusão temporal) — reduzindo falso positivo a praticamente zero.

## Resultados (conjunto de teste · dados sintéticos)

| Métrica | Valor |
|---|---|
| ROC AUC (janela) | 0,9996 |
| Recall de detecção (evento, antes da ignição) | 100% (30/30) |
| Lead-time médio / mediano | ≈ 142 s / 131 s |
| Lead-time mínimo | ≈ 24 s |
| Falso alarme (normal estressado) | 4,7% |
| Disparo indevido de supressão | 0% |

> **Importante:** TRL 4 — números obtidos em dados sintéticos plausíveis; são **metas a comprovar em bancada**, não garantia de desempenho.

## Métricas-alvo do projeto (a comprovar nas Fases 3–5)
Tempo de detecção < 1 s · Recall > 95% · Falso positivo < 2% · Operação local (offline).

## Explicabilidade
O módulo de importância por permutação mostra **quais sinais** mais pesam na predição (tipicamente gás/VOC, dT/dt, pressão e resistência) — essencial para auditoria e para a publicação científica.

## Roadmap do modelo
Fase 1: baseline Gradient Boosting (atual) → Fase 4: stack **autoencoder + LSTM + classificador** → exportação **TensorFlow Lite Micro** para ESP32-S3 / Jetson. A interface da classe `VZNeuroThermalDetector` é estável para troca do "miolo" sem reescrever o pipeline.
