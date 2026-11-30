# 14 — Estado Atual, Arquitetura e Reavaliação do MotorControl

**Projeto:** MotorControl  
**Versão do documento:** 2.1  
**Data:** 30 de novembro de 2026  
**Último commit documentado:** Fase A — estabilizar (PDF path, WAL, assinatura Config, stubs, docs 05/13)  
**Repositório:** https://github.com/Viniarnoni/MotorControl  

---

## 1. Objetivo deste documento

Este documento consolida **o que o sistema é hoje** (as-built), **como foi construído**, **quais regras valem de fato**, **o que diverge do PRD original** e **o que priorizar em melhorias**. Serve como base para reavaliação técnica e de produto.

Documentação legada em `docs/00`–`13` descreve a visão inicial (jul/2026). Vários pontos já divergem da implementação; use **este arquivo** como fonte da verdade operacional, e os docs 00–13 como histórico/intenção.

---

## 2. Visão geral do produto (estado real)

O **MotorControl** é um aplicativo **desktop Windows offline** para oficina de rebobinamento/recuperação de motores elétricos (marca operacional: **ELETRORECUPERADORA**).

### O que o usuário faz no dia a dia

1. Cadastra **clientes** (nome obrigatório; CNPJ/CPF, telefone e endereço opcionais e separados).
2. Cadastra **motores** vinculados ao cliente por **nome** (não por FK), com modelo, potência, tensão, fases, polos, foto opcional.
3. Mantém **tabela de preços** (matriz CV × fases × polos para rebobinagem + catálogo de peças).
4. Monta **orçamentos** (rebobinamento da tabela + peças + mão de obra livre).
5. Emite **PDF**, opcionalmente abre **WhatsApp**, acompanha status e histórico/rastreabilidade.
6. Configura cabeçalho da empresa e gera **backup manual** do SQLite.

### O que NÃO existe (embora o PRD original cite)

- Entidade formal de **Ordem de Serviço** com máquina de estados completa.
- Login / níveis de permissão.
- PDFs de comprovante de entrada e termo de garantia.
- Número de série como chave do prontuário.
- Validação obrigatória/única de CPF/CNPJ.
- Backup automático ao fechar.

---

## 3. Stack tecnológica (as-built)

| Camada | Tecnologia | Versão / notas |
|--------|------------|----------------|
| Linguagem | Python | 3.12 no ambiente de build; docs citam 3.11+ |
| UI | Flet | `flet==0.23.2` — desktop standalone, tema escuro |
| ORM / DB | SQLModel + SQLite | `sqlmodel==0.0.19` — arquivo `motorcontrol.db` |
| PDF | ReportLab | `reportlab==4.2.2` |
| Empacotamento | Flet pack → PyInstaller | Script `build_exe.ps1` |
| Migração runtime | `src/migration.py` | `ALTER` idempotente no boot |
| Migração formal | Alembic | Presente, **não** chamado no boot; revision stub vazia |
| Integração externa | WhatsApp Web (`wa.me`) | Única dependência de rede nas features core |

Dependências oficiais em `requirements.txt` (somente as três libs acima). Alembic/PyInstaller existem no ambiente, mas não estão listados lá.

---

## 4. Arquitetura real

### 4.1. Intenção documentada (docs/04)

Três camadas: UI → Domínio/Service → Repository/Data.

### 4.2. O que existe de fato

```
┌─────────────────────────────────────────────────────┐
│  UI (Flet) — views + components                     │
│  Contém também regras, SQL pontual e orquestração   │
├─────────────────────────────────────────────────────┤
│  Services (parcial)                                 │
│  pdf_service.py  |  order_service.py (planejado)    │
├─────────────────────────────────────────────────────┤
│  Repositories (CRUD / consultas)                    │
│  cliente, motor, orcamento, preços, config          │
├─────────────────────────────────────────────────────┤
│  Models (SQLModel) — entities.py                    │
├─────────────────────────────────────────────────────┤
│  Core — database.py, paths.py, migration.py         │
│  SQLite motorcontrol.db                             │
└─────────────────────────────────────────────────────┘
```

