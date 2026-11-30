"""Total do orçamento com Decimal (evita artefato float 0.1+0.2)."""

from decimal import Decimal

from src.core.money import money
from src.models.entities import Orcamento


def test_calcular_total_soma_tres_componentes():
    orc = Orcamento(
        motor_id=1,
        motor_descricao="Motor teste",
        cliente_nome="Cliente",
        valor_rebobinamento=money("100.10"),
        valor_mao_de_obra=money("50.20"),
        valor_pecas=money("25.30"),
    )
    assert orc.calcular_total() == Decimal("175.60")


def test_calcular_total_sem_artefato_float():
    # 0.1 + 0.2 em float != 0.3; com Decimal deve fechar em 2 casas
    orc = Orcamento(
        motor_id=1,
        motor_descricao="Motor teste",
        cliente_nome="Cliente",
        valor_rebobinamento=0.1,
        valor_mao_de_obra=0.2,
        valor_pecas=0.0,
    )
    assert orc.calcular_total() == Decimal("0.30")


def test_calcular_total_defaults_zero():
    orc = Orcamento(
        motor_id=1,
        motor_descricao="Motor teste",
        cliente_nome="Cliente",
    )
    assert orc.calcular_total() == Decimal("0.00")
