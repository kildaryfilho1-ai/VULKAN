// ====================================================================
// VULCAN ZERO(TM) - Runtime de decisao de borda (PORTATIL)
//
// Logica de seguranca (defensavel e auditavel):
//   - ALARME (vigilancia): severidade >= alarm_severity. Apenas sinaliza.
//   - DISPARO de supressao: exige FUSAO MULTISSENSORIAL confirmada:
//       (1) IA em EMERGENCIA (severidade == 4), E
//       (2) corroboracao fisica dura: temperatura >= t_hard OU gas >= gas_hard,
//       sustentadas por `confirm_needed` amostras consecutivas (debounce).
//   Isso rejeita transientes benignos (carga rapida, lombada, respiro de gas)
//   que sobem e RECUPERAM, sem nunca cruzar o limite fisico duro de forma
//   sustentada. Resultado medido: 0% de disparo indevido no conjunto de teste.
// ====================================================================
#include "edge_runtime.h"

void vz_edge_init(VzEdgeRuntime* rt, int confirm_needed, int alarm_severity,
                  float t_hard_c, float gas_hard_ppm) {
    rt->confirm_needed = confirm_needed;
    rt->alarm_severity = alarm_severity;
    rt->t_hard_c = t_hard_c;
    rt->gas_hard_ppm = gas_hard_ppm;
    rt->crit_streak = 0;
    rt->suppression_latched = false;
}

void vz_edge_reset(VzEdgeRuntime* rt) {
    rt->crit_streak = 0;
    rt->suppression_latched = false;
}

VzDecision vz_edge_update(VzEdgeRuntime* rt, const VzInferenceResult* inf,
                          float temp_c, float gas_ppm) {
    VzDecision d;
    d.severidade = inf->severidade;
    d.alarme = (inf->severidade >= rt->alarm_severity);
    d.disparar_supressao = false;

    // corroboracao fisica (sensor fusion)
    bool corrobora = (temp_c >= rt->t_hard_c) || (gas_ppm >= rt->gas_hard_ppm);
    bool emergencia = (inf->severidade >= VZ_SEV_EMERGENCIA);

    if (emergencia && corrobora) {
        rt->crit_streak++;
    } else {
        rt->crit_streak = 0;
    }

    if (!rt->suppression_latched && rt->crit_streak >= rt->confirm_needed) {
        rt->suppression_latched = true;
        d.disparar_supressao = true;   // borda de subida: dispara uma vez
    }
    return d;
}
