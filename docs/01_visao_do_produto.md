# 01 - Visão do Produto

**Projeto:** MotorControl  
**Versão:** 1.1  
**Data:** 30 de novembro de 2026  
**(v1.0 original: 01 de julho de 2026)**

## 1. Objetivo
O objetivo deste documento é definir o direcionamento estratégico, a proposta de valor e o posicionamento de mercado do MotorControl. Ele alinha a visão técnica com os objetivos de negócio, garantindo que o software resolva problemas reais dos usuários finais de forma eficiente.

## 2. Escopo
Este documento detalha o perfil dos usuários (personas), os problemas que o produto resolve, a declaração de posicionamento do produto e os principais recursos de alto nível (recursos macro), sem entrar em especificações técnicas de código.

> **Decisão de produto (2026-11-30):** o MotorControl é **orçamento-first**. O fluxo oficial é cliente → motor → orçamento → PDF. Ordem de Serviço completa fica **fora do escopo ativo** (futuro condicional). Fonte operacional: `14_estado_atual_reeavaliacao.md`.

---

## 3. Conteúdo Principal

### 3.1. Declaração de Posicionamento do Produto
Para pequenas oficinas de manutenção de motores elétricos, que sofrem com a desorganização de orçamentos em papel e perda de histórico de manutenções, o **MotorControl** é um software desktop **orçamento-first** que centraliza cadastro de clientes/motores, precificação e emissão de orçamento em PDF. Ao contrário de planilhas complexas ou sistemas ERP genéricos e caros baseados na nuvem, nosso produto oferece uma interface simples, funcionamento offline nas funções core e campos específicos para o ecossistema de motores elétricos.

### 3.2. Personas (Usuários-Alvo)

#### Persona 1: Seu Roberto (Dono da Oficina / Gestor)
* **Perfil:** 52 anos, técnico eletromecânico veterano e proprietário do negócio.
* **Comportamento:** Passa o dia atendendo clientes, precificando serviços e cobrando prazos dos mecânicos. Prefere ferramentas visuais rápidas e não gosta de digitar textos longos.
* **Dores:** Perde dinheiro por esquecer de cobrar peças usadas; não sabe o histórico de um motor que já quebrou três vezes; tem dificuldade em dar prazos assertivos aos clientes.

#### Persona 2: Lucas (Mecânico / Rebobinador)
* **Perfil:** 26 anos, focado no trabalho manual na bancada de testes e rebobinamento.
* **Comportamento:** Pragmático, trabalha com as mãos sujas de graxa/verniz. Quer apenas ver o que precisa ser feito e registrar que terminou.
* **Dores:** Perde tempo procurando o papel da Ordem de Serviço na oficina; esquece quais os dados nominais da placa do motor e precisa ir até o motor coletar as informações várias vezes.

### 3.3. Matriz de Problemas e Soluções

| Problema do Cliente | Solução do MotorControl | Princípio Aplicado |
| :--- | :--- | :--- |
| Perda de orçamentos em papel ou rasuras por graxa. | Centralização digital de orçamentos com busca por cliente/motor e PDF. | **KISS** (Fácil substituição do papel). |
| Esquecimento de dados da placa do motor no orçamento (mesmo sem rebobinar). | Cadastro do motor e bloco de dados no PDF, independente de rebobinamento. | **DRY** (Não repetir a coleta de dados). |
| Falta de clareza no status do serviço para o cliente que liga cobrando. | Status do orçamento (Pendente, Aprovado, Reprovado, Finalizado) + dashboard. | Alta Coesão (Interface focada no fluxo real da oficina). |

### 3.4. Recursos Macro (Épicos) — escopo ativo
* **EP01 - Gestão de Cadastros:** Clientes e Motores (fornecedores fora do escopo ativo).
* **EP02 - Orçamentos:** Montagem (peças, mão de obra, rebobinamento **opcional**), status e PDF.
* **EP03 - Histórico do Motor:** Rastreabilidade de orçamentos por motor.
* **EP04 - Configuração e Backup:** Cabeçalho/assinatura da empresa + backup manual do SQLite.

### 3.5. Fora do escopo ativo (futuro condicional)
* Ordem de Serviço completa com máquina de estados longa.
* PDFs de comprovante de entrada e termo de garantia.
* Login / permissões; número de série como chave de prontuário.

---

## 4. Boas Práticas
* **Foco na Usabilidade:** Como a Persona 2 (Lucas) trabalha em ambiente fabril/oficina, a interface do Flet deve ter fontes legíveis, botões grandes e inputs fáceis de navegar via teclado.
* **Garantia de Evolução:** Manter as entidades separadas por contexto comercial para facilitar se, no futuro, o cadastro de motores precisar virar um microsserviço ou API externa.

## 5. Observações
O foco inicial do produto é **sanar a dor operacional**. Não tentaremos criar módulos complexos de emissão de NF-e ou integrações contábeis nesta fase (Respeitando estritamente o princípio **YAGNI**).

## 6. Possíveis Melhorias Futuras
* Módulo de envio automático de alertas de "Motor Pronto" via WhatsApp (quando houver conexão à internet disponível).
* Banco de dados global compartilhado de esquemas de bobinagem (uma biblioteca de dados de motores de fábrica).

## 7. Dependências com Outros Documentos
* **Depende de:** `00 - Project Charter` (validação de escopo) e `00A - Glossário` (uso dos termos corretos).
* **É pré-requisito para:** `02 - Product Requirements Document (PRD)` (onde os Épicos virarão requisitos funcionais detalhados).
