# Falhas de contexto: diagnóstico, sinais e correção

Para nomear o que deu errado no contexto de um agente e achar a correção. Leia quando o agente errar ("esquece", "ignora a regra", "se perde", "insiste no erro") ou quando um achado de auditoria precisar do nome da falha.
Cobre envenenamento, distração, confusão, choque, degradação por tamanho e perda no meio, mais os 5 padrões de arquitetura. Tudo aqui é só leitura: das conversas e da memória, conte e aponte `arquivo:linha`; nunca copie o texto.

**Índice**
1. Diagnóstico em 4 perguntas (definição operacional e teste)
2. Testes de separação
3. Sinais e correção por falha (Hermes e Claude Code)
4. Mapa falha → estratégia
5. Os 5 padrões de arquitetura
6. O agente fez X → falha provável → onde olhar
7. O que não repetir como fato

## 1. Diagnóstico em 4 perguntas

Faça as perguntas nesta ordem sobre o item de contexto suspeito (síntese da skill a partir de Breunig 1 e Murat; nenhuma fonte entrega pronto, use como roteiro, não como medida).

| Pergunta | Se sim | Teste que confirma |
|---|---|---|
| 1. O item é falso (ou ficou falso) e o agente o trata como verdade? | **envenenamento** (poisoning) | Remoção: tirar o item e refazer o pedido resolve. |
| 2. O item é verdadeiro e pertinente, mas existe outro item pertinente que não dá para obedecer junto? | **choque** (clash) | Par: escreva a regra A e a regra B lado a lado; se não dá para cumprir as duas, é choque. Tirar uma resolve; escolher qual exige precedência escrita. |
| 3. O item não pertence a esta tarefa (ferramenta que não serve, trecho de outro assunto, requisito de outra tarefa) e foi usado? | **confusão** (confusion) | Remoção: tirar o item melhora ou não muda nada, sem decidir nada sobre outro item. |
| 4. Nenhum item é culpado e a qualidade cai com o volume (curto passa, longo falha; repete ações do histórico)? | **distração** (distraction) ou **degradação por tamanho** (context rot) | Tamanho: mesmo pedido com contexto curto e com contexto longo (seção 2). |

Desempate (decisão da skill):
- Versão velha contra versão nova de uma regra: choque, porque as duas já valeram no seu escopo. Regra errada desde o início: envenenamento.
- Requisitos de duas tarefas misturados: confusão se um deles não serve à tarefa atual; choque se os dois servem e são incompatíveis.
- Erro do próprio agente num turno antigo, reaproveitado depois: envenenamento.
- "Instrução conflitante" é choque, não confusão. A skill adota "confusão = o item não pertence à tarefa" porque é o único critério que o teste de remoção separa do choque (Breunig 1 chama de choque o que "conflita diretamente"; Murat define confusão como tarefa errada).
- Instrução que some depois da compactação não é choque nem envenenamento: é perda. Corrige-se pondo a regra num arquivo que a plataforma relê, não com precedência (Claude Code, doc memory).
- Ordem de custo da correção, da mais barata à mais cara: confusão (tirar o item) < envenenamento (cortar ou sessão nova) < choque (decidir quem manda e deixar uma fonte) < distração (comprimir ou isolar) (síntese da skill).

## 2. Testes de separação

| Teste | Como fazer | Como ler |
|---|---|---|
| Texto ou tamanho? | Rode a mesma instrução numa sessão nova, com contexto curto. | Falha também com contexto curto: o problema é o texto da instrução, não o tamanho (Murat). Corrija a instrução antes de mexer em compressão. |
| Linha de base | Rode o mesmo caso várias vezes antes de concluir; nunca diagnostique por uma execução ruim (Murat). | Só chame de degradação uma queda que se repete e acompanha o crescimento do contexto. |
| Remoção | Tire um item por vez (ferramenta, arquivo, trecho de memória) e repita. | Melhora sem decidir mais nada: confusão. Melhora porque o item era falso: envenenamento. |
| Par | Liste, para a ação suspeita, o que cada fonte de instrução manda. | Duas ordens opostas sobre a mesma ação: choque. Uma só ordem: procure outra falha. |
| Posição | Mesma regra no começo, no meio e no fim do arquivo ou da conversa. | Só falha no meio: perda no meio. Falha em todas: texto ou choque. |
| Repetição | No choque entre documentos, repita a mesma pergunta pelo menos 3 vezes. | Resposta plausível que muda de execução para execução é choque silencioso, não erro aleatório (Murat). |

