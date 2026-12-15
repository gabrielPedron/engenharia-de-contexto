# Agente escrito em código (Agent SDK ou API)

Leia quando o alvo for um programa que monta as chamadas ao modelo: usa o Agent SDK (Python ou TypeScript) ou chama a API direto. Aqui o laço é do dono do código, então a auditoria vê o que num perfil só configurado não se vê: a montagem de cada turno, as chamadas escondidas e as travas em código. Conferido contra a documentação de 2026-12-11 e 2026-12-12 (Claude Code 2.1.312): confira a versão e os preços antes de gravar número. Para a sessão interativa do Claude Code, leia `claude-code.md`.

Índice: 1 Antes de começar · 2 Onde ficam os 7 componentes · 3 Montagem por turno · 4 Os 3 princípios · 5 Recursos prontos · 6 Checagens · 7 O que muda na auditoria · 8 Onde as fontes discordam

## 1. Antes de começar
- O alvo usa o Agent SDK (roda o Claude Code por baixo) ou a API direta? Muda quase tudo: o SDK já traz compactação, cache, subagentes e busca de ferramentas; na API direta cada recurso é ligado à mão (SDK: docs do Agent SDK; API: docs da plataforma).
- Leia o código; não execute o agente. Rodar o laço dispara ferramentas e gasta dinheiro [Provável]. O número real vem do log ou de uma execução que o dono faça.
- Registros brutos das chamadas trazem o texto das conversas: conte e meça, não copie (regra de memória e mensagens).

## 2. Onde ficam os 7 componentes
| Componente | No SDK | Na API direta | O que olhar |
|---|---|---|---|
| 1. instruções fixas | `systemPrompt`: sem a opção, vem um prompt mínimo, sem as regras de segurança do Claude Code; ou `preset: claude_code` com `append`; arquivos de regras só entram via `settingSources` (omitido = usuário, projeto e local; `[]` desliga) (SDK: prompts do sistema) | campo `system` | texto estável byte a byte? duas ordens para a mesma ação (preset mais regra própria)? |
| 2. definições de ferramentas | `allowedTools`, `disallowedTools`, `tools`, `mcpServers`, ferramentas próprias; busca de ferramentas ligada por padrão (até 10.000, devolve 5 por busca) (SDK: busca de ferramentas) | lista `tools`; `defer_loading` para adiar | quantas o modelo vê de início; nomes parecidos; ordem fixa |
| 3. resultados de ferramentas | fluxo de mensagens; callbacks `PostToolUse` | blocos `tool_result` | tamanho, erro útil, o que é repetido a cada turno |
| 4. conhecimento buscado | não há busca embutida: ferramenta própria, MCP, skills de referência (opção `skills`) | o que o código injeta | pré-busca por código ou o modelo busca? ponteiro ou documento colado? |
| 5. histórico da conversa | sessão com `session_id`; `continue`, `resume`, `fork`; compactação automática | array `messages` montado pelo código | só acréscimo? quem corta e quando? |
| 6. memória | memória automática do Claude Code é carregada mesmo sem `settingSources` e gravada com Write/Edit; memória por subagente | ferramenta de memória (pasta no lado do código) ou arquivos próprios | quem grava; teto; data; dado sensível |
| 7. estado e plano | ferramentas de lista de tarefas; `maxTurns`, `maxBudgetUsd`; checkpoint de arquivos | o que o código guarda entre chamadas | estado só na conversa some ao cortar; limite do laço |
Isolar vários inquilinos: `settingSources: []`, desligar a memória automática (`CLAUDE_CODE_DISABLE_AUTO_MEMORY=1`) e dar a cada um seu sistema de arquivos (SDK: recursos do Claude Code).

## 3. Montagem por turno em 5 passos
A divisão em 5 passos é a síntese desta skill sobre o modelo "contexto como visão montada a cada chamada" (blog do ADK, 12-factor) [Provável]. Procure no código onde cada passo acontece; passo sem dono é achado.
| Passo | Pergunta | Sinal de problema | Correção |
|---|---|---|---|
| 1. coletar | De onde vem cada item (sessão, memória, arquivos, ferramentas)? | tudo que existe entra; ninguém sabe a origem de um trecho | listar as fontes; cada uma com escopo e validade |
| 2. selecionar | Qual critério deixa um item entrar neste turno? | documento inteiro colado "para garantir"; memória inteira em toda chamada | ponteiro e busca na hora; só o universal fica sempre carregado |
| 3. comprimir | Quem reduz, em que momento (antes, durante, depois) e o que nunca se corta? | resultado grande entra cru; corte pequeno a cada turno; resumo sem objetivo nem decisões | saída grande vai para arquivo e volta o caminho; resumo com campos fixos; cortar em lote |
| 4. ordenar | O estável vem antes do que muda? | data, hora, ID ou contador nas instruções; ferramentas reordenadas; chaves JSON em ordem instável | estável primeiro (ferramentas, instruções, contexto fixo, conversa); variável no fim ou em mensagem |
| 5. montar | Dá para ver o texto exato enviado? | ninguém mostra a chamada final; mensagem montada por colagem de texto | gerar e guardar a chamada montada (versionar); transformações em funções nomeadas |

