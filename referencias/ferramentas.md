# Ferramentas e skills: definições e resultados

Serve para projetar e auditar as definições de ferramentas (tool definitions; componente 2) e os resultados de ferramentas (tool results; componente 3), incluindo os esquemas MCP e a lista de descrições das skills.
Leia ao montar o conjunto de ferramentas e skills de um agente novo, quando o agente escolhe a ferramenta errada, não acha a skill certa, gasta muito com ferramentas ou se perde em resultados grandes.

**Índice:** 1. Triagem · 2. Critérios de uma boa ferramenta · 3. Conjunto mínimo e sobreposição · 4. Nomes e prefixo · 5. Descrição como gatilho · 6. Custo dos esquemas MCP e carregamento adiado · 7. Busca de ferramentas · 8. Esconder, remover ou adiar · 9. Código no lugar de chamada · 10. Resultados de ferramentas · 11. Onde as fontes discordam · 12. Números a não repetir

## 1. Triagem (sim = olhe a seção indicada)

- O agente vê dezenas de ferramentas ou vários servidores MCP desde o começo? → 6 e 7
- Duas ferramentas ou duas skills servem para o mesmo pedido? → 3
- O agente chama a ferramenta certa com parâmetro errado, várias vezes? → 2 e 5
- Uma skill que deveria disparar não dispara, ou dispara a errada? → 5
- Ferramenta, servidor ou skill entra ou sai no meio da sessão? → 8
- Uma tarefa encadeia várias chamadas e passa dado grande pelo modelo? → 9
- Um resultado de ferramenta ocupa muito da janela, ou o erro volta como código opaco? → 10

Ferramentas e skills que ele vê são "o que o agente consegue fazer e as skills que ele enxerga". Fale assim com ele; o número do componente vai só entre parênteses.

## 2. Critérios de uma boa ferramenta

Ferramenta é um contrato entre código previsível e um agente imprevisível: o agente só conhece o contrato pela descrição, e toda ambiguidade vira erro que instrução nenhuma conserta (Anthropic, escrever ferramentas; Koylan, tool-design).

| o que olhar | sinal de problema | correção |
|---|---|---|
| Propósito | Uma ferramenta por operação técnica (`listar_usuarios`, `listar_eventos`, `criar_evento`) | Uma ferramenta por fluxo de alto impacto que já filtra (`agenda_marcar_consulta` faz busca e criação) (Anthropic, escrever ferramentas) |
| Ferramenta que devolve tudo | `listar_*` ou `ler_*` sem filtro | Trocar por busca com filtro (`paciente_buscar`) (Anthropic, escrever ferramentas) |
| Operações afins espalhadas | Várias ferramentas quase iguais para o mesmo recurso | Juntar numa só com parâmetro de ação (doc da API, definir ferramentas) |
| Tamanho do esquema | Mais de 8 a 10 parâmetros, ou vários modos muito diferentes | Dividir por caso de uso; agrupar opcionais. Ponto de partida, sem experimento citado; meça no seu agente (Koylan, tool-design) |
| Parâmetros | Nome ambíguo (`user`, `id`, `data`); o mesmo conceito com nomes diferentes entre ferramentas | Nome sem ambiguidade (`paciente_id`) e igual em todas (Anthropic, escrever ferramentas; Koylan, tool-design) |
| Formato esperado | "Informe o ID" sem formato | Exemplo concreto no texto: "formato PAC-000123" (Koylan, tool-design) |
| Erros de parâmetro repetidos | Data, ID ou campo opcional errado várias vezes na mesma ferramenta | 1 a 5 exemplos de uso realistas só nessa ferramenta, variando mínimo, parcial e completo; cada um custa uns 100 a 200 tokens (doc da API, definir ferramentas) |
| Tom | "CRITICAL", "MUST", caixa alta na descrição ou nas instruções fixas | "Use quando...", com o motivo; a ênfase faz modelos recentes chamarem a ferramenta demais (doc da API, boas práticas de prompt) |

**Teste de uma ferramenta** (Koylan, tool-design): sem ambiguidade, completa, com erro recuperável, eficiente em tokens, consistente com as outras. Se uma pessoa não sabe dizer qual ferramenta usar numa situação, o agente também não sabe.

## 3. Conjunto mínimo e sobreposição

