from typing import List, Optional

from sqlalchemy import or_
from sqlmodel import select

from src.core.database import get_session
from src.core.db_errors import traduzir_integrity_ou_none
from src.models.entities import Cliente, Motor, Orcamento


class MotorRepositoryError(ValueError):
    """Erro de regra no cadastro de motor."""


class MotorRepository:
    @staticmethod
    def _validar(motor: Motor) -> None:
        marca = (motor.marca or "").strip()
        modelo = (motor.modelo or motor.tipo or "").strip()
        cliente_nome = (motor.cliente or "").strip()
        if not marca:
            raise MotorRepositoryError("A marca do motor é obrigatória.")
        if not modelo:
            raise MotorRepositoryError("O modelo do motor é obrigatório.")
        if not cliente_nome and motor.cliente_id is None:
            raise MotorRepositoryError("Informe o cliente do motor.")
        motor.marca = marca
        if motor.modelo is not None:
            motor.modelo = (motor.modelo or "").strip() or None
        if not (motor.tipo or "").strip():
            motor.tipo = modelo

        if motor.cliente_id is not None:
            with get_session() as session:
                cliente = session.get(Cliente, motor.cliente_id)
            if cliente is None:
                raise MotorRepositoryError(
                    "Cliente vinculado não encontrado. Selecione um cliente válido."
                )
            if (cliente.status or "").strip() == "Inativo":
                raise MotorRepositoryError(
                    "O cliente selecionado está inativo. Reative-o ou escolha outro."
                )

    @staticmethod
    def create(motor: Motor) -> Motor:
        """Salva um novo motor no banco de dados associado a um cliente."""
        MotorRepository._validar(motor)
        with get_session() as session:
            try:
                session.add(motor)
                session.commit()
                session.refresh(motor)
                return motor
            except Exception as ex:
                session.rollback()
                msg = traduzir_integrity_ou_none(ex)
                if msg:
                    raise MotorRepositoryError(msg) from ex
                raise

    @staticmethod
    def update(motor: Motor) -> Motor:
        """Atualiza os dados de um motor que já existe no banco."""
        MotorRepository._validar(motor)
        with get_session() as session:
            try:
                session.add(motor)
                session.commit()
                session.refresh(motor)
                return motor
            except Exception as ex:
                session.rollback()
                msg = traduzir_integrity_ou_none(ex)
                if msg:
                    raise MotorRepositoryError(msg) from ex
                raise

    @staticmethod
    def get_by_id(motor_id: int) -> Optional[Motor]:
        with get_session() as session:
            return session.get(Motor, motor_id)

    @staticmethod
    def get_all_active() -> List[Motor]:
        """Retorna todos os motores ativos com os dados dos clientes carregados."""
        with get_session() as session:
            statement = select(Motor).where(Motor.is_active == True)  # noqa: E712
            return list(session.exec(statement).all())

    @staticmethod
    def buscar_para_rastreabilidade(termo: str = "") -> List[Motor]:
        """Busca motores por marca, modelo ou nome do cliente para análise histórica."""
        with get_session() as session:
            statement = select(Motor).order_by(Motor.cliente, Motor.marca, Motor.modelo)

            if termo:
                termo_like = f"%{termo.strip()}%"
                statement = statement.where(
                    or_(
                        Motor.modelo.ilike(termo_like),
                        Motor.tipo.ilike(termo_like),
                        Motor.marca.ilike(termo_like),
                        Motor.cliente.ilike(termo_like),
                    )
                )

            return list(session.exec(statement).all())

    @staticmethod
    def obter_historico_por_motor(motor_id: int) -> list[dict]:
        """Retorna a linha do tempo de orçamentos vinculados ao motor."""
        with get_session() as session:
            statement = (
                select(Orcamento, Motor)
                .join(Motor, Motor.id == Orcamento.motor_id)
                .where(Orcamento.motor_id == motor_id)
                .order_by(Orcamento.data_emissao.desc(), Orcamento.id.desc())
            )

            historico = []
            for orcamento, motor in session.exec(statement).all():
                descricao_servico = (
                    orcamento.descricao_mao_de_obra
                    or motor.problema_relatado
                    or "Não informado"
                )
                historico.append(
                    {
                        "orcamento_id": orcamento.id,
                        "data_entrada": orcamento.data_emissao,
                        "problema_ou_servico": descricao_servico,
                        "valor_total": orcamento.valor_total or 0.0,
                        "status": orcamento.status or "Pendente",
                    }
                )

            return historico

    @staticmethod
    def desativar(motor_id: int) -> bool:
        """Faz o 'soft delete', alterando o is_active para False (vai para o Histórico)."""
        with get_session() as session:
            motor = session.get(Motor, motor_id)
            if motor:
                motor.is_active = False
                session.add(motor)
                session.commit()
                return True
            return False