## 3. Sinais e correção por falha

Hermes: perfil em `<perfil>/`; banco `state.db` aberto só leitura (`file:...?mode=ro`), só contagens e nomes de coluna, nunca o texto das mensagens (código do Hermes v0.23.6; confira na sua versão, e onde a doc e o código discordam vale o código). Claude Code: `/context`, transcrição `.jsonl` da sessão (formato não documentado; campos podem mudar entre versões, trate campo ausente), doc oficial (conferido na 2.1.312). Quem roda as consultas é a skill; ao dono vai só a conclusão em frase curta.

### 3.1 Envenenamento
Erro (alucinação, resultado ruim de ferramenta, inferência errada) entra no contexto e é citado de novo (Breunig 1). Grave porque o agente itera sobre a própria saída (vídeo). Vetores: resultado de ferramenta, documento buscado, resumo gerado pelo próprio modelo (Murat), memória gravada pelo agente.

| O que olhar | Sinal de problema | Correção |
|---|---|---|
| Hermes: mesma ferramenta repetida com erro na mesma sessão | Contagem por `tool_name` alta numa sessão; contagem de resultados com o mesmo marcador de erro | `/new` no tópico; regra no `AGENTS.md` da casa com a ferramenta certa para o caso |
| Hermes: revisão em segundo plano | Linhas "Background review complete ... result=memory\|skill" no `logs/agent.log`; `memories/MEMORY.md` ou `skills/` mudados sem pedido | Apagar a entrada errada; propor `memory.write_approval` e `skills.write_approval` ligados (o dono decide) (Hermes, background_review.py) |
| Hermes ou Claude Code: afirmação negativa virou regra | Memória ou skill dizendo "X não funciona", "X desconectado", "falta login" | Trocar pela correção (comando ou configuração), conferida na fonte; a constatação velha endurece em recusa (Hermes, background_review.py) |
| Claude Code: correção repetida sem resultado | Terceira correção do mesmo ponto na mesma sessão | `/clear` e pedido novo que já traga o que se aprendeu (Claude Code, doc best-practices); erro gravado em memória: editar pelo `/memory` |
| Resumo ou memória citados como fato | Resumo automático ou nota do agente usados como prova ("já fiz X") | Conferir na fonte antes de repetir; marcar origem e data (ECC) |

Regras da correção:
- Corte antes do ponto onde o erro entrou; não corrija por cima. Ache o primeiro turno com o erro, recomece de antes dele só com fontes conferidas e registre o que foi rejeitado (Murat). Na prática: sessão nova (`/new` no Hermes, `/clear` ou chat novo no Claude Code) com um resumo limpo.
- Valide o que vem de fora (resultado de ferramenta externa, página, documento) antes de reaproveitar ou gravar em memória (vídeo; ECC).
- O erro fica visível até ser corrigido; depois sai. Não deixe dez passos de depuração sem saída na conversa quando só a solução importa (vídeo). A skill adota essa regra entre "manter o erro" e "podar" porque o agente precisa do erro para não repeti-lo e não precisa dele depois.

### 3.2 Distração e degradação por tamanho
Distração: o contexto fica tão longo que o agente repete ações do histórico em vez de planejar (Breunig 1; o "esquece o treino" é interpretação do autor). Degradação por tamanho: em todos os modelos testados o desempenho cai conforme a entrada cresce, mesmo com a tarefa igual (Chroma). Trecho do mesmo assunto que quase responde (distrator) piora mais que conteúdo irrelevante (Chroma).