Mais ferramentas não dão resultado melhor: as falhas mais comuns são ferramenta errada e parâmetro errado, sobretudo com nomes quase iguais (Anthropic, escrever ferramentas; Anthropic, ferramentas avançadas). É a falha de confusão: item que não pertence à tarefa atrapalhando a escolha.

| o que olhar | sinal de problema | correção |
|---|---|---|
| Quantas ferramentas o agente vê de início | Acima de 30 a 50 visíveis (a precisão de escolha cai) | Cortar ao conjunto mínimo; desligar servidor sem uso; ligar a busca de ferramentas (seção 7) (doc da API, busca de ferramentas) |
| Ferramentas com o mesmo cenário | Duas servem ao mesmo pedido; o agente escolhe a errada | Fundir ou apagar a duplicada; se ficarem as duas, dizer na descrição de cada uma quando NÃO usar (Koylan, tool-design) |
| Skills com o mesmo cenário | Duas descrições disparam no mesmo pedido, ou nenhuma | Descrições que se distinguem logo no começo, com as palavras do usuário (doc do Claude Code, skills; Hermes v0.23.6, código) |
| Ferramentas pouco usadas | Muitas descrições carregadas, poucas chamadas | Desligar; numa skill, consultar o uso registrado pela plataforma antes de apagar (doc do Claude Code, skills; Hermes v0.23.6, código) |
| Servidor MCP onde há linha de comando | Servidor ativo para serviço com CLI própria ou que um script curto resolve | Usar a CLI ou o script e desligar o servidor; CLI não acrescenta lista de ferramentas (doc do Claude Code, custos) |
| Ferramentas que agem perto de conteúdo de fora | O mesmo agente lê conteúdo não confiável e tem ferramenta que envia ou altera | Separar por agente ou sessão; detalhe em `seguranca.md` (Willison) |

**Critério do conjunto mínimo:** cada ferramenta precisa de uma tarefa real do agente que só ela resolve. Sem isso, ela sai. Trocar muitas ferramentas por poucas primitivas genéricas (comando e consulta) só vale com dados bem documentados e com isolamento; num computador pessoal, é risco, não economia (Koylan, redução arquitetural).

## 4. Nomes e prefixo por categoria

| o que olhar | sinal de problema | correção |
|---|---|---|
| Padrão de nomes | Sem padrão; não dá para ligar ou bloquear um grupo | Prefixo por serviço e por recurso (`agenda_buscar`, `agenda_marcar`, `paciente_buscar`) (Anthropic, escrever ferramentas; Manus) |
| Forma do nome | Nomes como `x`, `param1`, `ajuda` | Verbo e objeto, em ordem fixa (Koylan, tool-design) |
| Vários servidores MCP | Dois servidores com ferramenta de mesmo nome | Nome qualificado pelo servidor (Koylan, tool-design) |

O prefixo ajuda o agente a raciocinar por categoria e faz uma busca de ferramentas achar o grupo inteiro (doc da API, busca de ferramentas). Prefixo ou sufixo muda o resultado conforme o modelo: decida por teste (Anthropic, escrever ferramentas).

## 5. Descrição como gatilho

A descrição é o fator que mais pesa no desempenho da ferramenta (doc da API, definir ferramentas). Nas skills, a descrição é o único filtro: o agente decide carregar a skill pela linha que vê na lista.

**O que uma descrição responde** (doc da API, definir ferramentas; Koylan, tool-design): o que faz; quando usar; quando não usar; o que cada parâmetro significa; limites; o que devolve. Para ferramenta, no mínimo 3 a 4 frases.

| o que olhar | sinal de problema | correção |
|---|---|---|
| Começo da descrição | Começa por frase genérica ("Use quando o usuário pedir...") igual à de outras | Objeto e palavra-chave da tarefa nas primeiras palavras |
| Onde está o gatilho | As frases de disparo estão no fim e caem no corte | Gatilho no começo; detalhe vai para o corpo da skill |
| Corte por plataforma | Descrição maior que o limite da plataforma (abaixo) | Encurtar até caber, ou ajustar o limite com o sim dele e medir o custo |
| Skill que age e dispara sozinha | Skill que envia, grava ou apaga entra pela descrição | No Claude Code, `disable-model-invocation: true` (só roda com `/nome`) (doc do Claude Code, skills) |
| Descrição reescrita pelo próprio agente | A plataforma deixa o agente alterar skills sem aprovação | Ligar a aprovação de escrita de skills ou trancar a skill; detalhe em `seguranca.md` (Hermes v0.23.6, código) |
| Disparo medido | Confiar que a skill entra sozinha: em medições de praticantes, sem ajuda, ela disparou em cerca de metade das vezes; uma skill mais larga falhou menos que várias por assunto, e um hook que obriga a conferir as skills chegou a 100% num teste (Disparo de skill) | Caso de teste "a skill certa abriu?" com 3 tentativas antes de confiar; menos skills e mais largas; no Hermes, skill ligada ao tópico |
| Teste de presença | Uma frase real dele não tem nenhuma palavra em comum com o trecho que chega à lista | Reescrever o começo da descrição. Filtro barato, não prova de escolha: confirme com caso de teste |

