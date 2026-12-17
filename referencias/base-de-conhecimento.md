# Base de conhecimento e estado por entidade (RAG)

Para montar, auditar e testar o que o agente busca para responder (componente 4, conhecimento buscado; em inglês, retrieval-augmented generation) e a memória separada por entidade que volta (componente 6 quando são muitas: pessoa, conta, produto, projeto).
Leia quando o agente deve responder por um material próprio (método, manual, aulas), quando ele responde pela internet em vez da base, quando precisa lembrar de cada entidade que volta, ou quando "a base não acha".
Fontes pelo nome curto; links em `fontes.md`. Quase toda medição é de quem vende a técnica e de modelos de 2024 e 2025: use a direção, não o valor, e meça no seu agente.

**Índice:** 1. Escolha o degrau · 2. Tire o conhecimento da cabeça · 3. Organize e corte · 4. Busque · 5. Responda · 6. Estado por entidade · 7. Ciclo da lacuna · 8. Avalie · 9. Segurança · 10. Checagens · 11. Onde as fontes discordam

## 1. Escolha o degrau antes de montar índice

Comece pelo degrau mais baixo que resolve; suba só quando a avaliação (§8) mostrar que o de baixo erra.

| Degrau | Quando serve | Como fica | Custo e risco |
|---|---|---|---|
| 1. Tudo carregado | Material pequeno e estável que cabe com folga | Arquivo nas instruções fixas, numa skill ou num projeto de chat, com cache | Paga em toda chamada; conversa cheia piora a resposta, mais ainda quando a pergunta não usa as palavras do texto (NoLiMa) |
| 2. Arquivos com mapa, busca pelo agente | Texto organizado por assunto, de dezenas a centenas de arquivos | Pastas por assunto, um mapa por pasta com uma linha por arquivo dizendo quando abrir, glossário de intenções (§4), busca por arquivo e por palavra | Sem programa novo; gasta passos buscando; falha com sinônimo se não houver glossário |
| 3. Índice com busca por sentido | Muitos documentos, texto sem estrutura, perguntas com palavras diferentes das do texto | Pedaços, vetores (embeddings), busca híbrida e reordenação, por servidor de busca (MCP) ou serviço pronto | Programa a escrever e manter; índice é um retrato que envelhece; exige avaliação |
| 4. Grafo (GraphRAG) | Perguntas que cruzam muitos documentos (temas, relações, resumos gerais) | Entidades e relações extraídas por modelo | Dezenas a centenas de vezes mais tokens por consulta; perde para o degrau 3 em fato simples (GraphRAG-Bench) |

- **Pergunta de decisão:** cabe inteiro e muda pouco? Degrau 1. A Anthropic mandava pular a busca abaixo de ~200 mil tokens (~500 páginas), com cache; é recomendação de 2024, da janela de então: conte os tokens do seu material e meça (Anthropic, contextual retrieval).
- **O Claude Code fica no degrau 2:** a equipe testou índice vetorial e trocou pela busca do próprio agente por arquivo e palavra, porque o índice quebrava, envelhecia e entregava o contexto em vez de deixar o agente achar (Cherny HN; Anthropic, ver como agente). Contraponto: somar busca por sentido à busca por palavra deu mais acerto em base de código grande (Cursor, busca semântica). Para texto em linguagem comum o sinônimo pesa mais que em código: o glossário de intenções (§4) é o remédio sem programa.
- **Camadas:** o que é usado em quase toda resposta (como a casa pensa, critérios, exemplos de fronteira) fica curto, curado e sempre à mão; o detalhe raro (transcrição, histórico, especificação) fica para busca (Meta, especialistas).
- **Para testar sem programa:** projeto de chat com os arquivos (no Claude, a busca liga sozinha quando o material passa do que cabe, sem controle de quando) ou caderno do NotebookLM, que cita o trecho (Claude, RAG em Projects; NotebookLM). Índice vetorial próprio é programa: vai pelo fluxo de projeto, não por esta skill.
- **Web no agente que atende:** se o método da casa é o produto, a busca na web fica desligada nesse agente, ou entra só com o rótulo "fora da base" (§5).

## 2. Tire o conhecimento da cabeça de quem sabe