## 4. Os 3 princípios como checagem
| Princípio | Pergunta | Sinal de problema | Correção |
|---|---|---|---|
| guardar separado de apresentar | O que o programa guarda é a mesma coisa que o modelo vê? | o registro é o próprio prompt; trocar o formato exige reescrever o histórico | guardar eventos e fatos; montar o que o modelo vê a cada chamada (blog do ADK) |
| transformações explícitas | Cada corte, resumo e filtro é um passo nomeado que dá para testar? | texto colado em vários pontos; reparo ou nova tentativa que muda a resposta sem aviso | um passo por transformação, em ordem fixa, com teste (blog do ADK; 12-factor) |
| nada entra sem ser incluído de propósito | Existe um motivo escrito para cada item da chamada? | o subagente herda o histórico inteiro por padrão; lembretes do SDK e arquivos de regras entram sem ninguém ter pedido | escopo mínimo por chamada e por subagente; desligar o que conflita (`includeGitInstructions`, `attribution`, `CLAUDE_CODE_DISABLE_CLAUDE_MDS`) (blog do ADK; SDK: prompts do sistema) |
Com prompt próprio no SDK, os lembretes de sistema (arquivos de regras, estilo, lista de skills, tarefas) continuam chegando como mensagens: diga no prompt que eles vêm da aplicação.

## 5. Recursos prontos: quando ligar e quando não
| Recurso | Serve a | Não use quando | Cuidado |
|---|---|---|---|
| cache de prefixo | custo e latência, não tamanho da janela (API: janela de contexto) | prefixo abaixo do mínimo do modelo (512 a 4.096 tokens, conforme o modelo): não cacheia, sem erro | ordem ferramentas, instruções, conversa; ponto de quebra em bloco que muda a cada chamada paga escrita e nunca lê (API: cache) |
| edição de contexto (beta) | apagar resultados de ferramenta antigos no servidor; padrão dispara em 100.000 tokens e mantém os 3 últimos usos | conversa curta | invalida o cache dali em diante: apagar em lote (`clear_at_least`); o código guarda o histórico completo (API: edição de contexto) |
| compactação no servidor | conversa contínua longa; padrão 150.000 tokens, mínimo 50.000 | tarefa com arquivos de estado (recomeçar pode ser melhor) | o resumo usa o mesmo modelo; instrução própria substitui a padrão por inteiro; falha se o modelo tentar chamar ferramenta ao resumir (API: compactação) |
| ferramenta de memória | memória entre conversas, em pasta que o código controla | dado sensível, caminho sem validação | validar caminhos, limitar tamanho, expirar o que não é lido; a API acrescenta ao prompt o protocolo "olhe a memória primeiro" (API: memória) |
| contagem de tokens | medir antes de enviar; gratuita, é estimativa | ferramentas de servidor e conector MCP (não aceita) | contar no modelo que vai rodar: o tokenizador dos modelos 4.7 em diante gera cerca de 30% mais tokens (API: contagem) |
| subagentes | janela limpa; volta só o resumo | tarefa sequencial, simples ou que pede o mesmo contexto | cerca de 4 vezes os tokens de uma conversa comum num agente e 15 vezes num sistema com vários (Anthropic: pesquisa multiagente; média, avaliação interna) |
| código no lugar de chamadas | filtrar dado grande e encadear 3 ou mais chamadas sem passar pelo modelo | 1 ou 2 chamadas pequenas e sequenciais (custo subiu cerca de 8% em teste) | ferramentas do conector MCP da API não podem ser chamadas por código; resultado de ferramenta pode trazer comando (API: chamada por código) |

