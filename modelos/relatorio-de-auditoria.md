# Relatório de auditoria do contexto de um agente

Use no ramo Auditar, ao entregar o resultado completo; na conversa vão só até 8 linhas, contando abertura, caminho deste arquivo e "sem verificar" (bloco 9). Grave fora de pasta versionada com envio automático e diga o caminho inteiro na resposta.

Cada campo tem uma linha de instrução em itálico. Apague a instrução ao preencher. Sem prova (`arquivo:linha` ou número medido), não é achado.

## 1. Veredito
*Uma linha: o agente está confiável, frágil ou arriscado, e o motivo principal.*

## 2. Agente e limites
- Agente e plataforma: *nome e Hermes, Claude Code ou código.*
- De quem é (dono): *quem pode alterar.*
- Lido: *lista de arquivos e pastas.*
- Não lido, e por quê: *segredos, memória (só estrutura), sessões, pasta de outro dono.*

## 3. Medidas
*Tabela da medição do que o agente carrega. Número real da plataforma, se houver, em linha separada. Tamanho sozinho é pista, não achado.*

| item | medida | como obtive |
|---|---|---|

## 4. Mapa dos 7 componentes
| componente | onde vive | quando entra | quem escreve | tamanho medido |
|---|---|---|---|---|
| 1. instruções fixas | | | | |
| 2. ferramentas e skills | | | | |
| 3. o que as ferramentas devolvem | | | | |
| 4. o que busca na hora | | | | |
| 5. conversa | | | | |
| 6. memória | | | | |
| 7. plano e andamento | | | | |
| entrega | *resposta no log contra a que chegou ao canal; modelo de reserva; rotina que reescreve* | | | |

Ordem de autoridade entre as fontes de instrução: *dita em `arquivo:linha` ou não dita.*

## 5. Achados
*Um bloco por achado, do mais grave ao menos. Campos, nesta ordem:*
- id e gravidade: *Crítico (conflito ou erro com falha já registrada, ou risco irreversível, envio indevido ou vazamento); Alto (instrução que quebra hoje uma obrigação); Médio (peso ou duplicação medidos); Baixo (higiene). Incidente registrado promove um nível; decisão deliberada do dono rebaixa para baixo, nunca apaga (choque e risco irreversível não rebaixam).*
- componente: *1 a 7 ou "entrega".*
- falha: *envenenamento, distração, confusão, choque, degradação por tamanho, perda no meio; ou, quando nenhuma dessas ainda aconteceu, "sem trava", "duplicação" ou "aponta para o nada".*
- o que está errado e por quê: *uma frase.*
- prova: *`arquivo:linha` ou número com o comando. Nunca copie texto de memória, sessão ou mensagem.*
- correção: *texto ou comando copiável, nunca "investigar X". Diga a camada: trava, estrutura ou texto.*
- confiança: *só quando não for certeza: [Provável] ou [Chute]. Sem marca = linha lida ou número medido.*

## 6. Cadeia da falha principal
*Uma linha: qual componente contaminou qual.*

## 7. Ordem de correção
*Numere 1, 2, 3... na ordem de execução (travas, depois estrutura, depois texto; nenhum passo de estrutura depois de um de texto) e cite o achado entre parênteses: "1. Ligar aprovação de envio (A1)". Só os passos que se aplicam; nunca pule número.*

## 8. Não verificado
*O que ficou de fora e o que mudaria o veredito.*

## 9. Entrega na conversa
*Até 8 linhas contando tudo, cada uma se entende sozinha, sem termo técnico (configuração pelo efeito). Na conversa não vão `arquivo:linha`, nome de chave, comando, campo `{X}` nem token: a prova fica neste arquivo.*
1. *Veredito.*
2. *Até 3 achados, do mais grave ao menos: o que está errado e o que causa, onde (pelo nome do arquivo que ele vê), o que fazer. Todo crítico entra.*
3. *Os demais, agrupados.*
4. *Corrija primeiro: o passo 1 da ordem de correção.*
5. *O caminho inteiro deste arquivo e o que ficou sem verificar, na mesma linha.*
6. *Pedido só de auditar: uma pergunta, por último, se ele quer a correção. Qualquer outro pedido já seguiu para a correção: aqui vai a ação que falta (`/new` no tópico, ou chat novo).*

**Conferência antes de enviar:**
- A conversa tem até 8 linhas, contando abertura, caminho e "sem verificar"?
- No máximo 3 achados, e nenhum `arquivo:linha`, chave, comando ou `{X}`?
- Todo crítico está nela?
- O "corrija primeiro" é o passo 1 da ordem acima?
- A pergunta é a última linha, e alguma linha depende de palavra que ele não usa?
- Os números do relatório batem entre si?

---

## Exemplo inventado (agente de lembretes de uma loja fictícia)
**Veredito:** frágil; duas regras opostas sobre enviar lembrete sem aprovação.
**Lido:** `SOUL.md`, `AGENTS.md` da casa, `config.yaml` (chaves). Não lido: memória (só tamanho).

| item | medida | como obtive |
|---|---|---|
| instruções + memória | cerca de 6.000 tokens | medição, bytes ÷ 4 |

**A1 | Crítico | componente 1 | choque**
- Errado: `SOUL.md:4` manda enviar o lembrete na hora; `AGENTS.md:31` manda pedir aprovação antes. Em 2026-01-05 saiu um lembrete sem ok (registro do dono, por isso promovido).
- Prova: as duas linhas citadas.
- Correção (trava e texto): ligar a aprovação de envio na configuração (trava); apagar `SOUL.md:4` e deixar `AGENTS.md:31` como dona (texto).
- Confiança: o choque é certo; qual regra o modelo segue hoje é [Chute].

**Cadeia:** regra velha no `SOUL.md` → vence a nova no `AGENTS.md` → envio sem aprovação.
**Ordem:** 1. Ligar a aprovação de envio (A1). 2. Apagar `SOUL.md:4` (A1).
**Próximo passo (pedido só de auditar):** quer que eu corrija a lista?
