# TASKS — automaxia-shared-utils

> Requisitos: [SPEC.md](SPEC.md) · Desenho: [SDD.md](SDD.md)
> Backlog transversal: [`../../../docs/TASKS.md`](../../../docs/TASKS.md)
> **Convenção de ID:** itens abertos usam `LIB-##`. Itens concluídos ficam como
> checklist histórica, sem ID.

Última revisão: **2026-12-07** — `LIB-52` (marca da última chave, 1.24.1).

> O backlog abaixo foi escrito na 1.12.0; o que entrou depois está nas seções por
> versão no fim e no [`../CHANGELOG.md`](../CHANGELOG.md), o histórico canônico
> desde a 1.14.0. Toda versão desde a 1.17.0 foi publicada no dia, com tag.
> O item que resta na frente continua o **`LIB-03`** (pin): o `deploy.bat` já usa
> `--no-cache-filter deps,runtime` e confere a versão na imagem (26/09/2026), o
> que falta é o pin.

---

## ✅ Done

### 1.10.0 → 1.12.0 (ago/2026 — integração ao Studio)
- [x] **Módulo `registration`**: `ProductManifest`, `ProductRegistrationConfig`,
      `register_with_platform`, `send_heartbeat`, `start_heartbeat_loop`.
- [x] **Gate de produto fail-closed** por default (503 quando não dá para
      decidir); `AUTH_PRODUCT_GATE_FAIL_OPEN=true` reverte.
- [x] **Helpers RBAC** (`require_permission`, `require_any_permission`,
      `has_permission`, `has_any_permission`, `enrich_user_with_permissions`,
      `invalidate_permission_cache`) via `POST /auth/me/full`, cache TTL 60s.
- [x] **Dimensões de custo por agente** em `track_token_usage`
      (`agent_id` = etapa, `area_agent_id` = área de negócio).
- [x] **Modelo do agente no `get_effective_prompt`** (`model_id`/`model_name`/
      `is_model_overridden`) + `track_token_usage(agent_slug=…)` resolvendo o
      mesmo modelo — o registro de custo deixa de divergir do que rodou.
- [x] **`run_migrations`** (alembic com retry) para o lifespan dos backends.
- [x] **`requires_connection_engines`** no manifest. Antes disso o campo já era
      declarado pelos manifests do Vision e do Harvest: o `TypeError` era engolido
      pelo `except Exception` do manifest do Harvest, que ficava
      `PRODUCT_MANIFEST=None` — **o produto nunca se registrava, em silêncio**.
- [x] **`registration/` passou a ser rastreado no git.** O módulo inteiro estava
      untracked: quem instalava por `@main` recebia 1.8.0 sem `ProductManifest`.
- [x] Tag `v1.12.0` publicada em `main`.

### Histórico anterior

### Núcleo
- [x] `AdminCenterConfig` com `from_env()` e settings via `.env`.
- [x] Singleton thread-safe (`get_admin_center_service`, `reset_admin_center_service`).
- [x] Exchange API key → JWT em `/auth/gerar-token/api-key`.
- [x] Refresh proativo do JWT (~55min) e em 401.
- [x] Mode `test|live` derivado do prefix da API key, propagado como claim
      e header `X-AdminCenter-Mode`.

### Logging
- [x] `log_application(level, message, context)`.
- [x] `log_execution(endpoint, method, status_code, response_time_ms)`.
- [x] `log_process(process_name, status, duration_ms, metadata)`.
- [x] Batch worker assíncrono (queue + thread) com `batch_size` e
      `batch_interval` configuráveis.
- [x] `flush()` síncrono para drain manual.
- [x] `AdminCenterContext` (context manager).
- [x] `@track_execution` (decorator com lifecycle started/completed/failed).
- [x] `log_process` herda `job_id` do run context (1.9.0) — vincula execução
      ao job p/ faturamento (cobrança Meta opt-in por job). Aceita `job_id` explícito.

### Cofre & catálogo
- [x] `get_secret(name)` (sem expor encriptados).
- [x] `get_variable(environment_id)` com cache.
- [x] `get_prompt(slug)`, `get_prompts(tags, is_active)`.
- [x] `get_effective_prompt(agent_slug, product_id)` — resolução
      customizado → selecionado → genérico.
