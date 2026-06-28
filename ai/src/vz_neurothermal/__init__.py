"""
VZ-NeuroThermal AI — Núcleo de IA de Borda do VULCAN ZERO™
===========================================================

Pacote de detecção preditiva de thermal runaway em baterias de lítio.

Módulos:
  physics       - constantes e primitivas de sinal do thermal runaway
  synthetic     - gerador do dataset proprietário (normal + 6 falhas)
  features      - extração de features por janela deslizante
  model         - detector VZ-IA-01 (+ mapeamento de severidade)
  edge_runtime  - simulação do Edge AI (inferência online + atuação)
  evaluate      - métricas (recall, falso positivo, lead-time) e gráficos

Propriedade Intelectual: Kildery Melo Gois | PlanetaNet Telecom
Software VZ-IA-01 — Registro em andamento (INPI)
"""

__version__ = "0.1.0"
__all__ = ["physics", "synthetic", "features", "model", "edge_runtime", "evaluate"]
