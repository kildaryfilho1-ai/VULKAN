# 01 · Arquitetura em 7 Camadas — Fluxo Ponta a Ponta

O Vulcan Zero é montado com **componentes comerciais já disponíveis**. A inovação está na **integração inteligente** entre predição por IA, supressão setorizada e contenção — não em inventar um componente novo.

```
 ┌────────┐   ┌──────────┐   ┌─────────┐   ┌─────────┐   ┌────────────┐   ┌───────────┐   ┌───────────┐
 │ 1 Sen- │──▶│ 2 Wire-  │──▶│ 3 Gate- │──▶│ 4 Edge  │──▶│ 5 Rede     │──▶│ 6 Atua-   │──▶│ 7 Dash-   │
 │ sores  │   │ less     │   │ way     │   │ AI      │   │ Neural     │   │ dores     │   │ board     │
 └────────┘   └──────────┘   └─────────┘   └─────────┘   └────────────┘   └───────────┘   └───────────┘
```

| # | Camada | Função | Componentes comerciais (exemplos) |
|---|---|---|---|
| 1 | **Sensores** | Temperatura, gases, fumaça, tensão, corrente, umidade, vibração, pressão, BMS | Termopar tipo K · NTC 10K · MLX90614 (IR) · MQ-series (VOC) · sensor CO/HF · shunt · Hall ACS758 |
| 2 | **Wireless** | Telemetria sem fio por célula, multi-protocolo | LoRa SX1276 · ESP32 BLE/Wi-Fi · Zigbee CC2530 |
| 3 | **Gateway** | Recebe, valida e padroniza os pacotes de todos os sensores | Concentrador industrial |
| 4 | **Edge AI** | Computa **localmente**, sem nuvem/internet | ESP32-S3 · Raspberry Pi CM4 · NVIDIA Jetson Nano |
| 5 | **Rede Neural** | `VZ-NeuroThermal` — prevê risco e classifica severidade | TensorFlow Lite Micro · PyTorch · ONNX |
| 6 | **Atuadores** | Supressão e isolamento **setorizados** | Relé de estado sólido · válvula solenoide · contator DC · agente FK-5-1-12 / aerossol condensado |
| 7 | **Dashboard** | Mapa térmico, alarmes, relatórios e auditoria | Painel web/NOC |

## Os 4 subsistemas (famílias de produto)

- **VZ-NeuroThermal (IA de Borda)** — o cérebro preditivo (camadas 4–5). **Implementado neste repositório.**
- **Wireless Matrix** — rede matricial de Smart Tags por célula (camadas 1–3).
- **Supressão setorizada + Contenção estrutural** — o corpo e a armadura (camada 6 + blindagem balística, aerogel, vedação hermética).
- **Symbiosis (autocura elétrica)** — *hot-disconnection* + compensação dinâmica de barramento + reintegração plug & play.

## Decisão de borda (offline)

A decisão crítica nunca depende de rede externa: a camada 4 executa a rede neural da camada 5 e aciona a camada 6 em milissegundos, registrando tudo para auditoria na camada 7. Conectividade externa serve apenas para **alerta e telemetria**, nunca para a decisão de segurança.

## Conformidade-alvo

NFPA 855 (instalação de BESS) · UL 9540A (propagação de *thermal runaway*) · IATA/IMO (transporte) · ANAC/FAA (aviação).