- [x] `log_prompt_usage(prompt_id, variables, final_prompt, tokens, model)`.

### Token tracking
- [x] Hierarquia de contagem (response.usage → LiteLLM → APIs nativas →
      tiktoken → fallback).
- [x] Hierarquia de preços (LiteLLM → AdminCenter cache → fallback hardcoded).
- [x] `track_api_response`, `track_openai_call`, `estimate_tokens_and_cost`.
- [x] `HybridTokenCounter` thread-safe.
- [x] `LangChainTokenCallback`.
- [x] Cotação USD/BRL com cache de 30min.
- [x] Detecção automática de provider (OpenAI/Anthropic/Google) por
      assinatura do `response`.

### JobRunner
- [x] `register(slug, handler)`, `start(block)`, `shutdown()`.
- [x] Listener HTTP (`http.server` da biblioteca padrão) em `0.0.0.0:8001` com
      `POST /control` e `GET /control/health`.
- [x] Validação HMAC-SHA256 (`X-AdminCenter-Signature`) constant-time.
- [x] Polling (padrão 60 s, opt-in) contra `/agent/job` com reconcile de APScheduler local.
- [x] Detecção de `force_run_at` (fallback de webhook).
- [x] Lifecycle de run (start → progress → finish) integrado.
- [x] `report_progress(percent, message, step_name)` com run-id local-thread.
- [x] APScheduler local resiliente — jobs disparam mesmo se AdminCenter cair.
- [x] **Cancelamento cooperativo (1.7.0)**: `JobCancelled`, `is_cancelled()`,
      `raise_if_cancelled()`, webhook `job.cancel_run`, mapa `_active_runs`
      thread-safe; `run_job` reporta `status='cancelled'` automaticamente.
- [x] **`existing_run_id` em `run_job` (1.7.0)**: webhook `job.run_now` aceita
      `run_id` no payload e reutiliza em vez de criar paralelo —
      evita órfão em 0% no fluxo `trigger-with-attachment`.
- [x] **Jobs manual-only (1.7.0)**: jobs sem `cron_expression` ficam fora do
      APScheduler; executam só via webhook "Rodar agora".
- [x] **`start(with_polling=False)` por default (1.7.0)**: webhook é o canal
      principal; polling vira opt-in para ambientes sem ingresso.

### AdminCenterService (1.7.0)
- [x] Auto-população de `organization_id`/`product_id`/`environment_id` a
      partir do JWT response em `_get_access_token` (migration 0022 do
      AdminCenter). `is_valid()` agora exige só `api_url+api_key`.
- [x] `log_application` com campos top-level (`logger_name`, `module_name`,
      `function_name`, `line_number`, `exception_type`, `exception_message`,
      `stack_trace`) batendo 1-a-1 com a tabela `application_logs`.
- [x] Injeção automática de `run_id`+`job_slug` em `extra_data` quando
      `log_application` é emitido dentro de handler de job
      (`current_run_context()` em `jobs.py`, thread-local).
- [x] `get_application_logs(...)` síncrono com filtros (level/logger/message/
      datas/`extra_data_filter`) e paginação.

### Auth middleware
- [x] `AdminCenterAuth` em modo LOCAL (HS256 + SECRET_KEY) e REMOTE.
- [x] `get_authenticated_user`, `require_product_access`,
      `login_via_admincenter`.

### Database connections (1.5.0)
- [x] DTO `ResolvedConnection` espelhando o backend (id, alias, engine,
      host, port, database_name, schema_name, username/password decriptados,
      use_tunnel, tunnel_type, tunnel_config, access_level,
      allowed_schemas/tables, denied_statements, version, expires_at).
- [x] `ConnectionResolver` com cache em memória por alias, invalidação por
      `version` mismatch e thread-safe.
- [x] `AdminCenterService.resolve_connection(alias=, connection_id=,
      force_refresh=)` chamando `GET /api/database-connection/resolve`.
