// ====================================================================
// VULCAN ZERO(TM) - Extracao de features por janela (PORTATIL)
// Replica numericamente o pipeline de treino (NumPy, ddof=0).
// ====================================================================
#include "vz_features.h"
#include <math.h>
#include <float.h>

void vz_extract_features(const float* window, int n_steps, float* out) {
    const int C = VZ_N_CHANNELS;
    const int W = n_steps;

    // tendencia linear: x = 0..W-1 ; mesma formula do features.py
    const double x_mean = (double)(W - 1) / 2.0;
    double denom = 0.0;
    for (int t = 0; t < W; ++t) {
        double dx = (double)t - x_mean;
        denom += dx * dx;
    }
    denom += 1e-9;  // igual ao Python

    for (int c = 0; c < C; ++c) {
        // media
        double sum = 0.0;
        for (int t = 0; t < W; ++t) sum += window[t * C + c];
        double mean = sum / (double)W;

        // std (populacional, ddof=0), min, max, inclinacao
        double var = 0.0, slope_num = 0.0;
        double mn = DBL_MAX, mx = -DBL_MAX;
        for (int t = 0; t < W; ++t) {
            double v = window[t * C + c];
            double d = v - mean;
            var += d * d;
            slope_num += ((double)t - x_mean) * d;
            if (v < mn) mn = v;
            if (v > mx) mx = v;
        }
        double sd = sqrt(var / (double)W);
        double last = window[(W - 1) * C + c];
        double slope = slope_num / denom;

        float* o = &out[c * 6];
        o[0] = (float)mean;
        o[1] = (float)sd;
        o[2] = (float)mn;
        o[3] = (float)mx;
        o[4] = (float)last;
        o[5] = (float)slope;
    }
}
