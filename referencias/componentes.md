# Componentes do contexto: perguntas e checagens

Um bloco por componente do contexto (o que o agente lê): o que é, perguntas para projetar, checagens para auditar, a estratégia que mais ajuda e onde olhar.
Leia no ramo Projetar ao preencher a tabela dos 7 componentes do plano, e no ramo Auditar ao percorrer os componentes atrás de achados.
Como usar: pergunta que os arquivos do alvo não respondem vira decisão a propor. Linha da tabela só vira achado com prova (`arquivo:linha` ou número medido) e consequência; tamanho ou contagem sozinhos são pista.
Fontes curtas: Anthropic (posts de engenharia), vídeo (curso de origem), Breunig (falhas de contexto), Chroma (degradação por tamanho), LitM (perda no meio), RAG-MCP, Manus, ECC (auditoria de arquitetura), Murat (coleção de skills de contexto), Hermes (código v0.23.6), doc CC (documentação do Claude Code). Links em `fontes.md`.

**Índice:** 1. Instruções fixas · 2. Definições de ferramentas · 3. Resultados de ferramentas · 4. Conhecimento buscado · 5. Histórico da conversa · 6. Memória · 7. Estado e plano · 8. Entrega (fora dos 7)
## 1. Instruções fixas (system prompt)
**O que é:** o texto que entra em toda chamada. Num agente ele define o trabalho (papel, fluxo por tipo de pedido, ferramenta por situação, o que fazer no erro, limites), não só o tom (Anthropic; vídeo).
**Estratégia que mais se aplica:** selecionar. Fixo pequeno e essencial; o que serve só às vezes vai para sob demanda (skill, arquivo lido na hora).

**Perguntas para projetar**
- Que trabalho ele faz, para quem, e como é cada tipo de pedido? Escreva o fluxo de cada tipo, não uma lista de casos de borda.
- Quais "nunca" e "só com o seu ok" existem? Cada um vira trava na configuração; no texto fica só o porquê.
- Em quantos arquivos ficam as regras e quem manda quando dois discordam? Uma fonte por regra, ordem de autoridade escrita.
- O que é crítico? Vai no começo ou no fim do arquivo.

**Checagens para auditar**

| O que olhar | Sinal de problema | Correção |
|---|---|---|
| Ações com efeito (gravar, enviar, apagar, pagar) | "Sempre" ou "nunca" só no texto, sem trava (ECC; doc CC: instrução é contexto, não imposição) | Travar por permissão, aprovação ou ferramenta desligada; testar um pedido que viole |
| Fontes de instrução cruzadas duas a duas | A mesma ação mandada num arquivo e proibida em outro: choque (Breunig; ECC) | Decidir quem manda, escrever a ordem e apagar a versão perdedora |
| Altitude | Cadeias de se-então e listas exaustivas, ou frases vagas sem sinal do que é boa saída (Anthropic) | Papel, escopo, roteiro curto e heurísticas com gatilhos; poucos exemplos canônicos |
| Regras repetidas | A mesma regra em instruções, memória e skill (ECC) | Uma casa só; os outros pontos apontam para ela |
| Posição | Regra crítica no meio de um arquivo longo (LitM) | Levar ao começo ou ao fim; encurtar o arquivo |
| Arquivo que não entra | Existe, mas a plataforma carrega outro tipo no lugar dele (Hermes; doc CC) | Juntar num tipo só ou importar de propósito |
| Arquivo de identidade | Ainda é o texto padrão do fornecedor, ou está em língua diferente da do dono e das outras regras. Onde mora a identidade real do agente? O primeiro bloco que o agente lê não diz quem ele é nem para quem trabalha: médio, ou baixo se a identidade real está noutro arquivo sempre carregado | 3 a 6 linhas de identidade real no arquivo de identidade, ou ponteiro para onde ela está |
| Texto de tarefa rara | Procedimento de uso raro pesando em toda chamada (doc CC; Hermes) | Mover para skill ou arquivo sob demanda |
| Começo variável | Data, hora ou identificador no topo (Manus; ECC) | Levar para o fim ou para a mensagem do turno |
| Tom | Muitas ordens em maiúsculas; o agente exagera numa regra (Anthropic) | Instrução normal, com o motivo |
- Teste de separação: se a regra falha também com contexto curto, o defeito é o texto, não o tamanho (Murat).
- Tamanho: sem teto universal. "Mínimo não é curto" (Anthropic) vence a faixa fixa de tokens de Murat, porque o que pesa é cada linha ter uso; use o teto da plataforma (doc CC: `CLAUDE.md` abaixo de 200 linhas) e meça.
- Posição: LitM achou a curva em U em modelos de 2023; Chroma não viu efeito de posição em 2025. A skill adota "crítico no começo ou no fim", sem prometer ganho, porque mover não custa nada.

