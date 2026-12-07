# SPEC — automaxia-shared-utils (`automaxia_utils`)

> **Escopo:** o que a lib entrega e o contrato que ela expõe aos produtos.
> Desenho interno: [SDD.md](SDD.md) · Backlog: [TASKS.md](TASKS.md)
> Contratos transversais: [`../../../docs/SDD.md`](../../../docs/SDD.md) — o
> lado servidor destes contratos vive no
> [`admincenter-api`](../../admincenter-api/docs/SPEC.md).

**Versão da lib:** a de `setup.py` e `automaxia_utils/__init__.py` (`__version__`) —
os dois andam juntos; ao subir a versão, mexa nos dois. Histórico em
[`../CHANGELOG.md`](../CHANGELOG.md) e índice no §12.
**Aderente ao `admincenter-api` até a migration `0079`** — `0044`
(`execution_steps`), `0053` (`allowed_tables`), `0054` (métricas da conexão),
`0061` (produtos derivados: `product_id` do job, `incluir_filhos`, escrita em
produto filho com a chave do pai), `0078` (consumo de IA na organização do
usuário) e `0079` (teto mensal de IA). Com AdminCenter anterior a cada uma, o
campo correspondente chega vazio ou a escrita é recusada no envelope.
Última revisão: **2026-12-07** — `chave_de_ia` (1.24.0, `LIB-51`); marca da última chave (1.24.1, `LIB-52`).

> ⚠️ Publicar **não** é o mesmo que chegar no pod. A camada do pip é chaveada
> pelo `requirements.txt`, que não muda quando a lib muda (`ST-11`/`LIB-03`);
> a conferência é `automaxia_utils.__version__` **no pod** (o `deploy.bat`
> confere na imagem antes do push).

---

## 1. O que a lib é

É a **cola do ecossistema Studio**: tudo que um produto satélite precisa para
falar com o control plane sem reimplementar nada. Um produto novo instala a lib,
declara um manifest e ganha identidade, permissão, credencial, prompt, log e
faturamento.

| Capacidade | Símbolos |
|---|---|
| **Auth/RBAC** — validar o JWT do AdminCenter localmente e checar permissão | `get_authenticated_user`, `require_permission`, `require_any_permission`, `has_permission`, `has_any_permission`, `enrich_user_with_permissions`, `invalidate_permission_cache`, `require_product_access`, `login_via_admincenter` |
| **Auto-registro** — entrar no catálogo declarando o que o produto é | `ProductManifest`, `ProductRegistrationConfig`, `register_with_platform`, `send_heartbeat`, `start_heartbeat_loop` |
| **Cofre de conexões** — resolver credencial de cliente em runtime | `ConnectionResolver`, `ResolvedConnection` (+ `resolve_connection`/`get_db_*` no serviço) |
| **Serviço do control plane** — logs, secrets, variáveis, prompts, tokens | `AdminCenterService`, `AdminCenterConfig`, `get_admin_center_service`, `AdminCenterContext`, `track_execution` |
| **Produto em escopo** (1.19.0) — gravar telemetria e resolver IA em nome de um produto derivado | `AdminCenterService.product_scope`, `product_id=` em `log_process`/`log_step`/`agent_step`/`track_token_usage` |
| **Jobs** — cron local + webhook HMAC do painel (polling opcional), com cancelamento cooperativo; agenda dos produtos derivados (1.19.0); cron no padrão, como o croniter do AdminCenter (1.20.1) | `JobRunner`, `JobCancelled`, `JobRunner(produtos_filhos=True)` + `register_derivados` |
| **Fluxos de agentes** (1.19.0) — interpretar um fluxo `formato: 1` com as ferramentas do produto; entrada opcional em ferramenta (1.20.0) | `FlowRunner`, `RegistroDeFerramentas`, `Ferramenta`, `ContextoFluxo`, `PedidoLLM`, `RespostaLLM`, `ResultadoFluxo`, `validar_fluxo`, `FluxoInvalido`, `IaNaoConfigurada`, `LimiteExcedido` |
| **Allowlist de SQL** (1.17.0) — recusar SQL que lê tabela fora da lista da conexão | `automaxia_utils.sql_allowlist`: `verificar_sql`, `tabelas_referenciadas`, `filtrar_tabelas`, `liberada`, `TabelaNaoLiberada` |
| **Token tracking** — contagem e custo multi-provider | `track_api_response`, `track_openai_call`, `count_tokens_smart`, `HybridTokenCounter`, `LangChainTokenCallback`, … |
| **Rate limit** (1.21.0) — janela deslizante por pessoa ou IP, cota por grupo de rota | `RateLimitMiddleware`, `Limite` |
| **Dono do consumo e teto de IA** (1.22.0) — consumo de IA na organização de quem usou; rota de IA recusada (402) com o teto mensal estourado | `definir_usuario_da_requisicao`, `usuario_da_requisicao`, `TetoDeIaMiddleware`, `TetoDeIaAtingido`, `AdminCenterService.situacao_consumo_ia`/`verificar_teto_ia` |
| **Chave de IA da organização** (1.24.0) — a chave do provedor cadastrada pela organização de quem usa, senão a do produto; consumo marcado para sair da cobrança | `chave_de_ia`, `usando_chave_da_organizacao`, `AdminCenterService.chave_ia` |
| **Migrations** — `alembic upgrade` com retry no lifespan | `run_migrations` |

**Regra que organiza tudo:** *falha de rede nunca derruba o produto consumidor.*
Registro, heartbeat, log e tracking são best-effort. As **exceções deliberadas**
são as barreiras de segurança (gate de produto e dependencies de permissão), que
são **fail-closed** desde a 1.10.0 — ver §9.4.

---

## 2. Requisitos

