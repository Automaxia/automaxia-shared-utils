"""Chave de IA da organização (1.24.0, LIB-51 / ST-125).

A chave do provedor de IA era UMA por produto (`OPENAI_API_KEY` nas variáveis
do ambiente) — a da Automaxia, usada para todos os clientes. Desde a 0083 do
AdminCenter a organização pode cadastrar a PRÓPRIA chave, e o produto deve
usá-la quando quem pergunta é dessa organização:

    from automaxia_utils import chave_de_ia
    cliente = OpenAI(api_key=chave_de_ia("openai", padrao=os.getenv("OPENAI_API_KEY")))

- Organização = a do usuário da requisição (marcada pelo `validate_token`, ver
  `usuario.py`). Sem usuário (agenda, webhook), ou sem chave cadastrada, ou com
  o AdminCenter fora → devolve `padrao` (fail-open: a IA não para por isso).
- Cache de 5 min por (organização, provedor), inclusive do "não tem chave".
  Trocar ou remover a chave na tela vale em até 5 min.
- Quando a chave da organização é usada, a requisição fica marcada e o
  `track_token_usage` grava `metadata.chave_ia = 'organizacao'`: o AdminCenter
  tira esse consumo da cobrança de IA (o cliente já paga o provedor direto).
  O teto mensal de IA continua contando — ele protege o bolso do cliente.

ContextVar, como o usuário: cada requisição tem o próprio valor. Thread criada
à mão (`threading.Thread`) não herda o usuário e cai no `padrao`.
"""
from __future__ import annotations

import threading
import time
from contextvars import ContextVar
from typing import Dict, Optional, Tuple

CACHE_S = 300.0

_cache: Dict[Tuple[str, str], Tuple[float, Optional[str]]] = {}
_trava = threading.Lock()

_chave_da_organizacao: ContextVar[bool] = ContextVar("automaxia_chave_ia_da_organizacao", default=False)


def do_cache(chave: Tuple[str, str]) -> Tuple[bool, Optional[str]]:
    with _trava:
        item = _cache.get(chave)
    if item and time.monotonic() - item[0] < CACHE_S:
        return True, item[1]
    return False, None


def guardar(chave: Tuple[str, str], valor: Optional[str]) -> None:
    with _trava:
        if len(_cache) > 10_000:
            _cache.clear()
        _cache[chave] = (time.monotonic(), valor)


def limpar_cache() -> None:
    with _trava:
        _cache.clear()


def usando_chave_da_organizacao() -> bool:
    """True se a requisição atual chamou a IA com a chave da organização."""
    return _chave_da_organizacao.get()


def chave_de_ia(provedor: str = "openai", padrao: Optional[str] = None,
                organization_id: Optional[str] = None) -> Optional[str]:
    """Chave do provedor para a organização de quem está usando; senão `padrao`."""
    from .service import get_admin_center_service
    from .usuario import usuario_da_requisicao

    org = organization_id or usuario_da_requisicao()[1]
    chave = None
    if org:
        try:
            chave = get_admin_center_service().chave_ia(str(org), provedor)
        except Exception:  # noqa: BLE001 — fail-open
            chave = None
    # A marca vale para a ÚLTIMA chave entregue neste contexto (1.24.1): uma chamada
    # com a chave do produto depois de uma com a da organização não pode sair marcada
    # — sairia da cobrança sem ter sido paga pelo cliente.
    _chave_da_organizacao.set(bool(chave))
    return chave or padrao


__all__ = ["chave_de_ia", "usando_chave_da_organizacao", "limpar_cache"]