**Limites por plataforma** (confira na versão instalada):

| plataforma | o que entra na lista | corte |
|---|---|---|
| Claude Code | Nome mais `description` e `when_to_use` de cada skill | 1.536 caracteres por skill; a lista inteira tem orçamento de 1% da janela por padrão (`skillListingBudgetFraction`) e, quando estoura, as descrições das menos usadas viram só nome (doc do Claude Code, skills) |
| Claude Code, MCP | Instruções do servidor e descrição de ferramenta | 4.096 caracteres quando carregada de início; 16.384 quando carregada pela busca (doc do Claude Code, MCP) |
| Hermes | `- nome: descrição` | `skills.index_desc_limit`, padrão 60 caracteres (aceita 60 a 1.024); corta na última palavra e põe `...` (Hermes v0.23.6, código) |

No Hermes, o texto fixo que acompanha a lista manda carregar a skill "até parcialmente relevante"; descrição vaga carrega demais (Hermes v0.23.6, código). No Claude Code, a linha "Skills" do `/context` já mostra o tamanho depois do corte; skill com menos de 20 tokens ali perdeu a descrição (doc do Claude Code, skills) [Provável].

## 6. Custo dos esquemas MCP e carregamento adiado

Todas as definições carregadas de início entram na janela antes do pedido (Anthropic, código com MCP). Ter ferramentas já custa um trecho fixo de instruções embutidas, mais cada definição (doc da API, preços).

| o que olhar | sinal de problema | correção |
|---|---|---|
| Peso das definições | 10 ou mais ferramentas, ou definições acima de 10 mil tokens, carregadas de início | Carregamento adiado (sob demanda): fica só o nome, o esquema entra quando o agente busca (doc da API, busca de ferramentas) |
| Claude Code: o que entra de início | `ENABLE_TOOL_SEARCH=false`; servidores com `alwaysLoad: true` sem necessidade | Deixar a busca ligada (padrão); `alwaysLoad` só para as poucas usadas toda rodada (doc do Claude Code, MCP) |
| Claude Code: número real | Estimativa sem medida | `/context` mostra as categorias de ferramentas, carregadas e adiadas; com MCP ligado aparece a categoria das ferramentas MCP (doc do Claude Code, contexto) |
| Hermes: o que entra de início | Conjuntos de ferramentas ligados sem uso; chave `tools.tool_search` desligada | Toda ferramenta do núcleo vai em toda chamada, então cortar conjuntos rende mais ali; capacidade nova entra como skill ou comando (Hermes v0.23.6, AGENTS.md do código) |
| Hermes: esquemas MCP | Esquemas de servidor MCP não aparecem na medição do tamanho das instruções | Somar à mão o tamanho do cache de esquemas MCP do perfil; detalhe em `hermes.md` |

## 7. Busca de ferramentas: quando ajuda, quando atrapalha

A busca de ferramentas (tool search) deixa as ferramentas adiadas fora da janela e carrega só as 3 a 5 que a tarefa pede (doc da API, busca de ferramentas).

| ajuda quando | atrapalha quando |
|---|---|
| 10 ou mais ferramentas | Menos de 10 ferramentas |
| Definições acima de 10 mil tokens | Definições pequenas |
| Vários servidores MCP | Todas as ferramentas são usadas em quase toda tarefa |
| O agente erra a escolha entre muitas | A palavra da tarefa não está no nome nem na descrição (a busca não acha) |

Fonte das duas colunas: Anthropic, ferramentas avançadas; doc da API, busca de ferramentas. Custo: um passo de busca a mais por tarefa.