| # | Requisito |
|---|---|
| RF-01 | Trocar API key por JWT e manter o token renovado sem o produto saber |
| RF-02 | Validar JWT do AdminCenter **localmente** (sem round-trip por request) |
| RF-03 | Resolver permissões efetivas do usuário e expor dependencies FastAPI |
| RF-04 | Registrar o produto no catálogo a partir de um manifest declarativo + heartbeat |
| RF-05 | Resolver credencial de banco do cliente por alias/`connection_id`, com cache e túnel |
| RF-06 | Ler variáveis de ambiente, secrets e prompts do AdminCenter |
| RF-07 | Enviar logs (aplicação/execução/processo) em lote assíncrono |
| RF-08 | Contabilizar tokens e custo por produto, agente e prompt |
| RF-09 | Executar jobs agendados pelo painel (cron local, webhook HMAC, polling opcional), disparando nos **mesmos** horários que o AdminCenter mostra no `next_run_at` — cron padrão de 5 campos, 0/7 = domingo (1.20.1) |
| RF-10 | Aplicar migrations do produto no startup com retry tolerante a banco indisponível |
| RF-11 | Recusar, antes do banco, SQL que lê objeto fora da `allowed_tables` da conexão (1.17.0) |
| RF-12 | Gravar telemetria e resolver agente/prompt/modelo em nome de um produto derivado, com a chave do pai (1.19.0) |
| RF-13 | Atender a agenda dos produtos derivados que o satélite hospeda (1.19.0) |
| RF-14 | Interpretar um fluxo de agentes (`formato: 1`) com IA só do AdminCenter, ferramenta de efeito inerte em teste e cada nó como `agent_step` (1.19.0) |
| RF-15 | Limitar requisições por pessoa (JWT conferido) ou IP, com cota por grupo de rota, sem derrubar o produto se o limitador falhar (1.21.0; identidade sem `X-API-Key` desde a 1.23.1) |
| RF-16 | Mandar no tracking de IA o usuário da requisição, para o consumo cair na organização de quem usou (1.22.0) |
| RF-17 | Recusar rota de IA e nó de agente quando o teto mensal de IA da organização estourou, fail-open e com cache de 60 s (1.22.0) |
| RF-18 | Um run de job = uma linha: o `log_process` do próprio job dentro do handler vai no `/finish` do run (1.23.0) |

| # | Requisito não-funcional |
|---|---|
| RNF-01 | Import do pacote **não pode quebrar** por dependência opcional ausente (FastAPI, alembic, psycopg2) |
| RNF-02 | Nenhuma chamada de rede no caminho quente do produto sem cache |
| RNF-03 | Thread-safe: singleton, fila de logs, cache de token e de preços |
| RNF-04 | Python 3.8+ (rodando em 3.13 no ecossistema) |

---

## 3. Estrutura

```
automaxia_utils/
├── __init__.py             # API pública (imports protegidos por try/except)
├── admin_center/
│   ├── service.py          # AdminCenterService
│   ├── jobs.py             # JobRunner (APScheduler + listener HTTP HMAC + polling opcional)
│   ├── connections.py      # ResolvedConnection + ConnectionResolver (+ BigQuery)
│   ├── usuario.py          # usuário da requisição — dono do consumo de IA (1.22.0)
│   └── teto_ia.py          # TetoDeIaAtingido + cache do teto (1.22.0)
├── auth/
│   └── middleware.py       # AdminCenterAuth + helpers RBAC
├── registration/
│   └── client.py           # ProductManifest + register/heartbeat
├── migrations/
│   └── runner.py           # run_migrations (alembic com retry)
├── token_tracking/
│   └── counter.py          # contagem + preço multi-provider + agente da requisição
├── flows/
│   └── runner.py           # FlowRunner, RegistroDeFerramentas, validar_fluxo (1.19.0)
├── sql_allowlist.py        # verificar_sql contra allowed_tables (1.17.0)
├── rate_limit.py           # RateLimitMiddleware + Limite (1.21.0), TetoDeIaMiddleware (1.22.0)
└── config/settings.py      # vazio (placeholder)
```

### 3.1 Imports opcionais — a razão dos `try/except`

`__init__.py` protege três blocos:

- **`migrations`** — `alembic` só é dependência de quem tem banco próprio. RPAs e
  clientes puros não instalam.
- **`auth`** — depende de **FastAPI**, que só faz sentido em quem expõe HTTP.
- **`rate_limit`** (1.21.0) — depende de **Starlette**.

Sem os guards, o import do pacote inteiro quebraria num RPA sem FastAPI.
`__all__` é montado condicionalmente (`_AUTH_AVAILABLE` / `_MIGRATIONS_AVAILABLE` / `_RATE_LIMIT_AVAILABLE`).

> ⚠️ Efeito colateral a conhecer: se o FastAPI estiver instalado mas o módulo
> `auth` tiver um erro de import legítimo, o sintoma é `ImportError: cannot
> import name 'require_permission'` no produto — não o erro real. Ao investigar,
> importe `automaxia_utils.auth.middleware` direto para ver a exceção verdadeira.

---

## 4. API pública