| O que olhar | Sinal de problema | Correção |
|---|---|---|
| Hermes: ações repetidas | Mesma chamada de ferramenta idêntica 3 ou mais vezes na mesma sessão (contagem por sessão; 3 é ponto de partida) | Sessão nova com resumo do trecho velho; rever o limiar de compressão |
| Hermes: a compressão rodou? | Mensagens com `compacted=1`, resumo com `_compressed_summary=1`; log "Context compression triggered"; colunas `compression_*` em `sessions` | Se nunca roda, a defesa é `/new`; baixar o limiar só com sintoma medido |
| Hermes: compressão sem modelo | `compression_fallback_streak` acima de 0 ou log "Summary generation failed" | O resumo de reserva declara estado e decisões perdidos: reconfirme o plano com o dono ou recomece (Hermes, context_compressor.py) |
| Claude Code: peso das mensagens | `/context` com Messages grande e pouco espaço livre; `context_window.used_percentage` alto na barra de status | `/clear` entre tarefas; `/compact <o que preservar>` numa pausa natural |
| Claude Code: compactações na sessão | Linhas `compact_boundary` na transcrição; duas ou mais na mesma sessão | Tarefas menores por sessão; subagente para leitura pesada |
| Resultado enorme de ferramenta | Listagem ou página inteira entrando no histórico | Filtrar ou resumir antes de entrar; saída grande vai para arquivo e volta o caminho |

Correção geral: resumir e cortar mesmo com janela grande sobrando (vídeo; Breunig 2). Não há limiar universal de início da queda: as fontes dão números que se contradizem e não são medidos no seu agente (Murat; Chroma). Use o limiar real da plataforma como ponto de partida e meça.

### 3.3 Confusão
Item que não pertence à tarefa é usado e piora a resposta (Breunig 1). Caso típico: ferramentas demais ou parecidas; num modelo pequeno, tirar ferramentas resolveu mesmo com tudo cabendo na janela (Breunig 1). Também: requisitos de outra tarefa da mesma sessão (Murat).

| O que olhar | Sinal de problema | Correção |
|---|---|---|
| Hermes: ferramenta errada ou inexistente | `tool_name` de ferramenta desconectada em `messages`; mensagem "outside the current host inventory" | Uma via de acesso por serviço nas instruções; conjunto mínimo de ferramentas por canal e por rotina; religar a busca de ferramentas só com teste |
| Hermes: skill duplicada | Nota "is not listed: it shares both its name and its path" no índice; mesmo nome em duas pastas | Renomear ou apagar a cópia (Hermes, prompt_builder.py) |
| Claude Code: skill errada abre | Campo `attributionSkill` diferente do esperado; skill de plugin chamada sem o prefixo | Chamar `plugin:nome`; descrições que não se sobrepõem |
| Claude Code: lista grande | `/context` com muitas skills e muitas ferramentas adiadas | Desligar o que não se usa; manter MCP adiado |
| Duas tarefas na mesma sessão | Resposta mistura requisitos das duas | Uma tarefa por sessão; se não der, marcar a troca de assunto explicitamente (Murat) |

### 3.4 Choque
Dois itens pertinentes se contradizem (Breunig 1). Sem precedência escrita, o modelo resolve de forma imprevisível (Murat); no Claude Code, a doc diz que ele pode escolher uma das instruções arbitrariamente (Claude Code, doc memory). Entre documentos o choque é silencioso: resposta plausível que muda entre execuções (Murat).

