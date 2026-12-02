<p align="center">
  <a href="https://doctoralia-scrapper.bebitterbebetter.com.br">
    <img src="docs/assets/brand/banner.png" alt="Doctoralia Scrapper: da avaliação à resposta, no automático" width="100%">
  </a>
</p>

<p align="center">
  <a href="https://github.com/bernardopg/doctoralia-scrapper/actions/workflows/ci.yml"><img src="https://github.com/bernardopg/doctoralia-scrapper/actions/workflows/ci.yml/badge.svg?branch=main" alt="CI"></a>
  <a href="https://github.com/bernardopg/doctoralia-scrapper/actions/workflows/docker.yml"><img src="https://github.com/bernardopg/doctoralia-scrapper/actions/workflows/docker.yml/badge.svg?branch=main" alt="Docker"></a>
  <a href="https://github.com/bernardopg/doctoralia-scrapper/releases/latest"><img src="https://img.shields.io/github/v/release/bernardopg/doctoralia-scrapper?color=146C94&label=release" alt="Última release"></a>
  <a href="https://pypi.org/project/doctoralia-scrapper/"><img src="https://img.shields.io/pypi/v/doctoralia-scrapper?color=146C94" alt="PyPI"></a>
  <img src="https://img.shields.io/badge/python-3.11%20a%203.15-146C94" alt="Python 3.11 a 3.15">
  <a href="LICENSE"><img src="https://img.shields.io/badge/licen%C3%A7a-MIT-F4B740" alt="Licença MIT"></a>
</p>

<p align="center">
  <a href="https://doctoralia-scrapper.bebitterbebetter.com.br"><strong>Site</strong></a> ·
  <a href="docs/quickstart.md">Início rápido</a> ·
  <a href="docs/Home.md">Documentação</a> ·
  <a href="docs/api.md">API</a> ·
  <a href="docs/dashboard-workspace.md">Dashboard</a> ·
  <a href="CHANGELOG.md">Novidades</a>
</p>

O **Doctoralia Scrapper** coleta as avaliações de um perfil no Doctoralia, analisa o sentimento, prepara as respostas e envia os relatórios no Telegram. Ele roda no seu ambiente, em uma stack Docker com API, dashboard, fila e navegador remoto.

```bash
cp .env.example .env
cp config/config.example.json config/config.json
docker compose up -d --build
```

API em <http://localhost:8000/docs>, dashboard em <http://localhost:5000>. O [início rápido](docs/quickstart.md) cobre o primeiro login e a primeira coleta.

## Como funciona

| Etapa | O que acontece |
| --- | --- |
| **1. Coleta** | Um navegador remoto (Selenium) lê o perfil público, com retry, circuit breaker e registro de coleta completa ou parcial. |
| **2. Análise** | Cada avaliação recebe sentimento e nota de qualidade. As que estão sem resposta entram na fila. |
| **3. Resposta** | Templates geram um rascunho por avaliação. Você revisa, ajusta e publica. Nada é publicado sozinho. |
| **4. Relatório** | Agendamentos enviam o resumo no Telegram, com anexos em CSV, TXT ou JSON e o estado da stack. |

## Recursos

- **API REST**: execução síncrona em `/v1/scrape:run` ou jobs assíncronos com idempotência e callback assinado.
- **Dashboard**: perfis monitorados, fila de respostas, histórico de snapshots e relatórios, com login e tema claro ou escuro.
- **Agendamentos no Telegram**: recorrência por perfil, coleta nova antes do envio, anexos e histórico de cada execução.
- **n8n**: webhook dedicado e [workflows de exemplo](examples/n8n) para ligar a coleta a outros sistemas.
- **Fila e resiliência**: Redis e RQ para o trabalho em segundo plano; retry com backoff e circuit breaker.
- **Segurança**: chave de API, webhooks com HMAC-SHA256, sessão assinada no dashboard e mascaramento de dados pessoais nos logs.
- **Histórico**: snapshots em JSON ou PostgreSQL, com identidade estável de cada avaliação entre coletas.
- **Observabilidade**: health, readiness e métricas em `/v1/metrics`.

## Dashboard

<table>
  <tr>
    <td width="50%">
      <a href="docs/assets/dashboard-responses.png">
        <img src="docs/assets/dashboard-responses.png" alt="Fila de respostas do dashboard, com avaliações pendentes e campo para a sugestão" width="100%">
      </a>
    </td>
    <td width="50%">
      <a href="docs/assets/dashboard-profiles.png">
        <img src="docs/assets/dashboard-profiles.png" alt="Página de perfis monitorados, com resumo e linha do tempo" width="100%">
      </a>
    </td>
  </tr>
  <tr>
    <td><strong>Fila de respostas</strong><br>Avaliações pendentes, sugestão por template e rascunho salvo para revisão.</td>
    <td><strong>Perfis monitorados</strong><br>Nota média, pendências e evolução de cada perfil.</td>
  </tr>
</table>

As capturas usam dados fictícios. Há mais telas em [Dashboard](docs/dashboard-workspace.md).

## Uso

Pela API:

```bash
curl -X POST http://localhost:8000/v1/scrape:run \
  -H "X-API-Key: $API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "doctor_url": "https://www.doctoralia.com.br/medico/exemplo",
    "include_analysis": true,
    "include_generation": true
  }'
```

