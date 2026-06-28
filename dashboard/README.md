# 📊 Dashboard — Painel de Operação (scaffold · Fase 4)

Estrutura reservada para o painel de monitoramento e auditoria (camada 7 da arquitetura). Ainda **não implementado**.

## Escopo planejado

- **Mapa térmico** por módulo/célula em tempo real.
- **Status e alarmes** com os 5 níveis de severidade.
- **Histórico de eventos** e relatórios de auditoria (timestamp, severidade, leituras, ação tomada).
- **Telemetria de frota** com alerta georreferenciado (GPS) para central e emergência.
- Integração com **DCIM** (Data Centers) e **NOC** (telecom).

## Observação

A decisão de segurança é sempre tomada na **borda** (offline). O dashboard cumpre papel de **supervisão, alerta e auditoria** — nunca de decisão crítica.

## Protótipo de visualização disponível hoje

O `run_demo.py` da IA já gera um **painel-resumo** (`ai/outputs/dashboard.png`) com KPIs, curva de risco, matriz de confusão e escalada de severidade — base visual para o dashboard operacional desta fase.
