# Estratégias: anotar, selecionar, comprimir, isolar

Para que serve: escolher e aplicar as 4 estratégias no alvo, com técnica, quando usar, quando não usar e custo de cada uma.
Leia quando: no plano de um agente novo (a seção "4 estratégias aplicadas"), ao escrever a correção de um achado ou ao decidir onde uma informação deve morar.
As 4 estratégias são o quadro da LangChain (LangChain; Lance Martin): anotar (write), selecionar (select), comprimir (compress), isolar (isolate).

Índice: 1. Qual estratégia · 2. Anotar · 3. Selecionar · 4. Comprimir · 5. Compactação por plataforma · 6. Isolar · 7. Discordâncias e regra adotada

## 1. Qual estratégia

Pergunta-guia para cada item do contexto: entra, fica de fora ou entra comprimido? (vídeo). Cada item precisa merecer o lugar (Breunig).

| Situação no alvo | Estratégia primeiro | Por quê |
|---|---|---|
| Informação precisa sobreviver à compactação ou à sessão | anotar | o que não foi anotado some quando a janela é resumida (vídeo; Anthropic, contexto) |
| Muita coisa disponível, pouca necessária a cada passo | selecionar | tudo no contexto influencia a resposta (Breunig) |
| Tudo é relevante, mas cresce sem parar | comprimir | conversa com muito vai e vem pede compactação (Anthropic, contexto) |
| Trabalho com frentes independentes ou leitura volumosa | isolar | o material bruto fica na janela do subagente (Anthropic, contexto) |
| Tarefa longa com marcos claros | anotar (notas e plano em arquivo) | serve a trabalho iterativo com marcos (Anthropic, contexto) |

Antes de aplicar qualquer uma: meça o que o agente carrega e tenha um caso de teste que diga se melhorou ou piorou (LangChain). Comece pela mais simples que funcione (Anthropic, contexto).

## 2. Anotar

Guardar fora da janela para trazer de volta depois. Só ajuda se o agente puxar de volta a coisa certa na hora certa (vídeo).

**Rascunho dentro da janela x arquivo fora dela.** Espaço para raciocinar não é persistência: a ferramenta "think" só acrescenta o pensamento ao registro da conversa, então o texto fica dentro da janela e some na compactação (Anthropic, think tool). Regra adotada: para pensar antes de agir, use raciocínio estendido ou pausa de conferência; para guardar, use arquivo. A própria Anthropic hoje recomenda o raciocínio estendido no lugar da ferramenta "think" na maioria dos casos (Anthropic, think tool, nota de 2025-12).

**Arquivo de regras** (memória procedural): entra no início de toda sessão. Leva só o que vale para qualquer tarefa: o quê, o porquê e o como do projeto; o resto vai para arquivos por assunto, com ponteiro (HumanLayer, arquivo de regras). Calibrar o texto é assunto de `instrucoes.md`.

**Memória**, três tipos (LangChain; Lance Martin):
- fatos (semântica): o que é verdade sobre o usuário ou o domínio;
- episódios (episódica): como algo parecido foi feito antes; servem de exemplo;
- procedimentos (procedural): instruções permanentes, isto é, o arquivo de regras.

**Estado e plano em arquivo**: plano, lista de itens verificáveis e arquivo de progresso, relidos no começo de cada sessão (Anthropic, andaimes longos; Manus).

