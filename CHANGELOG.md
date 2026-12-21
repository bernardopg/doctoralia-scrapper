# Changelog

Todas as mudanças notáveis deste projeto são documentadas aqui.

O formato segue a ideia do [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/) e a linha de versão publicada no repositório Git.

## [Unreleased]

## [2.9.2] - 2026-12-21

Atualização de dependências, sem mudança de comportamento. Publicada automaticamente depois da verificação completa.

### Dependencies

- **GitHub Actions**
  - `github/codeql-action/analyze` 4.39.5 → 4.39.6 ([#251](https://github.com/bernardopg/doctoralia-scrapper/pull/251))
  - `github/codeql-action/init` 4.39.5 → 4.39.6 ([#251](https://github.com/bernardopg/doctoralia-scrapper/pull/251))
  - `github/codeql-action/upload-sarif` 4.39.5 → 4.39.6 ([#251](https://github.com/bernardopg/doctoralia-scrapper/pull/251))
- **Pacotes Python**
  - `fastapi` 0.165.2 → 0.168.0 ([#252](https://github.com/bernardopg/doctoralia-scrapper/pull/252))
  - `filelock` 4.3.3 → 4.5.3 ([#252](https://github.com/bernardopg/doctoralia-scrapper/pull/252))
  - `httpx2` 2.18.0 → 2.18.1 ([#252](https://github.com/bernardopg/doctoralia-scrapper/pull/252))
  - `idna` 3.21 → 3.22 ([#252](https://github.com/bernardopg/doctoralia-scrapper/pull/252))
  - `pylint` 4.1.5 → 4.2.0 ([#252](https://github.com/bernardopg/doctoralia-scrapper/pull/252))
  - `rq` 3.0.1 → 3.1.0 ([#252](https://github.com/bernardopg/doctoralia-scrapper/pull/252))
  - `selenium` 4.54.0 → 4.55.0 ([#252](https://github.com/bernardopg/doctoralia-scrapper/pull/252))
  - `soupsieve` 4.1.4 → 4.1.5 ([#252](https://github.com/bernardopg/doctoralia-scrapper/pull/252))
  - `uvicorn` 0.55.0 → 0.56.0 ([#252](https://github.com/bernardopg/doctoralia-scrapper/pull/252))

## [2.9.1] - 2026-12-14

Atualização de dependências, sem mudança de comportamento. Publicada automaticamente depois da verificação completa.

### Dependencies

- **Pacotes Python**
  - `black` 26.10.1 → 26.12.0 ([#249](https://github.com/bernardopg/doctoralia-scrapper/pull/249))
  - `cryptography` 51.0.0 → 51.0.1 ([#249](https://github.com/bernardopg/doctoralia-scrapper/pull/249))
  - `fastapi` 0.165.0 → 0.165.2 ([#249](https://github.com/bernardopg/doctoralia-scrapper/pull/249))
  - `filelock` 4.3.2 → 4.3.3 ([#249](https://github.com/bernardopg/doctoralia-scrapper/pull/249))
  - `httpx2` 2.17.0 → 2.18.0 ([#249](https://github.com/bernardopg/doctoralia-scrapper/pull/249))
  - `idna` 3.20 → 3.21 ([#249](https://github.com/bernardopg/doctoralia-scrapper/pull/249))
  - `sqlalchemy` 2.1.9 → 2.1.10 ([#249](https://github.com/bernardopg/doctoralia-scrapper/pull/249))
  - `types-psutil` 7.2.2.20261122 → 7.2.2.20261206 ([#250](https://github.com/bernardopg/doctoralia-scrapper/pull/250))

## [2.9.0] - 2026-12-04

### Added

- **[site]** Site do projeto em
  <https://doctoralia-scrapper.bebitterbebetter.com.br>: landing page e toda a
  documentação, com busca e tema claro ou escuro. O site é gerado por
  `scripts/site/build.py` (`make site`) e publicado na Hostinger pelo workflow
  `site.yml`, com guarda do caminho remoto, backup, smoke test e rollback
  ([Automação](docs/automation.md#site)).
- **[marca]** Nova identidade visual: logo, símbolo, favicon, ícones, banner,
  imagens de preview, paleta e tipografia, documentados em
  [Marca e media kit](docs/brand.md). O dashboard usa o novo logo.
- **[docs]** Diagramas de arquitetura e do fluxo Telegram redesenhados em
  português, e capturas novas do dashboard com dados fictícios.

### Fixed

- **[dashboard]** Tema escuro: Minha Área, agendamentos do Telegram, histórico
  e health check usavam cores claras fixas e ficavam ilegíveis. Agora seguem os
  tokens do tema, e o ícone dos campos de data volta a aparecer.
- **[dashboard]** Celular e tablet: cabeçalho em uma linha (título, idioma e
  tema) com as ações da página abaixo; palavras longas, tabelas e rótulos não
  alargam mais a página nem quebram letra por letra; grades de indicadores sem
  cartão órfão; botões e caixas de seleção com área de toque maior.
- **[dashboard]** Contraste de textos secundários e de cores de status dentro
  do WCAG AA no tema claro.
- **[dashboard]** O título da página acompanha a troca de idioma, e `Esc` fecha
  o menu lateral em telas pequenas.
- **[api]** Salvar configurações (e marcar favoritos) falhava com "OpenAI API
  key must start with 'sk-'" quando a chave guardada vinha do ambiente e não
  era reenviada. O formato só é conferido para uma chave digitada.
- **[ci]** O release train não conseguia avançar a `main`: a proteção do
  branch recusava a atualização feita com o `GITHUB_TOKEN` ("3 of 3 required
  status checks are expected"). A `main` passa a ser protegida por um ruleset,
  e o train avança a `main` com um `git push` por SSH usando a deploy key do
  segredo `RELEASE_DEPLOY_KEY`, a única no bypass do ruleset.
- **[segurança]** O token do bot do Telegram que estava no histórico do
  repositório (`config/config.json`, junho de 2025) foi revogado. Com ele ainda
  válido, o TruffleHog do CI manual deixava a `main` vermelha.

### Changed

- **[deps]** Todas as dependências na última versão: `cryptography` 51,
  `uvicorn` 0.55, Poetry 2.5.2 e o restante do `poetry.lock`; imagens
  `postgres:19-alpine`, `selenium/standalone-chrome:4.54.0` e `n8nio/n8n:3.4.1`.
  **O PostgreSQL muda de versão principal**: siga
  [Atualizar o PostgreSQL de 18 para 19](docs/operations.md#atualizar-o-postgresql-de-18-para-19)
  antes de subir a stack nova, ou o banco começa vazio.
- **[tests]** Cobertura de testes em 100% das linhas de `src/`, exigida pelo
  CI (`fail_under = 100`). Os testes novos cobrem os caminhos de erro do
  dashboard e da API, o rate limit, os retries do Telegram e do Selenium, a
  migração 0005 e a CLI do armazenamento PostgreSQL. Código morto encontrado
  no caminho foi removido.
- **[docs]** README reescrito: o que o projeto faz, como subir, como usar e
  onde está cada guia.
- **[ci]** O health check semanal também confere o site e o certificado TLS, e
  o deploy do site roda depois de cada release.

- **[ci]** Atualizações do Dependabot passam a ser mescladas e lançadas sem
  intervenção ([Automação](docs/automation.md)): uma fila mescla um PR por vez
  depois da verificação completa (CI, stack Docker e CodeQL) em um commit
  atualizado com a `main`; com a fila vazia, o release train prepara a release
  em um branch `release/vX.Y.Z`, espera a verificação e publica (PyPI, GHCR,
  GitHub Release). Um health check semanal confere a `main` e a última
  release; a manutenção horária apaga branches mesclados. O dono só é
  notificado quando há decisão ou correção a fazer (rótulos `needs-review` e
  `needs-attention`, issues `automation-alert`).
- **[docker]** As imagens exportam as dependências direto do `poetry.lock` no
  estágio de build. O `requirements.txt` deixou de ser versionado:
  `make deps-sync` gera um arquivo local quando necessário, e `make deps-check`
  valida o lockfile.

### Fixed

- **[ci]** O Dependabot abria um PR por pacote: o primeiro grupo de cada
  ecossistema casava com todos os nomes mas só com versões major, e as
  atualizações minor e patch ficavam sem grupo. Os grupos agora são
  `*-minor-and-patch` e `*-major`.
- **[ci]** PRs do Dependabot ficavam presos em conflito: o commit que
  sincronizava o `requirements.txt` tornava outro autor dono do branch e o
  Dependabot deixava de rebaseá-lo. Sem arquivo gerado, o branch é só do
  Dependabot.

### Dependencies

- **GitHub Actions**
  - `actions/dependency-review-action` 5.0.0 → 5.0.1 ([#232](https://github.com/bernardopg/doctoralia-scrapper/pull/232))
  - `anchore/sbom-action` 0.24.3 → 0.24.4 ([#234](https://github.com/bernardopg/doctoralia-scrapper/pull/234))
  - `github/codeql-action/analyze` 4.39.3 → 4.39.5 ([#232](https://github.com/bernardopg/doctoralia-scrapper/pull/232), [#234](https://github.com/bernardopg/doctoralia-scrapper/pull/234))
  - `github/codeql-action/init` 4.39.3 → 4.39.5 ([#232](https://github.com/bernardopg/doctoralia-scrapper/pull/232), [#234](https://github.com/bernardopg/doctoralia-scrapper/pull/234))
  - `github/codeql-action/upload-sarif` 4.39.3 → 4.39.5 ([#232](https://github.com/bernardopg/doctoralia-scrapper/pull/232), [#234](https://github.com/bernardopg/doctoralia-scrapper/pull/234))
  - `trufflesecurity/trufflehog` 3.99.9 → 3.100.1 ([#232](https://github.com/bernardopg/doctoralia-scrapper/pull/232), [#234](https://github.com/bernardopg/doctoralia-scrapper/pull/234))
- **Pacotes Python**
  - `certifi` 2026.10.23 → 2026.11.20 ([#244](https://github.com/bernardopg/doctoralia-scrapper/pull/244))
  - `charset-normalizer` 3.5.2 → 3.5.3 ([#244](https://github.com/bernardopg/doctoralia-scrapper/pull/244))
  - `fastapi` 0.163.1 → 0.165.0 ([#233](https://github.com/bernardopg/doctoralia-scrapper/pull/233))
  - `filelock` 4.2.10 → 4.3.1 ([#233](https://github.com/bernardopg/doctoralia-scrapper/pull/233), [#239](https://github.com/bernardopg/doctoralia-scrapper/pull/239))
  - `packaging` 26.3 → 26.4 ([#244](https://github.com/bernardopg/doctoralia-scrapper/pull/244))
  - `poetry-plugin-export` 1.10.1 → 1.10.2 ([#244](https://github.com/bernardopg/doctoralia-scrapper/pull/244))
  - `pydantic` 2.14.3 → 2.14.4 ([#233](https://github.com/bernardopg/doctoralia-scrapper/pull/233))
  - `redis` 8.1.0 → 8.2.0 ([#244](https://github.com/bernardopg/doctoralia-scrapper/pull/244))
  - `selenium` 4.52.0 → 4.54.0 ([#233](https://github.com/bernardopg/doctoralia-scrapper/pull/233), [#238](https://github.com/bernardopg/doctoralia-scrapper/pull/238))
  - `soupsieve` 4.1.1 → 4.1.3 ([#233](https://github.com/bernardopg/doctoralia-scrapper/pull/233), [#244](https://github.com/bernardopg/doctoralia-scrapper/pull/244))
  - `types-psutil` 7.2.2.20261111 → 7.2.2.20261122 ([#236](https://github.com/bernardopg/doctoralia-scrapper/pull/236))

## [2.8.3] - 2026-11-16

Sem mudança de comportamento em relação à 2.8.2. Atualização opcional.

### Tests

- Teste ponta a ponta de `_execute_schedule` com geração de respostas
  ([#230](https://github.com/bernardopg/doctoralia-scrapper/pull/230)): o
  rascunho gerado é gravado com `draft_edit.version` incrementada, respostas
  vazias são ignoradas e uma edição feita no dashboard entre a geração e a
  gravação prevalece e sai do relatório do Telegram. As linhas novas da 2.8.2
  em `telegram_schedule_service.py` e `telegram_notifier.py` ficam 100%
  cobertas.

### Documentation

- [Prontidão](docs/release-readiness.md) registra os patches 2.8.1–2.8.3:
  PRs, verificações e checksums dos artefatos publicados (PyPI, GitHub
  Release e imagens GHCR).
- `TODO.md`, `ROADMAP.md` e a ficha REL-10 atualizados com o estado
  publicado e o que ainda depende da instalação em uso.

## [2.8.2] - 2026-11-16

### Fixed

- Agendamentos do Telegram com geração de respostas agora gravam o snapshot
  de forma atômica (lock + escrita atômica, nome com sufixo único), reconciliam
  rascunhos com os snapshots existentes e versionam o rascunho gerado. Uma
  edição concorrente feita no dashboard não é mais sobrescrita, e só as
  respostas efetivamente salvas entram na notificação.
- Com `STORAGE_BACKEND=postgres`, a geração agendada respeita rascunhos com
  conflito pendente (pula a avaliação) e sincroniza o rascunho gerado com o
  banco após a gravação.
- Respostas geradas vazias são ignoradas em vez de gravar rascunho em branco.
- Notificações do Telegram: escape de Markdown/MarkdownV2 refeito por
  segmentos (negrito e código inline preservados, conteúdo escapado
  corretamente); sem `parse_mode`, e no fallback após erro de parse, a
  mensagem e a legenda vão em texto puro, sem `*` e crases soltos.

## [2.8.1] - 2026-11-16

### Atualização

- A imagem Docker passa a usar Python 3.15 (`python:3.15-slim`). Reconstrua
  as imagens (`docker compose build`) ou baixe as novas tags publicadas.
- A versão mínima de Python sobe de 3.11 para 3.11.5, exigida pelo
  `soupsieve` 4.x. Instalações locais em 3.11.0–3.11.4 precisam atualizar o
  interpretador.

### Changed

- Dependências Python atualizadas para as versões mais recentes: `fastapi`
  0.163.1, `sqlalchemy` 2.1.9, `soupsieve` 4.1.1, `filelock` 4.2.10,
  `types-psutil` 7.2.2.20261111, `croniter` 7.0.0 (via `rq`), `regex`,
  `click`, `typing-inspection` e demais transitivas; ferramentas de
  desenvolvimento `pytest-asyncio` 1.5.0, `pylint` 4.1.4, `httpx2` 2.16.2 e
  `coverage` 7.17.3. `requirements.txt` regenerado a partir do lockfile.
- CI testa Python 3.11–3.15; lint, auditoria, build e release rodam em 3.15.
  `black` passa a mirar `py315`.
- `trufflesecurity/trufflehog` 3.99.9 no CI.
- Imagens do Compose: `selenium/standalone-chrome` 4.52.0 (alinhada ao
  cliente `selenium` 4.52.x) e `n8nio/n8n` 2.47.7.

## [2.8.0] - 2026-11-05

### Atualização

- Faça backup antes (`scripts/backup_restore.sh backup` e `verify`). A
  inicialização aplica as migrações `0001`–`0007`, todas aditivas; bancos da
  2.7.x (só `users`, `workspaces`, `memberships`) são preservados.
- O n8n deixou de subir por padrão. Quem o usa deve iniciar com
  `docker compose --profile n8n up -d`; o volume `n8n-data` é mantido.
- `reviews[].date` na API pode ser `null` quando a Doctoralia não informa a
  data. Consumidores que esperavam sempre texto precisam tratar `null`.
- Snapshots de versões até a 2.7.2 usam IDs posicionais e não são importados
  pelo backend PostgreSQL; faça uma coleta nova antes de ativá-lo.

### Added

- Backend PostgreSQL opt-in (`STORAGE_BACKEND=postgres`): coletas continuam
  gravando JSON e são sincronizadas no banco; o dashboard lê do banco; edição
  de rascunho com conflito pendente é recusada (HTTP 409). Cutover e rollback
  em `docs/storage-postgres.md` (`python -m src.db.review_store sync` e
  `export-drafts`).
- Importação verificável de snapshots: staging com checksum
  (`src.db.snapshot_import`) e reconciliação transacional por workspace
  (`src.db.snapshot_reconcile`) com rejeições e conflitos registrados.
- Resolução auditável de conflitos de rascunho
  (`python -m src.db.draft_resolution list|resolve`): `keep`, `choose` ou
  `clear`, com ator, revisão esperada e histórico append-only.
- Fila de respostas com filtro pela data de publicação da avaliação, datas de
  avaliação e de coleta visíveis e paginação no servidor.
- Avisos de coleta incompleta e de que sugestões precisam ser publicadas
  manualmente na Doctoralia; estados de carregamento, vazio e erro com nova
  tentativa.
- Roteiros de navegador com dados sintéticos: `scripts/test_dashboard_browser.py`
  (XSS) e `scripts/test_dashboard_ux.py` (estados, acessibilidade, layout).

### Changed

- Coleta síncrona e assíncrona compartilham o mesmo contrato e publicação;
  o Selenium roda fora do event loop da API.
- Coletas sem metadados de completude são marcadas como não verificadas; o
  Telegram só envia relatório de coleta completa.
- Identidade das avaliações usa o ID da Doctoralia (`doctoralia:<n>`), com
  fingerprint e ID ambíguo como fallback; rascunhos são preservados entre
  coletas por edição versionada.
- Normalização compartilhada em `src/normalization.py`; o módulo do n8n
  continua como compatibilidade.
- Filtros de data das demais telas indicam que se referem à data da coleta.
- Snapshots são lidos com cache por arquivo e gravam o horário da coleta com
  fuso; nomes de arquivo separam horário e sufixo.

### Fixed

- Extração de datas e do nome do profissional no HTML atual da Doctoralia.
- Dados de avaliações, perfis e respostas renderizados com escape em todas as
  telas, incluindo mensagens de erro, contadores e links de favoritos.
- Copiar sugestão funciona em HTTP sem contexto seguro.
- O dashboard não falha mais ao iniciar quando o arquivo de log não é
  gravável.
- Data de avaliação ausente não é mais substituída pela hora atual nem quebra
  a normalização da API.

## [2.7.2] - 2026-11-02

### Fixed

- Dashboard e API usam a mesma versão, validada junto ao pacote e à tag no
  processo de release.

## [2.7.1] - 2026-11-02

### Fixed

- Alinhadas as versões do pacote e da API à tag do release; a validação de
  release e os testes impedem divergências entre as duas declarações.

## [2.7.0] - 2026-11-02

### Changed

- O health check do WebDriver usa o Selenium Grid quando
  `SELENIUM_REMOTE_URL` está configurado, como o scraper já fazia; sem ele,
  continua abrindo o Chrome local.

### Security

- As imagens Docker (`api`, `worker`, `dashboard`) não trazem mais o
  `selenium-manager` embutido no wheel do `selenium`. O binário Rust nunca
  roda nos containers, que usam o Selenium Grid, e seus crates vendorizados
  (`zip`, `tokio`, `rustls` etc.) entravam no scan do Trivy. Isso remove
  achados como CVE-2026-115567 (`tokio` 1.54.0) e evita que o build volte a
  falhar a cada CVE nesses crates. Cada imagem fica ~30 MB menor.

## [2.6.1] - 2026-10-14

### Changed

- Atualizadas dependências Python (29 pacotes): `fastapi` 0.143.1,
  `selenium` 4.51.0, `pydantic` 2.14.1, `starlette` 1.8.0,
  `sqlalchemy` 2.1.4, `asyncpg` 0.32.0, `black` 26.10.1, `pylint` 4.1.3,
  `types-requests` 2.33.0.20261006 e demais transitivas; `poetry.lock` e
  `requirements.txt` regenerados.
- Atualizadas GitHub Actions (SHA pinned): `actions/upload-artifact`
  v7.0.1 → v7.0.2, `actions/download-artifact` v8.0.1 → v8.0.2 e
  `trufflesecurity/trufflehog` v3.97.9 → v3.99.2; demais já no latest.
- Imagens Docker atualizadas: `selenium/standalone-chrome` 4.49.0 → 4.51.0
  (Grid 4.51.x, compatível com o client `selenium` 4.51.0) e
  `n8nio/n8n` 2.41.7 → 2.44.1.

### Security

- `pip-audit` reporta 1 vulnerabilidade sem correção disponível:
  `nltk` 3.10.3 (PYSEC-2026-3740) — já se encontra na última versão
  publicada; aguardando release upstream.

## [2.6.0] - 2026-10-05

### Changed

- Atualizadas dependências Python: `fastapi` 0.142.2, `selenium` 4.50.0,
  `sqlalchemy` 2.1.3, `black` 26.10.0, `mypy` 2.4.0, `pylint` 4.1.2,
  `cryptography` 50.0.2, `charset-normalizer` 3.5.2, `markupsafe` 3.0.4,
  `python-dotenv` 1.2.4, `pyflakes` 4.0.2, `uvloop` 0.23.0,
  `websockets` 17.2 e demais transitivas; `poetry.lock` e `requirements.txt`
  regenerados. Constraint do `fastapi` ajustado (`^0.141.1` → `^0.142.2`).
- Atualizadas GitHub Actions (SHA pinned): Poetry na CI/release 2.4.3 → 2.5.1
  e `anchore/sbom-action` v0.24.2 → v0.24.3; demais já no latest.
- Imagens Docker atualizadas: `postgres` 17-alpine → 18-alpine,
  `selenium/standalone-chrome` 4.48.0-20260909 → 4.49.0 (Chrome 153.0),
  `n8nio/n8n` 2.40.1 → 2.41.7, `redis` 8-alpine na CI.

### Fixed

- Compatibilidade com PostgreSQL 18: volume do banco agora monta em
  `/var/lib/postgresql` (layout versionado exigido pela imagem 18+).
  **Atenção**: volumes existentes em 17 exigem `pg_dump`/`restore`
  ou `pg_upgrade` — não há upgrade automático in-place.

## [2.5.4] - 2026-09-17

### Changed

- Atualizadas dependências Python: `selenium` 4.49.0, `uvicorn[standard]` 0.53.0,
  `alembic` 1.20.0, `sqlalchemy` 2.0.54, `urllib3` 2.8.0, `httpx2`/`httpcore2` 2.13.0,
  `greenlet` 3.5.6, `coverage` 7.16.1, `regex` 2026.9.10, `tqdm` 4.70.1 e demais
  transitivas; `poetry.lock` e `requirements.txt` regenerados.
- Atualizadas GitHub Actions (SHA pinned): `github/codeql-action` v4,
  `docker/setup-buildx-action` v4.4.1, `docker/build-push-action` v7.4.0,
  `codecov/codecov-action` v7.1.1 e `trufflesecurity/trufflehog` main;
  comentários de versão alinhados para `actions/cache` v6.1.0,
  `actions/upload-artifact` v7.0.1, `docker/login-action` v4.6.0,
  `docker/metadata-action` v6.2.0 e `snok/install-poetry` v1.4.2.
- Poetry usado na CI/release atualizado de 2.2.1 para 2.4.3.
- Imagens Docker atualizadas: `redis` 8-alpine, `n8nio/n8n` 2.40.1 e
  `selenium/standalone-chrome` 4.48.0-20260909 (Grid mais recente disponível).
  `postgres` mantido em 17-alpine para evitar migração de major com volume existente.

## [2.5.3] - 2026-08-31

### Changed

- Bumped the GitHub Actions group with 5 updates.
- Bumped the python-minor-and-patch group with 2 updates.
- Bumped `isort` to 9.0.1 and `types-psutil` to 7.2.2.20260827, with the import
  formatting in `src/db/models.py` adjusted for the isort 9 style.
- Bumped `pydantic` to 2.13.5, `rq` to 2.12.0 and `websocket-client` to 1.9.2.
- Regenerated `poetry.lock` and `requirements.txt`.

## [2.5.2] - 2026-08-24

### Fixed

- Aligned the API runtime version with the released package version.

## [2.5.1] - 2026-08-24

### Changed

- Refreshed locked Python dependencies and generated requirements.

## [2.5.0] - 2026-08-15

### Added

- **[dashboard]** Skeleton shimmer (`skeleton-block`) para conteúdo dinâmico em carregamento.
- **[dashboard]** Breakpoint de toque (hover none) com alvos ampliados para 46px em nav, botões e ícones.
- **[dashboard]** Estilos de impressão (`@media print`) que ocultam sidebar, scrim e modais.

### Changed

- **[dashboard]** Design system reescrito do zero (`src/static/styles.css`, 307 regras, zero erros de parse). Temas claro e escuro com paridade total via ~40 tokens CSS (`:root` + `[data-theme="dark"]`), incluindo rampa de neutros verde-tint, superfícies, sombras por tema, sidebar dedicada, foco e overlay. Nomes de variáveis preservados para compatibilidade com estilos inline das páginas especializadas.
- **[dashboard]** Removidos ~425 linhas de CSS duplicado inline em `base.html`, consolidadas no design system.
- **[dashboard]** Gráficos Chart.js (overview, relatórios, perfis) passam a ler cores das variáveis CSS e re-renderizam ao alternar tema — antes exibiam texto ilegível no tema escuro (labels fixos em preto).
- **[dashboard]** Indicador ativo na navegação lateral, números tabulares em métricas, autofill do Chrome e date pickers corrigidos no tema escuro, scrollbars customizadas com `scrollbar-width: thin`.
- **[dashboard]** `select.form-control` com seta customizada em SVG inline (sem dependência de fonte externa) e transição suave na troca de tema.

### Fixed

- **[dashboard]** Overflow horizontal eliminado em desktop (1440px), tablet (820px) e mobile (390px), verificado programaticamente em todas as 10 páginas.
- **[dashboard]** Modal de scraping: foco automático no campo URL e fechamento via Escape confirmados por teste de browser; backdrop click fecha corretamente.
- **[dashboard]** Contraste WCAG AA validado nos dois temas contra fundo real composto (texto principal ≥ 4.5:1).

## [2.4.3] - 2026-08-13

### Changed

- **[repo]** O binário `codecov` (executável ELF x86-64 de ~11 MB do uploader legacy) estava commitado no repositório desde `26d6456`, com mensagem de commit que dizia "configuration file" mas era o binário de fato. O CI nunca o utilizou — o upload de cobertura roda pela action oficial `codecov/codecov-action v7.0.0`. Removido do versionamento e adicionado ao `.gitignore`, eliminando o bloat no histórico.
- **[docker]** A imagem `selenium/standalone-chrome` estava na tag volátil `:latest` em `docker-compose.yml`, único serviço da stack sem versão fixa. Fixada em `4.46.0-20260707` (Chrome 150.0.7871.124), alinhando a versão do Grid com o client `selenium==4.46.0` do lockfile e garantindo builds reprodutíveis.

## [2.4.2] - 2026-08-03

### Fixed

- **[ci]** PRs do dependabot continuavam travando com auto-merge armado e nenhuma retomada automática. Dois pushes do fluxo (sync de `requirements.txt` e `pulls.updateBranch`) são feitos com `GITHUB_TOKEN`; os runs que se seguem não disparam `synchronize` ou ficam em `action_required`, e sem evento pendente o PR nunca acordava sozinho (#154 ficou 8h bloqueado até intervenção manual). Adicionada varredura agendada a cada 30 min no workflow `dependabot-automerge.yml` que percorre os PRs abertos, aprova runs em `action_required`, arma o auto-merge e atualiza branches `behind`. Precisa do escopo `actions: write`; quando o token não pode aprovar um run, registra warning com a URL em vez de falhar o job (#156).

### Changed

- **[deps]** `fastapi` 0.140.1 → 0.141.1, `redis` 8.0.1 → 8.1.0, `uvicorn` 0.51.0 → 0.52.0 (#154).
- **[deps]** Imagem Docker `n8n` 2.31.4 → 2.32.7 (#155).
- **[deps]** GitHub Actions: `codeql-action` 4.37.4, `docker/login-action` 4.6.0 (#153).

## [2.4.1] - 2026-07-30

### Fixed

- **[ci]** O auto-merge de PRs do dependabot nunca concluía quando a branch estava desatualizada. O workflow chamava `pulls.updateBranch` e retornava, esperando um evento `synchronize` para tentar de novo — mas esse push é feito com `GITHUB_TOKEN`, que não dispara workflows, então a retentativa jamais acontecia e o PR ficava verde e parado indefinidamente (foi o caso do #150, aberto por 3 dias em estado `CLEAN`). Agora o auto-merge é armado **antes** de atualizar a branch, e o retorno `clean status` da API passa a resultar em merge direto em vez de derrubar o job.
- **[ci]** O scan de vulnerabilidades da imagem Docker quebrava `main` com dois HIGH inexistentes: `msgpack 1.1.2` (GHSA-6v7p-g79w-8964) e `setuptools 70.3.0` (CVE-2025-47273). Nenhum dos dois está instalado — a imagem carrega `setuptools 83.0.0` e o `poetry.lock` fixa `msgpack 1.2.1`. As ocorrências vinham de `pip/_vendor/vendor.txt`, o manifesto das cópias que o próprio pip vendoriza, lido pelo analisador `python-pkg` do Trivy. Como só mudam quando o pip re-vendoriza upstream, bloqueariam todo build indefinidamente. Excluído via `skip-dirs` restrito ao diretório vendorizado, preservando o report de CVEs reais desses pacotes.

### Changed

- **[deps]** `fastapi` 0.139.2 → 0.140.1, `certifi` 2026.6.17 → 2026.7.22, `soupsieve` 2.9 → 2.9.1 (#150). Atualizações de GitHub Actions: `actions/checkout` 7.0.1, `trufflehog` 3.96.0, `codeql-action` 4.37.3, `docker/login-action` 4.5.1 (#149).

## [2.4.0] - 2026-07-20

### Added

- **[ops]** `scripts/backup_restore.sh` reescrito com backup e restore reais e **validação automatizada**: além de `data/`, `src/config/` e `.env`, agora captura o **dump RDB do Redis** (job queue, métricas, notificações) e os **workflows do n8n** a partir da stack Docker em execução. Novo subcomando `verify` valida o arquivo (integridade tar.gz, manifesto, header RDB `REDIS`, JSON do n8n/config) sem efeitos colaterais; `restore` valida antes de aplicar. Corrige o caminho de config (`config/` → `src/config/`) e uma condição de corrida em que o Redis sobrescrevia o dump restaurado ao desligar (agora para o container antes de copiar o dump).
- **[tests]** Testes end-to-end do pipeline completo em `tests/test_e2e_flow.py`: `scrape -> generate -> analyze -> notify`, mockando apenas as fronteiras de I/O (rede do Selenium e HTTP do Telegram) e exercitando a orquestração real. Inclui caso de aborto quando o scrape não retorna dados.
- **[deploy]** Overlay de produção `docker-compose.prod.yml` com **Caddy** como reverse proxy e **TLS automático** (Let's Encrypt em produção, certificado self-signed da CA interna em local/staging). Roteia `/v1/*`, `/docs` e `/openapi.json` para a API e o restante para o dashboard; n8n em subdomínio dedicado. Aplica HSTS + `X-Frame-Options` + `X-Content-Type-Options` + `Referrer-Policy`, redirect HTTP→HTTPS e remove o header `Server`. Portas do Caddy configuráveis via `CADDY_HTTP_PORT`/`CADDY_HTTPS_PORT`.
- **[security]** O overlay de produção passa a exigir senha no Redis (`REDIS_PASSWORD`), injeta a `REDIS_URL` autenticada em `api`/`worker` e deixa de publicar as portas internas (Redis/API/dashboard/n8n/selenium) no host — só o Caddy expõe 80/443.
- **[db]** Camada assíncrona PostgreSQL (`src/db/`: engine, sessão, modelos `User`/`Workspace`/`Membership`/`WorkspaceRole`) com serviço `db-init` que roda schema init/seed antes de `api`, `worker` e `dashboard` subirem. Produção exige `POSTGRES_PASSWORD`. `/v1/ready` passou a checar conectividade com o PostgreSQL.
- **[tests]** `scripts/docker_smoke_prod.py`: smoke test da stack de produção validando `/v1/ready` (redis, queue, templates, nltk, selenium, database), config do Caddy e envio real via endpoint de teste do Telegram.
- **[ops]** Healthcheck do Caddy via API admin (`127.0.0.1:2019/config/`) — antes o container não reportava saúde.

### Changed

- **[refactor]** `EnhancedErrorHandler._is_fatal_error` endurecido: agora honra o flag `retryable` das exceções de domínio (`PageNotFoundError` é fatal, `RateLimitError` é retryável) e classifica exceções do Selenium — seletor/argumento inválido e driver/sessão inexistente são fatais; timeout, elemento obsoleto e `WebDriverException` genérica são transitórios. Import do Selenium é tardio/opcional (módulo funciona sem ele). Cobertura nova em `tests/test_error_handling.py`.
- **[refactor]** Provedores de IA extraídos de `src/response_generator.py` para o pacote `src/providers/` (`base.AIProvider`/`ProviderError` + `openai`, `gemini`, `claude` + factory `get_provider`). O gerador passa a delegar a chamada externa via `_call_*` finos, mantendo-se focado em templates e orquestração; `_extract_*` permanecem como API estável delegando aos provedores. Comportamento preservado (mesmos endpoints, headers, timeouts e mensagens de erro); `ProviderError` herda de `ValueError` por compatibilidade.
- **[docs]** `docs/deployment.md`: seção de reverse proxy reescrita de Nginx manual para o fluxo real com Caddy e o overlay `docker-compose.prod.yml`.
- **[config]** `.env.example`: adicionadas `APP_DOMAIN`, `N8N_DOMAIN`, `REDIS_PASSWORD`, `CADDY_HTTP_PORT` e `CADDY_HTTPS_PORT`.
- **[runtime]** Variáveis de ambiente de integração (Redis/Selenium/Telegram/API) passam a sobrescrever o `config.json` persistido, evitando que credenciais injetadas pelo Docker fossem ignoradas silenciosamente.
- **[ops]** Logs de acesso do Caddy deixam de registrar headers de requisições autenticadas.
- **[deps]** n8n atualizado de `2.11.4` para `2.31.4`; limite de memória do container elevado de `512M` para `1G` (a versão nova estourava OOM no limite antigo).
- **[ops]** Dashboard passa a ser servido via `waitress` em produção em vez do servidor de desenvolvimento do Flask (`app.run`).

### Fixed

- **[bug]** `DoctoraliaScraper.save_data()` crashava com `TypeError: expected string or bytes-like object, got 'NoneType'` quando `extract_doctor_name()` retornava `None` (timeout no site) mesmo com o restante do scraping bem-sucedido — derrubava silenciosamente toda notificação Telegram agendada que dependesse dele. `dict.get(chave, default)` só cobre chave ausente, não chave presente com valor `None`. Mesmo padrão corrigido em `mask_pii`/`sanitize_review` (`src/integrations/n8n/privacy.py`), no template `scraping_complete` do Telegram e na normalização de médico do n8n (`src/integrations/n8n/normalize.py`), que mostravam a string literal `"None"` em vez do rótulo de fallback. Reproduzido e validado contra a stack de produção real.
- **[security]** Corrigido falso-positivo do bandit B201 introduzido pela mudança do dashboard para `waitress`: literal `debug=True` disparava o alerta mesmo dentro do branch já protegido por `if debug:`; revertido para a variável `debug`.

## [2.3.1] - 2026-06-16

### Fixed

- **[docker]** Corrigido o estágio final do build multi-stage para instalar diretamente as wheels já construídas em `/wheels`, evitando que `pip install --no-index --find-links=/wheels -r requirements.txt` tente resolver novamente dependências VCS e chame `git` em imagens runtime sem Git instalado.

## [2.2.0] - 2026-06-11

### Security

- **[CodeQL fix]** Endurecida a validação de open-redirect em `src/dashboard/auth.py` (`_validate_redirect_target`), eliminando os alertas `py/url-redirection-from-remote-source` #1416 (`:50`) e #1417 (`:63`). Agora rejeita URLs protocol-relative (`//host`), truques de backslash (`/\host` que o browser normaliza para `//host`), caracteres de controle/whitespace (CR/LF/NUL/tab) e exige path enraizado em um único `/`. `src/dashboard/app.py::_safe_next_url` passou a delegar ao mesmo validador, evitando divergência entre os dois guards.
- **[CVE fix]** Atualizado `starlette` de `0.52.1` para `1.2.1`, corrigindo a falta de validação do header `Host` que envenena `request.url.path` e pode burlar checagens de segurança baseadas em path (Dependabot, 2x medium). Compatível com FastAPI 0.136 (`starlette>=0.46.0`, sem teto).

### Changed

- **[deps]** Atualizado `redis` de `7.4.0` para `8.0.0` (constraint `<8.0` → `<9.0`); compatível com `rq>=2.7` (`redis>6`) e com os comandos usados (`hincrby`, `pipeline`, `zremrangebyscore`, `hgetall`, `lrange`, `zcard`, `get`, `setex`, `incr`). (Dependabot #131)
- **[deps]** Atualizado o grupo `python-minor-and-patch` (Dependabot #130) e demais dependências de desenvolvimento/transitivas: `cryptography`, `click`, `coverage`, `croniter`, `ipython`, `jedi`, `regex`, `rich`, `tomlkit`, `tqdm`, `virtualenv`, `watchfiles`, `filelock`, `identify`, `markdown-it-py`, entre outras.
- **[ci]** Substituído `safety check` (deprecated desde 2024-06-01, exige autenticação) por `pip-audit` no scan de vulnerabilidades de dependências (CI + Makefile).
- **[ci]** Adicionado Python 3.13 à matriz de testes; `black` `target-version` ampliado para `py310`–`py314`.
- **[ci]** Novo workflow `auto-merge.yml`: habilita squash auto-merge em todo PR não-draft do próprio repositório direcionado a `main`. Branch protection na `main` agora exige `All Checks Passed`, `All Docker Checks Passed` e `Analyze Python` antes do merge.
- **[deps]** `flask-cors` fixado em `^6.0.5` (6.0.4 foi *yanked* por quebrar mypy em blueprints).
- **[refactor]** Layout consolidado sob `src/`: `config/` movido para `src/config/` e `static/` para `src/static/`.
- **[refactor]** `src/dashboard.py` (monólito de ~1647 linhas) dividido no pacote `src/dashboard/` com módulos focados (`app`, `auth`, `pages`, `reports`, `notifications`, `services`, `workspace`, `api_proxy`, `user_profile`); adicionado `__main__.py` para `python -m src.dashboard`.
- **[chore]** Removido código morto legado (`src/dashboard.py` e `config/` raiz) e padronizada a qualidade: isort, black, flake8 (ignora `E203`), mypy limpo e `nosec B104` nos binds `0.0.0.0` intencionais.

### Fixed

- **[docker]** Corrigido o build Docker que falhava com `"/static": not found`: removido o `COPY static ./static` quebrado (assets já chegam via `COPY src ./src`) e ajustado `static_folder` do dashboard para `src/static/`.
- **[ci]** Removido o campo inválido `exclude-paths` de `.github/dependabot.yml` (não existe no schema v2, fazia o bloco `pip` ser ignorado).
- **[build]** `make install-dev` não tenta mais instalar o inexistente `requirements-dev.txt`.

## [2.1.1] - 2026-05-19

### Security

- **[CVE fix]** Eliminado taint path CodeQL `py/stack-trace-exposure` em `src/api/v1/main.py`: `_sanitize_schedule_run_response` agora retorna apenas constantes fixas (`SCHEDULE_RUN_SUCCESS_MESSAGE` / `SCHEDULE_RUN_FAILURE_MESSAGE`) na chave `message`, impedindo que dados derivados de exceções fluam para respostas HTTP externas. (CodeQL alert #1394)
- **[Docker]** Adicionado `apt-get upgrade` na camada `base` do Dockerfile para aplicar patches de segurança do OS Debian 13.4: corrige `libcap2` (CVE-2026-4878) e `libsystemd0`/`libudev1` (CVE-2026-29111).

### Changed

- **[deps]** Atualizado `idna` de `3.14` para `3.15` (CVE-2026-45409: validação de labels DNS).
- **[deps]** Atualizado `requests` de `2.33.1` para `2.34.2`.
- **[deps]** Atualizado `lxml` de `6.1.0` para `6.1.1`.
- **[deps]** Atualizado `selenium` de `4.43.0` para `4.44.0`.
- **[deps]** Atualizado `webdriver-manager` de `4.0.2` para `4.1.1`.
- **[deps]** Atualizado `uvicorn` de `0.46.0` para `0.47.0` (constraint relaxada de `<0.47` para `<0.48`).
- **[deps]** Atualizado `black` de `26.3.1` para `26.5.1`.
- **[deps]** Atualizado `authlib` de `1.6.11` para `1.7.2`.
- **[deps]** Atualizado `types-psutil` de `7.2.2.20260508` para `7.2.2.20260518`.
- **[deps]** Atualizado `types-requests` de `2.33.0.20260508` para `2.33.0.20260518`.
- **[deps]** Atualizado `urllib3` de `2.6.3` para `2.7.0` (transitivo via `requests`).
- **[deps]** Atualizado `cryptography` de `47.0.0` para `48.0.0` (transitivo).
- **[deps]** Atualizado `pydantic` de `2.13.3` para `2.13.4` + `pydantic-core` de `2.46.3` para `2.46.4`.
- **[deps]** Atualizado `mypy` de `1.20.2` para `2.1.0`.
- **[actions]** Atualizado `codecov/codecov-action` de `v6.0.0` para `v6.0.1` (SHA: `e79a6962`) — corrige template injection (VULN-1652).
- **[actions]** Atualizado `github/codeql-action` (`init`, `analyze`, `upload-sarif`) de SHA `68bde559` para `9e0d7b8d`.

### Fixed

- Testes `test_run_telegram_notification_schedule_sanitizes_success_result_with_custom_message` e `test_run_telegram_notification_schedule_handles_unexpected_result_shapes` atualizados para refletir o novo comportamento seguro da resposta `message`.

## [2.1.0] - 2026-04-24

### Added

- Rate limiting por IP/API key nos endpoints da API (`X-RateLimit-Remaining` por janela deslizante via Redis).
- CSRF protection nas ações autenticadas do dashboard (`login`, `logout`, troca de senha e futuras mutações web).
- Mascaramento de segredos na tela de settings sem perder a capacidade de rotação de chave (`_mask_secret` / `_is_masked_secret`).
- Serviço de limpeza de jobs antigos do Redis (`scripts/cleanup_redis_jobs.py`).
- Target `test` no Dockerfile com `requirements-dev.txt` para execução de testes isolados em container.
- Serviço `test` no `docker-compose.yml` (ativado via profile `test`).
- Cabeçalho de navegação responsivo no template base do dashboard.
- Helper `_config_to_settings_model` e `_preserve_masked_settings` para serialização e atualização segura de settings.

### Fixed

- Corrigida formatação de código (Black/isort) em `src/api/v1/main.py`, `src/scraper.py` e `src/dashboard.py`.
- Corrigidos erros de tipo mypy em `src/api/v1/main.py`: tipagem do retorno de `redis.incr` e coerção de `id_salt` opcional.

## [2.0.1] - 2026-04-22

### Changed

- Dependências Python atualizadas via Dependabot: `lxml` `6.1.0`, `packaging` `26.1`, `fastapi` `0.136.0`, `pydantic` `2.13.2`, `rq` `2.8.0` e `authlib` `1.6.11`.
- GitHub Actions atualizadas via Dependabot: `actions/cache` `5.0.5`, `github/codeql-action` `4.35.2`, `trufflesecurity/trufflehog` `3.95.2` e `aquasecurity/trivy-action` `0.36.0`.
- Metadados de versão do pacote, API e dashboard alinhados para `2.0.1`.

## [1.2.0-rc.1] - 2026-03-27

### Added

- Scheduler Telegram completo no dashboard, com teste manual, CRUD, disparo imediato e histórico persistido.
- Serviço `TelegramScheduleService` Redis-backed para definições, locks, histórico e anexos.
- Métricas da API persistidas em Redis para leitura consistente entre processos.
- Wiki do repositório em `docs/`, com hub central, navegação lateral, página de `about` e documentação específica do scheduler Telegram.
- Assets visuais locais do projeto: logo, banner, social card, diagramas SVG e screenshots reais do dashboard.
- `DONE.md` com o inventário das funcionalidades principais já entregues e maduras.

### Changed

- `README.md` virou uma landing page do repositório, com visual, screenshots e mapa da documentação.
- `TODO.md` foi reduzido ao backlog aberto e realista; entregas estáveis foram separadas em `DONE.md`.
- Compose local do n8n foi endurecido:
  - bind em `127.0.0.1:5678`
  - Basic Auth obrigatória
  - `N8N_ENCRYPTION_KEY` obrigatória
  - versão fixada em `n8nio/n8n:2.11.4`
- Metadados de versão foram alinhados para a prerelease `1.2.0rc1` no pacote e `1.2.0-rc.1` na API.

### Fixed

- Retry de envio de documento no Telegram agora reposiciona o ponteiro do arquivo antes do reenvio.
- Health do scheduler Telegram não depende mais de self-call frágil para a própria API em execução local.
- Workflows e checagens de GitHub Actions foram endurecidos para reduzir falsos positivos e ruído operacional.
- Documentação passou a refletir o estado real do stack, incluindo Redis, n8n e scheduler interno.

### Quality

- Cobertura automatizada expandida para fluxos de dashboard, Redis real, autenticação/HMAC, jobs e Telegram.
- Estado validado nesta linha: `250 passed` e `74%` de coverage.

### Dependencies

- `redis` atualizado para `7.4.0`
- `requests` atualizado para `2.33.0`
- `nltk` atualizado para `3.9.4`
- `attrs` atualizado para `26.1.0`
- `types-requests` atualizado para `2.32.4.20260324`

## [1.1.1] - 2026-03-26

### Changed

- Release de manutenção focada em atualizações de dependências e endurecimento de CI/security scanning.

### Fixed

- Ajustes em workflows de Actions, dependabot e verificação de segurança do repositório.

## [1.1.0] - 2026-03-14

### Added

- Workspace dashboard com páginas dedicadas para overview, perfis, respostas, histórico, relatórios, settings e área do operador.
- Pipeline assíncrono endurecido com snapshots persistidos e melhor leitura do estado lógico dos jobs.

### Changed

- Reorganização operacional do dashboard para uso contínuo em vez de monitoramento superficial.
- Ajustes de CI e formatação para manter checks verdes com a nova superfície web.

## [1.0.0] - 2025-06-05

### Added

- Primeira linha estável do projeto, com scraping, geração automática de respostas, notificações Telegram, modo daemon, logging e configuração completa de desenvolvimento.

## Links

- [Unreleased]: https://github.com/bernardopg/doctoralia-scrapper/compare/v2.7.2...HEAD
- [2.7.2]: https://github.com/bernardopg/doctoralia-scrapper/compare/v2.7.1...v2.7.2
- [2.7.1]: https://github.com/bernardopg/doctoralia-scrapper/compare/v2.7.0...v2.7.1
- [2.7.0]: https://github.com/bernardopg/doctoralia-scrapper/compare/v2.6.1...v2.7.0
- [2.6.1]: https://github.com/bernardopg/doctoralia-scrapper/compare/v2.6.0...v2.6.1
- [2.6.0]: https://github.com/bernardopg/doctoralia-scrapper/compare/v2.5.4...v2.6.0
- [2.5.4]: https://github.com/bernardopg/doctoralia-scrapper/compare/v2.5.3...v2.5.4
- [2.5.3]: https://github.com/bernardopg/doctoralia-scrapper/compare/v2.5.2...v2.5.3
- [2.4.3]: https://github.com/bernardopg/doctoralia-scrapper/compare/v2.4.2...v2.4.3
- [2.4.2]: https://github.com/bernardopg/doctoralia-scrapper/compare/v2.4.1...v2.4.2
- [2.4.1]: https://github.com/bernardopg/doctoralia-scrapper/compare/v2.4.0...v2.4.1
- [2.4.0]: https://github.com/bernardopg/doctoralia-scrapper/compare/v2.3.1...v2.4.0
- [2.3.1]: https://github.com/bernardopg/doctoralia-scrapper/compare/v2.3.0...v2.3.1
- [2.2.0]: https://github.com/bernardopg/doctoralia-scrapper/compare/v2.1.1...v2.2.0
- [2.1.1]: https://github.com/bernardopg/doctoralia-scrapper/compare/v2.1.0...v2.1.1
- [2.1.0]: https://github.com/bernardopg/doctoralia-scrapper/compare/v2.0.1...v2.1.0
- [2.0.1]: https://github.com/bernardopg/doctoralia-scrapper/compare/2.0.0...v2.0.1
- [1.2.0-rc.1]: https://github.com/bernardopg/doctoralia-scrapper/compare/v1.1.1...v1.2.0-rc.1
- [1.1.1]: https://github.com/bernardopg/doctoralia-scrapper/compare/1.1.0...v1.1.1
- [1.1.0]: https://github.com/bernardopg/doctoralia-scrapper/compare/v1.0.0...1.1.0
- [1.0.0]: https://github.com/bernardopg/doctoralia-scrapper/releases/tag/v1.0.0
