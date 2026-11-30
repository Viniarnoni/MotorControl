"""Migração única em runtime (boot via init_db).

Decisão Fase B: Alembic foi aposentado — o schema evolui só por este módulo
(ALTER idempotente + backfill de dados). Não use alembic/ para mudanças novas.
"""

from __future__ import annotations

import sqlite3

from src.core.paths import get_database_path

# Colunas alinhadas a entities.py (idempotente: falha se já existir).
_SCHEMA_ALTERS = [
    "ALTER TABLE cliente ADD COLUMN gov_id VARCHAR",
    "ALTER TABLE cliente ADD COLUMN numero VARCHAR",
    "ALTER TABLE cliente ADD COLUMN bairro VARCHAR",
    "ALTER TABLE cliente ADD COLUMN cidade VARCHAR",
    "ALTER TABLE cliente ADD COLUMN estado VARCHAR",
    "ALTER TABLE motor ADD COLUMN cliente_id INTEGER REFERENCES cliente(id)",
    "ALTER TABLE motor ADD COLUMN modelo VARCHAR",
    "ALTER TABLE motor ADD COLUMN cv VARCHAR",
    "ALTER TABLE motor ADD COLUMN rpm VARCHAR",
    "ALTER TABLE motor ADD COLUMN tensao VARCHAR",
    "ALTER TABLE motor ADD COLUMN fases VARCHAR",
    "ALTER TABLE motor ADD COLUMN polos VARCHAR",
    "ALTER TABLE motor ADD COLUMN problema_relatado VARCHAR",
    "ALTER TABLE motor ADD COLUMN caminho_foto VARCHAR",
    "ALTER TABLE motor ADD COLUMN data_entrada DATE",
    "ALTER TABLE motor ADD COLUMN is_active BOOLEAN DEFAULT 1",
    "ALTER TABLE orcamento ADD COLUMN cliente_id INTEGER REFERENCES cliente(id)",
    "ALTER TABLE orcamento ADD COLUMN valor_rebobinamento FLOAT DEFAULT 0.0",
    "ALTER TABLE orcamento ADD COLUMN descricao_mao_de_obra VARCHAR",
    "ALTER TABLE orcamento ADD COLUMN valor_mao_de_obra FLOAT DEFAULT 0.0",
    "ALTER TABLE orcamento ADD COLUMN valor_pecas FLOAT DEFAULT 0.0",
    "ALTER TABLE orcamento ADD COLUMN valor_total FLOAT DEFAULT 0.0",
    "ALTER TABLE orcamento ADD COLUMN observacoes VARCHAR",
    "ALTER TABLE orcamento ADD COLUMN status VARCHAR DEFAULT 'Pendente'",
]


def _coluna_existe(cursor: sqlite3.Cursor, tabela: str, coluna: str) -> bool:
    cursor.execute(f"PRAGMA table_info({tabela})")
    return any(row[1] == coluna for row in cursor.fetchall())


def _backfill_cliente_id(cursor: sqlite3.Cursor) -> None:
    """Preenche cliente_id em motor/orcamento por igualdade de nome (case-insensitive)."""
    cursor.execute("SELECT id, nome FROM cliente WHERE nome IS NOT NULL AND TRIM(nome) != ''")
    clientes = cursor.fetchall()
    # mapa nome.lower() -> id; em empate, fica o primeiro id encontrado
    por_nome: dict[str, int] = {}
    for cid, nome in clientes:
        chave = (nome or "").strip().lower()
        if chave and chave not in por_nome:
            por_nome[chave] = cid

    if _coluna_existe(cursor, "motor", "cliente_id"):
        cursor.execute(
            "SELECT id, cliente FROM motor WHERE cliente_id IS NULL AND cliente IS NOT NULL"
        )
        for mid, nome_cliente in cursor.fetchall():
            chave = (nome_cliente or "").strip().lower()
            cid = por_nome.get(chave)
            if cid is not None:
                cursor.execute(
                    "UPDATE motor SET cliente_id = ? WHERE id = ?",
                    (cid, mid),
                )

    if _coluna_existe(cursor, "orcamento", "cliente_id"):
        cursor.execute(
            "SELECT id, cliente_nome FROM orcamento "
            "WHERE cliente_id IS NULL AND cliente_nome IS NOT NULL"
        )
        for oid, nome_cliente in cursor.fetchall():
            chave = (nome_cliente or "").strip().lower()
            cid = por_nome.get(chave)
            if cid is not None:
                cursor.execute(
                    "UPDATE orcamento SET cliente_id = ? WHERE id = ?",
                    (cid, oid),
                )


def migrate_db() -> None:
    conn = sqlite3.connect(get_database_path())
    cursor = conn.cursor()

    for q in _SCHEMA_ALTERS:
        try:
            cursor.execute(q)
        except Exception:
            # Coluna já existe — migração idempotente
            pass

    try:
        _backfill_cliente_id(cursor)
    except Exception:
        # Backfill best-effort; não impede o boot
        pass

    conn.commit()
    conn.close()


if __name__ == "__main__":
    migrate_db()
