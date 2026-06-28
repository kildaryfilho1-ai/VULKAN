// ====================================================================
// VULCAN ZERO(TM) - Nomes legiveis de canais e severidades (PORTATIL)
// ====================================================================
#include "vz_types.h"

static const char* const CH_NAMES[VZ_N_CHANNELS] = {
    "temperatura_c", "tensao_v", "corrente_a", "resistencia_interna_mohm",
    "gas_voc_ppm", "co_ppm", "fumaca_rel", "pressao_kpa", "vibracao_g"
};

static const char* const SEV_NAMES[5] = {
    "NORMAL", "VIGILANCIA", "ATENCAO", "CRITICO", "EMERGENCIA"
};

const char* vz_channel_name(int ch) {
    if (ch < 0 || ch >= VZ_N_CHANNELS) return "?";
    return CH_NAMES[ch];
}

const char* vz_severity_name(int sev) {
    if (sev < 0 || sev > 4) return "?";
    return SEV_NAMES[sev];
}
