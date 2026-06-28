// ====================================================================
// VULCAN ZERO(TM) - Camada de aquisicao (HAL dos 9 sensores)
// VZ_SIMULATION=1 -> sinais sinteticos realistas (roda sem hardware)
// VZ_SIMULATION=0 -> drivers reais (templates em sensors.cpp)
// ====================================================================
#ifndef VZ_SENSORS_H
#define VZ_SENSORS_H

#include "vz_types.h"

void sensors_init();

// Preenche `frame` com a leitura atual dos 9 canais (ordem VzChannel).
void sensors_read(VzSensorFrame* frame);

// Apenas em simulacao: segundos decorridos desde o boot (para o cenario).
unsigned long sensors_sim_seconds();

#endif // VZ_SENSORS_H
