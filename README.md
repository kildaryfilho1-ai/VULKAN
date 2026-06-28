# 🔥 VULCAN ZERO™ — Ecossistema de Segurança Térmica Preditiva

> **The End of Fire.** Detecção por IA de borda + supressão setorizada para neutralizar o *thermal runaway* de baterias de lítio **antes da ignição**.

**Titular:** Kildery Melo Gois · **Empresa:** PlanetaNet Telecom · **Local:** Fortaleza/CE
**Patente:** Depositada no INPI · **Parceria (em negociação):** Centro de Tecnologia da UFC · FIEC
**Maturidade atual:** Protótipo Fase 1 — TRL 4 · **Normas-alvo:** NFPA 855 · UL 9540A

---

## O que é

O Vulcan Zero combina **Inteligência Artificial de Borda** (predição de falha) com **supressão térmica setorizada** para agir no *thermal runaway* de baterias de lítio **antes da primeira chama** — de forma autônoma, local e offline. Diferente de tudo que existe hoje, que é **reativo**, o Vulcan Zero é **preditivo e cirúrgico**.

Este repositório organiza o projeto de engenharia e contém o **primeiro código funcional da IA** (`VZ-NeuroThermal`), pronto para demonstração.

---

## 🚀 Demonstração rápida (a IA rodando hoje)

```bash
cd ai
pip install -r requirements.txt
python run_demo.py
```

Em ~20 segundos o pipeline gera o dataset proprietário, treina o detector, avalia e produz as **provas visuais** em `ai/outputs/`.

### Resultado validado (conjunto de teste, dados sintéticos)

| Métrica | Resultado | Significado |
|---|---|---|
| **Recall de detecção** | **100%** (30/30 eventos) | Toda falha foi detectada **antes** da ignição |
| **Lead-time médio** | **≈ 142 s** | Antecedência média do alarme em relação à ignição |
| **ROC AUC** | **0,9996** | Separabilidade do modelo (janela) |
| **Falso alarme (normal estressado)** | **4,7%** | Apenas vigilância — sem ação |
| **Disparo indevido de supressão** | **0%** | Debounce de 10 s evita acionamento falso |

> ⚠️ Protótipo Fase 1 (TRL 4): as métricas são obtidas em **dados sintéticos** fisicamente plausíveis e representam metas a serem **comprovadas em bancada** (UFC/SENAI) nas Fases 3–5. O objetivo desta entrega é provar que o método é **construível e mensurável** — não afirmar resultado final.

---

## 🗂️ Estrutura do projeto

```
VULCAN ZERO/
├── README.md                  ← este arquivo (visão geral + como rodar)
├── LICENSE.txt                ← licença proprietária / confidencialidade
│
├── ai/                        ← 🧠 IA VZ-NeuroThermal (CÓDIGO FUNCIONAL)
│   ├── run_demo.py            ← roda o pipeline completo num comando
│   ├── requirements.txt
│   ├── src/vz_neurothermal/   ← pacote da IA (física, dados, modelo, borda)
│   └── outputs/               ← gráficos, modelo treinado, métricas (gerados)
│
├── docs/                      ← 📄 documentação técnica
│   ├── 00_VISAO_GERAL.md
│   ├── 01_ARQUITETURA_7_CAMADAS.md
│   ├── 02_IA_VZ_NEUROTHERMAL.md
│   ├── 03_ROADMAP_TRL.md
│   ├── proposta/              ← proposta FINEP (+ versões)
│   └── engenharia/            ← documentos de viabilidade de engenharia
│
├── firmware/                  ← 🔌 nó de sensores ESP32 (scaffold — Fase 4)
├── hardware/                  ← 🛡️ BOM e contenção estrutural (scaffold)
└── dashboard/                 ← 📊 painel de operação (scaffold — Fase 4)
```

---

## 🧱 Os 4 subsistemas do ecossistema

| Subsistema | Papel | Status |
|---|---|---|
| **VZ-NeuroThermal (IA de Borda)** | O cérebro: prevê a falha antes da ignição | ✅ Protótipo funcional |
| **Wireless Matrix** | Telemetria sem fio por célula (ESP32 / LoRa / BLE) | 🔌 Scaffold (Fase 4) |
| **Supressão setorizada** | O corpo: neutraliza só a célula afetada | 🛡️ Especificação (Fase 4–5) |
| **Symbiosis (autocura elétrica)** | Hot-disconnection + compensação de barramento | 📄 Especificação |

Detalhes em [`docs/01_ARQUITETURA_7_CAMADAS.md`](docs/01_ARQUITETURA_7_CAMADAS.md).

---

## 📌 Status e próximos passos

- ✅ IA de borda — protótipo funcional ponta a ponta (este repositório)
- 🔄 Acordo de cooperação técnica com a UFC (carta de intenções)
- 🔜 Fase 2–3: substituir dados sintéticos por **dataset real de bancada** (ensaios de abuso térmico)
- 🔜 Fase 4: firmware ESP32 + exportação do modelo para TensorFlow Lite Micro
- 🔜 Fase 5: protótipo em escala real + ensaios destrutivos

---

*VULCAN ZERO™ — Propriedade Intelectual: Kildery Melo Gois | PlanetaNet Telecom · Patente depositada no INPI · Fortaleza, Ceará, Brasil.*