**Padrão dominante:** UI chama Repository (e às vezes `get_session()` direto). A camada de **serviço de domínio** quase não existe (`order_service.py` vazio). Regras de status, montagem de orçamento e exclusões vivem em grande parte na UI.

### 4.3. Estrutura de pastas

```
MotorControl/
├── main.py                 # Entry do .exe / pack
├── build_exe.ps1           # Empacota Flet + copia db/logo
├── requirements.txt
├── alembic.ini / alembic/  # Paralelo; pouco usado em runtime
├── assets/logo.png         # Logo do PDF
├── docs/                   # Documentação (00–14)
├── backups/                # Backups manuais
├── orcamentos_emitidos/    # PDFs gerados (gitignore)
├── dist/MotorControl.exe   # Build (gitignore)
└── src/
    ├── main.py             # Shell Flet + NavigationRail
    ├── migration.py        # ALTER TABLE no boot
    ├── core/
    │   ├── database.py     # engine + init_db + get_session
    │   ├── paths.py        # raiz, db, backups, orcamentos, logo
    │   └── config.py       # planejado (docstring)
    ├── models/entities.py
    ├── repositories/
    ├── services/
    │   ├── pdf_service.py
    │   └── order_service.py  # planejado (docstring)
    └── ui/
        ├── views/   (dashboard, motor, cliente, preços, orçamento, config, login planejado)
        └── components/ (forms, cards, lista orçamento)
```

### 4.4. Bootstrap e caminhos

1. `main.py` (raiz) ajusta `sys.path` para `_MEIPASS` (exe) ou raiz do projeto.
2. Chama `src.main.main` via `ft.run`.
3. `init_db()` → `create_all` + `migrate_db()`.
4. Banco: `get_app_root() / motorcontrol.db` (ao lado do `.exe` em produção).
5. Logo: `assets/logo.png` ao lado do app ou embutida no bundle.

---

## 5. Modelo de dados real (`entities.py`)

### 5.1. Tabelas ativas no código

| Tabela | Campos principais | Observações |
|--------|-------------------|-------------|
| **cliente** | id, nome*, telefone, endereco, numero, bairro, cidade, estado, gov_id, status | Soft delete via `status='Inativo'`. Endereço **separado** (rua/nº/bairro/cidade/estado). CNPJ/CPF opcional. |
| **motor** | id, cliente (str), tipo, marca, modelo, cv, rpm, tensao, fases, polos, problema_relatado, caminho_foto, data_entrada, is_active | UI usa **Modelo** como campo principal; `tipo` é espelho do modelo na gravação (legado). Cliente é **nome**, não FK. |
| **precoservico** | id, cv, fases, polos, preco_rebobinagem | Matriz de preço de rebobinagem. |
| **precopeca** | id, nome, preco_unitario | Catálogo de peças. |
| **orcamento** | id, motor_id, motor_descricao, cliente_nome, data_emissao, valor_rebobinamento, descricao_mao_de_obra, valor_mao_de_obra, valor_pecas, valor_total, observacoes, status | Status: Pendente / Aprovado / Reprovado / Finalizado. Total = rebobinação + MO + peças. |
| **itemorcamento** | id, orcamento_id, descricao, quantidade, preco_unitario, preco_total | Snapshot de peça no orçamento (sem FK para PrecoPeca). |
| **config** | chave, valor | Criada via sqlite3 em `ConfigRepository` (fora do SQLModel). |

\* obrigatório na UI.

### 5.2. Drift de schema

`migration.py` tenta criar colunas que **não** estão no modelo UI atual (ex.: `motor.serial_number`, `motor.cliente_id`, `orcamento.desconto`, campos de teste). Podem existir no SQLite “fantasma”, sem uso na aplicação. Alembic tem revision de rebobinamento com corpo `pass` (sem DDL).

---

## 6. Módulos e funcionalidades (como funciona)

### 6.1. Dashboard

- Resumo financeiro: total de orçamentos, faturamento estimado, ticket médio.
- Funil por status (Pendente, Aprovado, Finalizado, Recusado ← mapeia “Reprovado”).
- Últimos 5 orçamentos (somente leitura).
- Fonte: `OrcamentoRepository`.