```python
# AdminCenter
AdminCenterService, AdminCenterConfig, AdminCenterEndpoints
get_admin_center_service, reset_admin_center_service
AdminCenterContext, track_execution

# Jobs
JobRunner, JobCancelled

# Cofre de conexões
ResolvedConnection, ConnectionResolver
build_bigquery_client                                                 # 1.16.0+

# Fluxos de agentes (1.19.0+) — também em automaxia_utils.flows (+ FalhaDoNo)
FlowRunner, RegistroDeFerramentas, Ferramenta, ContextoFluxo
PedidoLLM, RespostaLLM, ResultadoFluxo, validar_fluxo
FluxoInvalido, IaNaoConfigurada, LimiteExcedido

# Auto-registro (1.10.0+)
ProductManifest, ProductRegistrationConfig
register_with_platform, send_heartbeat, start_heartbeat_loop

# Migrations (opcional — requer alembic)
run_migrations

# Token tracking
track_api_response, track_openai_call, estimate_tokens_and_cost
count_tokens_tiktoken, count_tokens_litellm, count_tokens_smart
extract_tokens_from_response
HybridTokenCounter, LangChainTokenCallback, invalidate_model_price_cache
definir_agente, agente_atual, agente_em_uso                          # agente da requisição

# Rate limit (1.21.0) e teto de IA (1.22.0), opcional — requer Starlette
RateLimitMiddleware, Limite, TetoDeIaMiddleware

# Dono do consumo e teto de IA (1.22.0)
TetoDeIaAtingido, definir_usuario_da_requisicao, usuario_da_requisicao
# + AdminCenterService.situacao_consumo_ia() / .verificar_teto_ia()

# Chave de IA da organização (1.24.0)
chave_de_ia, usando_chave_da_organizacao
# + AdminCenterService.chave_ia(organization_id, provedor)

# Auth (opcional — requer FastAPI)
AdminCenterAuth, AdminCenterAuthConfig
get_authenticated_user (alias de get_current_user), require_product_access
login_via_admincenter
has_permission, has_any_permission, enrich_user_with_permissions      # 1.11.0+
require_permission, require_any_permission, invalidate_permission_cache
```

Fora da raiz, por import do submódulo: `automaxia_utils.sql_allowlist`
(1.17.0 — `verificar_sql`, `tabelas_referenciadas`, `filtrar_tabelas`,
`liberada`, `normalizar_allowlist`, `TabelaNaoLiberada`, `DIALETOS_SQLGLOT`),
`automaxia_utils.auth` (`AuthenticatedUser`, `configure_auth`, `get_current_user`),
`automaxia_utils.rate_limit.ISENTOS_PADRAO` e
`automaxia_utils.admin_center.jobs.gatilho_cron`.

Submódulos privados não têm garantia de estabilidade entre versões.

---

## 5. AdminCenterService

### 5.1 Configuração (`AdminCenterConfig.from_env`)

| Campo | Default | Env |
|---|---|---|
| `api_url` | — | `ADMIN_CENTER_URL` (em `ENVIRONMENT=development`, prioriza `ADMIN_CENTER_URL_LOCAL`/`ADMIN_CENTER_DEV_URL`) |
| `api_key` | — | `ADMIN_CENTER_API_KEY` (em dev, aceita `ADMIN_CENTER_API_KEY_test`) |
| `organization_id` / `product_id` / `environment_id` | — | opcionais desde 1.7.0 — ver abaixo |
| `enabled` | `true` | `ADMIN_CENTER_ENABLED` |
| `batch_mode` / `batch_size` / `batch_interval` | `true` / 50 / 2 | `ADMIN_CENTER_BATCH_*` |
| `timeout` / `max_retries` | 10 / 2 | `ADMIN_CENTER_TIMEOUT` / `_MAX_RETRIES` |

`is_valid()` exige apenas **`api_url` + `api_key`**. Com API key escopada
(migration 0022 do AdminCenter), o JWT devolve `organization_id`/`product_id`/
`environment_id` e a lib se auto-preenche em `_get_access_token`. Valor
explícito no `.env` **vence** o escopo da chave.

### 5.2 Métodos

| Método | Endpoint | Modo |
|---|---|---|
| `get_variable(environment_id?)` | `GET /environment/{env}/variables` | sync, sem cache |
| `get_secret(name)` | `GET /secret/decrypt?secret_id=` | sync, sem cache |
| `resolve_connection(alias=, connection_id=, force_refresh=)` | `GET /database-connection/resolve` | sync, cache TTL |
| `get_db_connection` / `get_db_engine` / `get_db_session` / `get_bigquery_client` | (via `/resolve`) | sync, lazy import |
| `invalidate_connection_cache(alias?)` | — | local |
| `get_prompt(slug)` · `get_prompt_by_id(id)` · `get_prompts(...)` | `GET /prompt/{slug}` · `/prompt/consulta_id` · `/prompt/listar` | sync, sem cache |
| `get_effective_prompt(agent_slug, product_id?)` | `GET /product/{product_id}/agent/{slug}/effective-prompt` | sync, sem cache (o modelo resolvido para o tracking tem cache próprio) |
| `situacao_consumo_ia(organization_id?, product_id?)` · `verificar_teto_ia(...)` (1.22.0) | `GET /billing/consumo-ia/situacao` | sync, cache 60 s; `verificar_teto_ia` levanta `TetoDeIaAtingido` |
| `chave_ia(organization_id, provedor="openai")` (1.24.0) | `GET /ia/chave` | sync, cache 5 min (inclusive o `None`); fail-open → `None` |
| `list_allowed_agents(jwt, product_id?)` · `is_agent_allowed` · `list_allowed_connection_ids` · `is_connection_allowed` | RBAC por perfil (`role_agents`/`role_connections`, com o **JWT do usuário**) | sync, cache |
| `resolve_agent_id(agent_slug, product_id?)` | (cache do effective-prompt) | sync |
| `product_scope(product_id)` (1.19.0) | — | context manager, `ContextVar` |
| `log_prompt_usage(...)` | `POST /prompt/{id}/log-usage` | fila |
| `log_application(...)` · `log_execution(...)` · `log_process(..., product_id?)` | `POST /logs/*` | fila |
| `agent_step(agent_slug, label=, product_id?)` · `execution_scope()` · `log_step(..., product_id?)` | `POST /logs/step` | fila, **em lote, um POST por produto** (1.19.0) |
| `get_application_logs(...)` | `GET /logs/application` | sync |
| `track_token_usage(..., product_id?)` | `POST /token-usage/` | fila |
| `invalidate_model_cache` · `invalidate_effective_model_cache` | — | local |
| `flush()` / `shutdown()` | — | drena fila / fecha túneis |

