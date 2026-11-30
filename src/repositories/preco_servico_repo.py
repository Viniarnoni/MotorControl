from typing import Optional

from sqlmodel import select

from src.core.database import get_session
from src.core.db_errors import traduzir_integrity_ou_none
from src.core.money import ZERO, money
from src.models.entities import PrecoServico


class PrecoServicoRepositoryError(ValueError):
    """Erro de regra na matriz de preços de serviço."""


class PrecoServicoRepository:
    @staticmethod
    def buscar_por_matriz(
        cv: str, fases: str, polos: str, *, exclude_id: Optional[int] = None
    ) -> Optional[PrecoServico]:
        with get_session() as session:
            statement = select(PrecoServico).where(
                PrecoServico.cv == cv,
                PrecoServico.fases == fases,
                PrecoServico.polos == polos,
            )
            for preco in session.exec(statement).all():
                if exclude_id is not None and preco.id == exclude_id:
                    continue
                return preco
            return None

    @staticmethod
    def _validar(preco: PrecoServico) -> None:
        cv = (preco.cv or "").strip()
        fases = (preco.fases or "").strip()
        polos = (preco.polos or "").strip()
        if not cv:
            raise PrecoServicoRepositoryError("A potência (CV) é obrigatória.")
        if not fases or not polos:
            raise PrecoServicoRepositoryError("Informe fases e polos da matriz.")
        try:
            preco.preco_rebobinagem = money(preco.preco_rebobinagem)
        except Exception as ex:
            raise PrecoServicoRepositoryError(
                "Informe um preço de rebobinagem válido (zero ou maior)."
            ) from ex
        if preco.preco_rebobinagem < ZERO:
            raise PrecoServicoRepositoryError(
                "Informe um preço de rebobinagem válido (zero ou maior)."
            )
        existente = PrecoServicoRepository.buscar_por_matriz(
            cv, fases, polos, exclude_id=preco.id
        )
        if existente:
            raise PrecoServicoRepositoryError(
                "Já existe preço de rebobinagem para esta combinação de "
                "potência, fases e polos."
            )
        preco.cv = cv
        preco.fases = fases
        preco.polos = polos

    @staticmethod
    def create(preco: PrecoServico):
        PrecoServicoRepository._validar(preco)
        with get_session() as session:
            try:
                session.add(preco)
                session.commit()
                session.refresh(preco)
                return preco
            except Exception as ex:
                session.rollback()
                msg = traduzir_integrity_ou_none(ex)
                if msg:
                    raise PrecoServicoRepositoryError(msg) from ex
                raise

    @staticmethod
    def get_all():
        with get_session() as session:
            return list(session.exec(select(PrecoServico)).all())

    @staticmethod
    def delete(preco_id: int):
        with get_session() as session:
            preco = session.get(PrecoServico, preco_id)
            if preco:
                session.delete(preco)
                session.commit()