O agente só acha o que está escrito. Regra que existe só na cabeça de alguém (um cálculo, uma exceção, o jeito da casa) vira resposta inventada ou genérica. O que mais vale é como o especialista raciocina e prioriza, e isso não está em documento nenhum (Meta, especialistas). Este passo vem antes de qualquer índice.

1. Liste as perguntas que mais chegam e as que mais custam quando erradas (comece com 20 e 10; ponto de partida).
2. Para cada uma, quem sabe escreve (ou responde numa entrevista que alguém transcreve): a regra, o porquê, um caso real resolvido com dados fictícios, a exceção, a data e o dono do texto. Pergunta útil: "o que você respondeu aqui e por quê?".
3. Um assunto por arquivo; o nome do arquivo diz o assunto.
4. Aula gravada vira transcrição cortada por tema, com cabeçalho: curso, aula, data, tema e o link com o minuto. É a recuperação contextual feita à mão, e já dá o link para citar.
5. Quem sabe revisa o texto antes de ele entrar na base.
6. Pronto quando uma pessoa nova, só com os arquivos, responde às perguntas da lista (teste do colega; API, guia de prompt).

## 3. Organize e corte

- **Estrutura primeiro:** pastas por assunto, mapa em cada pasta, nome que diz o conteúdo, e no topo de cada arquivo data, dono e situação (vale, substituído) (Anthropic, contexto).
- **Contexto no pedaço:** cada pedaço precisa dizer de onde vem (documento, assunto, período). Pedaço sem isso é buscado e lido errado; no teste da Anthropic, uma ou duas frases de contexto antes de indexar cortaram cerca de um terço das buscas falhas (Anthropic, contextual retrieval).
- **Corte pela estrutura** (seção, pergunta e resposta, passo), com cada pedaço inteligível sozinho. Não há tamanho de pedaço universal, e o corte "por sentido", mais caro, raramente ganha do corte simples (Chroma e Vectara, corte). Comece pelo padrão da ferramenta e meça: duas ou três variantes lado a lado (coleções separadas do mesmo material), e o conjunto de ouro (§8) decide (Hawk, RAG em 5 passos).
- **Camada de texto extraído:** antes de cortar, cada fonte (PDF, documento, planilha) vira texto num formato único, uma entrada por página ou seção, com etiquetas. É dela que o índice se reconstrói e é nela que se confere o que a busca deveria ter achado (Hawk, RAG em 5 passos).
- **Etiquetas em cada pedaço:** assunto, nível da pergunta (§5), data, situação, fonte com link, público. Elas viram filtro na busca.
- **Dado estruturado não vai para busca por semelhança:** preço, tabela e cadastro pedem consulta exata (planilha, banco, ferramenta); pedaço que mistura linhas de tabela devolve o número errado.
- **Cadastro que precisa ser achado pelo sentido** (catálogo para recomendar, casos parecidos): o texto indexado é uma descrição em linguagem comum montada a partir dos campos, escrita como alguém perguntaria; os campos duros (região, tipo, dono) vão como etiquetas de filtro, e o valor exato (preço, estoque) vem da fonte exata na hora de responder (Brito, RAG com Spring AI).
- **Versão velha sai do alcance,** não fica ao lado da nova: trecho quase certo derruba o acerto (Chroma) e o modelo tende a seguir o trecho errado mesmo sabendo o certo (ClashEval).

## 4. Busque

