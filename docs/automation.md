[Wiki Home](Home.md) · [Desenvolvimento](development.md) · [Operations](operations.md) · [Prontidão](release-readiness.md)

# Automação do repositório

Atualizações de dependências, releases, limpeza de branches e uma verificação
semanal de saúde rodam no GitHub Actions sem o dono do repositório. O dono é
notificado só quando algo precisa de decisão ou correção.

## Fluxo semanal

| Quando (America/Sao_Paulo) | O que acontece | Workflow |
| --- | --- | --- |
| Segunda 06:00 | O Dependabot abre no máximo dois PRs por ecossistema (pip, GitHub Actions, Docker): um com as atualizações major e um com todas as outras. | `.github/dependabot.yml` |
| Minutos depois | A verificação completa roda em cada PR. | `ci.yml`, `docker.yml`, `codeql.yml` |
| Ao fim de cada verificação | A fila mescla um PR por vez, depois que a verificação passou em um commit atualizado com a `main`. | `dependabot-queue.yml` |
| Fila vazia, 2 h depois do PR mais novo | O release train prepara o commit de release no branch `release/vX.Y.Z` e inicia a verificação dele. | `auto-release.yml` |
| Verificação da release verde | O release train leva a `main` para esse commit, cria a tag e dispara a publicação. | `auto-release.yml` |
| Logo depois | Pacote no PyPI, imagens `api` e `worker` no GHCR, GitHub Release. Falha gera alerta. | `release.yml` |
| Domingo 09:00 | Health check: CI e stack Docker na `main`, última release no GitHub, PyPI e GHCR. | `health.yml` |
| A cada hora | Branches mesclados são apagados, checks ausentes na `main` são iniciados, `main` vermelha gera alerta. | `maintenance.yml` |

## Verificação completa

Um commit só chega à `main` depois que os três checks exigidos pela proteção
do branch passam nele:

| Check | Workflow | O que garante |
| --- | --- | --- |
| *All Checks Passed* | `ci.yml` | Black, isort, Flake8, MyPy, lockfile consistente, Bandit, pip-audit, TruffleHog, a suíte de testes em Python 3.11 a 3.15 com Redis e PostgreSQL, e o build do pacote. |
| *All Docker Checks Passed* | `docker.yml` | Imagens `api` e `worker` construídas a partir do `poetry.lock`, varredura Trivy (HIGH/CRITICAL bloqueiam) e o teste de integração: a stack sobe com Docker Compose e a API responde. |
| *Analyze Python* | `codeql.yml` | Análise estática de segurança. |

É essa verificação que decide se uma atualização quebra o software. Ela roda
sobre o commit exato que será mesclado, já atualizado com a `main`.

## Fonte única de dependências

O `poetry.lock` é a única fonte de versões. O `Dockerfile` exporta as
dependências de produção direto dele no estágio de build, e o `pip-audit` do CI
audita essa mesma exportação. Não existe `requirements.txt` versionado:
`make deps-sync` gera um arquivo local, fora do Git, para quem precisa dele.

Isso importa para a automação: o Dependabot só rebaseia um PR com conflito
enquanto ele é o único autor do branch. Um commit de sincronização feito por
outro workflow deixava os PRs presos em conflito para sempre. O job
*Lockfile Check* falha se um `requirements*.txt` for versionado de novo.

## Fila do Dependabot

`dependabot-queue.yml` roda quando CI, Docker ou CodeQL terminam em um branch
do Dependabot, a cada 30 minutos como rede de segurança, e à mão
(`gh workflow run dependabot-queue.yml`). Ele só lê metadados e chama a API do
GitHub: nunca faz checkout nem executa código de PR.

