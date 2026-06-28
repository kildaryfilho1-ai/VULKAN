// ====================================================================
// VULCAN ZERO(TM) - Camada de aquisicao (HAL dos 9 sensores)
// ====================================================================
#include <Arduino.h>
#include <math.h>
#include "sensors.h"
#include "config.h"

static unsigned long g_sample_count = 0;

void sensors_init() {
    g_sample_count = 0;
#if !VZ_SIMULATION
    // Modo real: inicialize barramentos e ADCs aqui.
    // analogReadResolution(12);
    // Wire.begin();              // I2C para MLX90614, sensores digitais
    // ... inicializacao de cada driver (ver leitura abaixo)
#endif
}

unsigned long sensors_sim_seconds() {
    return g_sample_count;  // 1 amostra/seg
}

// --------------------------------------------------------------------
#if VZ_SIMULATION
// ---- SIMULADOR: baseline saudavel + cenario de falha opcional --------
// Reproduz a forma dos sinais usados no treino (escalas compativeis),
// permitindo demonstrar a deteccao ponta a ponta sem hardware.

static float pseudo_noise(float scale) {
    // ruido pseudoaleatorio leve e barato
    float r = (float)((esp_random() >> 8) & 0xFFFF) / 65535.0f - 0.5f;
    return r * 2.0f * scale;
}

static float smooth_ramp(float t, float t0, float t1, float hi) {
    if (t <= t0) return 0.0f;
    if (t >= t1) return hi;
    float u = (t - t0) / (t1 - t0);          // 0..1
    return hi * (u * u * (3.0f - 2.0f * u)); // smoothstep
}

void sensors_read(VzSensorFrame* f) {
    float t = (float)g_sample_count;

    // --- baseline saudavel ---
    float load = 0.8f + 0.5f * sinf(2.0f * 3.14159f * t / 240.0f);
    f->ch[VZ_CH_TEMPERATURA] = 30.0f + 2.5f * fabsf(load) + pseudo_noise(0.4f);
    f->ch[VZ_CH_TENSAO]      = 3.70f + pseudo_noise(0.02f);
    f->ch[VZ_CH_CORRENTE]    = 2.0f * load + pseudo_noise(0.1f);
    f->ch[VZ_CH_RESISTENCIA] = 28.0f + pseudo_noise(0.6f);
    f->ch[VZ_CH_GAS_VOC]     = 8.0f + fabsf(pseudo_noise(1.5f));
    f->ch[VZ_CH_CO]          = 1.0f + fabsf(pseudo_noise(0.3f));
    f->ch[VZ_CH_FUMACA]      = fabsf(pseudo_noise(0.4f));
    f->ch[VZ_CH_PRESSAO]     = 101.3f + pseudo_noise(0.3f);
    f->ch[VZ_CH_VIBRACAO]    = fabsf(0.02f + pseudo_noise(0.01f));

    // --- cenario de falha injetado (sobreaquecimento) ---
#if VZ_SIM_INJECT_FAILURE_AT_S > 0
    const float t0 = (float)VZ_SIM_INJECT_FAILURE_AT_S;  // onset do precursor
    const float t_ig = t0 + 150.0f;                      // ignicao
    if (t >= t0) {
        // precursores sobem ao longo da janela (calor externo + venting)
        f->ch[VZ_CH_TEMPERATURA] += smooth_ramp(t, t0, t_ig, 95.0f);
        f->ch[VZ_CH_GAS_VOC]     += smooth_ramp(t, t0, t_ig, 650.0f);
        f->ch[VZ_CH_CO]          += smooth_ramp(t, t0 + 5, t_ig, 90.0f);
        f->ch[VZ_CH_PRESSAO]     += smooth_ramp(t, t0, t_ig, 25.0f);
        f->ch[VZ_CH_RESISTENCIA] += smooth_ramp(t, t0, t_ig, 40.0f);
    }
    if (t >= t_ig) {
        // runaway: temperatura dispara, tensao colapsa, fumaca satura
        float dt = t - t_ig;
        f->ch[VZ_CH_TEMPERATURA] = 130.0f + 700.0f * (1.0f - expf(-dt / 30.0f));
        f->ch[VZ_CH_TENSAO]      = 3.7f - 2.2f * (1.0f - expf(-dt / 20.0f));
        f->ch[VZ_CH_FUMACA]     += 90.0f;
        f->ch[VZ_CH_GAS_VOC]    += 1200.0f;
    }
#endif

    g_sample_count++;
}

#else
// ---- DRIVERS REAIS (TEMPLATES) --------------------------------------
// Preencha cada funcao com o componente do BOM. Exemplos de referencia
// estao indicados; ajuste pinos/calibracao na bancada (Fase 4).

static float read_temperatura_C() {
    // Ex.: termistor NTC 10K em divisor -> Steinhart-Hart
    // int raw = analogRead(VZ_PIN_ADC_NTC); ... converter para C
    // Ou MLX90614 (IR) via I2C: mlx.readObjectTempC();
    return 25.0f; // TODO
}
static float read_tensao_V() {
    // Divisor resistivo do pack -> V real
    return 3.7f;  // TODO
}
static float read_corrente_A() {
    // Sensor Hall ACS758: V_out -> corrente
    return 0.0f;  // TODO
}
static float read_resistencia_mOhm() {
    // Estimativa via BMS (dV/dI) ou injecao de corrente conhecida
    return 28.0f; // TODO
}
static float read_gas_voc_ppm() {
    // MQ-series / sensor eletroquimico VOC (curva de calibracao)
    return 8.0f;  // TODO
}
static float read_co_ppm()    { return 1.0f; }   // TODO sensor CO
static float read_fumaca()    { return 0.0f; }   // TODO sensor particulado
static float read_pressao_kPa(){ return 101.3f; } // TODO transdutor de pressao
static float read_vibracao_g(){ return 0.02f; }  // TODO acelerometro (MPU/ADXL)

void sensors_read(VzSensorFrame* f) {
    f->ch[VZ_CH_TEMPERATURA] = read_temperatura_C();
    f->ch[VZ_CH_TENSAO]      = read_tensao_V();
    f->ch[VZ_CH_CORRENTE]    = read_corrente_A();
    f->ch[VZ_CH_RESISTENCIA] = read_resistencia_mOhm();
    f->ch[VZ_CH_GAS_VOC]     = read_gas_voc_ppm();
    f->ch[VZ_CH_CO]          = read_co_ppm();
    f->ch[VZ_CH_FUMACA]      = read_fumaca();
    f->ch[VZ_CH_PRESSAO]     = read_pressao_kPa();
    f->ch[VZ_CH_VIBRACAO]    = read_vibracao_g();
    g_sample_count++;
}
#endif