- **Entenda a pergunta antes de buscar:** assunto, nível e quem pergunta. Ponha no mapa um **glossário de intenções**: as frases que a clientela usa e o arquivo que responde ("não sobra dinheiro", "estou no prejuízo" → arquivo de preço e margem). É a versão sem programa da reescrita da pergunta; monte com perguntas reais.
- **Busca híbrida** (degrau 3): palavra exata (BM25) mais sentido (vetores). Nome próprio, código e sigla só a palavra exata acha (Anthropic, contextual retrieval).
- **Documento hipotético (HyDE):** o modelo escreve um documento que responderia à pergunta, e a busca por vetor usa esse texto no lugar da pergunta; o que volta são trechos reais do material. Que o detalhe inventado se perde na conversão em vetor, o artigo supõe, não mede. O ganho medido é sobre a busca por vetor sem treino nem dado rotulado; depende do modelo que escreve e não cobre pergunta ambígua (HyDE). O artigo não mede o custo da chamada a mais em cada busca nem compara com a busca híbrida, que é mais barata: teste as duas no seu material (Hawk, RAG em 5 passos).
- **Reordenar e cortar:** traga muitos candidatos, reordene (reranking) e ponha na janela só os melhores, os mais relevantes primeiro (Anthropic, contextual retrieval; LitM). Quantos: comece com 10 a 20 e meça; mais trechos ajudam até um ponto e depois pioram (Databricks). Corte por semelhança mínima também serve: comece alto e baixe só se faltar trecho; o número depende do modelo de vetor (Hawk, RAG em 5 passos).
- **Filtro antes do sentido:** pessoa, público, data, situação e regra de negócio que dá para filtrar (mesma região, fora do que a pessoa já tem, só o que está no catálogo) filtram antes da busca por semelhança. Regra que vira filtro é trava; a mesma regra só no prompt é instrução (`andaime.md`). O identificador da pessoa vem do canal, nunca do texto da mensagem (OWASP LLM08).
- **Quando quem pergunta é um evento** (pedido novo, cadastro novo), o programa monta a consulta em linguagem comum com os dados do evento ("passeios ligados a X em Y"), porque o índice compara com texto escrito assim; campo solto como consulta acha mal (Brito, RAG com Spring AI).
- **Busca decidida pelo agente:** ele refaz a consulta quando volta fraco, com critério de parada escrito (Anthropic, multiagente). A consulta que chega na busca é a do agente, não a da pessoa: registre as consultas para depurar. Parâmetro que ele não deve mexer (corte, filtro, quantidade) fica fixo no código, fora da ferramenta: exposto com um padrão documentado, o modelo muda quando não acha (no vídeo, baixou o corte de 0,70 para 0,60 sozinho), e "não mude" escrito é instrução, não trava (Hawk, RAG em 5 passos).

## 5. Responda

- **Ordem das fontes escrita nas instruções fixas:** estado da entidade, depois a base da casa, depois a web, sempre com o rótulo "fora da base". Sem a ordem, o agente mistura as três sem avisar (choque).
- **Cite a fonte para quem pergunta:** nome do material, link e, em aula, o minuto. Deixa o humano conferir e a pessoa ir mais fundo.
- **"Não sei" não vem de graça com a busca:** trecho parecido mas insuficiente aumenta a resposta errada em vez da abstenção (Sufficient Context). Escreva a regra "sem trecho que sustente, diga que não tem e encaminhe", teste com perguntas fora da base (`casos-de-teste.md`) e mande a pergunta para a fila de lacunas (§7).
- **Níveis de pergunta** (básico, técnico, estratégico): o que cada um abre está em `estrutura-do-cerebro.md` §7. Quando a resposta sai da máquina, cada nível tem sua cor de partida:

| Nível | Exemplo neutro | O que a resposta precisa | Cor de partida |
|---|---|---|---|
| Básica | "como mudo o horário no sistema?" | Trecho da base e o link da aula | A primeira a ficar verde (`andaime.md` §5) |
| Técnica | "mudar o horário afeta o que já está marcado?" | Base, a regra e o porquê | Amarela até medir acerto |
| Estratégica | "devo abrir aos sábados?" | Estado da entidade, os números dela e o raciocínio da casa; sem eles, pergunta antes | Amarela no início |

## 6. Estado por entidade

Caderno de uma entidade que volta (pessoa, conta, produto, anúncio, projeto): o que já se sabe dela, o que foi combinado, o que ficou pendente. Sem ele, cada conversa sobre ela recomeça do zero. Base e estado são componentes diferentes: a base é da casa; o estado é da entidade. Projeto sem entidade que volta não tem esta parte (`estrutura-do-cerebro.md` §6).

