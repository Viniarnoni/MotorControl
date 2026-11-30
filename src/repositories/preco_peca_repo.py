from typing import Optional

from sqlmodel import select

from src.core.database import get_session
from src.core.db_errors import traduzir_integrity_ou_none
from src.core.money import ZERO, money
from src.models.entities import PrecoPeca


class PrecoPecaRepositoryError(ValueError):
    """Erro de regra no catálogo de peças."""


class PrecoPecaRepository:
    @staticmethod
    def find_by_nome(
        nome: str, *, exclude_id: Optional[int] = None
    ) -> Optional[PrecoPeca]:
        alvo = (nome or "").strip().lower()
        if not alvo:
            return None
        with get_session() as session:
            for peca in session.exec(select(PrecoPeca)).all():
                if exclude_id is not None and peca.id == exclude_id:
                    continue
                if (peca.nome or "").strip().lower() == alvo:
                    return peca
        return None

    @staticmethod
    def _validar(peca: PrecoPeca) -> None:
        nome = (peca.nome or "").strip()
        if not nome:
            raise PrecoPecaRepositoryError("O nome da peça é obrigatório.")
        try:
            peca.preco_unitario = money(peca.preco_unitario)
        except Exception as ex:
            raise PrecoPecaRepositoryError(
                "Informe um preço unitário válido (zero ou maior)."
            ) from ex
        if peca.preco_unitario < ZERO:
            raise PrecoPecaRepositoryError(
                "Informe um preço unitário válido (zero ou maior)."
            )
        existente = PrecoPecaRepository.find_by_nome(nome, exclude_id=peca.id)
        if existente:
            raise PrecoPecaRepositoryError(
                "Já existe uma peça com este nome cadastrada."
            )
        peca.nome = nome

    @staticmethod
    def create(peca: PrecoPeca):
        PrecoPecaRepository._validar(peca)
        with get_session() as session:
            try:
                session.add(peca)
                session.commit()
                session.refresh(peca)
                return peca
            except Exception as ex:
                session.rollback()
                msg = traduzir_integrity_ou_none(ex)
                if msg:
                    raise PrecoPecaRepositoryError(msg) from ex
                raise

    @staticmethod
    def get_all():
        with get_session() as session:
            return list(session.exec(select(PrecoPeca).order_by(PrecoPeca.nome)).all())

    @staticmethod
    def delete(peca_id: int):
        with get_session() as session:
            peca = session.get(PrecoPeca, peca_id)
            if peca:
                session.delete(peca)
                session.commit()
