# 05 - Modelagem do Banco de Dados (DER)

**Projeto:** MotorControl  
**Versão:** 2.3  
**Data:** 30 de novembro de 2026  

> Fonte da verdade do schema em runtime: `src/models/entities.py` + `src/migration.py` + tabela `config` via `ConfigRepository`.  
> Visão consolidada: `14_estado_atual_reeavaliacao.md` §5.  
> A seção **legado** no final é intenção do PRD original (nomes em inglês / OS) e **não** reflete o código atual.

---

## 1. Visão geral (AS-BUILT)

Banco SQLite (`motorcontrol.db`) ao lado do app. Tabelas ativas em português (nomes SQLModel → SQLite em minúsculas).

Migração: **somente** `src/migration.py` no boot (`init_db`). Alembic está aposentado.

Relacionamentos:

- `orcamento.motor_id` → `motor.id`
- `itemorcamento.orcamento_id` → `orcamento.id`
- `motor.cliente_id` → `cliente.id` (FK opcional; balcão fica `NULL`)
- `orcamento.cliente_id` → `cliente.id` (FK opcional; preenchida na emissão / backfill)
- `motor.cliente` e `orcamento.cliente_nome` continuam como **snapshot de nome** (denormalizado) para UI/PDF legado

---

## 2. Dicionário de tabelas — AS-BUILT

### `cliente`

| Campo | Tipo | Observação |
|-------|------|------------|
| id | int PK | |
| nome | str | Obrigatório na UI |
| telefone | str? | |
| endereco | str? | Rua / logradouro |
| numero | str? | |
| bairro | str? | |
| cidade | str? | |
| estado | str? | |
| gov_id | str? | CPF/CNPJ opcional; se preenchido: dígitos verificadores + unicidade (índice parcial `ux_cliente_gov_id` por dígitos) |
| status | str? | Soft delete: `Ativo` / `Inativo` (inativo ainda ocupa o CPF/CNPJ; reativar em vez de cadastrar de novo) |

### `motor`

| Campo | Tipo | Observação |
|-------|------|------------|
| id | int PK | |
| cliente | str | Nome denormalizado (exibição) |
| cliente_id | int? FK | Vínculo real com `cliente.id`; `NULL` = balcão / sem match |
| tipo | str | Legado; UI grava espelho do modelo |
| marca | str | |
| modelo | str? | Campo principal na UI |
| cv | str? | Potência (ponto no banco) |
| rpm | str? | |
| tensao | str? | Ex.: `110`, `220`, `110/220`, `220/380` |
| fases | str? | Default Monofásico/Bifásico |
| polos | str? | Default 2 Polos |
| problema_relatado | str? | |
| caminho_foto | str? | Path absoluto |
| data_entrada | date | |
| is_active | bool | Soft delete |

### `precoservico`

| Campo | Tipo | Observação |
|-------|------|------------|
| id | int PK | |
| cv | str | Chave da matriz |
| fases | str | |
| polos | str | |
| preco_rebobinagem | Decimal | 2 casas; SQLite NUMERIC/REAL legado coerido |

**UNIQUE:** `(cv, fases, polos)` — índice `ux_precoservico_matriz`.

### `precopeca`

| Campo | Tipo | Observação |
|-------|------|------------|
| id | int PK | |
| nome | str | Único case-insensitive (`ux_precopeca_nome` em `lower(trim(nome))`) |
| preco_unitario | Decimal | 2 casas; SQLite NUMERIC/REAL legado coerido |

### `orcamento`

| Campo | Tipo | Observação |
|-------|------|------------|
| id | int PK | |
| motor_id | int | Referência ao motor |
| motor_descricao | str | Snapshot textual |
| cliente_nome | str | Snapshot do nome na emissão |
| cliente_id | int? FK | Preferencial para PDF/WhatsApp; backfill por nome |
| data_emissao | date | |
| valor_rebobinamento | Decimal | 2 casas |
| descricao_mao_de_obra | str? | Texto livre |
| valor_mao_de_obra | Decimal | 2 casas |
| valor_pecas | Decimal | 2 casas |
| valor_total | Decimal | rebobinação + MO + peças |
| observacoes | str? | |
| status | str | Pendente / Aprovado / Reprovado / Finalizado |

### `itemorcamento`

| Campo | Tipo | Observação |
|-------|------|------------|
| id | int PK | |
| orcamento_id | int | |
| descricao | str | Snapshot da peça |
| quantidade | int | Default 1 |
| preco_unitario | Decimal | 2 casas |
| preco_total | Decimal | 2 casas |

### `config`

Criada via `sqlite3` em `ConfigRepository` (fora do SQLModel).

| Campo | Tipo | Observação |
|-------|------|------------|
| chave | TEXT PK | Ex.: `empresa_nome`, `empresa_linha_1`, `empresa_linha_2`, `empresa_assinatura` |
| valor | TEXT | |

---

## 3. Migração, índices e colunas legadas

- **Fonte única:** `src/migration.py` (ALTER idempotente + backfill de `cliente_id` por nome + dedupe seguro + `CREATE UNIQUE INDEX IF NOT EXISTS`).
- **Runtime:** `PRAGMA journal_mode=WAL` e `PRAGMA foreign_keys=ON` em toda conexão (`database.py`).
- **Unicidade (anti-duplicidade):**
  - `ux_cliente_gov_id` — parcial; ignora NULL/vazio/placeholder `000…`; chave = dígitos do CPF/CNPJ.
  - `ux_precoservico_matriz` — `(cv, fases, polos)`.
  - `ux_precopeca_nome` — `lower(trim(nome))`.
- **Dedupe na migração (critério seguro):** antes de criar o índice, remove duplicatas mantendo o menor `id` (em `gov_id`, prefere registro `Ativo`); placeholders `000.000.000-00` viram `NULL`.
- **Alembic:** aposentado; não usar para novas mudanças.
- Bancos antigos podem ainda ter colunas fantasma criadas por migrações anteriores (`serial_number`, `desconto`, etc.). A UI/ORM atual **não** as usa; não são removidas automaticamente (SQLite).

---

## 4. Dicionário legado (intenção PRD v1 — não refletido 1:1 no código)

* **`clients`:** id (PK), name, gov_id (Unique), phone, email, is_active.
* **`motors`:** id (PK), client_id (FK), serial_number (Unique), brand, model, hp_kw, power_unit, rpm, voltage, is_active.
* **`order_services`:** id (PK), motor_id (FK), status, opened_at, symptom, execution_report, discount, total_value, test_voltage, test_current, test_insulation.
* **`item_services` / `item_pieces`:** Itens vinculados à OS com exclusão em cascata.