| O que olhar | Sinal de problema | Correção |
|---|---|---|
| Onde vive o plano | Só na conversa; some depois de compactar | Gravar o plano em arquivo logo no começo e reler ao retomar (Anthropic, multiagente) |
| Nota de progresso | Falta o feito, o testado, os problemas ou o próximo passo | Gabarito fixo atualizado ao fim de cada sessão (Anthropic, andaimes longos) |
| Critério de pronto | O agente declara a tarefa feita cedo | Lista de itens verificáveis, todos começando como não feitos (Anthropic, andaimes longos) |
| Formato do estado | Itens somem ou são reescritos | Estrutura com um único campo editável e regra de nunca remover item, com o motivo (Anthropic, andaimes longos) |
| Frequência de atualizar o plano | Parte grande das ações só reescreve a lista | Atualizar por fase, não a cada passo (Lance Martin sobre o Manus) |
| Memória: data e validade | Fato sem data; fato que contradiz o estado atual | Data absoluta, validade, expirar; invalidar a versão velha em vez de manter as duas (Murat, memória) |
| Memória: crescimento | Só cresce; entradas repetidas ou contraditórias | Uma entrada por fato; consolidação periódica (LangChain; Murat, memória) |
| Memória: escopo | Temporário, da sessão e permanente no mesmo lugar | Separar por escopo e validade (Google ADK, docs) |
| Memória gravada pelo agente | Grava a própria fala ou preferências sem revisão; texto com cara de ordem | Aprovação ou revisão antes de gravar; conteúdo gravado é dado, não ordem (Murat, arquivos; Murat, superfície de instrução) |
| Memória reescrita inteira | O arquivo encolhe de uma vez a cada sessão | Entradas itemizadas, atualização por acréscimo ou troca de item (Murat, auto-melhoria) |

Quando não anotar: tarefa de um turno, ou quando o contexto cabe com folga (Murat, arquivos).
Custo: arquivo que ninguém relê é peso morto; memória que só cresce vira fonte de envenenamento (Murat, memória).

## 3. Selecionar

Dar ao agente o que ele precisa para este passo, não tudo. A pergunta-chave é quem decide o que entra (vídeo).

**Busca tradicional x busca decidida pelo agente.**
- Tradicional (RAG): o sistema busca os trechos mais parecidos com a pergunta e os cola no contexto, de uma vez (Anthropic, multiagente).
- Decidida pelo agente (agentic RAG): o agente escolhe o que buscar, refina a consulta e decide quando parar; serve porque o relevante muda a cada passo (vídeo; Anthropic, multiagente).
- Custo da busca na hora: mais lenta e exige ferramentas e orientação; sem orientação o agente segue becos sem saída (Anthropic, contexto).

**Estratégia híbrida.** O essencial e estável entra sempre carregado; o resto o agente busca sob demanda. É como o Claude Code faz: `CLAUDE.md` no início, busca de arquivos na hora, sem índice que envelhece (Anthropic, contexto). O que é quase certo de ser usado pode vir pronto, buscado antes por código (12-factor). Regra de segurança ou de correção crítica fica sempre carregada (Murat, arquivos).

**Ponteiros e nomes como pista.** Guarde identificadores leves (caminho, link, consulta) e abra o conteúdo quando precisar. Nome do arquivo, pasta, data e tamanho já dizem propósito e relevância, quase de graça (Anthropic, contexto).

| O que olhar | Sinal de problema | Correção |
|---|---|---|
| Documento inteiro nas instruções fixas "para garantir" | Peso em toda chamada para algo usado às vezes | Ponteiro (caminho, link) e ferramenta para abrir quando precisar (Anthropic, contexto) |
| Nomes e pastas | Nomes genéricos, tudo numa pasta, sem data; o agente abre o arquivo errado | Nome, pasta e data que digam o que é (Anthropic, contexto) |
| Quantos trechos entram por busca | Dezenas de trechos sem ganho de acerto | Reordenar por relevância e cortar a lista: mais documentos rendem pouco (Lost in the Middle) |
| Versões parecidas na base ou na memória | Resposta confiante com dado vencido | Remover duplicatas, datar, apagar a versão antiga: trecho quase certo derruba o acerto (Chroma) |
| Jeito de buscar | Consultas longas que voltam vazias; mesma busca repetida | Começar curto e amplo, avaliar, afunilar (Anthropic, multiagente) |
| Memória injetada | Memória inteira em toda chamada, crescendo | Fixo só o universal; o resto buscado; combinar pré-carga por semelhança com busca por ferramenta (Google ADK, docs) |
| Memória do assunto errado | Recupera item de tema parecido, mas de outro contexto | Marcar domínio ou origem na entrada e filtrar na leitura (Murat, memória) |
| Ferramentas e skills que o agente vê | Muitas carregadas, poucas usadas; escolha errada | Kit por agente, escolhido antes da sessão; não trocar no meio, porque quebra o cache e deixa chamadas antigas órfãs (Manus; equipe do Claude Code, cache) |

