![Doctoralia Scrapper: da avaliação à resposta, no automático](assets/brand/banner.png)

# Doctoralia Scrapper Wiki

> Hub central da documentação. Use esta página como porta de entrada para operação, arquitetura, integrações e manutenção do projeto.

## O que este repositório entrega

Doctoralia Scrapper é uma plataforma Docker-first para coletar reviews do Doctoralia, analisar sentimento, gerar respostas sugeridas, operar tudo por dashboard, expor uma API consistente e disparar relatórios Telegram com agendamento persistido em Redis.

## Rotas rápidas

| Se você precisa de... | Vá para |
|---|---|
| Subir o projeto em poucos minutos | [Quickstart](quickstart.md) |
| Entender a arquitetura e o fluxo geral | [Visão Geral](overview.md) |
| Operar o workspace web | [Dashboard Workspace](dashboard-workspace.md) |
| Configurar agendamentos Telegram | [Telegram Notifications](telegram-notifications.md) |
| Integrar via API | [API REST](api.md) |
| Orquestrar com n8n | [n8n](n8n.md) |
| Fazer troubleshooting e monitoramento | [Operations](operations.md) |
| Contribuir e desenvolver localmente | [Development](development.md) |
| Entender atualizações, releases e alertas automáticos | [Automação](automation.md) |
| Preparar deploy | [Deployment](deployment.md) |
| Ajustar templates e mensagens | [Templates](templates.md) |
| Usar o logo, as cores e o media kit | [Marca e media kit](brand.md) |
| Conferir a descrição e os tópicos do repositório | [Sobre o repositório](about.md) |

## Mapa visual do sistema

![Arquitetura: entradas, núcleo e saídas da stack](assets/architecture.svg)

## Tour visual

<table>
  <tr>
    <td width="50%">
      <a href="assets/dashboard-responses.png">
        <img src="assets/dashboard-responses.png" alt="Fila de respostas do dashboard, com avaliações pendentes e campo para a sugestão" width="100%">
      </a>
    </td>
    <td width="50%">
      <a href="assets/dashboard-telegram.png">
        <img src="assets/dashboard-telegram.png" alt="Página de agendamentos Telegram do dashboard" width="100%">
      </a>
    </td>
  </tr>
  <tr>
    <td><strong>Fila de respostas</strong><br>Avaliações pendentes, sugestão por template e rascunho salvo para revisão.</td>
    <td><strong>Agendamentos Telegram</strong><br>Recorrência, teste rápido do bot, anexos e histórico persistido.</td>
  </tr>
  <tr>
    <td width="50%">
      <a href="assets/dashboard-profiles.png">
        <img src="assets/dashboard-profiles.png" alt="Página de perfis monitorados, com resumo e linha do tempo" width="100%">
      </a>
    </td>
    <td width="50%">
      <a href="assets/dashboard-reports.png">
        <img src="assets/dashboard-reports.png" alt="Página de relatórios, com tendência de snapshots e pendências" width="100%">
      </a>
    </td>
  </tr>
  <tr>
    <td><strong>Perfis monitorados</strong><br>Nota média, pendências e evolução de cada perfil.</td>
    <td><strong>Relatórios</strong><br>Tendência, inventário de snapshots e exportação em CSV e JSON.</td>
  </tr>
</table>

As capturas usam dados fictícios.

## Escolha sua trilha

### Operação diária

1. Leia [Quickstart](quickstart.md).
2. Use [Dashboard Workspace](dashboard-workspace.md).
3. Feche com [Operations](operations.md).

### Automação e integrações

1. Comece em [API REST](api.md).
2. Compare scheduler interno e fluxos externos em [Telegram Notifications](telegram-notifications.md) e [n8n](n8n.md).
3. Consulte [Templates](templates.md) para padronizar mensagens.

### Evolução técnica

1. Revise [Visão Geral](overview.md).
2. Entre em [Development](development.md).
3. Use [Deployment](deployment.md) quando sair do ambiente local.

## Fatos operacionais que valem lembrar

- O backbone do projeto hoje é Redis: fila RQ, métricas da API, agendamentos Telegram, locks e histórico de notificações.
- O scheduler recorrente de Telegram roda no processo da API. Se `api` parar, as recorrências param junto.
- `http://localhost:6379` no navegador não valida Redis. O teste correto é `docker compose exec -T redis redis-cli ping`.
- O dashboard é uma superfície operacional de verdade, não só observabilidade: ele faz proxy da API, gerencia settings, histórico, respostas e agendamentos.

## Meta do repositório

O objetivo não é apenas raspar reviews. O objetivo é transformar scraping em rotina operacional: captar, analisar, priorizar, responder, registrar histórico e distribuir informação no canal certo sem perder rastreabilidade.

## Próximos documentos recomendados

- [About & Repo Metadata](about.md)
- [Quickstart](quickstart.md)
- [Telegram Notifications](telegram-notifications.md)
