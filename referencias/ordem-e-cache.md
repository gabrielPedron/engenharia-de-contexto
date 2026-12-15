# Ordem e cache

Serve para decidir em que ordem o agente lê as coisas e para achar o que faz o agente pagar de novo por texto que não mudou. Leia ao projetar a montagem das instruções fixas e ao auditar custo, lentidão ou "a regra no meio sumiu". Cache muda o preço e a velocidade, não o que ocupa a janela: um problema de tamanho não se resolve com cache (doc de janela e de ferramentas da Anthropic).

Índice: 1 Regra de ordem · 2 O que vai no começo e no fim · 3 O que invalida o cache · 4 Data, hora e identificadores · 5 Quando a plataforma remonta as instruções · 6 Medir · 7 Checagens · 8 Onde as fontes discordam

## 1. Regra de ordem

O cache é casamento exato de prefixo: o que é igual do começo da chamada até certo ponto é reaproveitado; a primeira diferença invalida tudo dali em diante (doc de cache da Anthropic). Daí a ordem:

| Posição | O que entra | Por quê |
|---|---|---|
| 1º | Instruções fixas e definições de ferramentas | Não mudam entre chamadas |
| 2º | Contexto do projeto e memória carregados no início | Mudam por sessão, não por chamada |
| 3º | Conversa: mensagens, resultados de ferramentas | Só cresce |
| Último | O que muda a cada chamada: pedido atual, lembretes, estado do dia | Mudou, só invalida o que vem depois dele |

Fonte: ordem "ferramentas, instruções, conversa" na API (doc de cache); "estático primeiro, dinâmico por último" (post do time do Claude Code, Manus, blog do Google sobre o ADK). Atualização no meio da sessão entra como mensagem no fim, não como edição das instruções fixas (post do time do Claude Code).

Regra do uso diário: cada linha que muda com frequência mora em arquivo lido sob demanda ou em mensagem, nunca nas instruções fixas.

## 2. O que vai no começo e no fim (perda no meio)

O modelo pesa mais o começo e o fim da janela; o meio perde (curva em U). O paper citado no vídeo mede queda de "mais de 20%" na acurácia quando a informação relevante sai das pontas (arXiv 2307.03172, GPT-3.5, vários documentos). O "30 pontos" do vídeo não bate com o texto do paper: a skill não o repete (nota de conferência do vídeo).

| Onde | O que pôr | Fonte |
|---|---|---|
| Começo | Identidade, limites que não podem falhar (e a trava correspondente), ordem de autoridade entre fontes | Perda no meio; trava está em `seguranca.md` |
| Fim | A tarefa atual, o plano e o andamento, o resultado esperado | Manus (plano relido no fim); ACE-FCA |
| Documento longo (20 mil tokens ou mais) | Documentos no topo, cada um com a fonte marcada; pergunta no fim; pedir primeiro as citações relevantes. "Até 30% melhor" em testes da Anthropic, medida interna: ponto de partida, meça | doc de boas práticas de prompt da Anthropic |
| Meio | O que pode se perder sem dano: histórico antigo, resultados já usados | Perda no meio |

Efeitos práticos que as fontes confirmam:
- Arquivo de instruções acima do teto, no Hermes, é cortado mantendo 70% do começo e 20% do fim: o que fica no meio some, com aviso "TRUNCATED" (Hermes v0.23.6, código).
- Corpo de skill acima de 5.000 tokens, depois da compactação, perde o fim: o essencial vai no topo (doc do Claude Code).
- Regra de pasta com `paths` some depois da compactação até o arquivo gatilho ser tocado de novo: regra crítica sobe para o arquivo da raiz (doc do Claude Code).
- Instrução original sob dezenas de milhares de tokens de saídas de ferramentas "desaparece" (vídeo; ilustração, sem medida).

## 3. O que invalida o cache