**Onde olhar:** `hermes.md` (`SOUL.md`, arquivo de projeto pelo `terminal.cwd`, mensagens fixas por canal), `claude-code.md` (`CLAUDE.md` da hierarquia, regras, `AGENTS.md`), `agente-em-codigo.md` (texto passado na chamada).
## 2. Definições de ferramentas (tool definitions)
**O que é:** nome, descrição e parâmetros de cada ferramenta que o agente vê, incluindo esquemas MCP e a lista de descrições das skills. Entra antes de qualquer trabalho.
**Estratégia que mais se aplica:** selecionar (o conjunto mínimo para o trabalho); isolar quando um subagente pode ter um conjunto próprio.

**Perguntas para projetar**
- Que ações o trabalho exige? Ligue essas ferramentas e desligue o resto do pacote padrão.
- Duas ferramentas fazem quase o mesmo? Se uma pessoa não sabe dizer qual usar, o agente também não sabe (Anthropic).
- Qual ferramenta ele nunca deve ter? Desligue na configuração em vez de escrever "não use".
- Cada descrição diz o que faz, quando usar e o que devolve?

**Checagens para auditar**

| O que olhar | Sinal de problema | Correção |
|---|---|---|
| Quantidade carregada | Ferramentas, servidores MCP ou skills que a tarefa típica nunca usa; modelo pequeno sofre mais (Breunig: um modelo pequeno falhou com 46 ferramentas e acertou com 19, tudo cabendo na janela) | Kit mínimo por agente; desligar o que não usa |
| Sobreposição | Descrições parecidas; o agente chama a errada: confusão (Anthropic; Breunig) | Fundir, desligar uma ou escrever a fronteira nas duas descrições |
| Ferramenta morta | As instruções mandam ignorar uma ferramenta que segue ligada (Anthropic) | Desligar a ferramenta e apagar a frase |
| Descrição | Uma linha, parâmetro ambíguo, sem "quando usar" nem retorno (Anthropic; Murat) | Reescrever como para um funcionário novo: propósito, quando, formato, retorno |
| Descrição de skill cortada | Passa do limite do índice e perde o fim (Hermes: 60 caracteres por padrão; doc CC: 1.536 por skill) | Gatilho e palavras do dono no começo da descrição |
| Busca de ferramentas | Desligada com MCP grande: todos os esquemas entram sempre (Hermes; doc CC) | Deixar a busca da plataforma ligada; carga de início só para poucas ferramentas de uso constante |
| Ferramenta "obrigatória" | "Use sempre X" só no texto; o agente responde sem chamar (ECC) | Trava ou passo de verificação; caso de teste que tente pular |
| Erro de parâmetro repetido | O mesmo erro de chamada volta (Anthropic: caminho relativo) | Mudar o parâmetro para impedir o erro |
- Conjunto fixo x dinâmico: Manus evita pôr e tirar ferramentas no meio da tarefa (cache); RAG-MCP busca as relevantes a cada passo. A skill adota: escolher o conjunto na configuração por agente e por canal, deixar a busca de ferramentas da plataforma cuidar do resto e não trocar o conjunto no meio da sessão.

**Onde olhar:** `hermes.md` (conjuntos de ferramentas, `mcp_servers`, `tools.tool_search`, índice de skills), `claude-code.md` (MCP adiado, orçamento da lista de skills, permissões), `agente-em-codigo.md` (lista de ferramentas da chamada).
## 3. Resultados de ferramentas (tool results)
**O que é:** o que volta de cada chamada (arquivo lido, busca, erro, imagem). Fica no histórico e costuma ser o que mais cresce (Murat; Anthropic).
**Estratégia que mais se aplica:** comprimir (devolver pouco, limpar o antigo); isolar leituras volumosas num subagente que devolve só o resumo.

**Perguntas para projetar**
- Que ferramenta devolve muito? Defina filtro, paginação ou saída em arquivo com o caminho de volta.
- O que o agente faz com erro? E com resultado vazio? Escreva: ler o erro, ajustar, tentar uma vez, depois avisar; vazio é "não achei", não "não existe".
- Algum resultado vem de fora (página, e-mail, arquivo de terceiro)? É dado, não ordem.
- Usa imagem ou captura de tela? Defina manter só as últimas.