Quando não selecionar por busca: conteúdo pequeno e estável cabe sempre carregado, e buscar custaria mais que carregar (Anthropic, contexto).
Custo: errar a seleção é fácil numa coleção grande, e o item errado entra na resposta sem ninguém pedir (LangChain); informação certa no meio de muitos trechos chegou a render menos que nenhum trecho (Lost in the Middle).

## 4. Comprimir

Reduzir tokens mantendo o que importa ao trabalho em curso (vídeo). Os três momentos são do vídeo; as técnicas vêm das fontes indicadas.

| Momento | Técnica | Quando usar | Fonte |
|---|---|---|---|
| Antes de entrar | Dividir em pedaços coerentes, cortando em título ou parágrafo, não no meio da ideia | Base grande buscada por trechos | vídeo; Murat, fundamentos |
| Antes de entrar | Reordenar por relevância e cortar a lista | Busca que devolve muitos trechos | vídeo; Lost in the Middle |
| Antes de entrar | Saída grande vai para arquivo; no contexto ficam caminho e resumo curto | Página, PDF, planilha, JSON, registro | Manus; ADK, artefatos |
| Antes de entrar | Saída de teste ou script: uma linha no sucesso, completa só na falha | Comandos que imprimem muito | HumanLayer, saída enxuta |
| Durante | Resumo corrente com seções fixas | Conversa longa e contínua | vídeo; Murat, compressão |
| Durante | Últimas mensagens literais, resumo do resto | O agente precisa do detalhe recente | vídeo; Hermes v0.23.6 |
| Durante | Corte por regra fixa (descartar mensagens antigas) | Histórico de pouco valor | vídeo; LangChain |
| Durante | Consolidar pedido dado em fatias num bloco único e recomeçar | A resposta final ignora parte do pedido | Breunig, via estudo de conversas em vários turnos |
| Depois de agir | Limpar resultados antigos de ferramentas já usados, deixando a referência | Resultado que o agente já aproveitou | Anthropic, contexto; Lance Martin sobre o Manus |
| Depois de agir | Tirar do histórico as tentativas de um erro já resolvido | Depois que o problema fecha | vídeo; 12-factor |

**Seções do resumo** (esquema explícito supera resumo livre): objetivo, restrições do usuário, feito, decisões e porquê, estado atual, falha em aberto, próximos passos, arquivos e identificadores literais (Murat, compressão; HumanLayer, método em fases). O Hermes já usa um molde parecido no resumo automático (Hermes v0.23.6).

**Últimas mensagens literais**: o vídeo dá 10 como exemplo; o Hermes protege no mínimo 20 por padrão (vídeo; Hermes v0.23.6). Ponto de partida; meça no seu agente.

**Limpar em lote.** Cada edição do histórico invalida o cache dali em diante; limpe de uma vez, com ganho mínimo (API, edição de contexto). Por isso o Hermes vem com a poda proativa desligada (Hermes v0.23.6).

**Compressão restaurável.** Ao tirar um conteúdo, deixe sempre o caminho ou o link para buscar de novo; compressão sem volta é risco, porque não se sabe o que será decisivo depois (Manus).

**O erro fica até ser corrigido e depois sai.** Enquanto o problema está aberto, a ação que falhou e a mensagem de erro ficam no contexto: são a evidência que evita repetir (Manus). Depois de cerca de 3 tentativas iguais, pare e escale para uma pessoa (12-factor; ponto de partida). Resolvido, as tentativas saem ou viram uma linha de lição (vídeo; 12-factor).

**O que nunca se comprime**
- Definições de ferramentas (Murat, compressão).
- Identificadores literais: caminhos, nomes de arquivo, códigos, números, comandos exatos; vão numa seção própria e são conferidos contra a fonte antes de descartar o original, porque o resumo pode inventar detalhe plausível (Murat, compressão).
- Restrições, inclusive as dadas pelo usuário nos primeiros turnos: extrair para arquivo ou para as instruções fixas (Murat, compressão).
- As próprias instruções fixas (Murat, otimização).

