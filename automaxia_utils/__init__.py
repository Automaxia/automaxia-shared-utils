"""
Automaxia Utils - Pacote compartilhado
"""

__version__ = "1.24.0"
__author__ = "Automaxia"

# Importar de admin_center
from .admin_center import (
    AdminCenterService,
    AdminCenterConfig,
    AdminCenterEndpoints,
    get_admin_center_service,
    reset_admin_center_service,
    AdminCenterContext,
    track_execution,
    JobRunner,
    JobCancelled,
    ResolvedConnection,
    ConnectionResolver,
    build_bigquery_client,
)
# Teto mensal de IA e dono do consumo (1.22.0)
from .admin_center.teto_ia import TetoDeIaAtingido
from .admin_center.usuario import definir_usuario_da_requisicao, usuario_da_requisicao
# Chave de IA da organizacao (1.24.0)
from .admin_center.chave_ia import chave_de_ia, usando_chave_da_organizacao

# Importar de token_tracking
from .token_tracking import (
    track_api_response,
    track_openai_call,
    estimate_tokens_and_cost,
    count_tokens_tiktoken,
    count_tokens_litellm,
    count_tokens_smart,
    extract_tokens_from_response,
    HybridTokenCounter,
    LangChainTokenCallback,
    invalidate_model_price_cache,
    # Contexto de agente do token tracking. Existia so dentro de
    # token_tracking; sem reexportar aqui, `from automaxia_utils import
    # definir_agente` quebra — e e assim que o Balance importa.
    definir_agente,
    agente_atual,
    agente_em_uso,
)

# Fluxos de agentes (1.19.0) — FlowRunner, ferramentas, validacao
from .flows import (
    FlowRunner,
    RegistroDeFerramentas,
    Ferramenta,
    ContextoFluxo,
    PedidoLLM,
    RespostaLLM,
    ResultadoFluxo,
    validar_fluxo,
    FluxoInvalido,
    IaNaoConfigurada,
    LimiteExcedido,
)

# Importar de registration (auto-registro de produtos no AdminCenter)
from .registration import (
    ProductManifest,
    ProductRegistrationConfig,
    register_with_platform,
    send_heartbeat,
    start_heartbeat_loop,
)

# Migrations: alembic upgrade com retry, para o lifespan dos backends.
# Import protegido — alembic e' dependencia so' de quem tem banco proprio
# (RPAs e clientes puros nao instalam).
try:
    from .migrations import run_migrations
    _MIGRATIONS_AVAILABLE = True
except ImportError:
    _MIGRATIONS_AVAILABLE = False

# Importar de auth — depende de FastAPI, que e' opcional. Produtos que sao
# clientes (ex.: ischolar, RPAs) nao precisam de FastAPI; o auth/middleware so
# faz sentido em servicos que expoem API HTTP. Se nao estiver instalado,
# pula silenciosamente em vez de quebrar o import do pacote inteiro.
try:
    from .auth import (
        AdminCenterAuth,
        AdminCenterAuthConfig,
        get_current_user as get_authenticated_user,
        require_product_access,
        login_via_admincenter,
        has_permission,
        has_any_permission,
        enrich_user_with_permissions,
        require_permission,
        require_any_permission,
        invalidate_permission_cache,
    )
    _AUTH_AVAILABLE = True
except ImportError:
    _AUTH_AVAILABLE = False

# Rate limit (1.21.0) — middleware Starlette, opcional como o auth.
try:
    from .rate_limit import Limite, RateLimitMiddleware, TetoDeIaMiddleware
    _RATE_LIMIT_AVAILABLE = True
except ImportError:
    _RATE_LIMIT_AVAILABLE = False

__all__ = [
    # Fluxos de agentes (1.19.0)
    "FlowRunner", "RegistroDeFerramentas", "Ferramenta", "ContextoFluxo",
    "PedidoLLM", "RespostaLLM", "ResultadoFluxo", "validar_fluxo",
    "FluxoInvalido", "IaNaoConfigurada", "LimiteExcedido",
    # Admin Center
    "AdminCenterService",
    "AdminCenterConfig",
    "AdminCenterEndpoints",
    "get_admin_center_service",
    "reset_admin_center_service",
    "AdminCenterContext",
    "track_execution",
    "JobRunner",
    "JobCancelled",
    "ResolvedConnection",
    "ConnectionResolver",
    "build_bigquery_client",
    "TetoDeIaAtingido",
    "definir_usuario_da_requisicao",
    "usuario_da_requisicao",
    # Chave de IA da organizacao (1.24.0)
    "chave_de_ia", "usando_chave_da_organizacao",

    # Token Tracking
    "track_api_response",
    "track_openai_call",
    "estimate_tokens_and_cost",
    "count_tokens_tiktoken",
    "count_tokens_litellm",
    "count_tokens_smart",
    "extract_tokens_from_response",
    "HybridTokenCounter",
    "LangChainTokenCallback",
    "invalidate_model_price_cache",
    "definir_agente",
    "agente_atual",
    "agente_em_uso",

    # Registration (auto-registro de produtos)
    "ProductManifest",
    "ProductRegistrationConfig",
    "register_with_platform",
    "send_heartbeat",
    "start_heartbeat_loop",
]

if _RATE_LIMIT_AVAILABLE:
    __all__ += ["Limite", "RateLimitMiddleware", "TetoDeIaMiddleware"]

if _MIGRATIONS_AVAILABLE:
    __all__ += ["run_migrations"]

if _AUTH_AVAILABLE:
    __all__ += [
        "AdminCenterAuth",
        "AdminCenterAuthConfig",
        "get_authenticated_user",
        "require_product_access",
        "login_via_admincenter",
        "has_permission",
        "has_any_permission",
        "enrich_user_with_permissions",
        "require_permission",
        "require_any_permission",
        "invalidate_permission_cache",
    ]