- [x] `get_db_connection(alias)` → `psycopg2.connection`.
- [x] `get_db_engine(alias, **kwargs)` → SQLAlchemy `Engine`.
- [x] `get_db_session(alias)` → context manager com commit/rollback automático.
- [x] `invalidate_connection_cache(alias?)` para invalidar manualmente.
- [x] Túnel SSH transparente via `sshtunnel.SSHTunnelForwarder` (lazy import).
- [x] Túnel Cloudflare Access via override de host/porta para o cloudflared
      local.
- [x] Lazy imports de `psycopg2`/`sqlalchemy`/`sshtunnel` — extra opcional
      `pip install "automaxia-utils[database]"`.
- [x] `shutdown()` do AdminCenterService fecha túneis SSH abertos.

---

## 🛠 Todo (próximos passos imediatos)

### Versionamento & release
- [x] **LIB-01** — **`CHANGELOG.md` existe** e é o histórico canônico desde a
      1.14.0 (a tabela da [SPEC §12](SPEC.md) ficou como índice das versões).
      Fechado ao conferir em 08/09/2026.
- [x] **LIB-33** — **1.18.0 publicada no mesmo dia** (21/09/2026, commit
      `c3001a6`, tag `v1.18.0`, 144 testes verdes): `ResolvedConnection.metrics`.
      Lição da 1.17.0 aplicada — não ficou nem um dia só no monorepo.
- [x] **LIB-07** — **1.17.0 publicada** em 21/09/2026 (commit `dc30e6c` no `main`
      de `Automaxia/automaxia-shared-utils`, tag `v1.17.0`; 142 testes verdes).
      A 1.16.0 (BigQuery) e a 1.17.0 (`sql_allowlist`) estavam só no monorepo
      desde 15 e 17/09: o CI do `talk-api` e do `vision-api` falhava em todo
      push com "verificador indisponível", porque o que eles instalam é o `main`
      publicado. A 1.16.0 não ganhou tag própria (foi junto).
      ⚠️ O remoto mudou de nome: `automaxia/…` responde com redirect para
      `Automaxia/automaxia-shared-utils`.
- [x] **LIB-06** — **1.15.1 publicada** em 08/09/2026 (commit `e3c847f` no `main`
      de `automaxia/automaxia-shared-utils`, mais a tag `v1.15.1`), com os 116
      testes verdes. Até então o `main` estava em 1.15.0 e a correção do envelope
      (recusa de escrita chegando como `201`) não tinha alcançado pod nenhum.
      Fechou a metade viva do `ST-31`/`OF-03` e destravou o `LIB-03`.
      - Foi junto o sync do monorepo: renomeação Turing → Harvest nos
        comentários/exemplos (`ST-32`) e os docs no padrão MAIÚSCULO
        (`docs/spec.md` → `docs/SPEC.md`, idem TASKS).
- [ ] **LIB-02** — Tags Git para as versões **intermediárias**. Conferido no
      remoto em 03/12/2026: existem `v1.8.0`, `v1.12.0`, `v1.15.1` e todas de
      `v1.17.0` em diante (a 1.16.0 foi junto com a 1.17.0, sem tag).
      1.9/1.10/1.11, a linha 1.13–1.15.0 e a 1.16.0 continuam sem tag. Já dá para
      pinar a versão corrente; o que falta é poder pinar as antigas.
- [ ] **LIB-03** — **Pin de versão nos consumidores.** Todos instalam
      `git+…@main` sem pin (conferido em 08/09/2026 nos `requirements.txt` de
      `harvest-api`, `office-api` e irmãos); com `cache-from: type=gha` a lib
      congela na versão do dia em que a camada nasceu. Combinar `no-cache-filters`
      no estágio de deps + `@v<versão corrente>` (a tag existe desde a 1.17.0) no
      `requirements.txt`.
      **Destravado em 08/09/2026** pelo `LIB-06`: a tag existe, então agora é só
      fazer. Metade feita em 26/09/2026 pelo `deploy.bat` (filtro
      `deps,runtime` + versão da lib conferida na imagem contra a do monorepo);
      o pin continua pendente.
