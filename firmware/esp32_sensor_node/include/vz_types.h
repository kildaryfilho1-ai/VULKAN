// ====================================================================
// VULCAN ZERO(TM) - Tipos e constantes compartilhadas
// Codigo PORTATIL (sem dependencia de Arduino) -> compila no ESP32 e no PC.
// ====================================================================
#ifndef VZ_TYPES_H
#define VZ_TYPES_H

#include "vz_model.h"   // VZ_N_CHANNELS, VZ_WINDOW, VZ_N_FEATURES, ...

// Ordem CANONICA dos 9 canais sensoriais (igual ao treino em Python).
// NAO altere a ordem sem reexportar o modelo (export_model.py).
enum VzChannel {
    VZ_CH_TEMPERATURA = 0,   // C
    VZ_CH_TENSAO,            // V
    VZ_CH_CORRENTE,          // A
    VZ_CH_RESISTENCIA,       // mOhm
    VZ_CH_GAS_VOC,           // ppm
    VZ_CH_CO,                // ppm
    VZ_CH_FUMACA,            // rel
    VZ_CH_PRESSAO,           // kPa
    VZ_CH_VIBRACAO           // g
};

// 5 niveis de severidade (saida do classificador de borda)
enum VzSeverity {
    VZ_SEV_NORMAL = 0,
    VZ_SEV_VIGILANCIA,
    VZ_SEV_ATENCAO,
    VZ_SEV_CRITICO,
    VZ_SEV_EMERGENCIA
};

// Uma leitura instantanea dos 9 sensores
typedef struct {
    float ch[VZ_N_CHANNELS];
} VzSensorFrame;

// Resultado de uma inferencia
typedef struct {
    float risco;          // probabilidade de pre-falha [0,1]
    int   severidade;     // 0..4 (VzSeverity)
} VzInferenceResult;

// Decisao do runtime de borda
typedef struct {
    int  severidade;
    bool alarme;          // true quando alcanca/ultrapassa VZ_ALARM_SEVERITY
    bool disparar_supressao;  // true no instante em que confirma o disparo
} VzDecision;

#ifdef __cplusplus
extern "C" {
#endif

const char* vz_channel_name(int ch);
const char* vz_severity_name(int sev);

#ifdef __cplusplus
}
#endif

#endif // VZ_TYPES_H
