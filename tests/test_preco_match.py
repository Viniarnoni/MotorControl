"""Match de preço de rebobinagem por matriz CV × fases × polos."""

from decimal import Decimal

from src.core.money import money, parse_money


def _match_preco(cv, fases, polos, tabela):
    """Espelha a lógica de OrcamentoForm.buscar_preco_rebobinagem."""
    cv_norm = (cv or "").replace(",", ".")
    for s in tabela:
        if (
            (s["cv"] or "").replace(",", ".") == cv_norm
            and s["fases"] == fases
            and s["polos"] == polos
        ):
            return s
    return None


def test_match_preco_por_matriz_exata():
    tabela = [
        {
            "cv": "1.5",
            "fases": "Monofásico/Bifásico",
            "polos": "2 Polos",
            "preco": money("350.00"),
        },
        {
            "cv": "2",
            "fases": "Trifásico",
            "polos": "4 Polos",
            "preco": money("480.50"),
        },
    ]
    achado = _match_preco("1.5", "Monofásico/Bifásico", "2 Polos", tabela)
    assert achado is not None
    assert achado["preco"] == Decimal("350.00")


def test_match_preco_normaliza_virgula_no_cv():
    tabela = [
        {
            "cv": "1.5",
            "fases": "Trifásico",
            "polos": "2 Polos",
            "preco": money("400"),
        }
    ]
    achado = _match_preco("1,5", "Trifásico", "2 Polos", tabela)
    assert achado is not None
    assert achado["preco"] == Decimal("400.00")


def test_match_preco_sem_resultado():
    assert _match_preco("99", "Trifásico", "2 Polos", []) is None


def test_parse_money_aceita_virgula():
    assert parse_money("12,34") == Decimal("12.34")