1. **Classificação**, pelo `update-type` na mensagem de commit do Dependabot:
   - rótulo `automerge` para patch, minor, versões sem classificação e major de
     pacotes Python e de GitHub Actions;
   - rótulo `needs-review` para major de imagem Docker (um PostgreSQL ou Redis
     major pode exigir migração dos volumes de produção, que o CI não testa).
     O dono é atribuído e mencionado. Adicione `automerge` para aprovar; feche
     o PR para recusar.
   - Com a variável de repositório `AUTOMERGE_MAJOR=false`, todo major passa a
     esperar revisão.
2. **Conflito com a `main`**: a fila espera o Dependabot, que rebaseia os
   próprios PRs. Se o conflito durar mais de 12 horas, o PR vai para o dono
   (`needs-attention`).
3. **Atrás da `main`**: a fila rebaseia o PR na `main` e inicia a verificação
   do commit novo.
4. **Merge**: com os três checks verdes no commit atual e nenhum outro check
   falhando (a revisão de dependências, por exemplo), a fila faz squash-merge
   com `--match-head-commit`, apaga o branch e inicia os checks da nova `main`.
5. **Falha**: os jobs com falha rodam mais uma vez. Na segunda falha, o PR
   recebe `needs-attention`, o dono é atribuído e mencionado, e a fila pula o
   PR até chegar um commit novo (ou o rótulo ser removido).

Só um PR fica em andamento (rebaseado, esperando a verificação) por vez. Assim
cada merge foi testado contra a `main` em que ele entra, e dois PRs que mexem
no mesmo `poetry.lock` nunca entram juntos. Commits de qualquer autor que não
seja o Dependabot ou o dono param a fila para aquele PR.

Os status do Codecov são informativos e não bloqueiam o merge.

## Release train

`auto-release.yml` roda quando CI, Docker ou CodeQL terminam na `main` ou em um
branch `release/`, a cada 3 horas, e à mão. Como a `main` é protegida, ele
trabalha em duas etapas; cada execução faz a etapa que couber.

**Preparar.** Só quando tudo isto vale:

- a variável de repositório `AUTO_RELEASE` não é `false`;
- a `main` tem commits desde a última tag, e pelo menos um é do Dependabot (uma
  execução manual com `force` dispensa isso);
- nenhum PR do Dependabot está na fila (`automerge` sem `needs-attention`);
  PRs esperando revisão não seguram a release;
- todo PR aberto do Dependabot já foi classificado pela fila;
- nenhum PR do Dependabot foi bloqueado (`needs-attention`) nas últimas
  24 horas, para uma falha passageira não dividir a release da semana; depois
  de 24 horas o resto sai sem ele;
- o PR mais novo do Dependabot foi aberto há pelo menos 2 horas, para a rodada
  de segunda estar completa.

Uma execução manual dispensa as três últimas regras.

`scripts/release/prepare_release.py` então sobe a versão em `pyproject.toml` e
`src/version.py` e escreve a nova seção do `CHANGELOG.md`:

- as notas em `## [Unreleased]` passam para a release;
- as atualizações de dependências entram em `### Dependencies`, agrupadas em
  pacotes Python, GitHub Actions e imagens Docker, com o link de cada PR;
- sem notas em Unreleased, os assuntos dos commits `feat:` e `fix:` preenchem
  `### Added` e `### Fixed`.

O bump é patch, ou minor quando Unreleased tem `### Added` ou há um commit
`feat:`. O train nunca faz release major. O commit
`chore(release): prepare vX.Y.Z` vai para o branch `release/vX.Y.Z` e a
verificação completa roda nele.

**Publicar.** Com os três checks verdes nesse commit, o train avança a `main`
para ele (fast-forward: é o mesmo commit que foi verificado), cria a tag
anotada, apaga o branch e dispara o `release.yml` e a publicação das imagens
`latest`. Se a verificação falhar, os jobs rodam mais uma vez; na segunda
falha, um alerta é aberto. Se a `main` mudar antes disso, o branch é descartado
e preparado de novo.

Para ver o que a próxima release traria, sem alterar nada:

```bash
python scripts/release/prepare_release.py --last-tag "$(git describe --tags --abbrev=0)" --dry-run
```

