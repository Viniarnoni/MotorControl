from typing import List, Optional

from sqlmodel import select

from src.core.database import get_session
from src.core.db_errors import traduzir_integrity_ou_none
from src.core.validators import apenas_digitos, formatar_gov_id, validar_gov_id
from src.models.entities import Cliente, Motor, Orcamento


class ClienteRepositoryError(ValueError):
    """Erro de regra no cadastro de cliente."""


class ClienteRepository:

    @staticmethod
    def get_by_id(cliente_id: int) -> Optional[Cliente]:
        with get_session() as session:
            return session.get(Cliente, cliente_id)

    @staticmethod
    def get_by_nome(nome: str) -> Optional[Cliente]:
        if not nome or not nome.strip():
            return None
        alvo = nome.strip().lower()
        with get_session() as session:
            for cliente in session.exec(select(Cliente)).all():
                if cliente.nome and cliente.nome.strip().lower() == alvo:
                    return cliente
        return None

    @staticmethod
    def find_by_gov_id(
        gov_id: str, *, exclude_id: Optional[int] = None
    ) -> Optional[Cliente]:
        digitos = apenas_digitos(gov_id)
        if not digitos:
            return None
        with get_session() as session:
            for cliente in session.exec(select(Cliente)).all():
                if exclude_id is not None and cliente.id == exclude_id:
                    continue
                if apenas_digitos(cliente.gov_id) == digitos:
                    return cliente
        return None

    @staticmethod
    def _validar_nome(nome: str | None) -> str:
        limpo = (nome or "").strip()
        if not limpo:
            raise ClienteRepositoryError("O nome do cliente é obrigatório.")
        return limpo

    @staticmethod
    def _normalizar_gov_id_ou_erro(
        gov_id: str | None, *, exclude_id: Optional[int] = None
    ) -> Optional[str]:
        ok, digitos, erro = validar_gov_id(gov_id)
        if not ok:
            raise ClienteRepositoryError(erro or "Documento inválido.")
        if digitos is None:
            return None
        existente = ClienteRepository.find_by_gov_id(digitos, exclude_id=exclude_id)
        if existente:
            if (existente.status or "").strip() == "Inativo":
                raise ClienteRepositoryError(
                    "Já existe um cliente inativo com este CPF/CNPJ. "
                    "Reative o cadastro existente em vez de criar outro."
                )
            raise ClienteRepositoryError(
                "Já existe um cliente com este CPF/CNPJ cadastrado."
            )
        return formatar_gov_id(digitos)

    @staticmethod
    def create(cliente: Cliente) -> Cliente:
        """Salva um novo cliente no banco de dados oficial (motorcontrol.db)."""
        cliente.nome = ClienteRepository._validar_nome(cliente.nome)
        cliente.gov_id = ClienteRepository._normalizar_gov_id_ou_erro(cliente.gov_id)
        if not cliente.status:
            cliente.status = "Ativo"
        with get_session() as session:
            try:
                session.add(cliente)
                session.commit()
                session.refresh(cliente)
                return cliente
            except Exception as ex:
                session.rollback()
                msg = traduzir_integrity_ou_none(ex)
                if msg:
                    raise ClienteRepositoryError(msg) from ex
                raise

    @staticmethod
    def update(cliente: Cliente):
        """Atualiza os dados do cliente e sincroniza nome denormalizado em motor/orçamento."""
        nome = ClienteRepository._validar_nome(cliente.nome)
        gov_normalizado = ClienteRepository._normalizar_gov_id_ou_erro(
            cliente.gov_id, exclude_id=cliente.id
        )
        with get_session() as session:
            db_cliente = session.get(Cliente, cliente.id)
            if not db_cliente:
                return None

            nome_antigo = db_cliente.nome
            db_cliente.nome = nome
            db_cliente.telefone = cliente.telefone
            db_cliente.endereco = cliente.endereco
            db_cliente.numero = cliente.numero
            db_cliente.bairro = cliente.bairro
            db_cliente.cidade = cliente.cidade
            db_cliente.estado = cliente.estado
            db_cliente.gov_id = gov_normalizado
            db_cliente.status = cliente.status
            try:
                session.commit()
                session.refresh(db_cliente)
            except Exception as ex:
                session.rollback()
                msg = traduzir_integrity_ou_none(ex)
                if msg:
                    raise ClienteRepositoryError(msg) from ex
                raise

            # Mantém snapshot de nome alinhado quando há FK
            if nome_antigo != db_cliente.nome and db_cliente.id is not None:
                for motor in session.exec(
                    select(Motor).where(Motor.cliente_id == db_cliente.id)
                ).all():
                    motor.cliente = db_cliente.nome
                    session.add(motor)
                for orc in session.exec(
                    select(Orcamento).where(Orcamento.cliente_id == db_cliente.id)
                ).all():
                    orc.cliente_nome = db_cliente.nome
                    session.add(orc)
                session.commit()
                session.refresh(db_cliente)

            return db_cliente

    @staticmethod
    def desativar(cliente_id: int):
        """Marca o cliente como inativo em vez de apagar do banco."""
        with get_session() as session:
            db_cliente = session.get(Cliente, cliente_id)
            if db_cliente:
                db_cliente.status = "Inativo"
                session.commit()

    @staticmethod
    def reativar(cliente_id: int) -> Cliente:
        """Reativa cliente soft-deleted (status Inativo → Ativo)."""
        with get_session() as session:
            db_cliente = session.get(Cliente, cliente_id)
            if not db_cliente:
                raise ClienteRepositoryError("Cliente não encontrado.")
            db_cliente.status = "Ativo"
            session.add(db_cliente)
            session.commit()
            session.refresh(db_cliente)
            return db_cliente

    @staticmethod
    def get_all_active() -> List[Cliente]:
        """Busca todos os clientes ativos ordenados por nome."""
        with get_session() as session:
            statement = (
                select(Cliente).where(Cliente.status == "Ativo").order_by(Cliente.nome)
            )
            return list(session.exec(statement).all())

    @staticmethod
    def get_all_inactive() -> List[Cliente]:
        """Clientes inativos (soft delete), ordenados por nome."""
        with get_session() as session:
            statement = (
                select(Cliente)
                .where(Cliente.status == "Inativo")
                .order_by(Cliente.nome)
            )
            return list(session.exec(statement).all())