### 6.2. Clientes

- Form modal: nome*, CNPJ/CPF opcional, telefone (só números, formata BR), endereço em campos separados (todos opcionais).
- Soft delete → `status = Inativo`.
- Card exibe documento, telefone e endereço montado.
- **Sem** validação de unicidade de CPF/CNPJ.

### 6.3. Motores

- Form: cliente (dropdown), **modelo*** (substituiu Equipamento/Tipo na UI), marca*, CV (aceita `,` e normaliza para `.`), RPM, tensão (`110`, `220`, `110/220`, `220/380`), fases, polos, data, problema, foto.
- Soft delete → `is_active = False`.
- Busca por marca/modelo/cliente.
- Aba **Rastreabilidade**: histórico de orçamentos do motor (por `motor_id`).

### 6.4. Tabela de preços

- Aba serviços: CV × fases × polos → preço rebobinagem (CV aceita vírgula).
- Aba peças: nome + preço unitário.
- Toast flutuante customizado (thread + sleep — frágil).

### 6.5. Orçamentos

- Busca de cliente filtra motores; seleção do motor preenche detalhes.
- Switch “Buscar Preço Tabela” puxa rebobinagem da matriz.
- Peças: campo de **busca textual** + dropdown filtrado (seleção automática se só 1 resultado).
- Mão de obra geral: texto livre + valor.
- Persistência: orçamento + itens; edição recria itens.
- Histórico: filtro, mudança de status (menu), PDF, WhatsApp, editar, excluir (hard delete do orçamento + itens).

### 6.6. PDF (`PDFService`)

- Cabeçalho: logo centralizada + dados da empresa (Config) centralizados.
- Dados do cliente: busca por **igualdade de nome** com tabela cliente; preenche CNPJ/CPF, endereço, nº, bairro, cidade, estado, tel se existirem.
- Itens: rebobinar (descrição com fases/marca/modelo/CV/RPM) + peças + mão de obra.
- Nome do arquivo: `Orcamento_{Cliente}_{dd-mm-yyyy}.pdf` (com sufixo do id se já existir).
- Pasta: `orcamentos_emitidos/` via `get_orcamentos_dir()` (`get_app_root()`).
- Assinatura no rodapé: chave Config `empresa_assinatura` (editável em Configurações).

### 6.7. Configurações

- Edita `empresa_nome`, `empresa_linha_1`, `empresa_linha_2`, `empresa_assinatura`.
- Backup manual → `backups/backup_motorcontrol_YYYYMMDD_HHMM.db`.

### 6.8. Empacotamento

```powershell
.\build_exe.ps1
```

Gera `dist/MotorControl.exe`, copia `motorcontrol.db` e `assets/logo.png` para a pasta do dist.

---

## 7. Regras de negócio — documentadas vs aplicadas

| ID / Tema | Docs (03) | Aplicado hoje |
|-----------|-----------|---------------|
| Máquina de estados da OS | Ciclo longo EM_ORCAMENTO→…→FINALIZADA | **Não.** Status livre no orçamento (4 valores). |
| Soft delete | Clientes e motores | **Sim** (cliente por status; motor por is_active). Orçamento é hard delete. |
| Precificação + desconto 15% | Total = serviços + peças − desconto | Total = rebobinação + MO + peças. **Sem desconto** na UI. |
| Ficha de rebobinamento (fio/espiras) | Obrigatória se bobinagem | **Não implementada.** |
| Cliente ↔ Motor | FK cliente_id | **Nome em string** (`Motor.cliente`). |
| Unicidade CPF/CNPJ | Obrigatório + único | Opcional, **sem** unique check. |

---

## 8. Histórico recente do que foi feito (e como)

### 8.1. Evolução por commits (amostra relevante)