Pausar o train: `gh variable set AUTO_RELEASE --body false`. Retomar:
`gh variable delete AUTO_RELEASE`. Lançar à mão a qualquer momento:
`gh workflow run auto-release.yml -f bump=minor -f force=true`.

## Notificações

A automação fica em silêncio enquanto tudo passa. Os PRs do Dependabot não têm
revisores nem responsáveis. Ela avisa o dono de duas formas, ambas no GitHub:

- **No PR**: `needs-review` (major de imagem Docker) e `needs-attention`
  (bloqueado) atribuem o PR ao dono e o mencionam.
- **Issues `automation-alert`**, atribuídas ao dono, uma por problema:
  `release` (um job do `release.yml` falhou), `release-train`, `main-checks`
  (a `main` está vermelha) e `health`. Falhas repetidas comentam na issue
  aberta uma vez por mensagem diferente; a issue fecha sozinha quando a
  execução seguinte passa.

Para receber só isso, deixe o *Watch* do repositório em *Participating and
@mentions*: as notificações dos PRs do Dependabot param, e atribuições e
menções continuam chegando.

## Branches

Um merge feito com o `GITHUB_TOKEN` não gera evento `push` nem `closed`: nenhum
workflow inicia na `main` e a exclusão automática do repositório pula o branch.
A fila apaga o branch que ela mescla; o `maintenance.yml` apaga qualquer outro
branch mesclado cuja ponta já esteja na `main` (ou cujo último commit seja o
que foi mesclado) e inicia CI, Docker e CodeQL para um commit da `main` que
ainda não tenha execução.

PRs que não são do Dependabot continuam com o `auto-merge.yml`: o auto-merge
(squash) é habilitado em todo PR não rascunho para a `main` e conclui quando os
checks obrigatórios passam.

Localmente, depois de atualizar: `git fetch --prune` e
`git branch --merged main` mostram o que pode ser apagado.

## Configurações de que isto depende

- Proteção da `main`: histórico linear, branch atualizado e os checks
  *All Checks Passed*, *All Docker Checks Passed* e *Analyze Python*
  obrigatórios. Os nomes desses três jobs não podem mudar sem atualizar a
  proteção e a lista `REQUIRED` dos workflows de automação.
- *Allow auto-merge* e *Automatically delete head branches* ligados.
- Rótulos `automerge`, `needs-review`, `needs-attention` e `automation-alert`
  (os workflows criam os que faltarem).
- Variáveis de repositório opcionais: `AUTO_RELEASE` (`false` pausa o release
  train) e `AUTOMERGE_MAJOR` (`false` manda todo major para revisão).
- Segredos: `PYPI_TOKEN` (publicação no PyPI) e `CODECOV_TOKEN` (cobertura).
- Cada workflow e job declara as próprias `permissions`, então o resultado não
  depende do padrão do `GITHUB_TOKEN` no repositório.

## Quando a automação pede ajuda

| Aviso | O que fazer |
| --- | --- |
| PR com `needs-review` | Leia as notas do major. Adicione `automerge` para aprovar ou feche o PR. |
| PR com `needs-attention` | Veja a execução indicada no comentário. Corrija na `main` (o Dependabot rebaseia) ou feche o PR. Para tentar de novo o mesmo commit, remova o rótulo. |
| PR em conflito há mais de 12 h | Comente `@dependabot recreate` no PR. |
| Issue *A main está vermelha* | Corrija com um PR, ou reexecute o workflow se a falha for instável. |
| Issue *Release train falhou* | Veja a execução. Depois de corrigir, apague o branch `release/vX.Y.Z` (se existir) e rode `gh workflow run auto-release.yml`. |
| Issue *Release falhou* | A tag já existe. Corrija a causa e rode `gh workflow run release.yml -f version=vX.Y.Z`. |
| Issue *Health check semanal falhou* | O resumo da execução mostra o item que falhou. |