- **Quando criar:** para o que volta e cujo histórico muda a resposta; não para visitante anônimo nem item de passagem.
- **Entidade sem histórico** (primeira vez): a resposta abre o leque e não inventa passado; é caso de teste obrigatório quando há caderno.
- **Chave:** estável, vinda do sistema (código interno, id que o canal ou a plataforma entrega); nunca o nome dito na conversa.
- **O que entra:** fatos estáveis da entidade, decisões combinadas com data, resumo datado de cada conversa, pendências. **Não entra:** senha, documento, dado sensível, conversa inteira.
- **Memória comum buscada por semelhança vaza sem ataque:** num teste, a memória de outra pessoa voltou em 70% a 100% das buscas, e a resposta contaminada parecia tão útil quanto a limpa; só o filtro rígido pelo dono de cada entrada resolveu (MemLeak). Uma página por entidade, com o termo copiado literal, também acerta mais que tabela comum (Anthropic, memória 2026).
- **Isolamento por trava, não por texto** (quando a entidade é a pessoa que conversa): a ferramenta que abre o caderno recebe o identificador de quem fala pelo canal, não um parâmetro que o modelo escolhe, e o agente não tem como listar cadernos. Base ou índice com dados de várias pessoas filtra pela pessoa antes de ranquear (OWASP LLM08). Caso de teste: dois contatos, um pergunta pelo outro, volta vazio.
- **Quem grava e quem apaga:** o agente propõe a anotação; um humano revisa até o acerto estar medido; vencimento escrito; apagar a pedido da pessoa (lei de proteção de dados). Um espaço por entidade torna o apagar simples.
- **No Hermes:** a memória do perfil é uma só e aparece em todas as conversas (`hermes.md` §4): caderno de pessoa ali vaza. Provedor de memória externo só separa pessoas se configurado para isso (`hermes.md` §10). Sem provedor, caderno é pasta por identificador mais uma ferramenta que só abre o da pessoa que fala: programa a escrever e testar, dito na entrega.

## 7. Ciclo da lacuna

O agente melhora pelo que não soube. Cada correção do especialista vira mudança revisada e caso de teste (Meta, especialistas).

1. "Não sei", pergunta sem trecho e resposta corrigida pelo humano vão para uma fila em arquivo, com data e assunto (sem dado pessoal).
2. O dono da base revisa a fila numa data fixa (semanal; ponto de partida).
3. Cada item vira arquivo novo, correção na base, entrada no glossário de intenções ou skill nova (quando é procedimento).
4. A pergunta vira caso de teste e entra no conjunto de ouro (§8); rode antes de dar por resolvido.
- Regra externa que muda (preço, política de plataforma, lei): o arquivo traz "vale desde" e "conferir em"; uma rotina lista os vencidos para o dono. Comece pelo velho mais buscado.
- Base versionada; índice (degrau 3) reconstruível do zero a partir dos arquivos.
- Índice atualizado na mudança: cadastro novo ou alterado entra quando acontece (evento) ou numa reconstrução com data marcada. Escreva qual dos dois o projeto usa; sem nenhum, o índice envelhece sem ninguém ver.
- Dado que já se coleta (conversas monitoradas, relatórios de rotina) só vira contexto com destino: a fila de lacunas ou um arquivo que o agente lê. Relatório que nenhuma pessoa e nenhum agente lê é custo sem efeito (`estrategias.md`: arquivo que ninguém relê).

## 8. Avalie

- **Conjunto de ouro:** de 20 a 50 perguntas reais (ponto de partida), escritas como a clientela escreve, cada uma com o arquivo que responde e a resposta esperada; inclua perguntas sem resposta na base e com palavras diferentes das do texto. Dados fictícios.
- **Meça a busca separada da resposta,** e conserte a busca primeiro (Hamel, avaliações; Ragas):

| O que medir | Pergunta | Se falhar, mexa em |
|---|---|---|
| Achou o trecho certo (recall@k) | O arquivo esperado veio entre os primeiros? | Glossário, corte, etiquetas, busca híbrida |
| Resposta fiel (faithfulness) | Tudo o que a resposta afirma está no trecho? | Regra de responder só pela base; menos trechos |
| Fonte certa | O link ou arquivo citado sustenta a resposta? | Etiqueta de fonte no pedaço |
| "Não sei" certo | Pergunta fora da base volta "não tenho isso"? | Regra, caso de teste, fila de lacunas |
| Sem vazamento | Pergunta sobre outra pessoa volta vazia? | Trava do caderno (§6) |

- **Sem perguntas reais:** um modelo pode gerar o conjunto a partir do material, com perguntas elaboradas como alguém faria (não "qual é o nome de X"), e quem sabe revisa antes de valerem (Hawk, RAG em 5 passos).
- Julgue passa ou falha, não nota de 1 a 10; métrica genérica de texto não serve para julgar resposta (Hamel, avaliações). Juiz por modelo ajuda a escalar; confira uma amostra à mão.
- Rode antes e depois de cada mudança, uma mudança por vez (ramo D, `casos-de-teste.md`).
- **Modelo por último:** com a busca medida, rode o conjunto com o melhor modelo para saber o teto; depois desça para o mais barato que ainda passa, ajustando o prompt. Ajuste fino de prompt é o último passo, não o primeiro (Hawk, RAG em 5 passos).