- [ ] **LIB-04** — Documentar processo de release (bump em `setup.py`
      **e em `automaxia_utils/__init__.py`** — os dois divergiram até 08/09/2026 —,
      tag, push, atualizar consumidores).
- [~] **LIB-05 / `ST-10`** — Trocar o **PAT em texto puro** no remote do repositório por
      credential helper e revogar a chave. Credential helper por caminho desde 08/09/2026
      (monorepo e publicação sem PAT na URL). **Falta revogar**: o PAT ainda está em texto
      puro no `.git/config` de um clone antigo fora do monorepo
      (`admincenter_bk_08_2026/automaxia-shared-utils`, achado em 05/10/2026) — ação do
      dono da conta; detalhe no `ST-10` do backlog transversal.
- [x] Script `reinstall_in_consumers.ps1` (PowerShell) na raiz do repo:
      varre uma raiz (`D:\Automaxia\clientes` por default), encontra todas as
      venvs com `automaxia_utils` instalado e reinstala `--force-reinstall
      --no-deps` apontando para a source local. Suporta `-DryRun` e `-Exclude`.
      Útil em dev local pra propagar mudanças sem `pip install` manual por venv.

### JobRunner
- [ ] **LIB-11** — Suíte de testes (HMAC mismatch, polling, force_run_at, lifecycle
      completo).
- [x] **LIB-12** — **Retry com backoff** ao reportar `progress`/`finish` em caso de 5xx.
      Conferido em 03/12/2026 (`LIB-50`): criar run, `progress` e `finish` passam pelo
      `_make_request`, que repete 5xx e erro de conexão até `max_retries` (2) com espera
      de 1 s e 2 s.
- [ ] **LIB-13** — **Graceful shutdown** com timeout — esperar handlers em execução
      antes de derrubar o servidor.
- [ ] **LIB-14** — Validar que `webhook_url` no Job recebido é resolvível (URL absoluta
      OU relativa com `base_url` do environment) — útil pra dar feedback
      antes do trigger.
- [ ] **LIB-15** — Health check expor versão da lib (hoje `GET /control/health` →
      `{"status":"ok"}`; o alvo é `{ok: true,
      service: "automaxia-utils", version: automaxia_utils.__version__}`).
- [ ] **LIB-16** — Endpoint local `GET /jobs` (somente loopback) para debug — lista os
      handlers registrados e a config atual.

### Resiliência
- [ ] **LIB-17** — **Backoff exponencial** no batch worker quando `admincenter-api`
      retorna 5xx em sequência.
- [ ] **LIB-18** — Persistir fila de logs em arquivo local quando AdminCenter ficar fora
      por X minutos (replay no reconnect).
- [ ] **LIB-19** — Métrica interna de `queue_size` exposta para o produto consumidor
      monitorar.

### Database connections
- [ ] **LIB-20** — Suíte de testes (cache TTL, version bump, túnel mock, SQLAlchemy DSN
      por engine).
- [ ] **LIB-21** — Suporte oficial a **MySQL** (`pymysql`), **SQL Server** (`pyodbc`) e
      **Oracle** (`cx_Oracle`) — hoje só Postgres é validado em runtime.
- [ ] **LIB-22** — **Pool de túneis SSH** compartilhado entre processos via socket Unix
      (Linux) — hoje cada processo abre seu forwarder.
- [ ] **LIB-23** — Métrica de `cache_hit_ratio` para `/resolve`.
- [ ] **LIB-24** — Fallback offline: persistir último `ResolvedConnection` em disco
      criptografado com chave do `MASTER_KEY` local — usado se AdminCenter
      ficar fora durante runtime crítico.

### Token tracking
- [ ] **LIB-25** — Suporte a **streaming responses** (OpenAI `stream=True`) — hoje só
      funciona em respostas completas.
- [ ] **LIB-26** — **Pricing por região** (Anthropic Bedrock difere do Anthropic direto).
- [ ] **LIB-27** — Detecção de uso de **prompt cache** (Anthropic prompt caching beta).

### Auth middleware
- [ ] **LIB-28** — Cache de validação **REMOTE** (TTL curto) para reduzir round-trips.
- [ ] **LIB-29** — Suporte a `audience`/`issuer` no JWT — hoje aceita qualquer JWT
      assinado com a `SECRET_KEY` correta.

