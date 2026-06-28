// ====================================================================
// VULCAN ZERO(TM) - Runtime de decisao de borda (PORTATIL)
// Severidade -> alarme -> (fusao multissensorial) -> disparo de supressao.
// Mantém estado entre amostras (debounce de confirmacao).
// ====================================================================
#ifndef VZ_EDGE_RUNTIME_H
#define VZ_EDGE_RUNTIME_H

#include "vz_types.h"

typedef struct {
    int   confirm_needed;   // nº de amostras EMERGENCIA+corroboracao consecutivas
    int   alarm_severity;   // severidade minima para alarme
    float t_hard_c;         // corroboracao fisica: temperatura (C)
    float gas_hard_ppm;     // corroboracao fisica: gas VOC (ppm)
    // estado interno
    int   crit_streak;
    bool  suppression_latched;
} VzEdgeRuntime;

#ifdef __cplusplus
extern "C" {
#endif

void vz_edge_init(VzEdgeRuntime* rt, int confirm_needed, int alarm_severity,
                  float t_hard_c, float gas_hard_ppm);

// Atualiza com uma inferencia + leituras fisicas atuais (temp, gas).
// Retorna a decisao; `disparar_supressao` vem true UMA vez, no instante
// em que a confirmacao por fusao multissensorial e satisfeita.
VzDecision vz_edge_update(VzEdgeRuntime* rt, const VzInferenceResult* inf,
                          float temp_c, float gas_ppm);

void vz_edge_reset(VzEdgeRuntime* rt);

#ifdef __cplusplus
}
#endif

#endif // VZ_EDGE_RUNTIME_H