| Commit | Tema |
|--------|------|
| `bf3a748`…`aeee1bb` | PDF ReportLab; dashboard base |
| `20054fe`…`ffd65d2` | Modularização orçamento; busca de cliente |
| `12a5d1c` | Layout PDF (RPM, descrição dinâmica) |
| `f20cb89` | Configurações + cabeçalho dinâmico |
| `1caeadc` | Backup manual |
| `0d482a9` / `981be47` | Funil dashboard; rastreabilidade motor |
| `069a042` | CNPJ/CPF, endereço no PDF, busca de peças, logo, higiene, pack |
| `2c53949` | Modelo no lugar de tipo; vírgula no CV; tensão 220/380; PDF centralizado; nome arquivo; fix exclusão motor |

### 8.2. Decisões práticas das últimas iterações

1. **Cliente no PDF sem FK:** resolve por match de nome (mesmo padrão do WhatsApp).
2. **Endereço em campos separados** para bater com o layout do PDF (rua / nº / bairro / cidade / estado).
3. **Tipo de motor legado:** coluna `tipo` permanece no banco; UI grava modelo nela também para não quebrar registros antigos.
4. **Potência:** aceita vírgula na digitação e normaliza para ponto no banco (compatível com tabela de preços).
5. **Higiene:** `.gitignore` reforçado; remoção de build/dist/specs antigos do versionamento; debug WhatsApp removido.
6. **Logo:** gerada e colocada em `assets/logo.png`, incluída no pack.

### 8.3. “Regras” de engenharia usadas no desenvolvimento

- **KISS / YAGNI** citados no PRD — parcialmente seguidos (fotos e WhatsApp fogem do YAGNI original).
- Soft delete em cadastros mestres.
- Snapshot de preços no orçamento (não depende da tabela após emitir).
- Empacotamento one-file + dados ao lado do exe (db, logo).
- Migração “fail-safe” com `try/except` em `ALTER` (simples, mas opaca).

---

## 9. Gaps críticos: PRD × As-Built

| Requisito | Situação | Impacto na reavaliação |
|-----------|----------|------------------------|
| OS com estados | Substituída por Orçamento simplificado | Decidir se o produto é “orçamento-first” ou se OS completa ainda é meta |
| 3 tipos de PDF | Só orçamento | Escopo de documentos incompleto |
| CPF/CNPJ obrigatório/único | Opcional | Compliance / cadastro fiscal |
| Motor com série + FK cliente | String + sem série na UI | Prontuário frágil; renomear cliente quebra vínculo visual |
| Offline 100% | WhatsApp usa rede | Atualizar RNF01 ou isolar feature |
| WAL SQLite | Habilitado (`PRAGMA journal_mode=WAL`) | — |
| Decimal para dinheiro | float | Risco de arredondamento |
| Camada de domínio | Quase vazia | Testabilidade e manutenção |
| Docs 05/13 | Alinhados ao as-built (Fase A) | Manter sincronizados com o código |

---

## 10. Dívidas técnicas (priorizadas)

### Alta

1. **Cliente sem FK** em Motor/Orçamento — matching por nome no PDF/WhatsApp.
2. **SQL e regras na UI** — `orcamento_form` / `orcamento_lista` bypassam repositório.
3. ~~**PDF path relativo**~~ — resolvido na Fase A (`get_orcamentos_dir()`).
4. **Dualidade migration.py × Alembic × entities** — drift de schema.
5. ~~**Assinatura hardcoded**~~ — resolvido na Fase A (`empresa_assinatura` em Config). Defaults de empresa ainda existem como fallback em `ConfigRepository.DEFAULTS`.

### Média

6. Valores monetários em `float`.
7. Sem testes automatizados (há `docs/08`, zero `test_*.py` no repo). WAL habilitado na Fase A.
8. Stubs documentados como planejado (`login_view`, `order_service`, `config.py`) — sem implementação.
9. Toast com thread em preços.
10. Fotos com path absoluto — quebram se a pasta mudar.

### Baixa / higiene

11. Textos residuais PT-PT em alguns diálogos.
12. `contar_por_status` pouco usado vs funil.
13. Colunas fantasma no SQLite nunca usadas pela UI.

---

## 11. Roadmap sugerido para melhoria (reavaliação)

