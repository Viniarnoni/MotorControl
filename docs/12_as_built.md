# 12 - Documentação As-Built

**Projeto:** MotorControl  
**Versão:** 2.0  
**Data:** 27 de novembro de 2026  
**Commit de referência:** `2c53949`

> Detalhamento completo para reavaliação: ver **`14_estado_atual_reeavaliacao.md`**.

## 1. Objetivo

Registrar o estado **real** da engenharia entregue (não apenas a intenção do PRD).

## 2. Tech Stack de produção

| Item | Tecnologia |
|------|------------|
| Linguagem | Python 3.12 (build atual) |
| Interface | Flet 0.23.2 — desktop standalone, tema escuro |
| Persistência | SQLite via SQLModel 0.0.19 (`motorcontrol.db`) |
| Relatórios | ReportLab 4.2.2 (PDF local) |
| Empacotamento | `build_exe.ps1` → Flet pack / PyInstaller → `dist/MotorControl.exe` |
| Migração no boot | `src/migration.py` (ALTER idempotente) |
| Alembic | Presente no repo; **não** usado no boot |

## 3. Arquitetura entregue

- **UI:** `src/ui/views` + `src/ui/components` (Flet).
- **Serviços:** principalmente `PDFService`; domínio de OS/orçamento ainda concentrado na UI.
- **Dados:** repositórios em `src/repositories` + `entities.py`.
- **Core:** `database.py`, `paths.py` (raiz/exe, db, backups, logo).

## 4. Módulos entregues

| Módulo | Status |
|--------|--------|
| Dashboard (KPIs + funil) | Entregue |
| Clientes (soft delete, endereço separado, CNPJ/CPF opcional) | Entregue |
| Motores (modelo, CV com vírgula, tensão 220/380, foto, rastreabilidade) | Entregue |
| Tabela de preços (rebobinagem + peças) | Entregue |
| Orçamentos (montagem, histórico, status, PDF, WhatsApp) | Entregue |
| Configurações + backup manual | Entregue |
| OS completa / login / 3 tipos de PDF | **Não entregue** (ver doc 14) |

## 5. Artefatos de distribuição

- Executável: `dist/MotorControl.exe`
- Banco ao lado do exe: `motorcontrol.db`
- Logo: `assets/logo.png`
- Backups: pasta `backups/`
- PDFs: pasta `orcamentos_emitidos/` (nome `Orcamento_{Cliente}_{dd-mm-yyyy}.pdf`)

## 6. Referências

- Reavaliação e gaps vs PRD: `14_estado_atual_reeavaliacao.md`
- Intenção original de produto: `01_visao_do_produto.md`, `02_prd.md`