### Documentação
- [ ] **LIB-30** — Diagrama de sequência: produto → JobRunner → AdminCenter (rodar agora).
- [ ] **LIB-31** — Diagrama de threads/processos: main app + batch worker + jobs http +
      jobs poll + APScheduler.
- [ ] **LIB-32** — Guia de troubleshooting avançado (debug de batch, timeouts, HMAC).

---

## 📋 Backlog (melhorias futuras)

> Wish-list: sem ID. Ganha `LIB-##` quando entra no backlog comprometido acima.

### Distribuição
- [ ] Publicar no **PyPI** (hoje só Git+HTTPS).
- [ ] Wheel + sdist no release (`python -m build` + `twine upload`).
- [ ] Documentar matriz de compatibilidade Python (3.8/3.9/3.10/3.11/3.12/3.13).

### Observabilidade
- [ ] Métricas **Prometheus** opcionais (`automaxia_utils[metrics]`):
      tokens, latência batch, fila, jobs.
- [ ] Tracing OpenTelemetry em chamadas HTTP do `AdminCenterService`.

### JobRunner
- [ ] **Distributed lock** (Redis) — em deploys com múltiplos workers do
      produto, garantir que apenas um execute o job.
- [ ] Suporte a **pré e pós-handlers** globais (ex.: rotação de log file por
      execução).
- [x] ~~**Cancelamento de run em execução**~~ — implementado em **1.7.0** via
      webhook `job.cancel_run` + API cooperativa (`JobCancelled`,
      `is_cancelled`, `raise_if_cancelled`).
- [ ] Suporte a **políticas de retry** definidas no painel.

### Auth
- [ ] Suporte a **OAuth2** (Google/Microsoft) com mapeamento para usuário
      AdminCenter — hoje é só email/senha.
- [ ] **mTLS** opcional para webhook (alternativa ao HMAC, em ambientes
      regulados).

### Token tracking / Custos
- [ ] **Sumário diário** dos custos por produto enviado por email (via
      AdminCenter).
- [ ] Integração com **AWS Bedrock**, **Azure OpenAI**, **Vertex AI**.
- [ ] Custom pricing por contrato negociado (override do LiteLLM).

### LangChain
- [ ] Callback de **prompt caching** automático (descobrir prompt template
      e logar como mesmo `prompt_id` na AdminCenter).
- [ ] Integração com **LangSmith** opcional.

### Testes
- [ ] **Cobertura mínima 70%** com pytest (hoje parcial).
- [ ] Testes de **carga** do batch worker (queue cheia, drops, timeouts).
- [ ] **Mock do AdminCenter** (servidor fake em pytest) para testes
      end-to-end sem precisar do backend real.

### DX
- [ ] Tipos estritos com `mypy --strict`.
- [ ] **Pre-commit hooks** (black, flake8, mypy, isort).
- [ ] Documentação API gerada automaticamente (Sphinx ou MkDocs com
      `mkdocstrings`).

---

## ⚠️ Lacunas conhecidas

- **Sem versionamento de endpoints** — quando o `admincenter-api` mudar
  contrato, a lib quebra silenciosamente. Mitigar com header
  `X-Lib-Version` + checagem no backend.
- **JobRunner é single-process** — não há mecanismo de "primary" vs
  "replica" embutido. Em deploys com mais de uma réplica, todos disparam
  o mesmo cron simultaneamente. Solução atual: deploy de scheduler como
  Deployment com `replicas: 1`.
- **`get_secret`, `get_variable` e prompts sem cache** — cada chamada vai ao
  AdminCenter (rotação de secret vale na hora; chamada em laço paga a ida toda vez).
- **`ConnectionResolver` cache TTL = 5min** — herdado do `expires_at` do
  servidor. Em produtos com runs muito curtos, a primeira chamada paga
  round-trip; ok. Em runs longos com rotação de senha, vale chamar
  `admin.invalidate_connection_cache(alias)` antes ou usar
  `force_refresh=True`. A invalidação automática por `version` cobre o
  caso comum, mas só dispara na próxima chamada — não é proativa.
