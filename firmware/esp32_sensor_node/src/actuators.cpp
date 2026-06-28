// ====================================================================
// VULCAN ZERO(TM) - Camada de atuacao (supressao + isolamento)
// ====================================================================
#include <Arduino.h>
#include "actuators.h"
#include "config.h"

static bool g_suppression_active = false;
static unsigned long g_suppression_start_ms = 0;

void actuators_init() {
    pinMode(VZ_PIN_RELAY_SUPRESSAO, OUTPUT);
    pinMode(VZ_PIN_ISOLAR_CELULA, OUTPUT);
    pinMode(VZ_PIN_LED_STATUS, OUTPUT);
    pinMode(VZ_PIN_BUZZER, OUTPUT);
    // FAIL-SAFE: tudo desligado no boot
    digitalWrite(VZ_PIN_RELAY_SUPRESSAO, LOW);
    digitalWrite(VZ_PIN_ISOLAR_CELULA, LOW);
    digitalWrite(VZ_PIN_LED_STATUS, LOW);
    digitalWrite(VZ_PIN_BUZZER, LOW);
    g_suppression_active = false;
}

void actuators_trigger_suppression() {
    if (g_suppression_active) return;
    // 1) isola eletricamente a celula (hot-disconnection)
    digitalWrite(VZ_PIN_ISOLAR_CELULA, HIGH);
    // 2) abre a valvula / aciona o agente supressor
    digitalWrite(VZ_PIN_RELAY_SUPRESSAO, HIGH);
    digitalWrite(VZ_PIN_BUZZER, HIGH);
    g_suppression_active = true;
    g_suppression_start_ms = millis();
}

void actuators_service() {
    // watchdog de atuador: nao deixa a saida ligada alem do limite
    if (g_suppression_active &&
        (millis() - g_suppression_start_ms) >= (unsigned long)VZ_SUPPRESSION_MAX_MS) {
        digitalWrite(VZ_PIN_RELAY_SUPRESSAO, LOW);
        digitalWrite(VZ_PIN_BUZZER, LOW);
        // a celula permanece isolada (ISOLAR_CELULA continua HIGH) por seguranca
        g_suppression_active = false;
    }
}

void actuators_set_status(int severidade) {
    // LED: pisca mais rapido conforme a severidade sobe
    static unsigned long last = 0;
    static bool on = false;
    int period = (severidade >= 4) ? 80 : (severidade >= 3) ? 200 :
                 (severidade >= 2) ? 500 : (severidade >= 1) ? 1000 : 0;
    if (period == 0) { digitalWrite(VZ_PIN_LED_STATUS, LOW); on = false; return; }
    if (millis() - last >= (unsigned long)period) {
        last = millis(); on = !on;
        digitalWrite(VZ_PIN_LED_STATUS, on ? HIGH : LOW);
    }
}

bool actuators_suppression_active() {
    return g_suppression_active;
}