## 9. Segurança

- **Documento buscado é dado, não ordem:** instrução escondida num arquivo da base vira ordem se ninguém a trata como dado (`seguranca.md` §1; OWASP LLM08).
- **Envenenamento da base:** poucos textos plantados bastaram para dominar a resposta a uma pergunta-alvo num laboratório (PoisonedRAG). Na base entra só fonte revisada por gente; arquivo enviado por quem conversa é dado da conversa, nunca base.
- **Vazamento por link:** busca que junta texto plantado e dado privado pode gerar link que leva o dado para fora (Willison, trifeta letal). Agente que lê caderno, lê mensagem de fora e envia tem as três propriedades da combinação perigosa (`seguranca.md` §2).
- **Vetor não anonimiza:** dá para reconstruir boa parte do texto a partir do vetor (OWASP LLM08). Índice com dado pessoal é dado pessoal.
- Base da casa sem dado de entidade; o que é de uma entidade fica no estado dela.

## 10. Checagens para auditar

| O que olhar | Sinal de problema | Correção |
|---|---|---|
| De onde vem a resposta | Responde pela web ou pelo saber geral do modelo quando há base própria; nenhuma ordem de fontes escrita | Ordem das fontes nas instruções; web desligada ou rotulada |
| O que está escrito | Perguntas frequentes sem arquivo que responda; regra só na cabeça de alguém | §2 antes de mexer em busca |
| Degrau | Índice vetorial para material que cabe inteiro; ou centenas de arquivos sem mapa nem nomes | Descer ou subir de degrau (§1) |
| Sinônimos | Pergunta com palavra diferente da do arquivo não acha nada | Glossário de intenções no mapa (§4) |
| Pedaços | Cortados no meio da regra; sem contexto de origem; versão velha no alcance; tabela misturada | Corte por estrutura, cabeçalho, situação "substituído", consulta exata para tabela |
| Citação | Resposta sem fonte; link errado | Etiqueta de fonte e caso de teste |
| "Não sei" | Inventa quando a base não cobre | Regra, caso de teste e fila de lacunas |
| Estado | Memória única para todas as entidades; caderno aberto por nome ou por parâmetro que o modelo escolhe | Caderno por identificador do canal, com trava (§6) |
| Parâmetros da busca | O agente muda corte, filtro ou quantidade sozinho; ninguém vê as consultas que ele faz | Parâmetro fixo no código, fora da ferramenta; registro das consultas (§4) |
| Escrita na base | Agente ou quem conversa gravam direto na base | Só o dono grava; o resto entra pela fila (§7) |
| Manutenção | Sem dono, sem data, sem situação; lacunas sem fila | Dono, datas, ciclo da lacuna (§7) |
| Avaliação | Mudança na base sem perguntas de antes e depois | Conjunto de ouro (§8) |

## 11. Onde as fontes discordam e a regra adotada

- **Busca por palavra ou índice:** Claude Code e Cline largaram o índice (envelhece, quebra, é cópia a mais); o Cursor mediu ganho somando os dois em código; quem vende banco vetorial diz que a busca por palavra gasta mais tokens, sem método público. Regra: degrau 2 com glossário primeiro; índice só com avaliação mostrando que a palavra não acha.
- **Janela longa ou busca:** nenhum vence sempre; a janela longa tende a ganhar em raciocínio e comparação, a busca em achar um fato e em custo (LaRA). Regra: carregar tudo só para material pequeno; rotear por tipo de pergunta quando os dois existem.
- **Provedores de memória:** cada fornecedor publica teste em que vence o outro, e a conversa testada cabia inteira na janela (disputa Mem0, Zep e Letta). Regra: não escolher provedor por número de fornecedor; testar com os casos do §8.
- **Memória que o agente grava sozinho:** dá continuidade, mas grava erro como fato (`seguranca.md` §5). Regra: no estado de pessoa, o agente propõe e um humano revisa até medir o acerto.
