"""
VZ-NeuroThermal — Modelo físico do thermal runaway em células de lítio
=======================================================================

Este módulo concentra as constantes e as primitivas de sinal usadas para
gerar assinaturas sensoriais fisicamente plausíveis de baterias de lítio,
tanto em operação normal quanto na evolução para o thermal runaway.

Base científica (resumida):
- O thermal runaway é precedido por sinais PRECURSORES mensuráveis minutos
  a horas antes da ignição: venting de gases (VOC/CO), micro-variação de
  tensão, aumento da resistência interna, expansão da célula (pressão) e
  aceleração da taxa de variação de temperatura (dT/dt).
- A ignição (auto-sustentada) ocorre quando o calor gerado supera o calor
  dissipado; a temperatura dispara de ~150 °C (onset) para 800–1200 °C.
- O VULCAN ZERO atua na JANELA PRECURSORA, antes da ignição — é o que o
  modelo de IA precisa aprender a detectar.

Nada aqui assume um resultado provado: são modelos paramétricos plausíveis
usados para gerar o dataset proprietário que, em bancada (Fase 2–3), será
substituído/calibrado por medições reais de ensaios de abuso térmico.

Autor: PlanetaNet Telecom — Projeto VULCAN ZERO™
"""

from __future__ import annotations

import numpy as np

# ---------------------------------------------------------------------------
# Constantes físicas / operacionais (faixas típicas de célula 18650/21700 LFP/NMC)
# ---------------------------------------------------------------------------

AMBIENT_TEMP_C = 25.0          # temperatura ambiente de referência
NOMINAL_VOLTAGE_V = 3.7        # tensão nominal por célula
V_FULL_V = 4.2                 # tensão de plena carga
V_CUTOFF_V = 2.5               # tensão de corte (sub-descarga)
ONSET_RUNAWAY_C = 150.0        # temperatura de onset do runaway
PEAK_RUNAWAY_C = 850.0         # pico típico de temperatura no runaway
BASE_INTERNAL_RES_MOHM = 28.0  # resistência interna saudável (mΩ)
BASE_GAS_PPM = 8.0             # VOC de fundo (ppm)
BASE_CO_PPM = 1.0              # CO de fundo (ppm)
BASE_PRESSURE_KPA = 101.3      # pressão de referência (kPa)
BASE_HUMIDITY_PCT = 45.0       # umidade relativa de fundo (%)
BASE_VIBRATION_G = 0.02        # vibração de fundo (g)

# Frequência de amostragem dos sensores (Hz) e horizonte da janela
SAMPLE_RATE_HZ = 1.0           # 1 amostra por segundo (telemetria de borda)

# Nomes canônicos dos 9 canais sensoriais (ordem fixa em todo o pipeline)
SENSOR_CHANNELS = [
    "temperatura_c",          # 1. térmico
    "tensao_v",               # 2. elétrico
    "corrente_a",             # 3. elétrico
    "resistencia_interna_mohm",  # 4. BMS / SOH
    "gas_voc_ppm",            # 5. químico (venting de eletrólito)
    "co_ppm",                 # 6. químico (monóxido de carbono)
    "fumaca_rel",             # 7. particulado / fumaça
    "pressao_kpa",            # 8. mecânico (expansão / venting)
    "vibracao_g",             # 9. mecânico (vibração)
]

# Catálogo dos cenários de falha (6 modos de abuso, conforme doc de engenharia)
FAILURE_SCENARIOS = [
    "sobrecarga",          # overcharge: sobretensão -> venting
    "sobreaquecimento",    # calor externo -> venting
    "curto_interno",       # penetração / dendrito: queda súbita de tensão
    "sub_descarga",        # over-discharge: tensão despenca, dissolução de cobre
    "abuso_mecanico",      # vibração/impacto -> dano interno
    "envelhecimento",      # degradação de SOH -> deriva de resistência -> runaway
]

# 5 níveis de severidade (saída do classificador de borda)
SEVERITY_LEVELS = [
    "NORMAL",        # 0
    "VIGILANCIA",    # 1
    "ATENCAO",       # 2
    "CRITICO",       # 3
    "EMERGENCIA",    # 4  -> dispara supressão setorizada
]


# ---------------------------------------------------------------------------
# Primitivas de sinal
# ---------------------------------------------------------------------------

def sigmoid(x: np.ndarray) -> np.ndarray:
    """Sigmoide numericamente estável."""
    return 1.0 / (1.0 + np.exp(-np.clip(x, -60, 60)))


def smooth_ramp(t: np.ndarray, t_start: float, t_end: float,
                lo: float, hi: float, sharpness: float = 6.0) -> np.ndarray:
    """
    Rampa suave (sigmoide) de `lo` para `hi` entre t_start e t_end.

    Usada para modelar a subida gradual de precursores (gás, pressão,
    resistência) ao longo da janela precursora.
    """
    span = max(t_end - t_start, 1e-6)
    centered = (t - (t_start + t_end) / 2.0) / (span / sharpness)
    return lo + (hi - lo) * sigmoid(centered)


def exp_runaway(t: np.ndarray, t_ignition: float, base: float, peak: float,
                tau: float = 25.0) -> np.ndarray:
    """
    Disparo exponencial pós-ignição (ex.: temperatura no runaway).

    Antes de t_ignition mantém `base`; depois sobe exponencialmente
    saturando em `peak` com constante de tempo `tau` (segundos).
    """
    out = np.full_like(t, base, dtype=float)
    mask = t >= t_ignition
    dt = t[mask] - t_ignition
    out[mask] = base + (peak - base) * (1.0 - np.exp(-dt / tau))
    return out


def pink_noise(n: int, scale: float, rng: np.random.Generator) -> np.ndarray:
    """
    Ruído correlacionado (passa-baixa) — mais realista que ruído branco puro
    para sinais físicos lentos (temperatura, pressão).
    """
    white = rng.standard_normal(n)
    # filtro IIR de 1ª ordem (média móvel exponencial)
    alpha = 0.15
    out = np.zeros(n)
    acc = 0.0
    for i in range(n):
        acc = alpha * white[i] + (1 - alpha) * acc
        out[i] = acc
    return out * scale