### 5.3 O modelo de IA é do AGENTE, não do `.env`

`get_effective_prompt(agent_slug)` devolve, além do conteúdo, o **modelo
efetivo**: `model_id`, `model_name`, `is_model_overridden`. A resolução é
**override do produto → padrão do agente** (`product_agents.model_id` vence
`agents.model_id`).

Corolário operacional que já custou tempo: **mudar o modelo na tela de Agentes
não tem efeito** se existir override no vínculo agente × produto. Mude no
vínculo.

`track_token_usage` fecha o ciclo: passando só `agent_slug` (sem `model_name`),
a lib resolve o mesmo modelo do effective-prompt — o registro de custo não
diverge do que de fato rodou.

**Dimensões de custo por agente** (1.11.0, colunas da migration 0036):
`agent_id` = a **etapa** executora (roteador, gerador de SQL, sumarizador);
`area_agent_id` = a **área de negócio** dona da requisição. Ambos opcionais e
omitidos do payload quando `None`. Sem eles, o custo das etapas desaparece
dentro do agente de negócio.

### 5.4 Logs em lote

Fila `queue.Queue` + worker daemon; despacha por `batch_size=50` ou
`batch_interval=2s`. `flush()` drena de forma síncrona.

`log_application` aceita campos top-level que batem 1:1 com colunas indexáveis
de `application_logs` (`logger_name`, `module_name`, `function_name`,
`line_number`, `exception_*`, `stack_trace`); `context` vira `extra_data`
(JSONB) consultável por `extra_data_filter`.

Quando emitido **de dentro de um handler de job**, `run_id` + `job_slug` entram
automaticamente em `extra_data` (thread-local `current_run_context()` em
`jobs.py`) — dá para filtrar log por execução sem depender de substring.

Pelo mesmo mecanismo, `log_process()` e `@track_execution` herdam o `job_id` do
run (1.9.0) — é o que permite ao faturamento vincular execução ao job e aplicar
a cobrança de mensagens Meta, que é opt-in por job.

**Um run = uma linha (1.23.0).** O run do job já existe em `process_execution_logs`
(criado no início, fechado no `/finish`). Um `log_process` com o **mesmo nome do job**
dentro do handler (o padrão `track()`) **não grava linha**: o `output_data` é acumulado no
contexto e vai no `/finish` do run. Processo com outro nome dentro do job (sub-etapa) segue
virando linha própria, com o `job_id`.

### 5.5 Produto em escopo (1.19.0)

Para um satélite que **hospeda produtos derivados** (o Forge; contrato no SDD
do ecossistema §5.12):

```python
with admin.product_scope(derivado_id):
    admin.log_process('forge.execucao', 'started')        # run do FILHO
    with admin.agent_step('redator', label='redigindo'):  # passo do FILHO
        ep = admin.get_effective_prompt('redator')         # vínculo/modelo do FILHO
```

- Produto efetivo de cada escrita: **`product_id=` explícito > escopo > config**.
- Dentro do escopo vão para o filho: `log_process`, `log_step`/`agent_step`,
  `track_token_usage`, `get_effective_prompt`, `list_allowed_agents`,
  `resolve_agent_id`. Ficam no produto da config: `log_execution` e
  `log_application` (é o satélite atendendo a request).
- Produto de escopo/explícito vai **sem `environment_id`** — o ambiente da
  config é do pai.
- `product_id` que não é UUID → `ValueError` na entrada do bloco.
- O backend só aceita com a api-key do **pai** do produto (admincenter-api
  `0061`); fora disso a escrita é recusada no envelope (WARNING do batch
  worker, 1.15.1).
- Atravessa threads copiadas com `contextvars.copy_context()`; thread aberta sem
  copiar o contexto grava no produto da config.

---

## 6. Cofre de conexões

```python
admin = get_admin_center_service()
resolved = admin.resolve_connection(alias='base_do_cliente')   # DTO decifrado
engine   = admin.get_db_engine('base_do_cliente')              # SQLAlchemy
with admin.get_db_session('base_do_cliente') as s:             # commit/rollback
    s.execute(text('SELECT 1'))
```

- **Contrato:** `GET /database-connection/resolve?alias=…` ou `?id=<uuid>`, com o
  mesmo JWT do serviço. Resposta = `ResolvedConnection` (id, alias, engine, host,
  port, database_name, schema_name, username/password **decifrados**, use_tunnel,
  tunnel_type, tunnel_config, access_level, allowed_schemas/tables,
  denied_statements, `allowed_tables`, `metrics` (1.18.0), `version`,
  `expires_at`).
- **Cache** por alias no processo, conferindo `is_expired()`. `version` diferente
  invalida a entrada e **fecha o túnel SSH antigo** — é isso que permite
  rotacionar senha sem reiniciar o produto.
- **Túnel SSH** (`sshtunnel`, lazy) ou **Cloudflare Access** (aponta para o
  `cloudflared` local; subir/derrubar é do operador).
- **Lazy imports:** `psycopg2`/`sqlalchemy`/`sshtunnel` só entram quando usados —
  `pip install "automaxia-utils[database]"`.

---

## 7. Auto-registro de produtos (1.10.0+)

```python
MANIFEST = ProductManifest(
    code='meu-produto', name='Meu Produto', version='1.0.0',
    organization_slug='automaxia',          # só na PRIMEIRA criação
    base_url=..., frontend_url=...,
    product_type='web_app',                 # ENUM do AdminCenter
    requires_connection=True,
    requires_connection_engines=['postgresql'],
    permissions=[{'key': 'meu:read', 'label': 'Ver'}],
    menus=[{'key': 'x', 'label': 'X', 'route': '/x', 'requires': ['meu:read']}],
)
register_with_platform(MANIFEST)
start_heartbeat_loop(MANIFEST)
```

