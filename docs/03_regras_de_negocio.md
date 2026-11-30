# 03 - Regras de Negócio (RN)

**Projeto:** MotorControl  
**Versão:** 1.1  
**Data:** 30 de novembro de 2026  
**(v1.0 original: 01 de julho de 2026)**

## 1. Objetivo
Definir as políticas e cálculos que o software deve cumprir no modelo **orçamento-first**. Cruzar com `14_estado_atual_reeavaliacao.md`.

## 2. Conteúdo Principal — regras ativas

* **RN01 - Status do Orçamento:** Valores válidos: `Pendente`, `Aprovado`, `Reprovado`, `Finalizado`. Alteração livre na UI (sem máquina de estados rígida de OS).
* **RN02 - Soft Delete:** Clientes (`status='Inativo'`) e motores (`is_active=False`) não são apagados fisicamente. Orçamento usa hard delete (orçamento + itens).
* **RN03 - Precificação do Orçamento:**  
  `valor_total = valor_rebobinamento + valor_mao_de_obra + valor_pecas`.  
  Rebobinamento pode ser **0**. Não há desconto na UI atual.
* **RN04 - Rebobinamento opcional:** Incluir rebobinamento não é obrigatório para salvar/emitir orçamento. Dados do motor (modelo, potência, tensão, fases, polos, etc.) entram no orçamento/PDF pelo vínculo com o motor cadastrado.
* **RN05 - Conteúdo mínimo do orçamento:** Exige motor selecionado e ao menos um de: peças, mão de obra > 0 ou rebobinamento > 0.

## 3. Regras da v1.0 rebaixadas (futuro condicional)

* Máquina de estados completa da OS.
* Desconto máximo de 15%.
* Ficha técnica obrigatória de bobinagem (fio/espiras/passo) antes da manutenção.