**Checagens para auditar**

| O que olhar | Sinal de problema | Correção |
|---|---|---|
| Chamada que o agente diz ter feito | A resposta afirma que salvou, enviou ou consultou, e o log não tem a chamada (ECC) | Conferir no log (contagem por nome de ferramenta), nunca no texto da resposta; trava ou verificação no passo |
| Erro e status | Erro opaco; status ausente lido como sucesso; escrita repetida depois de leitura que falhou (ECC; Anthropic) | Erro que diz o que corrigir; status ausente = desconhecido; leitura que falhou nunca autoriza repetir escrita |
| Resultado vazio | Busca vazia vira resposta confiante, ou a mesma busca volta várias vezes (Murat; Anthropic) | Ampliar o filtro, depois perguntar ao dono; dizer "não achei" |
| Tamanho do retorno | Lista, log ou arquivo inteiro entra no histórico (Anthropic) | Busca em vez de listagem; corte com aviso de como buscar melhor; saída grande vai para arquivo e volta o caminho |
| Resultados antigos | Saídas já usadas seguem inteiras turnos depois (Anthropic: limpar resultados é a compactação mais segura) | Ligar a limpeza ou poda da plataforma; guardar em arquivo o que precisar voltar |
| Imagem e captura de tela | Muitas capturas acumuladas (vídeo: tokens de imagem são caros; doc CC: imagens acumuladas invalidam o cache) | Manter só as últimas; as antigas viram uma linha de texto |
| Conteúdo de fora | Página ou documento com instrução vira ação (ECC) | Tratar como dado; escrita externa só com aprovação |
| Retorno de subagente | Devolve transcrição ou material bruto (Anthropic: o retorno típico é de 1.000 a 2.000 tokens) | Pedir resumo curto ou arquivo com o caminho |
- Erro no contexto: Manus manda manter a tentativa errada à vista para o agente não repetir; o vídeo manda comprimi-la. A skill adota: o erro fica até ser corrigido e depois sai, porque à vista ele ensina e, resolvido, vira envenenamento.

**Onde olhar:** `hermes.md` (`state.db` em leitura, contagem por ferramenta, poda de resultados, resumo de subagente), `claude-code.md` (teto de saída MCP, saída de hook), `agente-em-codigo.md` (edição de contexto, limpeza de resultados).
## 4. Conhecimento buscado (retrieved knowledge, RAG)
**O que é:** o que o agente vai buscar quando precisa: arquivos, base, web, conteúdo de skill, conversas antigas.
**Estratégia que mais se aplica:** selecionar, no modo híbrido: o essencial carrega sempre, o resto o agente busca na hora por ponteiros (Anthropic).

**Perguntas para projetar**
- O que ele precisa saber sempre e o que só às vezes? O "às vezes" vira ponteiro (caminho, nome de skill, link), não texto colado.
- O conteúdo muda? O que muda se busca na hora; índice pronto fica velho (Anthropic).
- Nome de arquivo, pasta e data já dizem o que é e de quando (Anthropic)?
- Quando ele para de buscar? Escreva o critério (Anthropic).

**Checagens para auditar**

| O que olhar | Sinal de problema | Correção |
|---|---|---|
| Documento colado no fixo | Material inteiro nas instruções "para garantir" (Anthropic) | Ponteiro mais ferramenta para abrir |
| Versão velha ao lado da nova | Arquivos quase iguais, "v1", "antigo", fato com duas datas; resposta confiante com dado vencido (Chroma: trecho parecido que quase responde derruba o acerto) | Datar e tirar do alcance a versão velha |
| Nomes genéricos | Tudo numa pasta, nomes sem conteúdo; o agente abre o arquivo errado (Anthropic) | Nome e pasta que digam o conteúdo |
| Trechos demais | Muitos trechos por consulta, sem ganho (LitM) | Menos trechos, os mais relevantes primeiro |
| Jeito de buscar | Consultas longas que voltam vazias; a mesma consulta repetida (Anthropic) | Começar amplo e curto, depois afunilar |
| Skill fixada | Conteúdo de skill carregado em toda sessão sem uso constante (Hermes) | Deixar sob demanda pelo índice |
| Assunto errado | A busca traz item de tema parecido, de outro contexto (Murat) | Pasta ou marcação por assunto |

