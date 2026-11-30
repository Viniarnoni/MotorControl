# 08 - Plano de Testes

**Projeto:** MotorControl  
**Versão:** 1.1  
**Data:** 30 de novembro de 2026  

## 1. Objetivo
O objetivo deste documento é formalizar a estratégia, o escopo, os cenários e os critérios de aceitação para os testes de software do MotorControl. Ele garante que o sistema seja entregue livre de regressões, com cálculos exatos e resiliente a falhas locais de infraestrutura.

## 2. Escopo
Este plano cobre os Testes Unitários da camada de negócio, Testes de Integração com a persistência e relatórios, e os Testes de Caixa Preta/Interface (UI) baseados nas personas descritas.

**Estado atual (Fase C):** existe suíte mínima automatizada em `tests/` (pytest). Os cenários CT01–CT03 abaixo são legado do PRD (OS/desconto) e **não** refletem o produto orçamento-first; permanecem como histórico.

---

## 3. Conteúdo Principal

### 3.1. Estratégia de Testes

| Nível de Teste | Ferramenta | Foco Principal | Responsável |
| :--- | :--- | :--- | :--- |
| **Unitário** | `pytest` | Cálculo monetário (`Decimal`), match de preço, paths, backup. | Desenvolvedor |
| **Integração** | `pytest` | (Futuro) SQLModel + SQLite temporário; PDF ReportLab. | Desenvolvedor |
| **Sistema / E2E** | Manual / Flet | Fluxo cliente → motor → orçamento → PDF. | QA / PO |

### 3.2. Suíte mínima implementada (Fase C)

Rodar a partir da raiz do repositório:

```powershell
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m pytest tests -q
```

| Arquivo | O que cobre |
| :--- | :--- |
| `tests/test_orcamento_total.py` | `Orcamento.calcular_total()` com `Decimal` (inclui caso 0.1+0.2). |
| `tests/test_preco_match.py` | Match CV×fases×polos (vírgula/ponto) + `parse_money`. |
| `tests/test_pdf_path.py` | `get_orcamentos_dir()` e `_nome_arquivo_seguro`. |
| `tests/test_backup_service.py` | Cópia do `.db`, etiqueta `saida`, falha sem banco. |

### 3.3. Cenários legados do PRD (não automatizados / fora do escopo ativo)

#### CT01: Validação do Limite de Desconto (Regra RN03)
*Histórico — desconto não existe no as-built orçamento-first.*

#### CT02: Transição Inválida de Status da OS (Regra RN01)
*Histórico — OS completa fora do escopo ativo; status de orçamento é livre entre Pendente/Aprovado/Reprovado/Finalizado.*

#### CT03: Resiliência contra Queda Abrupta de Energia (Requisito RNF03)
* **Objetivo:** Validar a eficácia do modo WAL do SQLite em ambiente hostil de oficina.
* **Ação:** Iniciar uma transação pesada de gravação e forçar o encerramento do processo do Python (Kill Process / Simulação de queda de energia).
* **Resultado Esperado:** Ao reabrir o sistema, o arquivo `.db` deve estar íntegro, revertendo a transação incompleta para o último estado estável sem corromper o banco de dados.
* **Nota:** WAL está habilitado; este CT permanece manual / eventual.

---

## 4. Critérios de Aceite para Liberação (Go/No-Go)
* **Suíte mínima:** `pytest tests` verde na máquina de desenvolvimento / CI.
* **Bugs Críticos:** Zero bugs de severidade "Blocker" ou "Critical" abertos (ex: erro de cálculo financeiro ou crash que fecha a tela sozinho).
* **Portabilidade:** O executável compilado pelo PyInstaller deve abrir e executar todas as funções core em uma máquina limpa com Windows 10 (sem Python instalado).
* **Cobertura 80% em services:** meta aspiracional do plano original; **não** é gate atual — a Fase C priorizou casos baratos e estáveis.

## 5. Observações
Por se tratar de um sistema puramente offline, testes de carga com milhares de usuários simultâneos ou testes de latência de rede estão fora do escopo deste projeto (**Princípio YAGNI**).

## 6. Possíveis Melhorias Futuras
* Testes de integração com SQLite temporário para `OrcamentoService.salvar`.
* Automatização dos testes de interface (E2E) se o Flet oferecer caminho estável.

## 7. Dependências com Outros Documentos
* **Unifica critérios de:** `02 - PRD` (requisitos de qualidade) e `03 - Regras de Negócio` (regras a serem testadas) — cruzar com `14` (as-built).
* **É pré-requisito para:** `09 - Plano de Implantação` (só implantamos após aprovação nos testes).