**O que o registro sobrescreve** (todo boot chama `POST /product/register`):

| Fonte | Campos |
|---|---|
| **Cadastro** (a tela vence) | `name`, `description`, `slug`, `status`, `visible_on_home` |
| **Manifest** (todo deploy sobrescreve) | `version`, `base_url`, `frontend_url`, `product_type`, `health_path`, `contract_version`, `requires_connection`, `requires_connection_engines` + **replace-all das permissões** |

**Fluxos (1.19.0):** `tools` (lista de `RegistroDeFerramentas.specs()`) e
`flow_entrypoints` (`[{key, entradas: {nome: tipo}, saida_obrigatoria: [...]}]`)
— listas de dicts, `None` = não declarado.

**`None` significa "não declarado"** — `to_payload()` remove chaves nulas para
não zerar no catálogo o que o produto não declarou. É deliberado em
`requires_instance`/`requires_connection`: com default `False`, o re-registro
disparado por heartbeat zerava a flag ajustada na UI.

**Restrições do contrato** (divergência devolve 422 e o produto **não aparece**):
- `product_type` ∈ `web_app | api | mobile_app | desktop_app | bot`.
  `internal_tool` **não existe** aqui.
- `menus[].requires` é **lista**, não string.

> ⚠️ **1.12.0 — `requires_connection_engines`.** Os manifests do Vision e do
> Harvest já declaravam o campo antes do dataclass aceitá-lo. O `TypeError`
> resultante era engolido pelo `except Exception` do manifest do Harvest, que
> ficava com `PRODUCT_MANIFEST = None`: **o produto simplesmente nunca se
> registrava, em silêncio.** Se um satélite "não aparece no catálogo e não
> loga erro", suspeite primeiro de construção de manifest.

---

## 8. JobRunner

```python
runner = JobRunner(get_admin_center_service())
runner.register("meu_produto.rodada", handler)
runner.start(block=True)                 # webhook é o canal principal
runner.report_progress(30, "Baixando…")
runner.raise_if_cancelled()              # em loops longos
```

- **Canais:** listener HTTP local `:8001 POST /control` com HMAC-SHA256
  (`X-AdminCenter-Signature`; `GET /control/health` responde) é o principal ·
  polling `GET /agent/job` a cada 60 s, **opt-in** (`start(with_polling=True)`),
  para ambientes sem ingresso. Não há WebSocket.
- **APScheduler local** mantém o cron rodando mesmo com o AdminCenter fora.
  Job sem `cron_expression` é manual-only (não entra no scheduler).
- **Lifecycle:** `POST /agent/job/{id}/run` → `PATCH …/progress` → `POST …/finish`.
  Quando o webhook traz `run_id` (fluxo `trigger-with-attachment`), o runner
  **reutiliza** o run em vez de criar um paralelo órfão em 0%.
- **Cancelamento cooperativo:** evento `job.cancel_run` seta o `cancel_event` do
  run; `is_cancelled()`/`raise_if_cancelled()` levantam `JobCancelled`, que o
  `run_job` converte em `status='cancelled'`.
- **Produtos derivados (1.19.0):**

  ```python
  runner = JobRunner(admin, produtos_filhos=True)
  runner.register_derivados(lambda job: executar(job.product_id, job.slug))
  runner.start(with_polling=True)
  ```

  Lista com `GET /agent/job?incluir_filhos=true`; job de filho tem chave interna
  `<product_id>:<slug>` e vai para o handler único de `register_derivados`, que
  recebe o `_JobConfig` e roda dentro de `product_scope(job.product_id)`. O
  "rodar agora" do painel chega a filho por `force_run_at` — por isso
  `with_polling=True`.
- **Cron** (1.20.1, `LIB-43`): a expressão é o cron **padrão** de 5 campos
  (0/7 = domingo, 1 = segunda) — a mesma que o AdminCenter lê com o croniter
  para o `next_run_at`. `gatilho_cron(expressao, fuso)` (em
  `automaxia_utils.admin_center.jobs`, fora do `__init__`) monta o `CronTrigger`
  com o dia da semana em **lista explícita de nomes** (`1-5` →
  `mon,tue,wed,thu,fri`, `0-2` → `sun,mon,tue`, `*/2` → `sun,tue,thu,sat`; 1.20.2), porque o APScheduler 3.x numera a
  semana com 0 = segunda e o `from_crontab` não converte. Até a 1.20.0, `1-5`
  disparava de terça a sábado. Expressão que não tem 5 campos segue pelo
  `from_crontab`. Horário perdido não é recuperado.

---

## 8A. Fluxos de agentes — `automaxia_utils.flows` (1.19.0)

Interpretador do fluxo `formato: 1` (formato, nós e semântica: SDD do
ecossistema §5.11.2). Primeiro consumidor: o Forge.

```python
registro = RegistroDeFerramentas()

@registro.ferramenta('enviar_email', entradas=['assunto', 'corpo', 'anexo'],
                     saida=['enviado'], efeito='email',
                     opcionais=['anexo'])                 # 1.20.0: pode ficar sem origem
def enviar_email(ctx: ContextoFluxo, entradas: dict, config: dict) -> dict:
    ...

MANIFEST = ProductManifest(..., tools=registro.specs())

runner = FlowRunner(admin, registro, chamar_llm)       # chamar_llm(PedidoLLM) -> RespostaLLM
problemas = validar_fluxo(definicao, registro, entradas=['pergunta'], saidas=['resposta'])
with admin.product_scope(derivado_id):
    r = runner.run(definicao, {'pergunta': '...'}, modo='teste')
r.ok, r.saida, r.falha, r.no_falha, r.traco, r.tokens_entrada, r.correlation_id
```

