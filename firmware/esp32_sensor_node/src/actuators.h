// ====================================================================
// VULCAN ZERO(TM) - Camada de atuacao (supressao + isolamento)
// Projeto FAIL-SAFE: saidas iniciam DESLIGADAS; disparo é pulso
// controlado com tempo maximo (watchdog de atuador).
// ====================================================================
#ifndef VZ_ACTUATORS_H
#define VZ_ACTUATORS_H

void actuators_init();

// Dispara a supressao setorizada + isolamento eletrico da celula.
void actuators_trigger_suppression();

// Mantida no loop: desliga o atuador apos VZ_SUPPRESSION_MAX_MS (fail-safe).
void actuators_service();

// Indica severidade no LED/buzzer de status.
void actuators_set_status(int severidade);

bool actuators_suppression_active();

#endif // VZ_ACTUATORS_H
