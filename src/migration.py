"""Migração única em runtime (boot via init_db).

Decisão Fase B: Alembic foi aposentado — o schema evolui só por este módulo
(ALTER idempotente + backfill de dados + índices UNIQUE). Não use alembic/
para mudanças novas.
"""

from __future__ import annotations

import logging
import sqlite3

from src.core.paths import get_database_path

logger = logging.getLogger(__name__)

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

# Índices UNIQUE de negócio (IF NOT EXISTS = idempotente).
# gov_id: índice parcial por dígitos; NULL/vazio/placeholder ficam de fora.
_UNIQUE_INDEXES = [
    """
    CREATE UNIQUE INDEX IF NOT EXISTS ux_cliente_gov_id
    ON cliente (
        replace(replace(replace(trim(gov_id), '.', ''), '-', ''), '/', '')
    )
    WHERE gov_id IS NOT NULL
      AND trim(gov_id) != ''
      AND replace(replace(replace(trim(gov_id), '.', ''), '-', ''), '/', '')
          NOT IN ('00000000000', '00000000000000')
    """,
    """
    CREATE UNIQUE INDEX IF NOT EXISTS ux_precoservico_matriz
    ON precoservico (cv, fases, polos)
    """,
    """
    CREATE UNIQUE INDEX IF NOT EXISTS ux_precopeca_nome
    ON precopeca (lower(trim(nome)))
    """,
    # Índices de apoio a FKs (ORM marca index=True; create_all não recria em tabelas antigas)
    "CREATE INDEX IF NOT EXISTS ix_motor_cliente_id ON motor (cliente_id)",
    "CREATE INDEX IF NOT EXISTS ix_orcamento_cliente_id ON orcamento (cliente_id)",
]


def _coluna_existe(cursor: sqlite3.Cursor, tabela: str, coluna: str) -> bool:
    cursor.execute(f"PRAGMA table_info({tabela})")
    return any(row[1] == coluna for row in cursor.fetchall())


def _tabela_existe(cursor: sqlite3.Cursor, tabela: str) -> bool:
    cursor.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name=? LIMIT 1",
        (tabela,),
    )
    return cursor.fetchone() is not None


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


def _normalizar_gov_id_placeholder(cursor: sqlite3.Cursor) -> None:
    """Converte placeholders legado e strings vazias em NULL (fora do UNIQUE)."""
    if not _tabela_existe(cursor, "cliente") or not _coluna_existe(cursor, "cliente", "gov_id"):
        return
    cursor.execute(
        """
        UPDATE cliente
        SET gov_id = NULL
        WHERE gov_id IS NOT NULL
          AND (
            trim(gov_id) = ''
            OR replace(replace(replace(trim(gov_id), '.', ''), '-', ''), '/', '')
               IN ('00000000000', '00000000000000')
          )
        """
    )


def _digitos_gov(valor: str | None) -> str:
    return "".join(ch for ch in (valor or "") if ch.isdigit())


def _deduplicar_cliente_gov_id(cursor: sqlite3.Cursor) -> list[str]:
    """Mantém o menor id por dígitos de gov_id; limpa gov_id dos demais (seguro)."""
    avisos: list[str] = []
    if not _tabela_existe(cursor, "cliente") or not _coluna_existe(cursor, "cliente", "gov_id"):
        return avisos

    cursor.execute("SELECT id, gov_id, status FROM cliente WHERE gov_id IS NOT NULL")
    por_digitos: dict[str, list[tuple[int, str | None, str | None]]] = {}
    for cid, gov_id, status in cursor.fetchall():
        dig = _digitos_gov(gov_id)
        if not dig or dig in ("00000000000", "00000000000000"):
            continue
        por_digitos.setdefault(dig, []).append((cid, gov_id, status))

    for dig, grupo in por_digitos.items():
        if len(grupo) < 2:
            continue
        # Preferir Ativo com menor id; senão menor id
        ativos = [g for g in grupo if (g[2] or "").strip().lower() == "ativo"]
        manter = min(ativos or grupo, key=lambda g: g[0])
        for cid, _gov, _st in grupo:
            if cid == manter[0]:
                continue
            cursor.execute("UPDATE cliente SET gov_id = NULL WHERE id = ?", (cid,))
            avisos.append(
                f"cliente.id={cid}: gov_id duplicado ({dig}) removido "
                f"(mantido em id={manter[0]})"
            )
    return avisos