**Para montar uma base de conhecimento** (degrau, corte, busca, estado por entidade, avaliação): `base-de-conhecimento.md`. Forma do cérebro inteiro (áreas, mapa de rota, procedimentos): `estrutura-do-cerebro.md`.

**Onde olhar:** `hermes.md` (skills, `skills.auto_load`, `skills.external_dirs`, busca em sessões, §10 base e estado por entidade), `claude-code.md` (skills, `CLAUDE.md` de subpasta, leitura e busca de arquivos), `agente-em-codigo.md` (ferramentas de busca próprias).
## 5. Histórico da conversa (conversation history)
**O que é:** as mensagens anteriores da sessão; cresce a cada turno até a compactação.
**Estratégia que mais se aplica:** comprimir (compactação com instrução, limpeza) e isolar (uma sessão por assunto).

**Perguntas para projetar**
- As conversas são curtas ou longas, com uma pessoa ou várias? Defina quando começa sessão nova (por assunto, por tarefa).
- O que o resumo automático precisa preservar? Decisões, pendências, restrições do início e identificadores literais (Murat; doc CC).
- Quando compactar? Em fronteira de fase, não no meio da tarefa (ECC).

**Checagens para auditar**

| O que olhar | Sinal de problema | Correção |
|---|---|---|
| Sessão sem fim | Conversa de canal que nunca recomeça; assunto antigo volta em conversa nova (Hermes: o núcleo não encerra conversa por tempo) | Uma sessão por assunto; recomeço combinado (`/new`, chat novo) |
| Compactação sem instrução | O resumo perde decisões, pendências ou restrições do início (Breunig; Murat) | Instrução do que preservar; restrição do início vai para arquivo fixo |
| Limiar | Compacta muito tarde em janela grande; resultados velhos reenviados por muito tempo (Hermes) | Ajustar o limiar da plataforma e medir |
| Repetição | O agente repete ações antigas em vez de planejar: distração (Breunig) | Resumir e podar; sessão nova com resumo limpo |
| Erro reaproveitado | Fato errado segue citado depois de corrigido: envenenamento (Murat) | Cortar antes do ponto onde o erro entrou ou recomeçar; não corrigir por cima |
| Pedido em fatias | Pedido dado aos pedaços; a resposta ignora parte (estudo citado por Breunig: queda média de 39%) | Juntar o pedido num bloco e recomeçar |
| Depois da compactação | Ninguém conferiu se o resumo guardou o essencial | Sondas: qual o objetivo? o que decidimos? que arquivos mudaram? o que vem agora? (Murat) |
- Limiar de compactação: Murat sugere 70 a 80%; Hermes e Claude Code têm padrões próprios. A skill adota o limiar real da plataforma como ponto de partida e mede no agente, porque os números das fontes vêm de outros modelos.

**Onde olhar:** `hermes.md` (`compression.*`, tópicos e `/new`), `claude-code.md` (janela de compactação, instruções de compactação, `/clear`), `agente-em-codigo.md` (compactação e edição de contexto).
## 6. Memória (memory)
**O que é:** o que passa de uma conversa para outra: fatos, preferências, episódios. No Hermes, `MEMORY.md` e `USER.md`; no Claude Code, a memória automática do projeto.
**Estratégia que mais se aplica:** anotar, com curadoria (comprimir o que cresce).

**Perguntas para projetar**
- O que ele precisa lembrar entre conversas, e o que não deve lembrar?
- Quem grava: o dono, o agente com aprovação ou o agente sozinho? Gravar sozinho pede revisão.
- Quando um fato vence e quem o apaga? Cada entrada com data absoluta; no Hermes nada expira sozinho (`tools/memory_tool_store.py`), então diga quem apaga e quando.
- Procedimento é skill e regra fixa é instrução, não memória.

**Checagens para auditar**

| O que olhar | Sinal de problema | Correção |
|---|---|---|
| Teto | Perto ou acima do limite (Hermes: 2.200 e 1.375 caracteres por padrão, novas gravações bloqueadas acima; doc CC: 200 linhas ou 25 KB do índice) | Consolidar, apagar o vencido, mover procedimento para skill |
| Data e validade | Entradas sem data; duas versões do mesmo fato (Murat; ECC) | Uma entrada por fato, com data; a velha sai |
| Quem grava | O agente grava a própria fala como fato; revisão automática sem aprovação (ECC; Hermes) | Aprovação de gravação em agente sensível; revisar as pendentes |
| Correção do dono | A correção não pega: a memória velha volta (ECC) | Apagar a entrada velha; a correção do dono vence a fala do agente |
| Duplicação | A mesma regra em memória e instruções (ECC; doc CC) | Deixar só nas instruções |
| Ordem embutida | Imperativo que ninguém pediu em texto escrito pelo agente (Murat) | Tratar como suspeito; apagar e achar a origem |
| Memória como prova | "Já está feito" afirmado só pela memória (ECC) | Conferir na fonte antes de afirmar |
- Não é defeito: no Hermes, o que se grava no meio da sessão só aparece na sessão seguinte ou depois de uma compactação (Hermes).

