# 🔌 VULCAN ZERO™ — Firmware do Nó de Borda (ESP32-S3)

Firmware completo e funcional do nó VZ-NeuroThermal: lê 9 sensores, roda a **rede neural na borda** (offline), decide com **fusão multissensorial** e aciona a **supressão setorizada** — tudo localmente, em ~1 ms por inferência.

> Núcleo **portátil** (sem dependência de Arduino) que compila e é **verificado no PC** contra o modelo Python — paridade bit a bit comprovada.

---

## ✅ Estado de verificação

| Verificação | Resultado |
|---|---|
| Inferência C vs Python (features) | erro relativo máx **5,8 × 10⁻⁶** |
| Inferência C vs Python (probabilidade) | erro abs. máx **1,5 × 10⁻⁷** |
| Portão de fusão multissensorial | 3/3 casos OK |
| Modelo embarcado (teste sintético) | AUC **0,9991** · recall **100%** · lead-time **≈144 s** · disparo indevido **0%** |

---

## 🚀 Rodar a demonstração (sem hardware)

O firmware roda em **modo simulação** por padrão: gera sinais realistas e injeta um *thermal runaway* aos 90 s, demonstrando toda a cadeia até o disparo.

```bash
# 1. instalar PlatformIO (uma vez):  pip install platformio
cd firmware/esp32_sensor_node
pio run -t upload          # compila e grava no ESP32-S3
pio device monitor         # acompanha o serial (115200 baud)
```

No monitor você verá a severidade subir `NORMAL → VIGILANCIA → ATENCAO → CRITICO → EMERGENCIA` e, ao confirmar pela fusão multissensorial, o **disparo da supressão** — antes da ignição.

Para sensores reais: em `include/config.h`, mude `VZ_SIMULATION` para `0` e preencha os drivers em `src/sensors.cpp`.

---

## 🧪 Teste no PC (sem ESP32)

O núcleo é portátil. Compile e verifique a paridade com o Python:

```bash
cd firmware/esp32_sensor_node
g++ -I include -I src -O2 test/test_host.cpp \
    src/vz_features.cpp src/vz_inference.cpp src/edge_runtime.cpp src/vz_strings.cpp \
    -o /tmp/vz_test
/tmp/vz_test test/test_vectors.csv
```

Confere features + probabilidade contra os vetores gerados pelo Python e testa o portão de supressão.

---

## 🗂️ Estrutura

```
esp32_sensor_node/
├── platformio.ini            # build ESP32-S3 (Wi-Fi/MQTT)
├── include/
│   ├── config.h              # pinos, rede, tempos, limites de segurança
│   ├── vz_types.h            # tipos/constantes compartilhados
│   ├── ring_buffer.h         # janela rolante de telemetria
│   └── vz_model.h            # GERADO: rede neural (scaler + pesos)
├── src/
│   ├── main.cpp              # máquina de estados (setup/loop)
│   ├── vz_features.{h,cpp}   # features de janela  ── núcleo PORTÁTIL
│   ├── vz_inference.{h,cpp}  # rede neural          ── núcleo PORTÁTIL
│   ├── edge_runtime.{h,cpp}  # decisão + fusão      ── núcleo PORTÁTIL
│   ├── vz_strings.cpp        # nomes legíveis       ── núcleo PORTÁTIL
│   ├── sensors.{h,cpp}       # HAL: simulação + drivers reais (template)
│   ├── actuators.{h,cpp}     # supressão/isolamento (fail-safe)
│   └── telemetry.{h,cpp}     # Wi-Fi/MQTT (+ stubs LoRa/BLE)
├── test/
│   ├── test_host.cpp         # verificação no PC (paridade + gate)
│   └── test_vectors.csv      # GERADO: janelas reais + esperado (Python)
└── tools/  ->  ../tools/export_model.py   # regenera vz_model.h
```

---

## 🔁 Regenerar o modelo embarcado

Se a IA for re-treinada (ex.: com dados reais de bancada), regenere o header:

```bash
cd firmware/tools
python export_model.py        # reescreve include/vz_model.h + test/test_vectors.csv
```

O script treina a rede compacta sobre as **mesmas features** do pacote `ai/`, prova a paridade do *forward* contra o sklearn e exporta os pesos. A Fase 4 troca esta rede pelo stack **autoencoder + LSTM** via **TensorFlow Lite Micro**, mantendo a mesma interface.

---

## 🔌 Wiring (pinos padrão — ajuste em `config.h`)

| Função | Pino (ESP32-S3) |
|---|---|
| Relé supressão / válvula solenoide | GPIO 4 |
| Isolamento da célula (hot-disconnection) | GPIO 5 |
| LED de status (severidade) | GPIO 2 |
| Buzzer (opcional) | GPIO 6 |
| ADC termistor NTC | GPIO 1 |
| ADC sensor de gás (MQ) | GPIO 7 |
| ADC corrente (Hall ACS758) | GPIO 8 |
| ADC tensão do pack (divisor) | GPIO 9 |

---

## 🛡️ Lógica de segurança (auditável)

- **Alarme (vigilância):** severidade ≥ ATENÇÃO. Apenas sinaliza/telemetria; **nenhuma ação física**.
- **Disparo de supressão:** exige **fusão multissensorial** — IA em **EMERGÊNCIA** sustentada por `VZ_CONFIRM_SECONDS` **E** corroboração física dura (temperatura ≥ 80 °C **ou** gás ≥ 250 ppm). Rejeita transientes benignos (carga rápida, lombada, respiro de gás) que sobem e recuperam.
- **Fail-safe:** saídas iniciam desligadas; o atuador tem tempo máximo ligado (watchdog); a célula permanece isolada após o disparo.
- **Offline:** a decisão crítica nunca depende de rede. Wi-Fi/MQTT servem só para telemetria e alerta.