- **`AdminCenterAuth` LOCAL** assume que produto e AdminCenter têm a mesma
  `SECRET_KEY`. Risco de vazamento se distribuir mal.
- **Sem retry de webhook outbound** entre lib e AdminCenter — se o produto
  está atrás de NAT/proxy intermitente, eventos podem ser perdidos
  (mitigado pelo `force_run_at` no AdminCenter).

## 1.19.0 — produtos derivados e fluxos (2026-09-25; revisto em 2026-09-28)

- [x] **LIB-34** — `product_scope` + `product_id` explícito na telemetria (SDD
      §5.12). Testes em `tests/test_escopo_produto.py`.
- [x] **LIB-35** — `JobRunner(produtos_filhos=True)` + `register_derivados`.
      Testes em `tests/test_jobrunner_filhos.py`.
- [x] **LIB-36** — `automaxia_utils.flows` (`FlowRunner`, ferramentas,
      validação). Testes em `tests/test_flow_runner.py`.
- [x] **LIB-37** — Lote de passos por produto e `execution_scope` em ContextVar.
- [x] **LIB-38** — **Publicada em 25/09/2026** (commit `2d3a4bf`, tag `v1.19.0`;
      `pip install …@main` confirmado trazendo a 1.19.0). **Conferida no pod**
      em 28/09/2026: `automaxia_utils.__version__ == "1.19.0"` no `forge-back`
      (produção, imagem `2a63184`). Texto original: publicar a 1.19.0 no repositório da lib no mesmo dia do
      commit no monorepo, e conferir `automaxia_utils.__version__` **no pod** do
      Forge (§2.1 do SDD do ecossistema: lib só no monorepo é código que nenhum
      consumidor tem).
- [ ] **LIB-41** — **Instrução do nó onde o modelo obedece** (`FG-61` do Forge,
      28/09/2026). Hoje `_rodar_agente` põe a instrução no FIM do `system`
      (`Instrucao desta etapa:`), e o prompt do agente vence: medido 9/15 com
      o prompt real do Redator. Com a instrução no system com precedência
      explícita **e** repetida no fim da mensagem do usuário, 15/15. O Forge
      já remonta no `chamar_llm` dele reconhecendo o marcador; o certo é o
      runner montar assim (ou mandar `PedidoLLM.instrucao` em campo próprio) —
      vale para todo produto que adotar fluxos. Ao mudar, tirar a remontagem
      do Forge (`execucao/llm.py`, `mensagens()`).
- [ ] **LIB-39** — `FlowRunner` assíncrono (hoje síncrono, com ramos em threads).
      O Forge roda no `forge-worker`; na tela, via `run_in_threadpool`.
- [ ] **LIB-42** — **Aviso de corte nativo.** O `_texto_entradas` corta cada
      entrada de agente em `max_chars_entrada` (12.000) só com a marca
      `[... cortado: N caracteres]` no texto — nada no `traco` nem no passo. O
      Forge reconstrói o aviso depois da execução comparando o rastro com
      `runner.max_chars_entrada` (`forge-api/src/execucao/executor.py`,
      `avisos_de_corte`; `FG-R40`/`FG-56`). O certo é o runner registrar o
      corte (no registro do nó e no `detail` do `agent_step`) — é o
      `amostra_para_llm`/"grava aviso" do SDD do ecossistema §5.11.5, que a
      1.19.0 não implementou. Ao fazer, tirar a reconstrução do Forge.

## 1.20.x — entrada opcional e cron (2026-10-05)

- [x] **LIB-40** — (05/10/2026, **1.20.0**) Entrada **opcional** em ferramenta:
      `opcionais=` no `@ferramenta` (precisa estar em `entradas`, senão
      `ValueError` no registro), `spec()` com a lista (só quando há) e
      `validar_fluxo` sem "sem origem" nelas. O runner já só entregava o que foi
      mapeado. O Forge largou o contorno (`OPCIONAIS`) no mesmo dia (`FG-27`).
