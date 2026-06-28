// ====================================================================
// VULCAN ZERO(TM) - Inferencia da rede neural embarcada (PORTATIL)
// StandardScaler -> Dense(ReLU) -> Dense(sigmoid), pesos em vz_model.h
// ====================================================================
#ifndef VZ_INFERENCE_H
#define VZ_INFERENCE_H

#include "vz_types.h"

#ifdef __cplusplus
extern "C" {
#endif

// Recebe VZ_N_FEATURES features -> probabilidade de pre-falha [0,1].
float vz_infer_proba(const float* features);

// Mapeia probabilidade -> nivel de severidade (0..4).
int vz_prob_to_severity(float p);

// Conveniencia: janela (row-major) -> resultado completo.
VzInferenceResult vz_infer_window(const float* window, int n_steps);

#ifdef __cplusplus
}
#endif

#endif // VZ_INFERENCE_H