| O que olhar | Sinal de problema | Correção |
|---|---|---|
| Resultados antigos no histórico | Saídas já usadas continuam inteiras muitas chamadas depois | Trocar por referência; manter inteiros só os recentes (Lance Martin sobre o Manus; Anthropic, contexto) |
| Resumo da compactação | Texto livre; falta decisão, pendência ou identificador | Seções fixas acima e instrução do que preservar (Murat, compressão; Breunig) |
| Depois do resumo | O agente relê arquivos que já tinha lido ou refaz trabalho | Resumo pobre: enriquecer as seções (Murat, compressão; Anthropic, contexto) |
| Prova do resumo | Ninguém conferiu o que sobreviveu | Sondas: qual era o erro? que arquivos mudaram? o que foi decidido e por quê? qual o próximo passo? Comparar com antes (Murat, compressão) |
| Resumos em cadeia | Vários ciclos de resumo sobre resumo | A perda se multiplica: 3 ciclos a 95% deixam 0,0125% do original; voltar à fonte ou ao arquivo (Murat, compressão) |
| Tentativas erradas visíveis | O agente insiste no caminho errado | Sessão nova com resumo limpo, cortando antes do ponto onde o erro entrou (Breunig; Murat, degradação) |

Quando não comprimir: conversa curta que cabe com folga; resultado ainda em uso na rodada atual (Murat, otimização).
Custo: compactação agressiva perde contexto sutil cuja importância só aparece depois (Anthropic, contexto); cada edição quebra o cache (API, edição de contexto).

## 5. Compactação automática por plataforma

A compactação automática é rede de segurança; o ideal é comprimir de propósito antes dela (vídeo; HumanLayer, método em fases).

| Plataforma | Quando dispara | Como ajustar | O que se perde |
|---|---|---|---|
| Claude Code | Perto da janela de autocompactação; em modelos com janela de 1M, o padrão `auto` é 400K e dispara perto de 367K (doc. Claude Code, conferida em 2026-12) | `/autocompact`, `autoCompactWindow` nas configurações, variável `CLAUDE_CODE_AUTO_COMPACT_WINDOW`; `/compact <foco>` e uma seção de instruções de compactação no `CLAUDE.md` (doc. Claude Code) | Instruções dadas só na conversa, `CLAUDE.md` de subpasta e regras com caminho; o `CLAUDE.md` da raiz é relido do disco (doc. Claude Code) |
| Hermes | `compression.threshold` 0,50 da janela, com piso de 0,75 para janelas abaixo de 512K; com janela de 1M, só perto de 500K (Hermes v0.23.6) | `compression.threshold_tokens` para compactar antes; comando manual `/compress` (Hermes v0.23.6) | O meio da conversa vira resumo; se o resumo falhar, o padrão descarta o meio com um marcador (Hermes v0.23.6) |

Confira na versão instalada: estes valores mudam entre versões. O "95% da janela" do vídeo é de 2025 e não vale para o Claude Code atual (doc. Claude Code).
Checagem: instrução que precisa sobreviver à compactação está num arquivo relido do disco, não só na conversa.

## 6. Isolar

Dar a uma parte do trabalho uma janela própria e limpa; volta só o resumo (vídeo; Anthropic, contexto). Também evita contaminação: a pesquisa bruta não fica na janela de quem vai executar (vídeo).

**Quando compensa**
- Frentes independentes, que rodam em paralelo; leitura ou busca volumosa (Anthropic, multiagente).
- Revisão: um revisor com janela limpa acha mais erro por não herdar o contexto do autor (Cognition 2026).
- Uma sessão por assunto: o assunto anterior contamina o atual (Breunig).

Ponto de partida de 2026: um agente com skills sob demanda; dividir só quando o contexto de uma parte atrapalha a outra, há partes independentes em paralelo, ou ferramentas e instruções entram em conflito. Divida pelo contexto que cada parte precisa, não pelo papel (planejador, executor, revisor viram telefone sem fio); vários agentes gastam de 3 a 10 vezes mais tokens (Anthropic, multiagente 2026).