def _deduplicar_precoservico(cursor: sqlite3.Cursor) -> list[str]:
    """Mantém o menor id por (cv, fases, polos); apaga linhas extras (sem FK de uso)."""
    avisos: list[str] = []
    if not _tabela_existe(cursor, "precoservico"):
        return avisos
    cursor.execute(
        """
        SELECT cv, fases, polos, GROUP_CONCAT(id) AS ids, COUNT(*) AS n
        FROM precoservico
        GROUP BY cv, fases, polos
        HAVING COUNT(*) > 1
        """
    )
    for cv, fases, polos, ids_csv, _n in cursor.fetchall():
        ids = sorted(int(x) for x in (ids_csv or "").split(",") if x)
        if len(ids) < 2:
            continue
        manter, *extras = ids
        for eid in extras:
            cursor.execute("DELETE FROM precoservico WHERE id = ?", (eid,))
        avisos.append(
            f"precoservico: matriz ({cv!r}, {fases!r}, {polos!r}) — "
            f"mantido id={manter}, removidos {extras}"
        )
    return avisos


def _deduplicar_precopeca(cursor: sqlite3.Cursor) -> list[str]:
    """Mantém o menor id por nome case-insensitive; apaga extras."""
    avisos: list[str] = []
    if not _tabela_existe(cursor, "precopeca"):
        return avisos
    cursor.execute(
        """
        SELECT lower(trim(nome)) AS chave, GROUP_CONCAT(id) AS ids, COUNT(*) AS n
        FROM precopeca
        WHERE nome IS NOT NULL AND trim(nome) != ''
        GROUP BY lower(trim(nome))
        HAVING COUNT(*) > 1
        """
    )
    for chave, ids_csv, _n in cursor.fetchall():
        ids = sorted(int(x) for x in (ids_csv or "").split(",") if x)
        if len(ids) < 2:
            continue
        manter, *extras = ids
        for eid in extras:
            cursor.execute("DELETE FROM precopeca WHERE id = ?", (eid,))
        avisos.append(
            f"precopeca: nome {chave!r} — mantido id={manter}, removidos {extras}"
        )
    return avisos


def _aplicar_indices_unicos(cursor: sqlite3.Cursor) -> list[str]:
    """Cria índices UNIQUE; se falhar por duplicata residual, registra aviso e segue."""
    avisos: list[str] = []
    for sql in _UNIQUE_INDEXES:
        try:
            cursor.execute(sql)
        except sqlite3.IntegrityError as exc:
            aviso = f"Índice UNIQUE não aplicado ({exc})"
            logger.warning(aviso)
            avisos.append(aviso)
        except sqlite3.OperationalError as exc:
            # IF NOT EXISTS / tabela ausente em boot parcial
            logger.debug("Índice ignorado: %s", exc)
    return avisos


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

    avisos: list[str] = []
    try:
        _normalizar_gov_id_placeholder(cursor)
        avisos.extend(_deduplicar_cliente_gov_id(cursor))
        avisos.extend(_deduplicar_precoservico(cursor))
        avisos.extend(_deduplicar_precopeca(cursor))
        # Commit da limpeza antes dos índices (UNIQUE precisa ver dados já limpos)
        conn.commit()
        avisos.extend(_aplicar_indices_unicos(cursor))
    except Exception as exc:
        logger.warning("Falha na etapa de unicidade/índices: %s", exc)

    if avisos:
        for a in avisos:
            logger.info("migração unicidade: %s", a)

    conn.commit()
    conn.close()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    migrate_db()
