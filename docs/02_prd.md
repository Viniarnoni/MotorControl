# 02 - Product Requirements Document (PRD)

**Projeto:** MotorControl  
**Versão:** 1.1  
**Data:** 30 de novembro de 2026  
**(v1.0 original: 01 de julho de 2026)**

## 1. Objetivo
Especificar os requisitos do MotorControl alinhados à decisão **orçamento-first**. Para o estado real da implementação, cruzar sempre com `14_estado_atual_reeavaliacao.md`.

## 2. Escopo
Capacidades ativas: cadastros (cliente/motor), tabela de preços, orçamento (peças, mão de obra, rebobinamento opcional), PDF de orçamento, status, WhatsApp opcional, config e backup manual.

**Fora do escopo ativo (futuro condicional):** OS completa com máquina de estados, PDFs de entrada/garantia, login/permissões, série como chave de prontuário.

> A seção 3.1 abaixo é o **contrato atual**. Requisitos da v1.0 ligados só a OS completa foram rebaixados para a seção 3.3.

---

## 3. Conteúdo Principal

### 3.1. Requisitos Funcionais — escopo ativo (RF)

#### Módulo 01: Cadastros Base
* **RF01 - Cadastro de Clientes:**
    * **Descrição:** Criar, ler, atualizar e desativar (soft delete) clientes.
    * **Campos:** Nome (obrigatório); CNPJ/CPF, telefone, endereço (rua/nº/bairro/cidade/estado) opcionais.
    * **Nota:** Unicidade/validação fiscal de CPF/CNPJ não é obrigatória no escopo ativo.
* **RF02 - Cadastro de Motores:**
    * **Descrição:** Registrar motores vinculados a um cliente (hoje por **nome**; FK `cliente_id` é melhoria da Fase B).
    * **Campos principais:** Cliente, marca, modelo, potência (CV), tensão, fases, polos, RPM, problema, foto opcional.
    * **Regra:** Orçamento exige motor cadastrado; os dados do motor devem aparecer no PDF mesmo sem rebobinamento.

#### Módulo 02: Orçamentos (núcleo do produto)
* **RF03 - Montagem de Orçamento:**
    * **Descrição:** Montar orçamento a partir de um motor cadastrado.
    * **Itens:** Peças (catálogo), mão de obra livre (descrição + valor), rebobinamento **opcional** (tabela ou valor manual).
    * **Aceite:** É válido um orçamento só com peças e/ou mão de obra (ex.: troca de 2 rolamentos), **sem** linha de rebobinamento.
    * **Cálculo:** Total = rebobinamento + mão de obra + peças (rebobinamento pode ser 0).
* **RF04 - Status do Orçamento:**
    * **Estados:** `Pendente` | `Aprovado` | `Reprovado` | `Finalizado` (alteração livre na UI; sem máquina de estados rígida).
* **RF05 - Tabela de Preços:**
    * Matriz de rebobinagem (CV × fases × polos) e catálogo de peças.

#### Módulo 03: Histórico e PDF
* **RF06 - Rastreabilidade do Motor:**
    * Histórico de orçamentos do motor (por `motor_id`).
* **RF07 - PDF de Orçamento:**
    * Cabeçalho da empresa, dados do cliente (match por nome), **bloco de dados do motor** (sempre), itens (rebobinamento só se valor > 0), peças, mão de obra, total e assinatura configurável.

### 3.2. Requisitos Não Funcionais (RNF)

| Identificador | Categoria | Descrição do Requisito | Métrica/Critério de Sucesso |
| :--- | :--- | :--- | :--- |
| **RNF01** | Arquitetura | Operação 100% Autônoma e Offline. | Não deve haver nenhuma chamada de rede externa (Internet) para as funções core do app. |
| **RNF02** | Desempenho | Tempo de resposta de consultas locais. | Buscas por número de série ou nome de cliente devem levar menos de 500ms em bases com até 20.000 registros. |
| **RNF03** | Confiabilidade | Resiliência contra quedas de energia (muito comuns em ambientes industriais/oficinas). | Uso obrigatório do mecanismo de Write-Ahead Logging (WAL) do SQLite para garantir transações ACID intactas. |
| **RNF04** | Portabilidade | Distribuição simplificada sem instaladores complexos. | O arquivo compilado pelo PyInstaller deve rodar diretamente via clique duplo em sistemas Windows 10/11 sem dependências externas. |
| **RNF05** | Interface | Adaptabilidade de Tela. | A interface construída em Flet deve se auto-ajustar perfeitamente para a resolução mínima de 1366x768 pixels. |

### 3.3. Requisitos da v1.0 rebaixados (futuro condicional)

Não implementar no roadmap ativo:

* Abertura de OS com estados `EM_ORCAMENTO` → … → `FINALIZADA_ENTREGUE`.
* CPF/CNPJ obrigatório e único; número de série como chave.
* PDFs de comprovante de entrada e termo de garantia.
* Ficha técnica obrigatória de bobinagem (fio/espiras) antes da manutenção.

---

## 4. Boas Práticas
* **Campos Sanitizados:** Todos os campos de texto devem passar por trim automático (remoção de espaços extras no início e fim) antes de salvar no banco de dados.
* **Tratamento de Exceções Base:** Falhas de gravação no banco (ex: disco cheio) devem ser capturadas na camada de persistência e exibidas de forma amigável ao usuário (Snackbar ou Diálogo com mensagem clara), nunca quebrando a aplicação (Crash).

## 5. Observações
* Seguindo o princípio **YAGNI**, os cadastros não terão fotos ou anexos pesados de arquivos nesta primeira fase para evitar o crescimento descontrolado do tamanho do arquivo SQLite e manter backups simples.
* Campos numéricos de moeda devem sempre adotar precisão decimal fixa de duas casas para evitar erros de arredondamento de ponto flutuante comuns em Python puro.

## 6. Possíveis Melhorias Futuras
* Implementação de níveis de permissão de acesso simples (Administrador vs Mecânico) caso a oficina contrate mais funcionários no futuro.
* Mecanismo automático de backup zipado do arquivo `.db` do SQLite ao fechar o sistema.

## 7. Dependências com Outros Documentos
* **Depende de:** `01 - Visão do Produto` (para validação dos módulos base e personas).
* **É pré-requisito para:** `03 - Regras de Negócio` (onde validaremos o comportamento fino de transição de status) e `05 - Modelagem do Banco de Dados` (onde os campos e tipos definidos aqui virarão colunas físicos).