| o que olhar | sinal de problema | correção |
|---|---|---|
| Ferramenta que a busca não acha | Com a busca ligada, o agente não descobre a ferramenta certa | Palavras da tarefa no começo do nome e da descrição; a busca compara nome, descrição e parâmetros (doc da API, busca de ferramentas) |
| O que o agente sabe que existe | Nada nas instruções fixas diz que categorias existem | Uma linha nas instruções fixas listando as categorias (prefixos) disponíveis (doc da API, busca de ferramentas) |
| As mais usadas | As 3 a 5 ferramentas de toda tarefa também ficam adiadas | Mantê-las sempre carregadas (doc da API, busca de ferramentas) |

## 8. Esconder, remover ou adiar

Mexer na lista de ferramentas no meio da sessão quebra o cache de tudo o que vem depois e deixa o histórico citando ferramentas que sumiram, o que confunde o modelo (Manus; Claude Code, blog do cache). Sessão aberta continua com a lista antiga.

| o que olhar | sinal de problema | correção |
|---|---|---|
| Lista estável na sessão | Servidor, plugin ou conjunto de ferramentas ligado ou desligado no meio da conversa | Fixar o conjunto por agente ou por sessão; mudar só em sessão nova (`/new` no Hermes, chat novo no Claude Code) |
| Ferramenta que não deve rodar | "Não use X" só no texto | Trava: negar na permissão (no Claude Code, `permissions.deny`) ou desligar o conjunto na configuração. Instrução é conselho (doc do Claude Code, memória) |
| Ferramenta que varia por tarefa | Entra e sai conforme o pedido | Deixar adiada pela busca: a ferramenta adiada entra como bloco na conversa, sem tocar o começo da janela (doc da API, busca de ferramentas) |

**Esconder** (o Manus chama de máscara): a ferramenta fica na lista e a escolha é restringida na geração. Exige controlar a inferência; quem usa Hermes ou Claude Code não tem esse botão (Manus) [Provável]. O equivalente prático é: conjunto fixo, nomes com prefixo, trava de permissão para o que não pode rodar.
**Remover:** só entre sessões, nunca no meio. **Adiar:** é o jeito de ter muitas ferramentas sem pagar todas de início.

## 9. Código no lugar de chamada

O MCP não é substituído: o agente escreve código que chama as ferramentas MCP por baixo; os dados ficam no ambiente de execução e só o que o código imprime volta ao modelo (Anthropic, código com MCP; Cloudflare). Só a terceira variante abaixo tira o MCP de cena.

| variante | o que é | quem usa |
|---|---|---|
| Código chamando MCP | O agente lê só as funções de que precisa e escreve um script que encadeia as chamadas (Anthropic, código com MCP) | Agente em código; detalhe em `agente-em-codigo.md` |
| Chamada por código na API | O modelo escreve código num contêiner que chama as ferramentas do aplicativo; ferramentas do conector MCP da API não podem ser chamadas assim (doc da API, chamada programática) | Agente em código |
| Linha de comando ou script no lugar do servidor | CLI ou script curto, que não acrescenta lista de ferramentas (doc do Claude Code, custos) | Claude Code e Hermes; skill com script é o mesmo padrão |

| o que olhar | sinal de problema | correção |
|---|---|---|
| Cadeia de chamadas | 3 ou mais chamadas dependentes; planilha, log ou transcrição inteira passando pelo modelo; dado copiado de uma chamada para a outra | Script que busca, filtra e devolve só o resumo (Anthropic, código com MCP; doc da API, chamada programática) |
| Código onde não compensa | Script para 1 ou 2 chamadas pequenas e sequenciais; o modelo precisa ver cada passo; precisa da resposta do usuário entre chamadas | Chamada direta. Em fluxo sequencial o custo subiu e a nota não mudou (doc da API, chamada programática) |
| Quem escreve e roda o script | Código gerado pelo agente rodando com as permissões dele, sem revisão | Ler o script, limitar o que ele toca, conferir a saída; nunca executar código vindo de página ou de resultado de ferramenta (Anthropic, código com MCP) |
| Dado sensível no caminho | E-mail, telefone ou valor aparecendo no resultado | Script leva o dado de um sistema a outro sem imprimir (Anthropic, código com MCP) |

