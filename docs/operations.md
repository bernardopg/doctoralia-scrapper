[Wiki Home](Home.md) · [Quickstart](quickstart.md) · [Visão Geral](overview.md) · [Telegram Notifications](telegram-notifications.md)

# Operations & Monitoring

## Objetivo

Esta página concentra o runbook do projeto: health, logs, agendamentos, retenção, backup e diagnóstico rápido.

## Endpoints de saúde

| Endpoint | Uso |
|---|---|
| `/v1/health` | disponibilidade básica da API |
| `/v1/ready` | readiness com Redis, queue, PostgreSQL, Selenium e NLTK |
| `/v1/statistics` | estatísticas agregadas |
| `/v1/metrics` | métricas Redis-backed da API |

## Painéis operacionais no dashboard

| Página | Uso |
|---|---|
| `/login` | acesso autenticado ao dashboard |
| `/` | visão consolidada do workspace |
| `/me` | favoritos do operador e rotação de senha |
| `/history` | auditoria e prune de snapshots |
| `/reports` | inventário e resumo executivo |
| `/health-check` | leitura visual de saúde |
| `/notifications/telegram/schedule` | agendamentos e histórico de notificações |

## Fluxo assíncrono do projeto

1. A API enfileira um job em Redis.
2. O worker processa scraping, análise e geração.
3. O resultado final é salvo como snapshot em `data/`.
4. O dashboard passa a enxergar o novo estado operacional.
5. O scheduler Telegram pode usar esse snapshot ou disparar um novo scraping.

## Logs e arquivos importantes

| Item | Caminho |
|---|---|
| Snapshots | `data/` |
| Anexos de notificações | `data/notifications/` |
| Logs locais | `data/logs/` ou `logs/` |
| Config local | `config/config.json` |

## Diagnóstico rápido

```bash
make health
python scripts/system_diagnostic.py
python scripts/monitor_scraping.py
docker compose ps
```

## Scheduler Telegram: regra operacional

> O scheduler recorrente roda no processo da API. Se o serviço `api` cair, as recorrências param mesmo que Redis continue saudável.

Checklist quando um agendamento não dispara:

1. confirme que `api` está no ar
2. confirme que o agendamento está `enabled`
3. confira `next_run_at`
4. confira histórico em `/v1/notifications/telegram/history`
5. confira se há erro salvo em `last_error`

## Backups e retenção

### Preparar snapshots para migração

Após atualizar o esquema com `python -m src.db.init_db init`, inspecione os JSONs sem gravar no banco:

```bash
python -m src.db.snapshot_import --data-dir ./data
```

O relatório contém nomes de arquivo, checksums e contagens de IDs legados, ambíguos ou duplicados; arquivos inválidos são listados em `rejected`. Para preservar os arquivos válidos na área de staging do workspace selecionado, configure `DATABASE_URL` e execute:

```bash
python -m src.db.snapshot_import --data-dir ./data --workspace-id ID_DO_WORKSPACE --backup-dir ./backup-snapshots --apply
```

O comando cria cópias nomeadas pelo SHA-256 sem sobrescrever arquivos existentes, verifica o checksum e grava os bytes originais em `snapshot_imports`. Uma nova execução não duplica conteúdo no mesmo workspace. As cópias e o banco contêm dados de avaliações: mantenha-os protegidos e inclua-os na política de backup. Arquivos rejeitados não são copiados para staging. Esta etapa **não** normaliza avaliações, não resolve conflitos e não muda a fonte de dados do dashboard.

Se houver arquivos rejeitados, o comando retorna código 2 e apresenta os motivos no relatório; com `--apply`, os arquivos válidos já terão sido preservados. A gravação dos válidos é transacional: erro de banco ou conteúdo divergente reverte toda a inserção daquela execução.

| Item | Frequência sugerida | Observação |
|---|---|---|
| `data/` | diária | mantém snapshots e anexos |
| `config/config.json` | a cada mudança | contém comportamento da stack |
| logs críticos | semanal | rotacione ou compacte |

Exemplo simples:

```bash
tar -czf backup_$(date +%Y%m%d).tgz data config/config.json
```

### Atualizar o PostgreSQL de 18 para 19

A partir da 2.9.0 o serviço `db` usa `postgres:19-alpine`. O PostgreSQL não lê
os arquivos de dados de outra versão principal: a imagem nova cria um cluster
vazio em `19/docker`, ao lado do antigo (`18/docker`), no mesmo volume
`db-data`. Sem a migração abaixo, a stack sobe com o banco vazio.

Faça nesta ordem, antes de trocar a imagem:

```bash
# 1. Com a stack antiga no ar, exporte tudo.
docker compose exec -T db pg_dumpall -U "$POSTGRES_USER" > backup-pg18.sql

# 2. Atualize o código e suba só o banco novo.
docker compose stop api worker dashboard
docker compose up -d db

# 3. Importe o backup no cluster novo.
docker compose exec -T db psql -U "$POSTGRES_USER" -d postgres < backup-pg18.sql

# 4. Suba o restante.
docker compose up -d --build
```

Confira o resultado com
`docker compose exec db psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c '\dt'`.
O diretório `18/docker` continua no volume: apague-o só depois de validar a
stack. Para voltar atrás, restaure `image: postgres:18-alpine` e suba de novo.

## Troubleshooting

| Sintoma | Verificar |
|---|---|
| Browser em `localhost:6379` retorna vazio | Normal. Redis não fala HTTP. |
| Jobs pendentes para sempre | Worker parado ou Redis inacessível |
| Workspace sem atualização | Snapshot não salvo ou leitura incorreta de `data/` |
| Histórico Telegram vazio | Nenhum envio concluído ou Redis limpo |
| Health parcial | Dependência fora do ar, especialmente Selenium |
| Login do dashboard falha | Verifique `user_profile.username`, bootstrap via `API_KEY` e se já existe `dashboard_password_hash` |
| Callback n8n falhando | Assinatura HMAC, timeout ou URL de callback |

## Robustez sugerida

- rotacionar logs antigos
- versionar ou copiar snapshots críticos
- monitorar Redis e Selenium junto da API
- separar filas por prioridade se o volume crescer

## Próximas leituras

- [Telegram Notifications](telegram-notifications.md)
- [n8n](n8n.md)
- [Deployment](deployment.md)
