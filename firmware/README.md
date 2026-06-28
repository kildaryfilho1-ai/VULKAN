# 🔌 Firmware — VULCAN ZERO™

Firmware embarcado da **Wireless Matrix** e do **Edge AI** (camadas 1–6 da arquitetura).

## Nó implementado

➡️ **[`esp32_sensor_node/`](esp32_sensor_node/)** — nó de borda **funcional e verificado** para ESP32-S3:
aquisição dos 9 sensores → rede neural na borda (offline) → decisão por fusão multissensorial → supressão setorizada, com telemetria Wi-Fi/MQTT.

Veja o guia completo (build, flash, wiring, testes) em [`esp32_sensor_node/README.md`](esp32_sensor_node/README.md).

| Verificação | Resultado |
|---|---|
| Inferência C vs Python | erro de probabilidade **1,5 × 10⁻⁷** (bit-fiel) |
| Camadas Arduino | compilam (smoke test) |
| Replay integrado (simulação) | alarme **128 s** e supressão **79 s** antes da ignição |

## Ferramentas

- [`tools/export_model.py`](tools/export_model.py) — treina a rede compacta sobre as mesmas features do pacote `ai/` e gera `esp32_sensor_node/include/vz_model.h` + vetores de teste.

## Roadmap

- **Agora:** nó ESP32-S3 com rede neural embarcada (header C) + Wi-Fi/MQTT.
- **Fase 4:** drivers dos sensores reais do BOM; LoRa/BLE; stack autoencoder+LSTM via TensorFlow Lite Micro.
- **Fase 5:** integração no protótipo em escala real + ensaios.