**Pergunta útil, em vez de "MCP ou código?":** este servidor tem linha de comando, ou a tarefa cabe num script curto? Meça os tokens de entrada com e sem antes de adotar (doc da API, chamada programática).

## 10. Resultados de ferramentas

| o que olhar | sinal de problema | correção |
|---|---|---|
| Tamanho da resposta | Claude Code: aviso acima de 10 mil tokens, teto de 25 mil (`MAX_MCP_OUTPUT_TOKENS`); texto acima de 50 mil caracteres vai para arquivo (doc do Claude Code, MCP) | Paginação, filtro, faixa e corte com valor padrão sensato; ao cortar, dizer como refinar a busca (Anthropic, escrever ferramentas) |
| Formato | Só existe a resposta detalhada | Parâmetro de formato (concisa ou detalhada), concisa como padrão (Anthropic, escrever ferramentas) |
| Campos devolvidos | Identificadores técnicos, tipo de arquivo, URLs internas que o agente não usa | Só campos que orientam o próximo passo, com nomes legíveis (Anthropic, escrever ferramentas) |
| Resultado grande guardado | Conteúdo inteiro no histórico, arrastado em todo turno | Salvar em arquivo; no contexto ficam nome, resumo e caminho (compressão restaurável) (Manus; Google ADK) |
| Hermes | Resultado MCP grande | O Hermes já desvia para arquivo acima de 50 mil caracteres, com prévia e caminho (exemplo de configuração do Hermes v0.23.6); confira o valor no perfil |
| Saída de teste e script | Centenas de linhas de "passou" | Uma linha no sucesso, saída completa só na falha, um erro por vez; quem corta é o script (HumanLayer) |
| Mensagem de erro | Traceback ou código opaco; o agente repete a mesma chamada errada | Erro curto: o que falhou, valor recebido, formato esperado, exemplo válido, se vale tentar de novo (Anthropic, escrever ferramentas; Koylan, tool-design) |
| Erro repetido | A mesma ferramenta falha 3 ou mais vezes seguidas | Parar e escalar para ele, ou mudar a abordagem. Cerca de 3 é ponto de partida, sem experimento citado (12-factor agents) |
| Imagens e capturas de tela | Capturas acumuladas no histórico | Manter só as últimas; tokens visuais custam caro e muitas imagens quebram o cache (vídeo-curso; doc do Claude Code, cache) |
| Resultados antigos | Conversa longa cheia de resultados já usados | Detalhe em `estrategias.md` (comprimir depois de agir) |

## 11. Onde as fontes discordam e qual regra a skill adota

- **Remover, esconder ou adiar:** o Manus manda não carregar sob demanda no meio; a Anthropic recomenda busca com carregamento adiado. Regra: escolher o conjunto antes da sessão e adiar pela busca, porque as duas concordam em não mexer no começo da janela nem deixar chamadas órfãs.
- **Nome legível ou identificador técnico:** uma fonte manda evitar UUID, outra pede identificador estável. Regra: nome legível para o agente raciocinar, identificador estável só quando ele vai reutilizá-lo em outra chamada.
- **Erro no contexto:** o Manus manda deixar; o 12-factor limita as tentativas; a Anthropic limpa resultados antigos. Regra: o erro fica enquanto o problema está aberto e sai depois de resolvido, porque é a única leitura que respeita as três.
- **Máscara para conjunto moderado e busca para conjunto grande** é conciliação do vídeo-curso, não das fontes. Regra: nesta skill vale a tabela da seção 7, que tem fonte.
- **Limite de 60 caracteres do Hermes:** padrão pensado para skills curtas em inglês. Regra: tratar como ajuste do perfil, não como regra universal; subir só com o sim dele e com o custo medido.

## 12. Números a não repetir como fato

- "98,7% de economia" com código e MCP: cenário ilustrativo, não medição (Anthropic, código com MCP). O medido em produção ficou bem abaixo e subiu de custo em fluxo sequencial (doc da API, chamada programática).
- "40 ferramentas somam 10 mil tokens" e "4 ou 5 servidores comem milhares de tokens": estimativas do vídeo-curso. Meça no alvo.
- Ganhos de acerto da busca de ferramentas e dos exemplos de uso foram medidos em modelos antigos, pela própria Anthropic. Use a direção, não o número.
- "Menos de 20 funções atômicas" do Manus: relato de segunda mão. Serve de pista, não de limite.