**Regras do motor (não dependem do desenho):**

| # | Regra |
|---|---|
| RN-LIB-FL-01 | Prompt e modelo de todo nó agente vêm de `get_effective_prompt(slug)` do produto em escopo. Sem vínculo ou sem modelo → `IaNaoConfigurada`; nunca texto ou modelo de reserva. |
| RN-LIB-FL-02 | Em `modo='teste'`, ferramenta com `efeito` **não é chamada**: o nó devolve `{simulado: True, enviado: False, faria: {...}}`. |
| RN-LIB-FL-03 | Cada nó `agente`/`ferramenta` é um `agent_step` dentro de um `execution_scope`; o run faturado é de quem chama. |
| RN-LIB-FL-04 | Ferramenta que sumiu do registro ou mudou de `versao` falha o nó ("fluxo quebrado") — nunca é pulada. |
| RN-LIB-FL-05 | Falha de nó não levanta: vai em `ResultadoFluxo.falha`/`no_falha` e numa linha `tipo='erro'` do `traco`. |
| RN-LIB-FL-06 | Saída `json`/`escolha` fora do formato ganha **uma** nova tentativa com a correção; a segunda falha o nó. |
| RN-LIB-FL-07 | Toda entrada declarada é obrigatória para o `validar_fluxo` ("Entrada … sem origem"), **menos** as de `opcionais` (1.20.0). Opcional fora de `entradas` → `ValueError` no registro. O runner entrega à função só o que o nó mapeou; `spec()` leva `opcionais` (ordenada) só quando há. |

**Limites** (`FlowRunner(...)`): `max_nos` (padrão e teto 60 nós executados),
`max_tokens` e `max_segundos` (opcionais, por execução), `max_voltas` 1–5 por
aresta de retorno, `max_chars_entrada` (padrão **12.000** caracteres por entrada
de agente — o excedente é cortado com a marca `[... cortado: N caracteres]`) e
`paralelo` (padrão 4 threads para ramos paralelos).

**`PedidoLLM`**: `modelo`, `sistema`, `usuario`, `json`, `temperatura`,
`max_tokens` (os dois últimos do effective-prompt; `None` = não enviar).
**`RespostaLLM`**: `texto`, `tokens_entrada`, `tokens_saida`.

`run(..., ao_passo=cb)` chama `cb(registro)` ao entrar e ao sair de cada nó
(progresso ao vivo); `rotulo_versao` vai no `detail` do passo como
`flow_version`.

---

## 9. Auth e RBAC

### 9.1 Modos

- **LOCAL** (`AUTH_LOCAL_VALIDATION=true`, padrão) — HS256 com a `SECRET_KEY`
  compartilhada. Sem ida ao AdminCenter por request. É o modo usado no Studio.
- **REMOTE** (`AUTH_LOCAL_VALIDATION=false`) — valida chamando o AdminCenter.

Token válido marca o usuário e a organização da requisição num `ContextVar`
(1.22.0) — é dele que o `track_token_usage` tira o dono do consumo.

### 9.2 O `sub` do AdminCenter é o E-MAIL

O id do usuário vem no claim `user_id` (UUID). Produto que faz `int(sub)`
levanta `ValueError` — que **não é `JWTError`** e escapa do `except` óbvio,
mandando o usuário logado de volta para a tela de login.

### 9.3 Helpers de permissão (1.11.0)

```python
@app.get("/relatorio")
def relatorio(_ = Depends(require_permission("meu:read"))):
    ...
```

- Resolução via **`POST /auth/me/full`** do AdminCenter, com **cache TTL 60s** por
  `user_id` (`invalidate_permission_cache(user_id?)` limpa).
- `organization_permissions` valem para qualquer produto;
  `products[].permissions` são escopadas por `product_slug`.
- Super admin (`system:full_access`) bypassa qualquer check.
- `AuthenticatedUser.permission_detail` guarda o bloco estruturado.

### 9.4 Fail-closed é o default (1.10.0)

O gate de produto e as dependencies de permissão **negam com 503** quando não
conseguem resolver (5xx, timeout, conexão). `AUTH_PRODUCT_GATE_FAIL_OPEN=true`
restaura o comportamento antigo — use só para destravar incidente, nunca como
configuração permanente. Envelope HTTP 200 com `{success:false, status_code:403}`
conta como **negado**.

---

## 10. Migrations (`run_migrations`)

`alembic upgrade <target>` com retry tolerante a banco ainda subindo — feito para
o lifespan dos backends.

| Env | Default | Papel |
|---|---|---|
| `ALEMBIC_AUTO_UPGRADE` | `true` | `false` pula as migrations (testes) |
| `ALEMBIC_CONFIG_PATH` | `alembic.ini` | caminho do ini |
| `ALEMBIC_RETRY_MAX` | 30 | tentativas |
| `ALEMBIC_RETRY_DELAY` | 2 | segundos entre tentativas |

`alembic.ini` ausente → `FileNotFoundError` (falha explícita, não silenciosa).

> ⚠️ **Não** coloque `?options=-csearch_path%3D…` na `DATABASE_URL`: o Alembic lê
> a URL com `ConfigParser`, que trata `%` como interpolação. Defina o
> `search_path` **no role** (ver [`../../../docs/SDD.md`](../../../docs/SDD.md) §4.1).

---

## 11. Variáveis de ambiente do consumidor

