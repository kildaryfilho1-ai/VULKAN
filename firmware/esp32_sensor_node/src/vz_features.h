// ====================================================================
// VULCAN ZERO(TM) - Extracao de features por janela (PORTATIL)
// Espelho EXATO de ai/src/vz_neurothermal/features.py::_window_features
// ====================================================================
#ifndef VZ_FEATURES_H
#define VZ_FEATURES_H

#include "vz_types.h"

#ifdef __cplusplus
extern "C" {
#endif

// Recebe a janela em ordem temporal, row-major [t*VZ_N_CHANNELS + c],
// com `n_steps` linhas e VZ_N_CHANNELS colunas.
// Escreve VZ_N_FEATURES features em `out`, ordem canal-major:
//   por canal c: [media, std, min, max, ultimo, inclinacao]
void vz_extract_features(const float* window, int n_steps, float* out);

#ifdef __cplusplus
}
#endif

#endif // VZ_FEATURES_H