| O que olhar | Sinal de problema | Correção |
|---|---|---|
| Hermes: sessão aberta antes da regra mudar | `sessions.started_at` anterior à data de alteração de `SOUL.md`, `AGENTS.md` ou skill, com atividade depois; vários `system_prompt_hash` entre sessões ativas | `/new` em cada tópico afetado; reiniciar o serviço não basta |
| Hermes: prompt do canal contra instruções ou skill | Duas regras diferentes para o mesmo caso | Uma regra, um dono; mensagem fixa de canal curta |
| Hermes ou Claude Code: memória em tom de ordem | Entrada de memória em imperativo ("sempre", "nunca") | Reescrever como fato sobre o usuário; ordem relida em sessão futura pode anular o pedido atual (Hermes, prompt_builder.py) |
| Hermes: depois da compressão, só narra ou retoma tarefa velha | Turnos seguidos sem chamada de ferramenta logo após o resumo; retomada de item antigo | Conferir que o prefixo do resumo é o da versão atual; mandar uma mensagem nova e clara (Hermes, context_compressor.py) |
| Claude Code: `CLAUDE.md` de usuário x projeto x subpasta x regras | Dois arquivos com ordens opostas, ambos listados em Memory Files no `/context` | `/doctor prompt-audit` (só propõe); escrever qual vence; apagar a versão perdedora |
| Claude Code: quais regras estavam carregadas | Não se sabe se o par em conflito entrou junto | Hook `InstructionsLoaded` gravando arquivo e motivo num log local (mexe na configuração: só com o sim do dono) |
| Documentos buscados contraditórios | Resposta escolhe uma versão sem avisar | Filtrar versão velha antes de entrar; marcar a precedência |

Correção: escrever a ordem de autoridade antes do conflito (vídeo; Murat), resolver o choque apagando a versão perdedora (uma fonte por regra) e, onde a contradição for legítima, anotar tema, fonte A, fonte B, qual vale e por quê (Murat). A ordem de autoridade não tem fonte primária: vem do vídeo e do Murat; Breunig 2 não dá tática para choque.

### 3.5 Perda no meio
O começo e o fim do contexto pesam mais que o meio, em curva em U (Lost in the Middle, modelos de 2023). O estudo da Chroma, com modelos de 2025, não viu variação pela posição na busca simples, mas viu vantagem do começo na tarefa de cópia. Regra da skill: regra crítica no começo ou no fim, sem prometer ganho em número.

| O que olhar | Sinal de problema | Correção |
|---|---|---|
| Regras críticas em arquivo longo de instruções fixas | Regra de segurança ou de formato no terço do meio | Levar ao começo ou ao fim; títulos como âncora; encurtar o arquivo |
| Documento inteiro colado no contexto | Dado presente e ignorado; resposta contradiz o contexto | Abrir com resumo e fechar com conclusões (Murat); mandar só o trecho |
| Instruções enterradas sob resultados de ferramenta | Regra do começo da sessão deixa de valer depois de muitas chamadas | Limpar resultados já usados; regra num arquivo relido, não só na conversa |

### 3.6 Perda depois da compactação (não é choque)
No Claude Code, some o que foi dito só na conversa, o `CLAUDE.md` de subpasta e a regra com `paths:` que ainda não casou arquivo; o `CLAUDE.md` da raiz é relido do disco (Claude Code, doc memory e context-window). Correção: pôr a regra no `CLAUDE.md` da raiz ou tirar o `paths:`. No Hermes, o resumo trata o pedido atual como a fonte de verdade e a memória como autoritativa (Hermes, context_compressor.py): plano e restrições que só existiam na conversa precisam estar em arquivo.

## 4. Mapa falha → estratégia

Síntese do vídeo; não está em Breunig 1 nem 2. Use como ponto de partida para a correção, não como regra.

| Falha | Estratégia | Na prática |
|---|---|---|
| Envenenamento | comprimir (cortar) e isolar | sessão nova antes do erro; validar o que vem de fora; conferir o que vai para memória |
| Distração | comprimir | resumir e cortar; limpar resultados antigos de ferramentas |
| Confusão | selecionar | conjunto mínimo de ferramentas e skills; uma tarefa por sessão |
| Choque | anotar e selecionar | ordem de autoridade escrita; uma fonte por regra |
| Degradação por tamanho | comprimir e isolar | sessão por assunto; subagente para leitura pesada |
| Perda no meio | selecionar | crítico no começo ou no fim |