**Quando não usar**
- Tarefa sequencial, simples, de um arquivo só, ou que precisa do mesmo contexto entre passos (Anthropic, multiagente; guia de prompt da Anthropic).
- Dois ou mais agentes escrevendo na mesma obra em paralelo: decidem coisas incompatíveis (Cognition 2025 e 2026).
- Poucas subtarefas: abaixo de 3, a coordenação tende a custar mais do que economiza (Murat, otimização; ponto de partida).

**Custo.** Agente gasta cerca de 4 vezes os tokens de um chat; sistema com vários agentes, cerca de 15 vezes (Anthropic, multiagente). [Provável] Num plano por assinatura isso aparece como limite consumido mais rápido. Supervisor que reescreve a resposta do subagente perde fidelidade (Murat, arquitetura).

**Como escrever o pedido ao subagente** (Anthropic, multiagente):
1. Objetivo: uma tarefa central, com o porquê.
2. Formato de saída: o que volta, em que estrutura e tamanho.
3. Ferramentas e fontes: quais usar e em quais confiar.
4. Limites: o que fica fora do escopo e quanto esforço gastar.
Pedido de uma linha faz subagentes duplicarem trabalho ou errarem o alvo (Anthropic, multiagente).
Exemplo neutro (agente de agenda de uma clínica fictícia): "Leia as regras de remarcação na pasta de políticas e devolva, em até 10 linhas, as condições de cancelamento com o arquivo e a linha de cada uma; só leitura; não abra a pasta de pacientes."

**O que volta**
- Resumo destilado, na ordem de 1.000 a 2.000 tokens, depois de o subagente gastar dezenas de milhares (Anthropic, contexto).
- Material grande vai para arquivo; volta só o caminho (Anthropic, multiagente).
- Cada afirmação aponta para o que foi lido ou executado na sessão (Murat, arquitetura).

| O que olhar | Sinal de problema | Correção |
|---|---|---|
| Pedido ao subagente | Uma frase vaga | Os 4 itens acima (Anthropic, multiagente) |
| Retorno | Transcrição ou material bruto na janela principal | Resumo em formato fixo; o grande em arquivo (Anthropic, contexto) |
| Quantos subagentes | Muitos para pergunta simples | Esforço proporcional escrito no pedido (Anthropic, multiagente) |
| O que o subagente herda | Histórico inteiro do pai por padrão | Quem só lê ou revisa recebe o mínimo (ADK; Lance Martin sobre o Manus) |
| Passagem de bastão | O novo agente trata as ações do anterior como suas | Recontar como narrativa e atribuir quem fez o quê (ADK) |

## 7. Discordâncias e regra adotada

- Erro no contexto: o Manus manda manter, o vídeo manda comprimir a tentativa falha; a skill mantém enquanto o problema está aberto e tira depois de resolvido, porque o erro aberto é evidência e o resolvido é ruído.
- Plano recitado: o Manus reescrevia a lista a cada passo e depois abandonou pelo custo; a skill quer plano em arquivo atualizado por fase.
- Contexto do subagente: a Cognition (2025) pede o rastro completo, Anthropic e ADK pedem o mínimo; a skill passa o mínimo a quem só lê e mantém a escrita num agente só (Cognition 2026).
- Vários agentes: a Cognition (2025) diz não construir, a Anthropic mostra ganho em pesquisa; a skill usa subagente para ler e pesquisar, não para escrever em paralelo, ponto em que as duas convergiram.
- Momento de compactar: a HumanLayer fala em 40% a 60% da janela, a coleção do Murat em 70% a 80%, o Hermes em 50% ou 75%; nenhum número foi medido em comum, então a skill trata todos como ponto de partida e mede no alvo.
- Rascunho como "anotar": LangChain e Breunig chamam a ferramenta "think" de rascunho, mas ela fica dentro da janela; a skill separa raciocinar de guardar.
