"""Helpers monetários com Decimal (2 casas, arredondamento HALF_UP)."""

from __future__ import annotations

from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from typing import Any

TWOPLACES = Decimal("0.01")
ZERO = Decimal("0.00")


def money(valor: Any) -> Decimal:
    """Normaliza float/str/int/Decimal/None para Decimal com 2 casas."""
    if valor is None:
        return ZERO
    if isinstance(valor, Decimal):
        bruto = valor
    elif isinstance(valor, bool):
        raise InvalidOperation("Valor monetário inválido.")
    elif isinstance(valor, int):
        bruto = Decimal(valor)
    elif isinstance(valor, float):
        # str evita artefato binário típico de float (ex.: 0.1)
        bruto = Decimal(str(valor))
    else:
        texto = str(valor).strip().replace("R$", "").replace(" ", "").replace(",", ".")
        if not texto:
            return ZERO
        bruto = Decimal(texto)
    return bruto.quantize(TWOPLACES, rounding=ROUND_HALF_UP)


def parse_money(texto: str | None, *, default: Decimal = ZERO) -> Decimal:
    """Converte texto de UI (aceita vírgula ou ponto) em Decimal; inválido → default."""
    if texto is None:
        return default
    limpo = str(texto).strip().replace("R$", "").replace(" ", "").replace(",", ".")
    if not limpo:
        return default
    try:
        return money(limpo)
    except (InvalidOperation, ValueError):
        return default


def format_money(valor: Any, *, prefixo: str = "R$ ") -> str:
    """Formata para exibição: 'R$ 12.34'."""
    return f"{prefixo}{money(valor):.2f}"


def format_money_plain(valor: Any) -> str:
    """Formata só o número com 2 casas (campos TextField)."""
    return f"{money(valor):.2f}"