A resposta traz o médico, as avaliações, a análise, as respostas sugeridas e `collection.status` (`complete`, `partial` ou `unknown`). Para coletas longas, crie um job em `POST /v1/jobs` e receba o resultado em um webhook. A [referência da API](docs/api.md) lista todos os endpoints.

Pela linha de comando, em um ambiente local:

```bash
make venv
make run-url URL="https://www.doctoralia.com.br/medico/exemplo"       # só a coleta
make run-full URL="https://www.doctoralia.com.br/medico/exemplo"      # coleta, análise e respostas
```

## Arquitetura

![Arquitetura: dashboard, clientes da API, n8n e agendador chamam a API FastAPI, que enfileira jobs no Redis; o worker usa o Selenium e produz snapshots, rascunhos, mensagens no Telegram e webhooks](docs/assets/architecture.svg)

| Serviço | Papel |
| --- | --- |
| `api` | FastAPI: endpoints síncronos e assíncronos, configurações, saúde, métricas e o agendador do Telegram. |
| `worker` | Coleta, análise, geração de respostas e snapshots em segundo plano. |
| `dashboard` | Interface web para a operação diária. |
| `redis` | Fila RQ, métricas, agendamentos, locks e histórico. |
| `selenium` | Navegador remoto para a coleta. |
| `db` | PostgreSQL: usuários, workspaces e, opcionalmente, os snapshots (`STORAGE_BACKEND=postgres`). |
| `n8n` | Opcional (`docker compose --profile n8n up -d`): orquestração externa. |

Detalhes em [Visão geral](docs/overview.md), [Deploy](docs/deployment.md) e [Operações](docs/operations.md).

## Documentação

| Página | Conteúdo |
| --- | --- |
| [Início rápido](docs/quickstart.md) | Subir a stack, primeiro login, primeira coleta. |
| [Visão geral](docs/overview.md) | Arquitetura e responsabilidades. |
| [Dashboard](docs/dashboard-workspace.md) | Operação diária na interface web. |
| [Notificações Telegram](docs/telegram-notifications.md) | Agendamentos, anexos e histórico. |
| [API REST](docs/api.md) | Endpoints, autenticação, erros e callbacks. |
| [n8n](docs/n8n.md) | Workflows e webhook dedicado. |
| [Templates](docs/templates.md) | Modelos de resposta e de mensagem. |
| [Armazenamento PostgreSQL](docs/storage-postgres.md) | Ativação, cutover e rollback. |
| [Deploy](docs/deployment.md) e [Operações](docs/operations.md) | Produção, monitoramento e solução de problemas. |
| [Desenvolvimento](docs/development.md) | Ambiente local, testes e padrões. |
| [Automação](docs/automation.md) | Dependências, releases, health check e deploy do site. |
| [Marca e media kit](docs/brand.md) | Logo, cores, tipografia e artes. |

A mesma documentação está no [site](https://doctoralia-scrapper.bebitterbebetter.com.br), com busca.

## Coletas e armazenamento

- Consulte `collection.status` antes de tratar um resultado como completo. O histórico do dashboard marca os snapshots parciais e mantém a última coleta completa como referência, quando disponível.
- As avaliações usam o ID da Doctoralia quando ele existe. Sem ele, autor, comentário e data geram um ID determinístico; dados insuficientes ou repetidos geram um ID temporário com `identity_status: ambiguous`, e os rascunhos não são transferidos automaticamente.
- Por padrão, snapshots e rascunhos ficam em arquivos JSON em `data/`, gravados com arquivo temporário e bloqueio compartilhado. O backend PostgreSQL é opcional; veja [Armazenamento PostgreSQL](docs/storage-postgres.md) e a [preparação de snapshots](docs/operations.md#preparar-snapshots-para-migração).
- Faça backup de `data/`, do Redis e da configuração.

## Qualidade e manutenção

Toda mudança passa por Black, isort, Flake8, MyPy, a suíte de testes em Python 3.11 a 3.15 (com Redis e PostgreSQL), Bandit, pip-audit, TruffleHog, CodeQL, Trivy e um teste de integração que sobe a stack com Docker Compose.

As atualizações de dependências, as releases e o deploy do site são automáticos: o Dependabot abre os PRs na segunda-feira, uma fila mescla um por vez depois da verificação completa, e o release train publica a versão no PyPI e as imagens no GHCR. Um alerta é aberto no GitHub só quando algo precisa de decisão. Veja [Automação](docs/automation.md).

## Limitações atuais

- A API REST ainda não tem rate limiting global como middleware.
- O agendador recorrente roda dentro do processo da API: ele depende de o serviço `api` estar no ar.
- A troca de senha do dashboard valida apenas o tamanho mínimo no servidor.
- O PostgreSQL ainda não é a fonte de dados padrão do dashboard.

O [roadmap](ROADMAP.md) lista o que vem a seguir.

## Contribuir

Leia [CONTRIBUTING.md](CONTRIBUTING.md) e o [código de conduta](CODE_OF_CONDUCT.md). Para relatar uma vulnerabilidade, siga [SECURITY.md](SECURITY.md).

```bash
make install-dev
make test
make lint
```

## Uso responsável

Colete apenas perfis que você administra ou tem autorização para acompanhar. Respeite os termos de uso do Doctoralia e a LGPD: as avaliações contêm dados pessoais de terceiros.

Projeto independente de código aberto. Não é afiliado, patrocinado nem endossado pela Doctoralia ou pelo grupo Docplanner. "Doctoralia" é marca de seus titulares.

## Licença

[MIT](LICENSE)