```ini
# Identidade de bootstrap — o mínimo
ADMIN_CENTER_ENABLED=true
ADMIN_CENTER_URL=https://admincenter-api.automaxia.com.br/api
ADMIN_CENTER_URL_LOCAL=http://127.0.0.1:8020/api     # dev
ADMIN_CENTER_API_KEY=sk_live_…
ADMIN_CENTER_PRODUCT_SLUG=meu-produto

# Opcionais desde 1.7.0 (a API key escopada resolve)
ADMIN_CENTER_ORGANIZATION_ID= / _PRODUCT_ID= / _ENVIRONMENT_ID=

# Auto-registro
PRODUCT_REGISTRATION_KEY=<mesma chave do AdminCenter>
PRODUCT_VERSION= / PRODUCT_BASE_URL= / PRODUCT_FRONTEND_URL=
PRODUCT_AUTO_REGISTER=false        # em dev: --reload re-registra a cada save
PRODUCT_HEARTBEAT_INTERVAL_SECONDS=60

# JobRunner
ADMIN_CENTER_JOBS_WEBHOOK_PORT=8001
ADMIN_CENTER_JOBS_WEBHOOK_SECRET=<products.webhook_secret>

# Auth (o rate limit lê as mesmas SECRET_KEY/ALGORITHM)
SECRET_KEY=<mesma do AdminCenter>   # cai para JWT_SECRET_KEY
ALGORITHM=HS256
AUTH_LOCAL_VALIDATION=true
AUTH_CACHE_TTL=300
AUTH_PRODUCT_GATE_FAIL_OPEN=false  # só para destravar incidente

# BigQuery (1.16.0) — teto de bytes por consulta quando a chamada não passa um
BIGQUERY_MAXIMUM_BYTES_BILLED=

# Rate limit (1.21.0) — lidas na primeira requisição
RATE_LIMIT_ENABLED=true            # false desliga
RATE_LIMIT_REQUESTS=300            # cota padrão por minuto (o construtor define o padrão)
RATE_LIMIT_REDIS_URL=              # cai para REDIS_URL; sem nenhum, conta por worker
```

---

## 12. Histórico de versões

| Versão | Marco |
|---|---|
| v1.0.0 | Base: tracking + AdminCenterService |
| v1.1.0 | Prompts centralizados + LiteLLM + Gemini |
| v1.4.0 | JobRunner + modo `test`/`live` |
| v1.5.0 | Broker de conexões (`ConnectionResolver`, túnel SSH/Cloudflare) |
| v1.7.0 | Cancelamento cooperativo; `existing_run_id`; jobs manual-only; webhook como canal default; auto-população de escopo via API key; logs estruturados |
| v1.8.0 | `ADMIN_CENTER_API_KEY_test` em `ENVIRONMENT=development` |
| v1.9.0 | `log_process` herda `job_id` do run (faturamento por job) |
| v1.10.0 | **Módulo `registration`** (manifest + heartbeat); gate de produto **fail-closed** |
| v1.11.0 | **Helpers RBAC** via `/auth/me/full` (cache 60s, fail-closed); `agent_id`/`area_agent_id` no token tracking |
| v1.12.0 | Consolidação no Studio: `registration` **rastreado no git** (antes o módulo inteiro estava untracked — quem instalava por `@main` recebia 1.8.0 sem `ProductManifest`), `requires_connection_engines` no manifest, `run_migrations`, modelo do agente no effective-prompt e `track_token_usage(agent_slug=…)`. Tag `v1.12.0`. |
| v1.13.0 | `fastapi` e `python-jose` declarados como extras (CI da lib passa) |
| v1.14.0 *(2026-08-26)* | Sincronização com a `infrabalance-shared-utils` 2.9.0: gate de produto voltou a funcionar (`ADMIN_CENTER_PRODUCT_SLUG`), auth em dev deixa de bater em produção, `ResolvedConnection` cobre `rest`/`arcgis`/`databricks` e os campos da migration 0042, `log_min_level`, desmembramento do `context` do log, guardas de `has_logging_identity()`, descoberta de `product_id`/`environment_id` por slug, `log_process(execution_id=…)`. Detalhes em [`../CHANGELOG.md`](../CHANGELOG.md). |
| v1.15.0 *(2026-08-31)* | **Execução observável**: `agent_step`/`execution_scope`/`log_step` gravam a linha do tempo de dentro de uma execução (`execution_steps`, migration 0044), com o modelo EFETIVO por etapa; `log_process` ganha `agent_slug`/`area_agent_slug`/`connection_id` (migration 0043) resolvendo pelo mesmo cache do token tracking; passos vão num POST só. Detalhes em [`../CHANGELOG.md`](../CHANGELOG.md). |
| **v1.24.1** *(2026-12-07)* | **Marca da chave sem vazar**: `chave_de_ia` define a marca a cada chamada (a da organização liga, o `padrao` desliga). Na 1.24.0 ela só ligava, e uma chamada com a chave do produto depois de uma com a da organização saía da cobrança (`LIB-52`) |
| **v1.24.0** *(2026-12-07)* | **Chave de IA da organização**: `chave_de_ia(provedor, padrao)` devolve a chave cadastrada pela organização do usuário da requisição (`GET /ia/chave`, cache de 5 min, fail-open) e marca o consumo (`metadata.chave_ia = 'organizacao'`) para sair da cobrança (`LIB-51`, `ST-125`) |
| **v1.23.1** *(2026-11-17)* | **Rate limit sem brecha**: a `X-API-Key` deixou de ser identidade do `RateLimitMiddleware` (não era validada — chave aleatória por requisição dava cota nova a cada vez); conta pelo JWT conferido ou pelo IP. Membro único no sorted set do Redis (`LIB-49`). |
| **v1.23.0** *(2026-11-03)* | **Um run de job = uma linha**: `log_process` do próprio job dentro do handler é absorvido no run (sem `started` órfão nem `completed` duplicado no faturamento) e a saída vai no `/finish`; horários do `log_process` em UTC com fuso (`LIB-48`). |
| **v1.22.0** *(2026-10-27)* | **Consumo de IA na organização de quem usou** (o `track_token_usage` manda o usuário do JWT da requisição, `LIB-46`) e **teto mensal de IA** (`TetoDeIaMiddleware`, `verificar_teto_ia`, conferência no `FlowRunner`, `LIB-47`). Precisa do admincenter-api com as migrations `0078`/`0079`. |
| **v1.21.0** *(2026-10-27)* | **Rate limit para os satélites**: `RateLimitMiddleware` + `Limite` (`automaxia_utils.rate_limit`), Redis com fallback em memória, fail-open (`LIB-45`). |
| **v1.20.2** *(2026-10-05)* | **Intervalo que começa no domingo**: `0-2` virava `sun-tue` e o APScheduler recusava; o dia da semana vira sempre lista de nomes, com teste contra o croniter (`LIB-44`). |
| **v1.20.1** *(2026-10-05, publicada no mesmo dia — `e7efd42`, tag `v1.20.1`)* | **Dia da semana do cron**: o `JobRunner` convertia `1-5` em terça–sábado (APScheduler 3.x, 0 = segunda); agora `gatilho_cron` converte para nomes (`LIB-43`). |
| **v1.20.0** *(2026-10-05, publicada no mesmo dia — `8cdf25c`, tag `v1.20.0`)* | **Entrada opcional em ferramenta**: `opcionais=` no `@ferramenta`, a lista no `spec()` e `validar_fluxo` sem "sem origem" nelas (`LIB-40`). Sem mudança para quem não usa. |
| **v1.19.0** *(2026-09-25, publicada no mesmo dia — `2d3a4bf`, tag `v1.19.0`)* | **Produtos derivados e fluxos**: `product_scope`, `product_id` explícito na telemetria, `JobRunner(produtos_filhos=True)` + `register_derivados`, `automaxia_utils.flows` (`FlowRunner`, ferramentas, `validar_fluxo`), `tools`/`flow_entrypoints` no manifest. Exige admincenter-api com a migration `0061` para gravar em produto filho. |
| **v1.18.0** *(2026-09-21, publicada no mesmo dia — `c3001a6`)* | **Camada semântica**: `ResolvedConnection.metrics` — as métricas de negócio ATIVAS da conexão (migration `0054` do AdminCenter). Lista vazia com AdminCenter anterior. |
| **v1.17.0** *(2026-09-17, publicada 21/09)* | **Allowlist de tabelas por conexão**: `sql_allowlist` (`tabelas_referenciadas`, `verificar_sql`, `DIALETOS_SQLGLOT`, via sqlglot) e `allowed_tables` no `ResolvedConnection`. Os satélites recusam, ANTES do banco, SQL que lê objeto fora da lista (migration `0053` do AdminCenter). |
| **v1.16.0** *(2026-09-15, publicada junto com a 1.17)* | **BigQuery no cofre**: engine `bigquery` no `ConnectionResolver` (projeto como catálogo, dataset como schema). |
| **v1.15.1** *(2026-09-04)* | **Recusa de escrita viajava dentro de um `201`**: as rotas `POST /logs/*` declaram `status_code=201` no decorator e devolvem a rejeição no envelope (`success:false`), então o batch worker contabilizava "1/1 enviados" para uma linha que nunca existiu. Passou a inspecionar o envelope (`_envelope_aceito`) e a logar a recusa em **WARNING** — antes até falha de rede saía em `debug`. Foi o que escondeu um produto gravando **zero** `application_logs` por dias. |

