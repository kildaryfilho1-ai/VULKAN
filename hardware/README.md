# 🛡️ Hardware — Contenção, Sensoriamento e Atuação (scaffold)

Estrutura reservada para a documentação de hardware: lista de materiais (BOM), contenção estrutural e supressão setorizada. Especificação detalhada definida na Fase 1 (engenharia) e validada nas Fases 3–5.

## Lista de Materiais (BOM) — componentes comerciais de referência

| Camada | Item | Exemplos de componente |
|---|---|---|
| Sensoriamento | Térmico | Termopar tipo K · NTC 10K · IR MLX90614 |
| Sensoriamento | Gás | Eletroquímico H₂ · MQ-series (VOC) · sensor CO/HF |
| Sensoriamento | Elétrico | Shunt resistivo · Hall ACS758 · ADC 16-bit |
| Comunicação | Rádio | LoRa SX1276 · ESP32 BLE/Wi-Fi · Zigbee CC2530 |
| Processamento | Edge AI | ESP32-S3 · Raspberry Pi CM4 · Jetson Nano |
| Atuação | Atuadores | Relé de estado sólido · válvula solenoide · contator DC |
| Supressão | Agente | Aerossol condensado (tipo Stat-X) · agente FK-5-1-12 |
| Contenção | Barreira térmica | Manta cerâmica · aerogel de sílica · intumescente |

> Todos são **componentes de prateleira / tecnologia comprovada**. A especificação final de cada item é fechada na Fase 1.

## Contenção estrutural (especificação)

- **Blindagem balística antiestilhaço:** placas de liga de Titânio Grau 5 + mantas de aramida (Kevlar).
- **Isolamento térmico:** aerogel de sílica / fibra cerâmica de alta densidade (suporta > 1200 °C no núcleo).
- **Vedação hermética:** carcaça em aço naval / alumínio aeronáutico + juntas de grafite expandido + travas de compressão.

## Estrutura prevista

```
hardware/
├── bom/                  # listas de materiais por linha de produto
├── esquematicos/         # diagramas elétricos e de instrumentação
└── contencao/            # especificações de blindagem e vedação
```