### Fase A — Estabilizar (curto prazo, baixo risco)

- [x] PDF e pasta de emissão via `get_app_root()`.
- [x] Habilitar `PRAGMA journal_mode=WAL`.
- [x] Mover assinatura do PDF para Config.
- [x] Remover stubs vazios ou documentar como “planejado”.
- [x] Atualizar `13_manual_operacao.md` ao fluxo real (cliente → motor → orçamento → PDF).
- [x] Alinhar `05_modelagem_banco_dados.md` às tabelas reais em PT.

### Fase B — Integridade de dados (médio prazo)

- [ ] Introduzir `cliente_id` em Motor (e opcionalmente em Orçamento), com migração de dados por nome.
- [ ] Unificar migração (só Alembic **ou** só migration.py; eliminar o outro).
- [ ] Validação opcional de CPF/CNPJ + unicidade se preenchido.
- [ ] Extrair serviços de domínio: `OrcamentoService`, regras de status.

### Fase C — Produto (médio/longo)

- [ ] Decidir: evoluir Orçamento → OS completa **ou** oficializar orçamento como núcleo e reescrever PRD.
- [ ] PDFs adicionais (entrada / garantia) se ainda forem necessidade de negócio.
- [ ] Backup automático periódico ou ao sair.
- [ ] Testes automatizados mínimos (total do orçamento, match de preço, PDF path).
- [ ] Trocar `float` por `Decimal` em valores.

### Fase D — Escala / operação

- [ ] Usuários e permissões (se a oficina crescer).
- [ ] Número de série / placa como chave de prontuário.
- [ ] Relatórios gerenciais além do dashboard atual.

---

## 12. Como rodar e gerar o executável

### Desenvolvimento

```powershell
cd C:\Projetos\MotorControl
.\.venv\Scripts\Activate.ps1
python main.py
# ou: python -m src.main  (conforme path)
```

### Build

```powershell
.\build_exe.ps1
```

Saída: `dist\MotorControl.exe` (+ `motorcontrol.db` e `assets\logo.png` copiados).

### Dados persistentes em produção

Manter junto do `.exe`: `motorcontrol.db`, pasta `assets\` (logo), pasta `backups\` (gerada), pasta `orcamentos_emitidos\` (gerada ao emitir PDF).

---

## 13. Mapa rápido: docs oficiais × uso

| Arquivo | Uso recomendado agora |
|---------|----------------------|
| `00`–`03`, `02_prd` | Intenção original; **não** use como checklist sem cruzar com este doc |
| `04_arquitetura` | Idealizado; reality check na §4 deste doc |
| `05_modelagem` | As-built em PT (v2.1); legado EN só no final |
| `07` segurança | Conceitos; WAL habilitado; validar backups reais |
| `08` testes | Plano; implementação de testes ainda ausente |
| `09` implantação | Complementar com `build_exe.ps1` |
| `12_as_built` | Resumo curto; detalhes aqui e na revisão do 12 |
| `13_manual` | Fluxo real cliente → motor → orçamento → PDF |
| **`14` (este)** | **Fonte da verdade para reavaliação 2026** |

---

## 14. Conclusão executiva

O MotorControl **está operacional** como sistema de **cadastro + precificação + orçamento + PDF + WhatsApp + backup**, adequado ao uso diário de uma oficina pequena/média em Windows offline (com exceção do WhatsApp).

A distância maior em relação ao PRD de julho/2026 é a **não implementação da OS completa** e a simplificação do domínio (cliente por nome, status livre, um único tipo de PDF). A arquitetura em camadas está **iniciada**, mas a UI ainda concentra regra e persistência.

Para a reavaliação, a decisão estratégica principal é:

> **Oficializar o produto “orçamento-first”** (atualizar PRD/docs) **ou** **investir em OS + estados + FK cliente** para cumprir a visão original.

Sem essa decisão, melhorias técnicas (WAL, Decimal, serviços) ainda valem, mas o roadmap de produto fica ambíguo.

---

*Documento gerado a partir da inspeção do código em `src/`, commits do repositório GitHub e da pasta `docs/` existente.*
