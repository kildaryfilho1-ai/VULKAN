# 03 · Roadmap de Maturidade Tecnológica (TRL)

A validação sobe de escala de forma **gradual e segura** — metodologia padrão de desenvolvimento tecnológico. Nenhum teste é feito num BESS de MWh logo de início.

```
 TRL 4 ──▶ TRL 5 ──▶ TRL 6–7 ──▶ TRL 8
 Bancada   Módulo    Rack         Campo
 célula    pequeno   piloto       (BESS real)
```

| Etapa | Escala | O que se valida |
|---|---|---|
| **TRL 4 · Bancada** | Célula única (18650/21700) | Ensaios de abuso térmico; coleta de assinaturas; treino inicial da IA |
| **TRL 5 · Módulo** | Conjunto de células + barreiras | Supressão setorizada e anti-propagação |
| **TRL 6–7 · Rack** | 100–500 kWh integrado | Ciclo ponta a ponta com atuação real |
| **TRL 8 · Campo** | BESS real com cliente | Operação assistida em ambiente relevante |

## Cronograma de P&D (12 meses)

| Fase | Meses | Objetivo | Entregáveis |
|---|---|---|---|
| **1 · Homologação e arquitetura** | 01 | Base legal + escopo + equipe | Acordo UFC/FIEC; equipe; especificação de hardware |
| **2 · Modelagem e simulação** | 02–03 | Validar design antes do físico | Modelo 3D; simulação criogênica; **dataset de bancada** |
| **3 · Testes de bancada** | 04–06 | Validação laboratorial | Telemetria sem fio (ESP32); maquete setorizada; relatório técnico |
| **4 · Firmware e IA** | 07–09 | Construir o cérebro | Firmware de borda; stack autoencoder+LSTM+classificador; APIs; **export TF Lite Micro** |
| **5 · Protótipo real** | 10–12 | Escala real + ensaios destrutivos | Protótipo funcional; ensaios; dados para publicação |

## Posição atual

✅ **Protótipo Fase 1 (TRL 4) da IA entregue neste repositório** — pipeline funcional, métricas mensuráveis e provas visuais, sobre dataset sintético.

🔜 **Próximo marco crítico:** Fase 2–3 com a UFC — gerar o **dataset real de bancada** (ensaios de abuso térmico em células reais), que substitui o sintético e se torna o ativo proprietário central do projeto.

## Onde a IA evolui em cada fase

- **Fase 1 (agora):** baseline explicável (Gradient Boosting) sobre dados sintéticos.
- **Fase 3:** re-treino com dados reais de bancada.
- **Fase 4:** arquitetura de produção (autoencoder + LSTM + classificador) e embarque no ESP32-S3 / Jetson via TensorFlow Lite Micro.
- **Fase 5:** validação em condições reais com ensaios destrutivos.