- [x] **LIB-43 / `FG-117`** — (05/10/2026, **1.20.1**) **Dia da semana do cron no JobRunner.** O
      `CronTrigger.from_crontab` do APScheduler 3.x lê o dia da semana com 0 = segunda: `1-5`
      virava terça a sábado (agendas do Forge rodaram no sábado 03/10 e pularam a segunda
      05/10 em produção). `gatilho_cron` converte para nomes; conferido à mão contra o
      croniter em 10 crons (intervalo, lista, domingo 0/7, passo, nomes, sem dia).
      Publicada (`e7efd42`, tag `v1.20.1`) e no pod do Forge (imagem `bfc6616`).
- [x] **LIB-44** — (05/10/2026, **1.20.2**) **Intervalo de dia da semana que começa no
      domingo.** Na 1.20.1, `0-2` virava `sun-tue` e o APScheduler recusava ("The minimum
      value in a range must not be higher than the maximum" — para ele domingo é o último
      dia): o job ficava fora do agendador. Agora o dia da semana numérico vira sempre
      lista explícita de nomes. `tests/test_gatilho_cron.py`: 17 crons contra o croniter
      (10 disparos cada), incluindo `0-2`, `5-7` e `0-7` (o `N/passo` sem fim ficou de fora: o croniter muda de leitura entre versões).

### 1.21.0 (27/10/2026)

- [x] **LIB-45 / `ST-106`** — (27/10/2026, **1.21.0**) **Rate limit para os satélites.** Só o
      AdminCenter e o Talk limitavam requisições, cada um com o seu middleware; Vision, Harvest,
      Office, Viewer, Forge e Cartógrafo aceitavam qualquer ritmo, inclusive nas rotas de LLM.
      `automaxia_utils.rate_limit` (`RateLimitMiddleware`, `Limite`), porte do middleware do
      admincenter-api com cota por grupo de rota, identidade por JWT/api-key/IP, Redis com
      fallback em memória e ambiente lido na primeira requisição (SDD §4.7, D-19). Conferido com
      script contra um app FastAPI (cota padrão, rota com `*` e `**`, isentos, IP do XFF, JWT
      PyJWT, Redis local e Redis fora do ar → memória) e importando o `server.py` dos seis
      satélites com a lib do monorepo. **Publicada no mesmo dia** (`c488974`, tag `v1.21.0`).

### 1.22.0 (27/10/2026)

- [x] **LIB-46 / `ST-107`** — (27/10/2026, **1.22.0**) **Consumo de IA na organização de quem
      usou.** O faturamento somava IA pelo dono do produto, e quase nenhum satélite passava
      `user_id`. `admin_center/usuario.py`: o `validate_token` marca o usuário da requisição e o
      `track_token_usage` o envia (SDD §4.8). Provado no AdminCenter local com a lib do monorepo:
      consumo do produto `viewer` (organização da plataforma) feito por usuário de outra
      organização gravou `organization_id` = a do usuário.
- [x] **LIB-47 / `ST-108`** — (27/10/2026, **1.22.0**) **Teto mensal de IA.**
      `situacao_consumo_ia`/`verificar_teto_ia` (cache 60 s, fail-open), `TetoDeIaAtingido`,
      `TetoDeIaMiddleware` (402 nas rotas de IA) e conferência no nó de agente do `FlowRunner`
      (D-20). Provado no local: sem teto → livre; teto R$ 0,01 → `bloqueado`, a exceção sai, o
      middleware devolve 402 na rota de IA e 200 na comum e para a outra organização, e o aviso
      entra uma vez só no sino. **Publicada no mesmo dia** (`db14be0`, tag `v1.22.0`).

### 1.23.0 (03/11/2026)

- [x] **LIB-48** — (03/11/2026, **1.23.0**) **Um run de job = uma linha.** O `track()` da folha
      gerava, por execução, um `started` órfão e um `completed` duplicado em
      `process_execution_logs` (na lista de runs do job e no faturamento: 239 min a mais na
      folha; mesmo padrão no Talk e no Forge). `log_process` com o nome do job dentro do handler
      passa a ser absorvido no `_RunContext` e a saída vai no `/finish`; horários em UTC com
      fuso e `started_at` reconstruído pela duração. `tests/test_run_sem_duplicata.py` (6).
      Par no admincenter-api: compatibilidade para produtos ainda na lib antiga, `metadata` e
      fuso do lado do servidor.

