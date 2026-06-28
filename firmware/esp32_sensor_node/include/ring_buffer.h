// ====================================================================
// VULCAN ZERO(TM) - Buffer circular da janela de telemetria
// Guarda as ultimas VZ_WINDOW leituras dos 9 canais e as entrega em
// ordem temporal (matriz contigua) para a extracao de features.
// Codigo PORTATIL (sem Arduino).
// ====================================================================
#ifndef VZ_RING_BUFFER_H
#define VZ_RING_BUFFER_H

#include "vz_types.h"

typedef struct {
    float data[VZ_WINDOW][VZ_N_CHANNELS];
    int   head;     // proxima posicao de escrita
    int   count;    // quantas amostras validas (satura em VZ_WINDOW)
} VzRingBuffer;

static inline void vz_ring_init(VzRingBuffer* rb) {
    rb->head = 0;
    rb->count = 0;
}

static inline void vz_ring_push(VzRingBuffer* rb, const VzSensorFrame* f) {
    for (int c = 0; c < VZ_N_CHANNELS; ++c)
        rb->data[rb->head][c] = f->ch[c];
    rb->head = (rb->head + 1) % VZ_WINDOW;
    if (rb->count < VZ_WINDOW) rb->count++;
}

static inline bool vz_ring_full(const VzRingBuffer* rb) {
    return rb->count >= VZ_WINDOW;
}

// Copia a janela em ordem temporal (mais antiga -> mais recente)
// para `out`, layout row-major [t*VZ_N_CHANNELS + c] (igual ao treino).
static inline void vz_ring_copy_ordered(const VzRingBuffer* rb, float* out) {
    int start = rb->head;  // quando cheio, head aponta para a mais antiga
    for (int i = 0; i < VZ_WINDOW; ++i) {
        int idx = (start + i) % VZ_WINDOW;
        for (int c = 0; c < VZ_N_CHANNELS; ++c)
            out[i * VZ_N_CHANNELS + c] = rb->data[idx][c];
    }
}

#endif // VZ_RING_BUFFER_H