**Onde olhar:** `hermes.md` (`memories/`, `memory.*`, revisão automática), `claude-code.md` (memória automática e índice), `agente-em-codigo.md` (ferramenta de memória).
## 7. Estado e plano (agent state, plan)
**O que é:** onde o agente está na tarefa: passos, lista de tarefas, arquivo de progresso, rascunho.
**Estratégia que mais se aplica:** anotar (o plano fora da janela) e isolar (subagente com pedido completo).

**Perguntas para projetar**
- A tarefa passa de uma sessão? Precisa de arquivo de progresso: o que foi feito, o que falta, o próximo passo (Anthropic).
- O que conta como pronto? Lista verificável, tudo começando como não feito (Anthropic).
- Em que passo o dono aprova antes de seguir? O plano é o melhor ponto de revisão (vídeo).
- Vai delegar a subagente? O pedido leva objetivo, formato de saída, ferramentas e limites (Anthropic).

**Checagens para auditar**

| O que olhar | Sinal de problema | Correção |
|---|---|---|
| Plano só na conversa | Some depois da compactação (Anthropic; ECC) | Gravar o plano em arquivo e reler ao retomar |
| Pronto cedo | Declara concluído sem testar (Anthropic) | Lista verificável; teste antes de marcar |
| Estado reescrito | Itens somem ou mudam de texto (Anthropic) | Formato estruturado; só o campo de situação muda |
| Várias frentes | Nada fechado quando a janela acaba (Anthropic) | Uma unidade por vez, fechada e registrada |
| Pedido ao subagente | Uma linha; o filho não vê as instruções nem a memória do pai (Hermes; doc CC) | Passar no pedido arquivos, decisões e regras críticas |
| Escrita compartilhada | Dois agentes gravam no mesmo arquivo de estado (Murat) | Arquivo por agente; o coordenador só lê |
| Laço sem teto | Repete a mesma ação com outras palavras, sem limite de tentativas (ECC) | Teto de tentativas e escalar para o dono |
| Estado vencido | Arquivo de status antigo usado como prova do presente (ECC) | Data visível; conferir na fonte |

**Onde olhar:** `hermes.md` (lista de tarefas, planos, rotinas, subagentes), `claude-code.md` (lista de tarefas, plano, subagentes), `agente-em-codigo.md` (estado guardado pelo código).
## 8. Entrega (fora dos 7)
**O que é:** o caminho entre a resposta que o modelo gerou e o que chega ao canal. Não é contexto, mas é onde um agente acerta e chega errado (ECC). Na ordem de correção fica no grupo das travas, logo depois de travar o que não pode falhar (`auditoria.md` §10).

**Perguntas para projetar**
- Por qual canal sai a resposta e o que o canal muda (formatação, corte, divisão em várias mensagens)?
- Há modelo de reserva? Quando ele entra e como se sabe que entrou?
- Alguma rotina, plugin ou segunda chamada de modelo mexe na resposta antes de sair?

**Checagens para auditar**

| O que olhar | Sinal de problema | Correção |
|---|---|---|
| Log x canal | A resposta no log difere da que chegou (formato quebrado, corte, troca) (ECC) | Passar adiante sem transformar; testar no canal real com caso marcado TESTE |
| Modelo de reserva | Configurado sem registro de quando entra; o estilo muda sem explicação (ECC) | Deixar explícito na configuração e dizer no relatório qual modelo respondeu |
| Rotina que reescreve a resposta | Segunda passada de modelo, resumo ou reparo que troca a resposta em silêncio (ECC) | Tornar explícita, com regra escrita, ou remover |
- Privacidade: pode ler log e mensagem de canal para comparar; no relatório vão só `arquivo:linha` ou horário e a diferença descrita em palavras próprias, sem copiar o texto.

**Onde olhar:** a referência da plataforma do alvo (`hermes.md`, `claude-code.md` ou `agente-em-codigo.md`).
