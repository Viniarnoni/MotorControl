from datetime import date
from typing import Optional

from sqlalchemy import UniqueConstraint
from sqlmodel import Field, SQLModel

# Status válidos do orçamento (domínio orçamento-first)
STATUS_ORCAMENTO = ("Pendente", "Aprovado", "Reprovado", "Finalizado")


class Cliente(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    nome: str
    telefone: Optional[str] = None
    endereco: Optional[str] = None  # Rua / logradouro
    numero: Optional[str] = None
    bairro: Optional[str] = None
    cidade: Optional[str] = None
    estado: Optional[str] = None
    # Unicidade real (por dígitos) via índice parcial em migration.py
    gov_id: Optional[str] = None  # CNPJ ou CPF (opcional; único se preenchido)
    status: Optional[str] = "Ativo"


class Motor(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    cliente: str  # Nome denormalizado (exibição / legado)
    cliente_id: Optional[int] = Field(default=None, foreign_key="cliente.id", index=True)
    tipo: str
    marca: str
    modelo: Optional[str] = None
    cv: Optional[str] = None
    rpm: Optional[str] = None
    tensao: Optional[str] = None

    # Campos da Matriz de Orçamento
    fases: Optional[str] = Field(default="Monofásico/Bifásico")
    polos: Optional[str] = Field(default="2 Polos")

    problema_relatado: Optional[str] = None
    caminho_foto: Optional[str] = None
    data_entrada: date = Field(default_factory=date.today)

    is_active: bool = Field(default=True)


class PrecoServico(SQLModel, table=True):
    __table_args__ = (
        UniqueConstraint("cv", "fases", "polos", name="ux_precoservico_matriz"),
    )

    id: Optional[int] = Field(default=None, primary_key=True)
    cv: str
    fases: str
    polos: str
    preco_rebobinagem: float


class PrecoPeca(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    # Unicidade case-insensitive via índice em migration.py (lower(trim(nome)))
    nome: str
    preco_unitario: float


class Orcamento(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    motor_id: int
    motor_descricao: str
    cliente_nome: str  # Snapshot do nome na emissão
    cliente_id: Optional[int] = Field(default=None, foreign_key="cliente.id", index=True)
    data_emissao: date = Field(default_factory=date.today)

    valor_rebobinamento: float = 0.0
    descricao_mao_de_obra: Optional[str] = None
    valor_mao_de_obra: float = 0.0

    valor_pecas: float = 0.0
    valor_total: float = 0.0
    observacoes: Optional[str] = None
    status: str = Field(default="Pendente")

    def calcular_total(self) -> float:
        return (
            (self.valor_mao_de_obra or 0.0)
            + (self.valor_rebobinamento or 0.0)
            + (self.valor_pecas or 0.0)
        )


class ItemOrcamento(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    orcamento_id: int
    descricao: str
    quantidade: int = 1
    preco_unitario: float
    preco_total: float
