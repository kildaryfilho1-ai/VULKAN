// ====================================================================
// VULCAN ZERO(TM) - Verificacao no PC (host) do nucleo do firmware
//
// 1) PARIDADE: para cada janela real (test_vectors.csv), confere que a
//    extracao de features e a inferencia em C batem com o Python.
// 2) GATE: testa a logica de fusao multissensorial do runtime de borda.
//
// Compilar (sem hardware):
//   g++ -I include -I src -O2 test/test_host.cpp \
//       src/vz_features.cpp src/vz_inference.cpp src/edge_runtime.cpp \
//       src/vz_strings.cpp -o /tmp/vz_test && /tmp/vz_test
// ====================================================================
#include <cstdio>
#include <cstdlib>
#include <cmath>
#include <vector>
#include <string>
#include "vz_types.h"
#include "vz_features.h"
#include "vz_inference.h"
#include "edge_runtime.h"

static const int W = VZ_WINDOW;
static const int C = VZ_N_CHANNELS;
static const int NF = VZ_N_FEATURES;

// ---- parser CSV simples (uma linha -> vetor de doubles) ----
static bool read_row(FILE* f, std::vector<double>& out) {
    out.clear();
    std::string tok;
    int ch;
    bool any = false;
    while ((ch = fgetc(f)) != EOF) {
        if (ch == '\n') { any = true; break; }
        if (ch == ',') { out.push_back(atof(tok.c_str())); tok.clear(); any = true; }
        else tok.push_back((char)ch);
    }
    if (!tok.empty()) out.push_back(atof(tok.c_str()));
    return any && !out.empty();
}

int main(int argc, char** argv) {
    const char* path = (argc > 1) ? argv[1] : "test/test_vectors.csv";
    FILE* f = fopen(path, "r");
    if (!f) { printf("ERRO: nao abriu %s\n", path); return 2; }

    // pula cabecalho
    std::vector<double> row;
    read_row(f, row);

    int n = 0, fail = 0;
    double max_feat_err = 0.0, max_p_err = 0.0;
    const int expect_cols = W * C + NF + 1;

    while (read_row(f, row)) {
        if ((int)row.size() < expect_cols) continue;
        // reconstroi janela (row-major: t*C + c)
        float window[VZ_WINDOW * VZ_N_CHANNELS];
        for (int i = 0; i < W * C; ++i) window[i] = (float)row[i];

        // features em C
        float feats[VZ_N_FEATURES];
        vz_extract_features(window, W, feats);

        // compara features com o esperado (Python)
        for (int i = 0; i < NF; ++i) {
            double exp = row[W * C + i];
            double err = fabs((double)feats[i] - exp);
            double scale = 1.0 + fabs(exp);
            double rel = err / scale;
            if (rel > max_feat_err) max_feat_err = rel;
        }

        // inferencia em C vs prob esperada
        float p = vz_infer_proba(feats);
        double p_exp = row[W * C + NF];
        double perr = fabs((double)p - p_exp);
        if (perr > max_p_err) max_p_err = perr;

        if (max_feat_err > 1e-4 || perr > 1e-4) fail++;
        n++;
    }
    fclose(f);

    printf("== PARIDADE C vs PYTHON ==\n");
    printf("  janelas testadas .......... %d\n", n);
    printf("  erro rel. max (features) .. %.2e\n", max_feat_err);
    printf("  erro abs. max (prob) ...... %.2e\n", max_p_err);
    bool parity_ok = (n > 0) && (max_feat_err < 1e-4) && (max_p_err < 1e-4);
    printf("  resultado ................. %s\n", parity_ok ? "OK" : "FALHOU");

    // ---- teste do gate de fusao multissensorial ----
    printf("\n== GATE DE SUPRESSAO (fusao multissensorial) ==\n");
    VzEdgeRuntime rt;
    vz_edge_init(&rt, 5 /*confirm*/, VZ_SEV_ATENCAO, 80.0f, 250.0f);
    VzInferenceResult emerg = { 0.99f, VZ_SEV_EMERGENCIA };
    bool gate_ok = true;

    // (a) EMERGENCIA mas SEM corroboracao fisica -> NUNCA dispara (estresse benigno)
    vz_edge_reset(&rt);
    bool fired = false;
    for (int i = 0; i < 30; ++i) {
        VzDecision d = vz_edge_update(&rt, &emerg, 55.0f /*temp baixa*/, 90.0f /*gas baixo*/);
        if (d.disparar_supressao) fired = true;
    }
    printf("  (a) EMERGENCIA sem corroboracao: %s (esperado: nao dispara)\n",
           fired ? "DISPAROU!!" : "nao disparou");
    gate_ok = gate_ok && !fired;

    // (b) EMERGENCIA COM corroboracao sustentada -> dispara apos confirm
    vz_edge_reset(&rt);
    int fire_at = -1;
    for (int i = 0; i < 30; ++i) {
        VzDecision d = vz_edge_update(&rt, &emerg, 120.0f /*temp alta*/, 600.0f /*gas alto*/);
        if (d.disparar_supressao && fire_at < 0) fire_at = i;
    }
    printf("  (b) EMERGENCIA corroborada: disparou na amostra %d (esperado: 4)\n", fire_at);
    gate_ok = gate_ok && (fire_at == 4);

    // (c) corroboracao INTERMITENTE (sobe e recupera) -> nao dispara
    vz_edge_reset(&rt);
    fired = false;
    for (int i = 0; i < 30; ++i) {
        float temp = (i % 2 == 0) ? 120.0f : 55.0f;   // quebra a sequencia
        VzDecision d = vz_edge_update(&rt, &emerg, temp, 90.0f);
        if (d.disparar_supressao) fired = true;
    }
    printf("  (c) corroboracao intermitente: %s (esperado: nao dispara)\n",
           fired ? "DISPAROU!!" : "nao disparou");
    gate_ok = gate_ok && !fired;
    printf("  resultado ................. %s\n", gate_ok ? "OK" : "FALHOU");

    printf("\n%s\n", (parity_ok && gate_ok) ? ">>> TODOS OS TESTES PASSARAM"
                                            : ">>> FALHA EM ALGUM TESTE");
    return (parity_ok && gate_ok) ? 0 : 1;
}
