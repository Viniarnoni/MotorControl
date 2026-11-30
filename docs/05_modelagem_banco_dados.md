# 05 - Modelagem do Banco de Dados (DER)

**Projeto:** MotorControl  
**Versão:** 2.1  
**Data:** 30 de novembro de 2026  

> Fonte da verdade do schema em runtime: `src/models/entities.py` + tabela `config` via `ConfigRepository`.  
> Visão consolidada: `14_estado_atual_reeavaliacao.md` §5.  
> A seção **legado** no final é intenção do PRD original (nomes em inglês / OS) e **não** reflete o código atual.

---

## 1. Visão geral (AS-BUILT)

Banco SQLite (`motorcontrol.db`) ao lado do app. Tabelas ativas em português (nomes SQLModel → SQLite em minúsculas).

Relacionamentos reais hoje:

- `orcamento.motor_id` → `motor.id` (inteiro; sem FK declarada no ORM).
- `itemorcamento.orcamento_id` → `orcamento.id`.
- `motor.cliente` e `orcamento.cliente_nome` guardam o **nome** do cliente (string), não FK para `cliente.id`.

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
| gov_id | str? | CNPJ ou CPF (opcional, sem unique) |
| status | str? | Soft delete: `Ativo` / `Inativo` |

### `motor`

| Campo | Tipo | Observação |
|-------|------|------------|
| id | int PK | |
| cliente | str | Nome do cliente (não FK) |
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
| preco_rebobinagem | float | |

### `precopeca`

| Campo | Tipo | Observação |
|-------|------|------------|
| id | int PK | |
| nome | str | |
| preco_unitario | float | |

### `orcamento`

| Campo | Tipo | Observação |
|-------|------|------------|
| id | int PK | |
| motor_id | int | Referência ao motor |
| motor_descricao | str | Snapshot textual |
| cliente_nome | str | Nome (não FK) |
| data_emissao | date | |
| valor_rebobinamento | float | |
| descricao_mao_de_obra | str? | Texto livre |
| valor_mao_de_obra | float | |
| valor_pecas | float | |
| valor_total | float | rebobinação + MO + peças |
| observacoes | str? | |
| status | str | Pendente / Aprovado / Reprovado / Finalizado |

### `itemorcamento`

| Campo | Tipo | Observação |
|-------|------|------------|
| id | int PK | |
| orcamento_id | int | |
| descricao | str | Snapshot da peça |
| quantidade | int | Default 1 |
| preco_unitario | float | |
| preco_total | float | |

### `config`

Criada via `sqlite3` em `ConfigRepository` (fora do SQLModel).

| Campo | Tipo | Observação |
|-------|------|------------|
| chave | TEXT PK | Ex.: `empresa_nome`, `empresa_linha_1`, `empresa_linha_2`, `empresa_assinatura` |
| valor | TEXT | |

---

## 3. Drift e colunas fantasma

`migration.py` pode criar colunas que a UI atual não usa (ex.: `motor.serial_number`, `motor.cliente_id`, `orcamento.desconto`). Podem existir no arquivo SQLite sem efeito na aplicação. Alembic está presente, mas não é chamado no boot.

---

## 4. Dicionário legado (intenção PRD v1 — não refletido 1:1 no código)

* **`clients`:** id (PK), name, gov_id (Unique), phone, email, is_active.
* **`motors`:** id (PK), client_id (FK), serial_number (Unique), brand, model, hp_kw, power_unit, rpm, voltage, is_active.
* **`order_services`:** id (PK), motor_id (FK), status, opened_at, symptom, execution_report, discount, total_value, test_voltage, test_current, test_insulation.
* **`item_services` / `item_pieces`:** Itens vinculados à OS com exclusão em cascata.