## 6. Checagens do agente em código
| O que olhar | Sinal de problema | Correção |
|---|---|---|
| Regra "obrigatória" só no texto do prompt | nenhuma validação antes da ação; ferramenta obrigatória que o modelo pode pular | travar no código (validar antes de executar) e testar um caso que viole (ECC: auditoria de arquitetura) |
| Chamadas ao modelo fora do laço principal | resumo, reparo, nova tentativa ou troca de modelo em silêncio | dar contrato (quando roda, o que muda) ou remover |
| Leitura do resultado de ferramenta | compara campos sem ver status; repete escrita depois de leitura falha; erro vira "vazio" | ordem: erro de transporte, status, forma; status ausente é desconhecido, não sucesso |
| Erros no histórico | apagados em silêncio, ou repetidos mais de umas 3 vezes | erro fica enquanto o problema está aberto; contador de tentativas e escalada a uma pessoa; sai depois de resolvido (12-factor; Manus) |
| Histórico reescrito | o código edita turnos antigos | só acrescentar; em modelos recentes, editar turnos antigos pode invalidar o raciocínio preservado (API: Fable 5.2) |
| Orçamento de tokens escrito no prompt | número fixo de tokens ou "economize" nas instruções | tirar ou testar com e sem (API: Fable 5.2) |
| Saber o saldo da janela | código supõe que o modelo vê o orçamento restante | só Sonnet 4.5 e Haiku 4.5 o recebem; nos demais use `task_budget` (beta) ou controle no código |
| Entrada total de uma chamada | conta só `input_tokens` | entrada = `input_tokens` + `cache_read_input_tokens` + `cache_creation_input_tokens`; com compactação, somar `usage.iterations` |
| Taxa de acerto do cache | ninguém mede; escrita alta a cada turno | leitura ÷ total de entrada por sessão; cruzar a queda com troca de modelo, de esforço, de ferramentas ou pausa maior que a validade (5 min ou 1 h) |
| Estado da tarefa | plano e progresso só na conversa | arquivo de progresso; lista verificável em JSON com um único campo editável (o modelo altera JSON indevidamente menos que Markdown); git como ponto de retorno (Anthropic: tarefas longas) |
| Pedido ao subagente | uma frase; devolve material bruto | objetivo, formato de saída, ferramentas e fontes, limites; devolução de 1.000 a 2.000 tokens ou arquivo com caminho; um só agente escreve |
| Trifeta | o mesmo processo lê dado privado, lê conteúdo de fora e envia ou altera algo | no máximo 2 das 3 por sessão; aprovação humana antes de ação com consequência; filtro e frase no prompt sozinhos não bastam (Willison) |
| Dado sensível no contexto | senha, token ou dado de cliente na chamada ou no log | filtrar antes de montar; o script leva o dado de um sistema a outro sem imprimir |

## 7. O que muda na auditoria
- A evidência passa a ser `arquivo:linha` do código do laço, não só de arquivos de instrução. Busque com Grep: regra de ferramenta só no texto ("deve usar"), chamada de ferramenta sem validação, chamadas ao modelo fora do laço principal, onde se decide gravar na memória, nova tentativa e fallback, onde a saída é alterada antes de entregar (ECC: auditoria de arquitetura).
- A ordem de correção original do ECC volta a valer: código antes de texto. (1) travar no código a ferramenta obrigatória; (2) dar contrato a reparo e fallback; (3) tirar duplicação entre instruções, histórico e memória; (4) apertar a admissão de memória (a correção do dono vale mais que a fala do agente); (5) apertar os gatilhos de resumo; (6) passar a saída adiante sem transformar; (7) trocar prosa livre por mensagens tipadas entre etapas.
- O bloco "entrega" ganha prova no código: onde a resposta é alterada entre a geração e o canal.
- Meça com `get_context_usage()` (Python) ou `getContextUsage()` (TypeScript): categorias, total e máximo. `usage` e `modelUsage` vêm em cada resultado; `total_cost_usd` é estimativa local, não fatura (SDK: custos).
- O corpo bruto da chamada (`OTEL_LOG_RAW_API_BODIES=file:<pasta>`) mostra o que o modelo recebeu de fato, inclusive os lembretes que o fluxo de mensagens não mostra; contém texto de conversa: só com o sim do dono, sem copiar [Provável].
- Casos de teste: veja `casos-de-teste.md`; com o laço em código, o dono pode repetir cada caso 3 vezes e comparar o estado final.

## 8. Onde as fontes discordam (regra adotada)
- Compactar ou recomeçar: a API trata a compactação como principal para conversa contínua; o guia de prompts diz que recomeçar com estado em arquivo pode ser melhor. Regra: compactação para conversa contínua; arquivo de estado mais janela nova para tarefa longa em várias sessões.
- Erro no histórico: um autor manda manter o erro; outro limita a cerca de 3 tentativas; a Anthropic corta resultado velho primeiro. Regra: o erro fica enquanto o problema está aberto, sai depois, e repetição é sinal de parar.
- Ferramentas: remover, mascarar ou adiar. Regra: fixar o conjunto por sessão e adiar o que varia; nunca mudar a lista no meio, porque invalida o cache e deixa chamadas antigas órfãs.
- Onde mora a memória automática: uma página do Claude Code diz "contexto do projeto", outra diz "prompt de sistema". Regra: não afirmar; conferir no corpo bruto da chamada.
- Identificador técnico: uma fonte manda evitar UUID, outra pede identificador estável. Regra: nome legível para o modelo raciocinar; identificador estável quando ele vai reutilizá-lo em outra chamada.
- Faixa de uso da janela (40 a 60%, 160.000 de 200.000, 100.000 tokens): são heurísticas de cada casa, sem medição comum. Regra: ponto de partida; meça no seu agente.
- Números de 2025 (busca de ferramentas, código com MCP, multiagente) vieram de modelos antigos e avaliações internas: use a direção, não o valor; "98%" de economia é cenário, não medida.
