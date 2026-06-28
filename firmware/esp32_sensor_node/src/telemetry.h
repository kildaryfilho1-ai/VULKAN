// ====================================================================
// VULCAN ZERO(TM) - Telemetria e alertas
// Backend padrao: Wi-Fi + MQTT. LoRa e BLE ficam como stubs prontos.
// Sempre faz eco no Serial (util na demonstracao/depuracao).
// ====================================================================
#ifndef VZ_TELEMETRY_H
#define VZ_TELEMETRY_H

#include "vz_types.h"

void telemetry_init();
void telemetry_loop();   // manutencao da conexao (reconnect MQTT)

// Publica um quadro de telemetria periodico.
void telemetry_publish_frame(const VzSensorFrame* f, float risco, int severidade);

// Publica um alerta (alarme ou disparo de supressao) georreferenciavel.
void telemetry_publish_alert(const char* tipo, float risco, int severidade,
                             float temp_c, float gas_ppm);

#endif // VZ_TELEMETRY_H