## 5. Os 5 padrões de arquitetura (ECC, adaptados a agente configurado por arquivo)

| Padrão | Sinal observável | Onde olhar | Correção |
|---|---|---|---|
| Regressão do invólucro: o modelo puro acerta, as camadas em volta pioram | Funciona numa sessão limpa e quebra no agente; piorou depois da última mudança nas instruções | Data da última alteração das instruções contra a data do primeiro erro | Desfazer a última camada e medir; não culpar o modelo antes disso |
| Contaminação de memória | Assunto velho em conversa nova; correção do dono não pega; memória cresce sem teto | Memória (tamanho, datas, entradas em imperativo); quem grava | Correção do dono vence a fala do agente; teto e data; aprovação para gravar |
| Disciplina de ferramenta só no texto | "Use sempre X" ou "nunca faça Y" sem trava; responde sem chamar; duas ferramentas disputam a função | Lista de diretivas nas instruções contra a configuração (ferramentas ligadas, aprovação, permissão) | Travar por configuração e testar um caso que viole |
| Corrupção na entrega | Log mostra uma resposta, o canal mostra outra | Resposta no log contra a que chegou ao canal | Passar adiante sem transformar; testar no canal real |
| Camada escondida | Modelo de reserva, nova tentativa ou rotina que reescreve a resposta sem contrato; saída muda entre gerar e entregar | Configuração de modelo de reserva; rotinas; plugins | Deixar explícito ou remover |

## 6. O agente fez X → falha provável → onde olhar

| O agente fez | Falha provável | Onde olhar |
|---|---|---|
| Repete um erro mesmo depois de corrigido | envenenamento | primeiro turno do erro; memória e skills gravadas pelo agente |
| Diz que algo "não funciona" que já foi consertado | envenenamento por afirmação negativa | memória e skills |
| Repete ações que já fez, não avança | distração | tamanho da sessão; repetição de chamadas; compressão |
| Responde pior em sessão longa que em curta | degradação por tamanho | teste de tamanho (seção 2) |
| Chama ferramenta que não serve ou que está desligada | confusão | lista de ferramentas e skills que ele vê |
| Mistura pedidos de duas tarefas | confusão | sessão com assuntos diferentes |
| Ora segue uma regra, ora a oposta | choque | as fontes de instrução cruzadas duas a duas |
| Ignora regra que você acabou de mudar | choque com versão antiga | sessão aberta antes da mudança |
| Esquece regra dada só na conversa depois de longa sessão | perda depois da compactação | onde a regra vive; compactações da sessão |
| Ignora regra presente num arquivo longo | perda no meio ou texto ruim | posição da regra; teste com contexto curto |
| Retoma tarefa velha ou só narra depois do resumo automático | choque com o resumo | prefixo do resumo; mensagem seguinte |
| Pula passo "obrigatório" | disciplina de ferramenta só no texto | trava na configuração |
| Resposta certa no log, errada no canal | corrupção na entrega | log contra canal; modelo de reserva; rotina que reescreve |

## 7. O que não repetir como fato

- Limiar universal de início da degradação (as fontes trazem vários, sem reconciliação nem medida no seu agente) (Murat).
- Queda de "mais de 30 pontos" por posição e "janela de 200 mil degrada com 50 mil": não conferem na fonte primária (Lost in the Middle; Chroma).
- Limiar fixo de quantidade de ferramentas como lei: veio de um estudo com um modelo e poucas tarefas (RAG-MCP).
- O experimento de pedido em vários turnos como prova de choque: o mecanismo descrito é erro antigo reaproveitado, ou seja, envenenamento (Breunig 1).
- Detector de "atenção" que gera números simulados não mede nada (Murat).