| Plataforma | Invalida | Mantém |
|---|---|---|
| API (doc de cache) | Mudar definição de ferramenta (tudo); ferramentas reordenadas; schema serializado em ordem diferente; data, hora ou ID nas instruções; histórico editado em vez de só acrescentado; mudar `tool_choice` ou presença de imagem (mensagens); trocar de modelo (cache é por modelo) | Ferramenta adiada pela busca de ferramentas (entra como bloco na conversa); mensagem nova acrescentada |
| Claude Code (doc de cache do Claude Code) | Trocar de modelo (`/model`, skill com modelo próprio); trocar esforço; ligar modo rápido; conectar ou remover servidor MCP e negar ferramenta inteira com a busca de ferramentas desligada; ligar ou desligar plugin; compactar; acumular imagens; atualizar o programa | Editar arquivos do projeto; editar `CLAUDE.md` no meio (só vale depois de `/clear`, `/compact` ou reinício); mudar modo de permissão; invocar skill; `/rewind`; criar subagente |
| Hermes v0.23.6 (leitura do código) | Trocar de modelo no meio; compressão; `micro_compact`; poda de resultados com cache quente; mexer em configuração que muda as instruções (só vale na sessão seguinte) | Extras de canal e tópico, que entram como efêmeros; memória externa e contexto de plugins, que entram na mensagem do turno |

Validade: API, 5 minutos por padrão ou 1 hora, renovada a cada leitura (doc de cache). Claude Code com assinatura: 1 hora na conversa principal; subagentes, compactação e chave de API: 5 minutos (doc do Claude Code). Hermes: `auto` começa em 5 minutos e passa a 1 hora em conversa de pessoa; rotina agendada e subagente ficam em 5 minutos (exemplo de configuração do Hermes; confira no perfil).

Subagente tem prefixo próprio: não lê o cache do pai nem o perturba (doc do Claude Code). Por isso mandar tarefa para outro modelo é por subagente, não por troca de modelo na conversa.

## 4. Data, hora e identificadores

- Data e hora com segundos no começo das instruções é o erro clássico: paga escrita toda vez e nunca lê (Manus; doc de cache).
- Também quebram: contador, número de sessão, status do dia, lista de tarefas de hoje, ID interpolado.
- Hermes já se protege: põe só a data (sem hora) numa linha da faixa volátil, perto do fim do prompt (Hermes v0.23.6, código). Sessão que passa de um dia sem compressão continua achando que é o dia de início: normal até a compressão. Para rotina que precisa do horário, usar ferramenta de hora, não o texto das instruções.
- Correção: instruções estáveis byte a byte; o que varia vai em arquivo lido na hora ou em mensagem no fim.

## 5. Quando a plataforma remonta as instruções

Sessão aberta guarda a versão antiga das instruções; mexer no arquivo não muda a conversa em curso. Depois de qualquer correção, a skill diz a ação que falta.

| Plataforma | Quando remonta | Ação que a skill manda |
|---|---|---|
| Hermes | Uma vez por sessão, e de novo depois de compressão ou sessão nova; a memória é relida do disco na remontagem (Hermes v0.23.6, código). Tópico com skill vinculada só carrega a skill na sessão nova | `/new` nos tópicos afetados |
| Claude Code | `CLAUDE.md`, regras e memória: depois de `/clear`, `/compact` ou reinício. Compactar relê do disco `CLAUDE.md` da raiz, regras sem `paths` e memória (doc do Claude Code) | Abrir um chat novo |
| Agente em código | A cada chamada, quem monta decide | Conferir o código que monta |

Corolário: corrigir arquivo e testar na mesma conversa não prova nada. Teste em sessão nova.

## 6. Medir

- Claude Code: `/usage` mostra a linha do cache da conversa principal (acertos, falhas, causa provável da última falha); `/context` mostra o que ocupa a janela. A resposta em JSON de `claude -p` traz `cache_read_input_tokens` e `cache_creation_input_tokens` (doc do Claude Code). Sem interface só num projeto cujos hooks ele leu.
- API: entrada total = leitura de cache + escrita de cache + `input_tokens` (este só conta o que vem depois do último ponto de quebra) (doc de cache).
- Hermes: a tabela de uso por modelo guarda tokens lidos e escritos de cache por sessão; a razão leitura ÷ entrada mostra se o cache funciona (Hermes v0.23.6). A skill só lê agregados.
- Taxa baixa não diz a causa. Cruze com troca de modelo ou esforço, compactação e pausa maior que a validade.
- Preço: escrita de 5 minutos custa 1,25 vez a entrada, de 1 hora 2 vezes, e a leitura de 0,025 a 0,1 vez conforme o modelo; compensa a partir de uma leitura (doc de cache e de preços, conferidos em 2026-12-11). Preço muda: reconfira antes de citar. O "10 vezes" do vídeo é datado (nota de conferência do vídeo).
- Quem assina o Claude Code sente o cache em limite de uso e velocidade, não em fatura por token; no Hermes ligado a API paga por uso, pesa direto no custo (post do time do Claude Code; leitura da skill, [Provável]).

