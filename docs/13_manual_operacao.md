# 13 - Manual de Operação (Guia do Usuário)

**Projeto:** MotorControl  
**Versão:** 2.2  
**Data:** 30 de novembro de 2026  

## 1. Objetivo

Instruções para o uso diário na oficina, alinhadas ao sistema **como está hoje**.

## 2. Como iniciar

1. Abra `MotorControl.exe` (pasta `dist` ou atalho na Área de Trabalho).
2. Mantenha na mesma pasta do executável: `motorcontrol.db` e `assets\logo.png` (para PDF com logo).
3. Pastas geradas automaticamente ao lado do app: `backups\` e `orcamentos_emitidos\`.

## 3. Fluxo de trabalho padrão

Ordem recomendada no dia a dia:

```
Cliente → Motor → Orçamento → PDF (e opcionalmente WhatsApp)
```

1. **Clientes** — cadastre o cliente (nome obrigatório). Opcional: CNPJ/CPF, telefone, rua, nº, bairro, cidade, estado.
2. **Motores** — selecione o cliente, informe **modelo**, marca, potência (pode usar vírgula, ex.: `1,5`), tensão, fases, polos, problema e foto se quiser.
3. **Preços** (quando necessário) — mantenha a tabela de rebobinagem (CV × fases × polos) e o catálogo de peças.
4. **Orçamentos** — busque o cliente, escolha o motor. **Rebobinamento é opcional** (ex.: só trocar rolamentos): deixe o valor em `0,00` ou não ligue o switch de preço da tabela. Inclua peças e/ou mão de obra; salve.
5. **PDF** — no histórico, gere o PDF; opcionalmente abra o WhatsApp. O PDF sempre traz o bloco **Dados do motor**, mesmo sem rebobinamento.
6. **Status / rastreabilidade** — em Orçamentos, altere status (Pendente, Aprovado, Reprovado, Finalizado). Na aba de motores, consulte o histórico daquele equipamento.

## 4. PDF

- Cabeçalho com logo e dados da empresa (editáveis em **Configurações**).
- Bloco **Dados do motor** (marca, modelo, potência, tensão, fases, polos, RPM) — sempre, se o motor existir.
- Linha de rebobinamento só aparece se o valor for maior que zero.
- Assinatura do rodapé também vem de **Configurações** (campo *Assinatura no PDF*).
- Se o nome do cliente do orçamento for igual ao cadastro, o PDF preenche CNPJ/CPF, endereço e telefone.
- Arquivo salvo em `orcamentos_emitidos\` (sempre ao lado do app / `.exe`), com nome: `Orcamento_NomeDoCliente_dd-mm-aaaa.pdf`.

## 5. Configurações e backup

Em **Configurações**:

- Edite nome da empresa, linhas do cabeçalho e assinatura do PDF.
- Use **Gerar Backup do Sistema** para copiar o banco para a pasta `backups\`.

## 6. Observações

- Não existe tela de login nesta versão.
- Produto **orçamento-first**: não há “Ordem de Serviço” completa no escopo ativo.
- Detalhes técnicos: ver `14_estado_atual_reeavaliacao.md`.