Distribuição: `pip install git+https://github.com/Automaxia/automaxia-shared-utils.git`.
Sem PyPI. A partir da 1.14.0 o histórico canônico é o
[`CHANGELOG.md`](../CHANGELOG.md); esta tabela fica como índice das versões.

---

## 13. Limitações conhecidas

- **Congelamento no Docker:** consumidores instalam por `git+…@main` sem pin e a
  camada do `pip` é chaveada pelo `requirements.txt`, que nunca muda. Com
  `cache-from: type=gha` a lib congela na versão do dia em que a camada nasceu.
  Use `no-cache-filters` no estágio de deps e confira a versão **no pod**.
- **Sem versionamento de endpoint** — mudança de contrato no `admincenter-api`
  quebra a lib em silêncio. Mitigação proposta: header `X-Lib-Version`.
- **`JobRunner` é single-process** — várias réplicas disparam o mesmo cron.
  Deploy do scheduler com `replicas: 1`.
- **`get_secret`, `get_variable` e prompts sem cache** — cada chamada é uma ida
  ao AdminCenter; quem chama em laço precisa guardar o valor.
- **`AdminCenterAuth` LOCAL** assume a mesma `SECRET_KEY` em todo o ecossistema;
  rotação é big-bang (sem `kid`/JWKS).
- **Cobertura de teste parcial** — o ciclo do `JobRunner` (webhook HMAC,
  polling, cancelamento) e o broker de conexões não têm suíte própria; há
  `test_jobrunner_filhos.py` (modo `produtos_filhos`), `test_gatilho_cron.py`
  (cron contra o croniter), `test_run_sem_duplicata.py` (um run = uma linha) e
  `test_connections_bigquery.py`. `rate_limit.py` e o teto de IA não têm teste
  em `tests/` (`LIB-45`/`LIB-47` foram provados por script).
- **`FlowRunner` síncrono** (ramos em threads) — em rota FastAPI, use
  `run_in_threadpool` (`LIB-39`).
- **Instrução do nó no fim do `system`** perde para o prompt do agente (medido
  9/15 no Forge, `LIB-41`); o Forge remonta a mensagem no `chamar_llm` dele.
- **Corte de entrada sem aviso estruturado** — `max_chars_entrada` corta em
  silêncio; quem chama precisa conferir o `traco` (`LIB-42`).
