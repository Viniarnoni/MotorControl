# 05 - Modelagem do Banco de Dados (DER)

**Projeto:** MotorControl  
**Versão:** 2.0  
**Data:** 27 de novembro de 2026  

> **Atenção:** a seção abaixo da versão 1.0 (nomes em inglês / OS) é **intenção antiga**.  
> Modelo **real** usado pelo código: ver `src/models/entities.py` e `14_estado_atual_reeavaliacao.md` §5.

## 1. Dicionário de Tabelas — AS-BUILT (SQLite / SQLModel)

* **`cliente`:** id (PK), nome, telefone, endereco, numero, bairro, cidade, estado, gov_id, status (`Ativo`/`Inativo`).
* **`motor`:** id (PK), cliente (string), tipo, marca, modelo, cv, rpm, tensao, fases, polos, problema_relatado, caminho_foto, data_entrada, is_active.
* **`precoservico`:** id, cv, fases, polos, preco_rebobinagem.
* **`precopeca`:** id, nome, preco_unitario.
* **`orcamento`:** id, motor_id, motor_descricao, cliente_nome, data_emissao, valor_rebobinamento, descricao_mao_de_obra, valor_mao_de_obra, valor_pecas, valor_total, observacoes, status.
* **`itemorcamento`:** id, orcamento_id, descricao, quantidade, preco_unitario, preco_total.
* **`config`:** chave, valor (criada pelo ConfigRepository via sqlite3).

## 2. Dicionário legado (intenção PRD v1 — não refletido 1:1 no código)

* **`clients`:** id (PK), name, gov_id (Unique), phone, email, is_active.
* **`motors`:** id (PK), client_id (FK), serial_number (Unique), brand, model, hp_kw, power_unit, rpm, voltage, is_active.
* **`order_services`:** id (PK), motor_id (FK), status, opened_at, symptom, execution_report, discount, total_value, test_voltage, test_current, test_insulation.
* **`item_services` / `item_pieces`:** Itens vinculados à OS com exclusão em cascata.
