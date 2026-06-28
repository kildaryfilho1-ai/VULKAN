// ====================================================================
// VULCAN ZERO(TM) - No de borda VZ-NeuroThermal (ESP32-S3)
//
// Loop @ 1 Hz:  sensores -> janela rolante -> features -> IA (rede neural)
//               -> severidade -> decisao (fusao multissensorial) -> atuacao
//               -> telemetria/alerta.  Tudo LOCAL e OFFLINE.
// ====================================================================
#include <Arduino.h>
#include "config.h"
#include "vz_types.h"
#include "ring_buffer.h"
#include "vz_inference.h"
#include "edge_runtime.h"
#include "sensors.h"
#include "actuators.h"
#include "telemetry.h"

static VzRingBuffer g_ring;
static VzEdgeRuntime g_rt;
static float g_window[VZ_WINDOW * VZ_N_CHANNELS];
static unsigned long g_next_sample_ms = 0;
static int g_last_sev = -1;

void setup() {
    Serial.begin(115200);
    delay(300);
    Serial.println("\n========================================================");
    Serial.println(" VULCAN ZERO(TM) :: no de borda VZ-NeuroThermal");
    Serial.printf (" modelo: %d features -> %d hidden | janela %ds @ %dms\n",
                   VZ_N_FEATURES, VZ_N_HIDDEN, VZ_WINDOW, VZ_SAMPLE_PERIOD_MS);
#if VZ_SIMULATION
    Serial.printf (" MODO: SIMULACAO (sem hardware) | injeta falha em t=%ds\n",
                   VZ_SIM_INJECT_FAILURE_AT_S);
#else
    Serial.println(" MODO: SENSORES REAIS");
#endif
    Serial.println("========================================================\n");

    sensors_init();
    actuators_init();
    telemetry_init();
    vz_ring_init(&g_ring);

    int confirm = VZ_CONFIRM_SECONDS * 1000 / VZ_SAMPLE_PERIOD_MS;  // amostras
    vz_edge_init(&g_rt, confirm, VZ_ALARM_SEVERITY, VZ_T_HARD_C, VZ_GAS_HARD_PPM);

    g_next_sample_ms = millis();
}

void loop() {
    telemetry_loop();      // mantem conexao MQTT
    actuators_service();   // watchdog do atuador (fail-safe)

    unsigned long now = millis();
    if ((long)(now - g_next_sample_ms) < 0) return;   // ainda nao e hora
    g_next_sample_ms += VZ_SAMPLE_PERIOD_MS;

    // 1) aquisicao
    VzSensorFrame frame;
    sensors_read(&frame);
    vz_ring_push(&g_ring, &frame);

    // aquece a janela antes de inferir
    if (!vz_ring_full(&g_ring)) {
        Serial.printf("[boot] preenchendo janela %d/%d\n", g_ring.count, VZ_WINDOW);
        return;
    }

    // 2) features + inferencia (rede neural na borda)
    vz_ring_copy_ordered(&g_ring, g_window);
    VzInferenceResult inf = vz_infer_window(g_window, VZ_WINDOW);

    // 3) decisao de borda com fusao multissensorial
    float temp = frame.ch[VZ_CH_TEMPERATURA];
    float gas  = frame.ch[VZ_CH_GAS_VOC];
    VzDecision d = vz_edge_update(&g_rt, &inf, temp, gas);

    // 4) status + telemetria periodica
    actuators_set_status(inf.severidade);
    telemetry_publish_frame(&frame, inf.risco, inf.severidade);

    // alerta na transicao de severidade (>= ATENCAO)
    if (d.alarme && inf.severidade != g_last_sev) {
        telemetry_publish_alert("ALARME", inf.risco, inf.severidade, temp, gas);
    }
    g_last_sev = inf.severidade;

    // 5) disparo de supressao (borda de subida, uma unica vez)
    if (d.disparar_supressao) {
        actuators_trigger_suppression();
        telemetry_publish_alert("SUPRESSAO", inf.risco, inf.severidade, temp, gas);
        Serial.println(">>> SUPRESSAO SETORIZADA DISPARADA + CELULA ISOLADA <<<");
    }
}