### 1.23.1 (17/11/2026)

- [x] **LIB-49** — (17/11/2026, **1.23.1**) **Rate limit contornável pela `X-API-Key`** (`ST-110`). O
      `RateLimitMiddleware` contava pela chave sem validá-la: chave aleatória por requisição = cota nova
      a cada vez, nos seis satélites. Saiu da identidade (JWT conferido → IP); membro do sorted set do
      Redis com sufixo aleatório. Provado por script: 120 requisições do mesmo IP, cada uma com uma
      chave nova, cota 50 → 50 passam e 70 levam 429. Publicação e deploy dos satélites no `ST-110`.

### Revisão dos documentos (03/12/2026)

- [x] **LIB-50** — (03/12/2026) **Revisão geral dos documentos contra o código** (lib sem mudança
      de código desde a 1.23.1). Corrigido: **SDD** — o `JobRunner` não tem WebSocket (canal
      principal é o webhook HMAC em `:8001/control`, polling opcional de 60 s; dependência lazy só
      `apscheduler`); o JWT não renova proativamente nem tem `_token_lock` (renova uma vez no 401,
      circuit breaker quando o 401 persiste); singleton em `_instance_lock`; tabela de estado do §3
      com usuário da requisição, cache do teto de IA, contagem do rate limit, cache RBAC e negativa
      de 300 s; imports entre módulos (auth → `usuario`, `TetoDeIaMiddleware` → `service`); rotas
      reais no risco "contrato sem versão"; cabeçalho sem a cadeia de versões. **SPEC** — versão
      apontando para `setup.py`/`__init__.py` (dizia 1.22.0); aderência até a migration `0079`;
      capacidades e RF-15…RF-18 de rate limit, dono do consumo, teto de IA e um run = uma linha;
      `AuthenticatedUser` fora da raiz; rotas reais de `get_secret` (`/secret/decrypt`),
      `get_effective_prompt` (`/product/{id}/agent/{slug}/effective-prompt`) e `log_prompt_usage`
      (`/prompt/{id}/log-usage`) e "sem cache" em variáveis, secrets e prompts; canais do
      `JobRunner`; `AUTH_LOCAL_VALIDATION`/`SECRET_KEY` no lugar do inexistente
      `ADMIN_CENTER_AUTH_SECRET`; `ALEMBIC_AUTO_UPGRADE`; lacunas falsas do `AdminCenterContext`
      (chama `shutdown()`) e do `get_secret` (não tem cache). **TASKS** — listener é `http.server`
      com `GET /control/health` (não `aiohttp`/`/healthz`), polling de 60 s, tags conferidas no
      remoto (`LIB-02`), pin sem a tag velha (`LIB-03`), `LIB-12` fechado (já coberto pelo
      `_make_request`).

### Chave de IA da organização (07/12/2026)

- [x] **LIB-51** — (07/12/2026, **1.24.0**, `ST-125`) `chave_de_ia(provedor, padrao)` +
      `usando_chave_da_organizacao()` (`admin_center/chave_ia.py`) e `AdminCenterService.chave_ia` contra o
      `GET /ia/chave` do AdminCenter (0083); o `track_token_usage` grava `metadata.chave_ia = 'organizacao'`
      quando a requisição usou a chave da organização. Provado com a api-key do Talk contra o AdminCenter
      local: organização com chave → a chave dela e a marca; sem chave, não vinculada ao produto e sem
      usuário → o `padrao`, sem marca.
- [x] **LIB-52** — (07/12/2026, **1.24.1**, `ST-126`) A marca `usando_chave_da_organizacao()` passou a valer
      para a **última** chave entregue no contexto: `chave_de_ia` a liga com a chave da organização e a
      desliga ao devolver o `padrao`. Na 1.24.0 ela só ligava — achado no teste do Forge, que chama a IA de
      várias organizações e sem organização no mesmo processo. Provado com a api-key do Forge contra o
      AdminCenter local (`FG-126`).
