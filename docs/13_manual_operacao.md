# 13 - Manual de Operação (Guia do Usuário)

**Projeto:** MotorControl  
**Versão:** 2.0  
**Data:** 27 de novembro de 2026  

## 1. Objetivo

Instruções para o uso diário na oficina, alinhadas ao sistema **como está hoje**.

## 2. Como iniciar

1. Abra `MotorControl.exe` (pasta `dist` ou atalho na Área de Trabalho).
2. Mantenha na mesma pasta: `motorcontrol.db` e `assets\logo.png` (para PDF com logo).

## 3. Fluxo de trabalho padrão

1. **Clientes** — cadastre o cliente (nome obrigatório). Opcional: CNPJ/CPF, telefone, rua, nº, bairro, cidade, estado.
2. **Motores** — selecione o cliente, informe **modelo**, marca, potência (pode usar vírgula, ex.: `1,5`), tensão, fases, polos, problema e foto se quiser.
3. **Preços** — mantenha a tabela de rebobinagem (CV × fases × polos) e o catálogo de peças.
4. **Orçamentos** — busque o cliente, escolha o motor, use o preço de tabela se desejar, inclua peças (há busca por nome) e mão de obra extra.
5. **Salvar** — o sistema grava o orçamento; você pode gerar o **PDF** e enviar pelo **WhatsApp**.
6. **Histórico / Rastreabilidade** — na aba de motores, consulte orçamentos anteriores daquele equipamento; em Orçamentos, altere status (Pendente, Aprovado, Reprovado, Finalizado).

## 4. PDF

- Cabeçalho com logo e dados da empresa (editáveis em **Configurações**).
- Se o nome do cliente do orçamento for igual ao cadastro, o PDF preenche CNPJ/CPF, endereço e telefone.
- Arquivo salvo em `orcamentos_emitidos` com nome: `Orcamento_NomeDoCliente_dd-mm-aaaa.pdf`.

## 5. Backup

Em **Configurações** → **Gerar Backup do Sistema**. A cópia vai para a pasta `backups`.

## 6. Observações

- Não existe tela de login nesta versão.
- Não há “Ordem de Serviço” separada: o fluxo principal é o **Orçamento**.
- Detalhes técnicos e limitações: ver `14_estado_atual_reeavaliacao.md`.
