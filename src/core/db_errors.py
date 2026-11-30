"""Traduz erros de constraint do SQLite/SQLAlchemy em mensagens PT-BR para a UI."""

from __future__ import annotations

from sqlalchemy.exc import IntegrityError

# Índices UNIQUE criados em migration.py → mensagem amigável
_MAPA_UNIQUE: tuple[tuple[str, str], ...] = (
    (
        "ux_cliente_gov_id",
        "Já existe um cliente com este CPF/CNPJ cadastrado.",
    ),
    (
        "ux_precoservico_matriz",
        "Já existe preço de rebobinagem para esta combinação de potência, fases e polos.",
    ),
    (
        "ux_precopeca_nome",
        "Já existe uma peça com este nome cadastrada.",
    ),
)

_MSG_FK = "Referência inválida: o registro vinculado não existe ou foi removido."
_MSG_GENERICA = "Não foi possível salvar: conflito de dados no banco. Verifique duplicidade ou vínculos."


def mensagem_integrity_error(exc: BaseException) -> str:
    """Extrai mensagem PT-BR a partir de IntegrityError (ou causa aninhada)."""
    texto = " ".join(
        str(parte)
        for parte in (exc, getattr(exc, "orig", None), getattr(exc, "__cause__", None))
        if parte is not None
    ).lower()

    for indice, mensagem in _MAPA_UNIQUE:
        if indice.lower() in texto:
            return mensagem

    if "unique" in texto or "unique constraint" in texto:
        return _MSG_GENERICA
    if "foreign key" in texto:
        return _MSG_FK
    return _MSG_GENERICA


def traduzir_integrity_ou_none(exc: BaseException) -> str | None:
    """Retorna mensagem se for IntegrityError; senão None."""
    if isinstance(exc, IntegrityError):
        return mensagem_integrity_error(exc)
    orig = getattr(exc, "orig", None)
    if orig is not None and "integrity" in type(orig).__name__.lower():
        return mensagem_integrity_error(exc)
    return None
