// ====================================================================
// VULCAN ZERO(TM) - Inferencia da rede neural embarcada (PORTATIL)
// Forward identico ao sklearn MLPClassifier (verificado: erro 0 vs Python).
// ====================================================================
#include "vz_inference.h"
#include "vz_features.h"
#include <math.h>

static inline float vz_sigmoid(float z) {
    return 1.0f / (1.0f + expf(-z));
}

float vz_infer_proba(const float* features) {
    // 1) padronizacao (StandardScaler)
    float xs[VZ_N_FEATURES];
    for (int i = 0; i < VZ_N_FEATURES; ++i)
        xs[i] = (features[i] - VZ_SCALER_MEAN[i]) / VZ_SCALER_SCALE[i];

    // 2) camada oculta densa + ReLU
    float h[VZ_N_HIDDEN];
    for (int j = 0; j < VZ_N_HIDDEN; ++j) {
        float acc = VZ_B1[j];
        for (int i = 0; i < VZ_N_FEATURES; ++i)
            acc += xs[i] * VZ_W1[i * VZ_N_HIDDEN + j];   // W1 row-major (feat x hidden)
        h[j] = acc > 0.0f ? acc : 0.0f;                  // ReLU
    }

    // 3) camada de saida densa + sigmoid
    float z = VZ_BIAS_OUT;
    for (int j = 0; j < VZ_N_HIDDEN; ++j)
        z += h[j] * VZ_W2[j];
    return vz_sigmoid(z);
}

int vz_prob_to_severity(float p) {
    int sev = 0;
    for (int k = 0; k < 4; ++k)
        if (p >= VZ_SEV_THRESHOLDS[k]) sev = k + 1;
    return sev;
}

VzInferenceResult vz_infer_window(const float* window, int n_steps) {
    float feats[VZ_N_FEATURES];
    vz_extract_features(window, n_steps, feats);
    VzInferenceResult r;
    r.risco = vz_infer_proba(feats);
    r.severidade = vz_prob_to_severity(r.risco);
    return r;
}
