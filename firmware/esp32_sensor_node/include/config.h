// ====================================================================
// VULCAN ZERO(TM) - Configuracao do no de borda ESP32-S3
// Edite este arquivo para ajustar pinos, rede, tempos e seguranca.
// ====================================================================
#ifndef VZ_CONFIG_H
#define VZ_CONFIG_H

// --------------------------------------------------------------------
// MODO DE OPERACAO
// VZ_SIMULATION 1 -> gera sinais sinteticos (roda/demonstra SEM hardware)
// VZ_SIMULATION 0 -> le os sensores reais (drivers em sensors.cpp)
// (pode ser sobrescrito em platformio.ini via -DVZ_SIMULATION=...)
// --------------------------------------------------------------------
#ifndef VZ_SIMULATION
#define VZ_SIMULATION 1
#endif

// Em simulacao: injeta um evento de falha apos N segundos (0 = nunca)
#define VZ_SIM_INJECT_FAILURE_AT_S   90
#define VZ_SIM_FAILURE_SCENARIO      "sobreaquecimento"

// --------------------------------------------------------------------
// AMOSTRAGEM (deve casar com o treino: 1 Hz)
// --------------------------------------------------------------------
#define VZ_SAMPLE_PERIOD_MS   1000      // 1 amostra/seg

// --------------------------------------------------------------------
// SEGURANCA / LOGICA DE DISPARO (fusao multissensorial)
// Supressao so dispara com: EMERGENCIA (IA) sustentada por
// VZ_CONFIRM_SECONDS E corroboracao fisica (temp OU gas duros).
// --------------------------------------------------------------------
#define VZ_ALARM_SEVERITY     2         // ATENCAO -> alarme acionavel (vigilancia)
#define VZ_CONFIRM_SECONDS    10        // s de EMERGENCIA sustentada p/ disparar
#define VZ_T_HARD_C           80.0f     // corroboracao: temperatura dura (C)
#define VZ_GAS_HARD_PPM       250.0f    // corroboracao: gas VOC duro (ppm)
#define VZ_SUPPRESSION_MAX_MS 8000      // tempo maximo do atuador ligado (fail-safe)

// --------------------------------------------------------------------
// PINOS (ESP32-S3) -- ajuste conforme a placa/protótipo
// --------------------------------------------------------------------
#define VZ_PIN_RELAY_SUPRESSAO   4      // rele de estado solido / valvula solenoide
#define VZ_PIN_ISOLAR_CELULA     5      // hot-disconnection (isolamento eletrico)
#define VZ_PIN_LED_STATUS        2      // LED de status (severidade)
#define VZ_PIN_BUZZER            6      // alarme sonoro (opcional)

// ADCs dos sensores analogicos (exemplos; ver sensors.cpp)
#define VZ_PIN_ADC_NTC           1      // termistor NTC
#define VZ_PIN_ADC_GAS           7      // sensor de gas (MQ-series)
#define VZ_PIN_ADC_CORRENTE      8      // sensor Hall ACS758
#define VZ_PIN_ADC_TENSAO        9      // divisor de tensao do pack

// --------------------------------------------------------------------
// CONECTIVIDADE
// Selecione UM backend ativo. Wi-Fi/MQTT e o padrao testavel.
// --------------------------------------------------------------------
#define VZ_TELEMETRY_WIFI_MQTT   1
#define VZ_TELEMETRY_LORA        0      // stub pronto (telemetry.cpp)
#define VZ_TELEMETRY_BLE         0      // stub pronto (telemetry.cpp)

// Wi-Fi
#define VZ_WIFI_SSID          "SUA_REDE_WIFI"
#define VZ_WIFI_PASS          "SUA_SENHA"

// MQTT
#define VZ_MQTT_BROKER        "192.168.0.10"
#define VZ_MQTT_PORT          1883
#define VZ_MQTT_CLIENT_ID     "vulcan-zero-node-01"
#define VZ_MQTT_TOPIC_TELEM   "vulcanzero/node01/telemetria"
#define VZ_MQTT_TOPIC_ALERT   "vulcanzero/node01/alerta"

// Identificacao do no (vai nos alertas)
#define VZ_NODE_ID            "NODE-01"
#define VZ_NODE_LOCAL         "BESS-A / Rack-03"

#endif // VZ_CONFIG_H