## 7. Checagens

| O que olhar | Sinal de problema | Correção |
|---|---|---|
| Começo das instruções fixas e dos arquivos sempre carregados | Data, hora, contador, ID, status do dia | Tirar de lá; vai em arquivo lido na hora ou mensagem no fim |
| Ordem do montado | Algo dinâmico antes de algo estável | Reordenar: ferramentas, instruções, contexto do projeto, conversa, pedido atual |
| Lista de ferramentas ao longo da sessão | Servidor MCP, plugin ou conjunto de ferramentas ligado ou desligado no meio | Fixar a lista por sessão; mudar só em sessão nova; o que varia entra adiado pela busca |
| Ordem das ferramentas e das chaves serializadas | Muda entre chamadas iguais | Ordenação fixa (agente em código) |
| Modelo, esforço e modo rápido | Troca no meio de uma sessão longa | Escolher no começo; outro modelo vai em subagente com nota de passagem |
| Edição do histórico | Turnos antigos reescritos, poda pequena a cada turno | Só acrescentar; podar em lote; correção vai em mensagem nova |
| Regra crítica | No meio de um arquivo grande, ou com `paths`, ou no fim de um corpo de skill longo | Subir para o começo do arquivo da raiz; se não pode falhar, trava |
| Documento fixo grande reenviado | O mesmo material entra em toda conversa | Deixar na parte estável antes da conversa; ou sob demanda se só serve às vezes |
| Teto de arquivo de instruções (Hermes) | Arquivo perto do teto de contexto | Enxugar; o corte come o meio |
| Pausa antes de `/compact` | Compactar depois de pausa longa (cache frio) ou no meio de tarefa | Compactar em pausa natural; depois de pausa longa, estado em arquivo e chat novo ([Provável]) |
| Taxa de leitura de cache | Perto de zero em sessão longa, ou falhas seguidas no `/usage` | Achar a causa na tabela da seção 3 e corrigir uma por vez, medindo |
| Sessão aberta depois da correção | A conversa ainda se comporta pela versão velha | `/new` (Hermes) ou chat novo (Claude Code) |

Perguntas para projetar: o que muda de uma chamada para a outra e onde isso está? O que precisa ser lembrado no fim e está no começo, ou o contrário? Qual ação (`/new`, chat novo) o dono faz depois de mudar o arquivo?

## 8. Onde as fontes discordam

- **Ferramentas: tirar, mascarar ou adiar.** Manus manda manter todas e restringir na geração (exige controle da inferência, que quem usa Hermes ou Claude Code não tem); a Anthropic manda conjunto mínimo e busca de ferramentas com carregamento adiado. Regra da skill: lista fixa por sessão, escolhida antes de começar; o que varia entra adiado; nunca ligar ou desligar no meio. Os dois lados e o time do Claude Code concordam em não mexer no prefixo.
- **Editar o histórico ou só acrescentar.** Manus pede só acrescentar; a Anthropic limpa resultados antigos e avisa que isso invalida o cache. Regra da skill: editar pouco e em lote (a opção `clear_at_least` existe por isso); erro corrigido sai, erro em aberto fica.
- **Trocar de modelo.** O time do Claude Code diz que, com 100 mil tokens de conversa, responder com o modelo caro sai mais barato que refazer o cache no barato. Sem conta publicada: ponto de partida, meça. Regra da skill: não trocar no meio; usar subagente.
- **Plano no fim, a cada passo ou por fase.** Manus reescrevia a lista a cada passo e depois abandonou (cerca de um terço das ações era só atualizar a lista, relato de segunda mão). Regra da skill: plano em arquivo, atualizado por fase, relido no começo de cada fase.
- **Doc do Hermes contra o código.** A documentação põe o índice de skills na faixa estável; o código o põe na faixa volátil (v0.23.6). Vale o código; confira na versão instalada.
- **Preço e validade.** Os do vídeo estão datados; valem os da doc, com a data da conferência.
