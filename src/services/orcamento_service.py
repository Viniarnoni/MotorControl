"""Serviço de domínio do orçamento (Fase B).

Centraliza regras de status, validação de conteúdo e persistência create/update/delete
para a UI não falar SQL direto nesses fluxos.
"""

from __future__ import annotations

from decimal import Decimal
from typing import Any, Optional

from sqlmodel import select

from src.core.database import get_session
from src.core.db_errors import traduzir_integrity_ou_none
from src.core.money import ZERO, money
from src.models.entities import (
    STATUS_ORCAMENTO,
    Cliente,
    ItemOrcamento,
    Motor,
    Orcamento,
)

# Cores Flet usadas na lista (hex/nome lógico — UI mapeia para ft.Colors)
COR_STATUS = {
    "Pendente": "ORANGE_700",
    "Aprovado": "GREEN_700",
    "Finalizado": "BLUE_700",
    "Reprovado": "RED_700",
}


class OrcamentoServiceError(ValueError):
    """Erro de regra de negócio no orçamento."""


class OrcamentoService:
    STATUS_VALIDOS = STATUS_ORCAMENTO

    @staticmethod
    def status_validos() -> tuple[str, ...]:
        return STATUS_ORCAMENTO

    @staticmethod
    def validar_status(status: str) -> str:
        if status not in STATUS_ORCAMENTO:
            raise OrcamentoServiceError(
                f"Status inválido: {status}. Use um de: {', '.join(STATUS_ORCAMENTO)}"
            )
        return status

    @staticmethod
    def cor_status(status: str) -> str:
        return COR_STATUS.get(status or "", "RED_700")

    @staticmethod
    def descricao_motor(motor: Motor) -> str:
        return f"{motor.marca} {motor.modelo or motor.tipo or ''} ({motor.cv}CV)".strip()

    @staticmethod
    def validar_conteudo(
        valor_rebobinamento: Decimal | float | int | str,
        valor_mao_de_obra: Decimal | float | int | str,
        valor_pecas: Decimal | float | int | str,
    ) -> None:
        if money(valor_rebobinamento) <= ZERO and money(valor_mao_de_obra) <= ZERO and money(valor_pecas) <= ZERO:
            raise OrcamentoServiceError(
                "Inclua ao menos peças, mão de obra ou rebobinamento. "
                "O motor já fica no orçamento/PDF pelo cadastro."
            )

    @staticmethod
    def montar_itens(itens_pecas: list[dict[str, Any]]) -> list[ItemOrcamento]:
        return [
            ItemOrcamento(
                orcamento_id=0,
                descricao=item["nome"],
                quantidade=item["qtd"],
                preco_unitario=money(item["preco_uni"]),
                preco_total=money(item["total"]),
            )
            for item in itens_pecas
        ]

    @staticmethod
    def _validar_vinculos(motor: Motor, cliente_id: Optional[int]) -> None:
        if motor is None or motor.id is None:
            raise OrcamentoServiceError("Selecione um motor válido para o orçamento.")
        with get_session() as session:
            motor_db = session.get(Motor, motor.id)
            if motor_db is None:
                raise OrcamentoServiceError("Motor não encontrado no banco.")
            if cliente_id is not None:
                cliente = session.get(Cliente, cliente_id)
                if cliente is None:
                    raise OrcamentoServiceError(
                        "Cliente vinculado ao motor não existe. Atualize o cadastro do motor."
                    )

    @staticmethod
    def salvar(
        motor: Motor,
        *,
        valor_rebobinamento: Decimal | float | int | str,
        valor_mao_de_obra: Decimal | float | int | str,
        descricao_mao_de_obra: str | None,
        itens_pecas: list[dict[str, Any]],
        observacoes: str | None = None,
        orcamento_id: Optional[int] = None,
        status: str = "Pendente",
    ) -> int:
        """Cria ou atualiza orçamento + itens. Retorna o id persistido."""
        valor_rebobinamento = money(valor_rebobinamento)
        valor_mao_de_obra = money(valor_mao_de_obra)
        total_pecas = ZERO
        for item in itens_pecas:
            total_pecas += money(item.get("total") or 0)
        total_pecas = money(total_pecas)
        OrcamentoService.validar_conteudo(
            valor_rebobinamento, valor_mao_de_obra, total_pecas
        )
        status = OrcamentoService.validar_status(status)

        cliente_nome = motor.cliente or ""
        cliente_id = getattr(motor, "cliente_id", None)
        motor_descricao = OrcamentoService.descricao_motor(motor)
        OrcamentoService._validar_vinculos(motor, cliente_id)

        with get_session() as session:
            try:
                if orcamento_id:
                    orcamento_db = session.get(Orcamento, orcamento_id)
                    if not orcamento_db:
                        raise OrcamentoServiceError("Orçamento não encontrado.")
                    orcamento_db.motor_id = motor.id
                    orcamento_db.motor_descricao = motor_descricao
                    orcamento_db.cliente_nome = cliente_nome
                    orcamento_db.cliente_id = cliente_id
                    orcamento_db.valor_rebobinamento = valor_rebobinamento
                    orcamento_db.descricao_mao_de_obra = descricao_mao_de_obra
                    orcamento_db.valor_mao_de_obra = valor_mao_de_obra
                    orcamento_db.valor_pecas = total_pecas
                    orcamento_db.observacoes = observacoes
                    orcamento_db.valor_total = orcamento_db.calcular_total()
                    session.add(orcamento_db)
                    session.commit()

                    itens_antigos = session.exec(
                        select(ItemOrcamento).where(
                            ItemOrcamento.orcamento_id == orcamento_id
                        )
                    ).all()
                    for item in itens_antigos:
                        session.delete(item)
                    session.commit()
                    id_vinculo = orcamento_id
                else:
                    novo = Orcamento(
                        motor_id=motor.id,
                        motor_descricao=motor_descricao,
                        cliente_nome=cliente_nome,
                        cliente_id=cliente_id,
                        valor_rebobinamento=valor_rebobinamento,
                        descricao_mao_de_obra=descricao_mao_de_obra,
                        valor_mao_de_obra=valor_mao_de_obra,
                        valor_pecas=total_pecas,
                        observacoes=observacoes,
                        status=status,
                    )
                    novo.valor_total = novo.calcular_total()
                    session.add(novo)
                    session.commit()
                    session.refresh(novo)
                    id_vinculo = novo.id

                for item in itens_pecas:
                    session.add(
                        ItemOrcamento(
                            orcamento_id=id_vinculo,
                            descricao=item["nome"],
                            quantidade=item["qtd"],
                            preco_unitario=money(item["preco_uni"]),
                            preco_total=money(item["total"]),
                        )
                    )
                session.commit()
                return id_vinculo
            except OrcamentoServiceError:
                session.rollback()
                raise
            except Exception as ex:
                session.rollback()
                msg = traduzir_integrity_ou_none(ex)
                if msg:
                    raise OrcamentoServiceError(msg) from ex
                raise

    @staticmethod
    def mudar_status(orcamento_id: int, novo_status: str) -> None:
        OrcamentoService.validar_status(novo_status)
        with get_session() as session:
            orcamento = session.get(Orcamento, orcamento_id)
            if not orcamento:
                raise OrcamentoServiceError("Orçamento não encontrado.")
            orcamento.status = novo_status
            session.add(orcamento)
            session.commit()

    @staticmethod
    def excluir(orcamento_id: int) -> None:
        with get_session() as session:
            itens = session.exec(
                select(ItemOrcamento).where(ItemOrcamento.orcamento_id == orcamento_id)
            ).all()
            for item in itens:
                session.delete(item)
            orcamento = session.get(Orcamento, orcamento_id)
            if orcamento:
                session.delete(orcamento)
            session.commit()

    @staticmethod
    def listar(termo: str = "") -> list[Orcamento]:
        with get_session() as session:
            session.expire_all()
            orcamentos = list(
                session.exec(select(Orcamento).order_by(Orcamento.id.desc())).all()
            )
        termo_norm = (termo or "").strip().lower()
        if not termo_norm:
            return orcamentos
        return [
            o
            for o in orcamentos
            if termo_norm in (o.cliente_nome or "").lower()
            or termo_norm in (o.motor_descricao or "").lower()
        ]

    @staticmethod
    def obter(orcamento_id: int) -> Optional[Orcamento]:
        with get_session() as session:
            return session.get(Orcamento, orcamento_id)

    @staticmethod
    def obter_itens(orcamento_id: int) -> list[ItemOrcamento]:
        with get_session() as session:
            return list(
                session.exec(
                    select(ItemOrcamento).where(
                        ItemOrcamento.orcamento_id == orcamento_id
                    )
                ).all()
            )
