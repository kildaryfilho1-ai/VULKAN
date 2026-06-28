"""
VZ-NeuroThermal — Runtime de Borda (Edge AI)
=============================================

Simula a operação ONLINE do VULCAN ZERO na borda: o sistema recebe a
telemetria amostra a amostra (como chegaria do ESP32 via rede matricial),
mantém um buffer rolante, extrai features da janela atual, consulta o modelo
e decide a ação — TUDO LOCAL, sem internet/nuvem.

Lógica de decisão (defensável e auditável):
  - calcula severidade a cada passo (5 níveis);
  - aplica DEBOUNCE: só confirma EMERGÊNCIA após N leituras críticas
    consecutivas (fusão temporal -> reduz falso positivo);
  - ao confirmar, "dispara" a supressão setorizada e registra o evento
    (timestamp, severidade, leituras) para auditoria.

É a ponte entre o modelo e os atuadores (Camada 6 da arquitetura).

Autor: PlanetaNet Telecom — Projeto VULCAN ZERO™
"""

from __future__ import annotations

from dataclasses import dataclass, field
from collections import deque

import numpy as np

from . import physics as ph
from . import features as feat
from .model import VZNeuroThermalDetector, prob_to_severity


@dataclass
class EdgeEvent:
    """Registro de um evento de decisão da borda."""
    t_s: float
    severidade: int
    severidade_nome: str
    risco: float
    acao: str


@dataclass
class EdgeResult:
    """Resultado completo de uma execução de borda sobre uma sequência."""
    risco: np.ndarray              # risco por passo avaliado
    severidade: np.ndarray         # severidade por passo avaliado
    t_eval: np.ndarray             # tempos avaliados (s)
    eventos: list = field(default_factory=list)
    t_alarme: float = None         # 1º instante de alarme acionável (ATENCAO+)
    t_supressao: float = None      # instante de disparo de supressão (EMERGENCIA confirmada)


class VulcanEdgeRuntime:
    """
    Núcleo de inferência de borda. Processa uma sequência em streaming.

    Parâmetros
    ----------
    detector : VZNeuroThermalDetector treinado
    window, stride : configuração da janela (igual ao treino)
    confirm_n : nº de leituras EMERGÊNCIA consecutivas para disparar supressão
    alarm_severity : severidade mínima que conta como "alarme acionável"
    """

    def __init__(self, detector: VZNeuroThermalDetector,
                 window: int = 30, stride: int = 1,
                 confirm_n: int = 3, alarm_severity: int = 2):
        self.detector = detector
        self.window = window
        self.stride = stride
        self.confirm_n = confirm_n
        self.alarm_severity = alarm_severity

    def run(self, seq: np.ndarray, dt: float = 1.0, verbose: bool = False) -> EdgeResult:
        n_steps = seq.shape[0]
        buf = deque(maxlen=self.window)
        risco_list, sev_list, t_list, eventos = [], [], [], []
        crit_streak = 0
        t_alarme = None
        t_supressao = None
        last_sev = -1

        for i in range(n_steps):
            buf.append(seq[i])
            if len(buf) < self.window or (i % self.stride != 0):
                continue
            win = np.array(buf)
            F = feat._window_features(win)[None, :]
            p = float(self.detector.predict_proba(F)[0])
            sev = int(prob_to_severity(p)[0])
            t = i * dt
            risco_list.append(p)
            sev_list.append(sev)
            t_list.append(t)

            # 1º alarme acionável
            if t_alarme is None and sev >= self.alarm_severity:
                t_alarme = t

            # debounce de emergência -> disparo de supressão
            if sev >= 4:
                crit_streak += 1
            else:
                crit_streak = 0
            if t_supressao is None and crit_streak >= self.confirm_n:
                t_supressao = t
                eventos.append(EdgeEvent(
                    t, 4, ph.SEVERITY_LEVELS[4], p,
                    "DISPARO DE SUPRESSAO SETORIZADA + ISOLAMENTO DA CELULA"))

            # log de transições de severidade
            if sev != last_sev and verbose:
                eventos.append(EdgeEvent(
                    t, sev, ph.SEVERITY_LEVELS[sev], p,
                    f"transicao -> {ph.SEVERITY_LEVELS[sev]}"))
            last_sev = sev

        return EdgeResult(
            risco=np.asarray(risco_list),
            severidade=np.asarray(sev_list),
            t_eval=np.asarray(t_list),
            eventos=eventos,
            t_alarme=t_alarme,
            t_supressao=t_supressao,
        )
