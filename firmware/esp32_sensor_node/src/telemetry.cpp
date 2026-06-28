// ====================================================================
// VULCAN ZERO(TM) - Telemetria e alertas
// ====================================================================
#include <Arduino.h>
#include "telemetry.h"
#include "config.h"

#if VZ_TELEMETRY_WIFI_MQTT
#include <WiFi.h>
#include <PubSubClient.h>
#include <ArduinoJson.h>

static WiFiClient g_wifi;
static PubSubClient g_mqtt(g_wifi);

static void wifi_ensure() {
    if (WiFi.status() == WL_CONNECTED) return;
    WiFi.mode(WIFI_STA);
    WiFi.begin(VZ_WIFI_SSID, VZ_WIFI_PASS);
    unsigned long t0 = millis();
    while (WiFi.status() != WL_CONNECTED && millis() - t0 < 8000) delay(200);
}

static void mqtt_ensure() {
    if (g_mqtt.connected()) return;
    g_mqtt.setServer(VZ_MQTT_BROKER, VZ_MQTT_PORT);
    g_mqtt.connect(VZ_MQTT_CLIENT_ID);
}
#endif

void telemetry_init() {
    Serial.printf("[TELEM] no=%s local=%s\n", VZ_NODE_ID, VZ_NODE_LOCAL);
#if VZ_TELEMETRY_WIFI_MQTT
    wifi_ensure();
    mqtt_ensure();
    Serial.printf("[TELEM] WiFi=%s MQTT=%s\n",
                  WiFi.status() == WL_CONNECTED ? "ok" : "off",
                  g_mqtt.connected() ? "ok" : "off");
#endif
#if VZ_TELEMETRY_LORA
    // TODO Fase 4: LoRa.begin(BAND); configurar SX1276 (SPI + pinos)
#endif
#if VZ_TELEMETRY_BLE
    // TODO Fase 4: BLEDevice::init("VulcanZero"); criar servico/caracteristica
#endif
}

void telemetry_loop() {
#if VZ_TELEMETRY_WIFI_MQTT
    if (!g_mqtt.connected()) { wifi_ensure(); mqtt_ensure(); }
    g_mqtt.loop();
#endif
}

void telemetry_publish_frame(const VzSensorFrame* f, float risco, int severidade) {
    // eco no Serial (sempre)
    Serial.printf("[T=%-5s] risco=%.3f T=%.1fC V=%.2f gas=%.0fppm\n",
                  vz_severity_name(severidade), risco,
                  f->ch[VZ_CH_TEMPERATURA], f->ch[VZ_CH_TENSAO], f->ch[VZ_CH_GAS_VOC]);
#if VZ_TELEMETRY_WIFI_MQTT
    if (!g_mqtt.connected()) return;
    JsonDocument doc;   // ArduinoJson 7: documento elastico (recomendado)
    doc["node"] = VZ_NODE_ID;
    doc["risco"] = risco;
    doc["severidade"] = vz_severity_name(severidade);
    JsonObject s = doc["sensores"].to<JsonObject>();
    for (int c = 0; c < VZ_N_CHANNELS; ++c) s[vz_channel_name(c)] = f->ch[c];
    char buf[512];
    size_t n = serializeJson(doc, buf);
    g_mqtt.publish(VZ_MQTT_TOPIC_TELEM, (const uint8_t*)buf, n, false);
#endif
}

void telemetry_publish_alert(const char* tipo, float risco, int severidade,
                             float temp_c, float gas_ppm) {
    Serial.printf("\n*** ALERTA [%s] sev=%s risco=%.3f T=%.1fC gas=%.0fppm ***\n\n",
                  tipo, vz_severity_name(severidade), risco, temp_c, gas_ppm);
#if VZ_TELEMETRY_WIFI_MQTT
    if (!g_mqtt.connected()) return;
    JsonDocument doc;   // ArduinoJson 7: documento elastico (recomendado)
    doc["node"] = VZ_NODE_ID;
    doc["local"] = VZ_NODE_LOCAL;
    doc["tipo"] = tipo;                 // "ALARME" | "SUPRESSAO"
    doc["severidade"] = vz_severity_name(severidade);
    doc["risco"] = risco;
    doc["temp_c"] = temp_c;
    doc["gas_ppm"] = gas_ppm;
    doc["ts_ms"] = millis();
    char buf[384];
    size_t n = serializeJson(doc, buf);
    g_mqtt.publish(VZ_MQTT_TOPIC_ALERT, (const uint8_t*)buf, n, true /*retain*/);
#endif
}
