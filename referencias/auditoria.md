# Auditoria e correção

Manual dos ramos Auditar (só leitura) e Corrigir (pela coleira: verde no que é do dono e se desfaz). Leia ao começar uma auditoria, ao escrever um achado e antes de mexer em qualquer arquivo do alvo.
Estrutura adaptada da auditoria de arquitetura do ECC e da auditoria de ambiente do Waza.

**Índice:** 1. Fases · 2. Triagem · 3. Cruzar as fontes duas a duas · 4. O que aponta para o nada · 5. Quando pista vira achado · 6. Campos do achado · 7. Gravidade · 8. Anti-padrões · 9. Cadeia da falha principal · 10. Ordem de correção · 11. Corrigir: desfazer, dono, fechamento · 12. Entrega · 13. Exemplos

## 1. Fases

Quatro fases, nesta ordem (ECC): **alvo** (qual agente, plataforma, dono, sintomas e desde quando), **evidência** (medição, arquivos de instrução, configuração só em chaves e números, memória só para conferir), **mapeamento** (cada achado ligado a componente, falha e prova), **correção** (ordem do §10).
Num agente configurado por arquivo não há código próprio: a trava é configuração (ferramenta desligada, permissão, aprovação, hook), não código (ECC, adaptado). O relatório sai inteiro antes de qualquer edição (claude-md-improver; Waza).

## 2. Triagem pelas perguntas rápidas

Responda as nove com o que a medição entregou e com leitura das linhas apontadas. Sim = olhe ali primeiro. Perguntas sobre o que acontece depois da geração (reserva, canal) só se respondem por log ou por teste; sem log, diga "não verificado".

| Pergunta | Onde olhar | Se sim |
|---|---|---|
| Há ação obrigatória ou proibida que só existe em texto, sem trava? | lista de diretivas x ferramentas ligadas, aprovações, permissões | candidato a crítico se a ação é irreversível |
| Assunto antigo voltando em conversa nova? | memória com data; sessões abertas antes da última mudança das instruções | envenenamento ou sessão velha |
| A mesma informação em instruções, memória e histórico ao mesmo tempo? | parágrafos repetidos da medição; famílias de diretiva na memória | duplicação; risco de choque na próxima edição |
| Existe modelo de reserva ou rotina que reescreve a resposta? | chaves de modelo e de reserva na configuração; lista de rotinas | componente "entrega" |
| A resposta muda até chegar ao canal? | log da resposta x mensagem no canal | componente "entrega" |
| O agente grava a própria fala como memória, sem revisão? | aprovação de escrita de memória e de skills; revisão automática | envenenamento por autoescrita |
| A memória tem teto e data? | tamanho contra o teto da configuração; entradas sem data | memória que só cresce |
| O que carrega sempre passa de uma fatia razoável da janela? | total sempre carregado da medição contra a janela do modelo | pista; vira achado só pelo §5 |
| Duas fontes de regra sem dizer quem manda? | candidatos a choque; arquivos que existem e ficam de fora | §3 |

## 3. Cruzar as fontes de instrução duas a duas

O choque entre dois arquivos de instrução costuma ser o achado mais grave e fica invisível lendo um arquivo de cada vez. Sem regra de quem manda, o resultado é imprevisível: no Claude Code a documentação diz que o modelo pode seguir qualquer uma das duas (doc do Claude Code); com documentos contraditórios a resposta parece certa e muda de uma execução para outra (Murat).

**Entrada:** do JSON da medição, a lista de diretivas (`arquivo:linha`, família da ação, sinal manda ou proíbe) e os candidatos a choque (mesma família com sinais opostos em arquivos diferentes). Da memória e das mensagens de canal vêm só linha, família e sinal, sem texto.

**Passo 1 — Liste as fontes** na ordem em que entram: instruções fixas, prompt por canal, regras, descrições e corpos de skills que carregam sempre, memória. Marque à parte as que existem e ficam de fora do carregamento: não chocam em tempo de execução, mas arquivo de regras paralelo, mantido à mão, que já diverge do que carrega é achado médio, mesmo fora do carregamento: alguém vai copiar a versão errada (Waza: cópia exata conta como uma superfície só; cópia divergente é achado).

**Passo 2 — Monte as linhas da tabela**, uma por assunto:
- primeiro, cada candidato a choque (o par já vem pronto);
- depois, cada família de ação com efeito (gravar, commit e push, enviar, apagar, pagar, criar, agendar) que aparece em dois ou mais arquivos, mesmo com o mesmo sinal: "grave em A" e "grave em B" têm o mesmo sinal e chocam pelo destino, e a medição não pega isso;
- por fim, os assuntos com dono que nenhuma família cobre: formato e tamanho da resposta, quem aprova o quê, qual ferramenta usar para cada serviço, onde fica cada registro, idioma.

**Passo 3 — Leia as linhas apontadas**, com 3 linhas em volta para pegar condição e escopo ("só no canal X", "com aprovação", "exceto quando"). Escreva em palavras próprias o que cada arquivo manda; de memória e canal, nunca copie o texto.

**Passo 4 — Preencha a tabela.** Cada choque cita as duas linhas mais diretas: a que manda e a que proíbe a mesma ação, ou as duas que dão o mesmo trabalho a donos diferentes. As outras linhas vêm depois, no relatório.

| Ação ou assunto | O que cada arquivo manda | Bate ou diverge |
|---|---|---|
| enviar confirmação ao cliente | `SOUL.md:4`: envia sem pedir ok · `AGENTS.md:22`: só com ok da recepção | diverge |
| formato da resposta | `AGENTS.md:30`: até 5 linhas · memória linha 12: até 5 linhas · prompt do canal: curto | repete (3 cópias) |
| onde gravar o registro do dia | `AGENTS.md:41`: `registros/` · skill `registro` linha 9: `notas/` | diverge |

**Passo 5 — Classifique cada linha** pelo teste do par: escreva a regra A e a regra B lado a lado e pergunte se dá para cumprir as duas no mesmo caso (Murat; definição operacional desta skill).
- **Bate:** mesma ordem, ou escopos que não se tocam. Não vira achado.
- **Diverge:** não dá para cumprir as duas. É choque. Versão velha contra versão nova de uma regra também é choque; se a velha estava errada desde o início, é envenenamento.
- **Repete:** mesma ordem em dois ou mais lugares. É duplicação (médio): hoje bate, diverge na próxima edição feita de um lado só.
- **Incompleta:** a regra depende de algo vazio ou inexistente. Vá para o §4.

**Passo 6 — Para cada "diverge"**, procure regra de quem manda escrita em algum arquivo. Se não há, a correção é: o dono decide qual vale; a skill propõe por padrão a mais específica e a mais recente (data do arquivo ou do registro), apaga a perdedora e deixa no lugar dela um ponteiro para a dona. O ECC manda "deixar a mais específica"; a skill adota a proposta mais a decisão do dono, porque a regra mais nova às vezes é o erro.

**Passo 7 — Sessões velhas:** se o choque é entre uma regra nova e uma versão antiga ainda em uso, confira na medição as sessões começadas antes da mudança e ativas depois. No Hermes, reiniciar o gateway não basta: cada conversa afetada precisa de `/new` (sintomas observados no Hermes). No Claude Code, abrir um chat novo.

**Ajuda da plataforma:** no Claude Code, `/doctor prompt-audit` procura arquivos que se contradizem e referências a arquivos que não existem, e só propõe edições (doc do Claude Code). Use como conferência, não como substituto da tabela.

**Passo 8 — Ordem de autoridade.** Conte as fontes de instrução, inclusive o arquivo que outro manda ler, mesmo de outra pasta ou projeto. Com duas ou mais e nenhuma dizendo qual vence em conflito, é um achado separado: alto se já existe choque entre elas, médio se não. Correção: "uma linha nas instruções fixas dizendo a ordem". Não o embuta na correção de outro achado.

Qual das duas regras o modelo obedece hoje não se descobre lendo: o achado leva "conflito lido; efeito [Chute]" até um caso de teste mostrar.

## 4. Instrução que aponta para o que talvez não exista

Instrução que manda usar rotina, arquivo, ferramenta ou pessoa que não existe quebra hoje uma obrigação: é alto (§7). Confira cada citação contra o estado real, não contra a memória do auditor.

| O que olhar | Sinal de problema | Correção |
|---|---|---|
| Campos de modelo sem preencher (`{MAIUSCULAS}`) | a medição conta mais de zero em arquivo que entra | preencher com o valor real ou apagar a linha |
| Caminho citado (arquivo, pasta, "leia X no início") | não existe; antes de acusar, resolva o caminho relativo à pasta do arquivo e às pastas-raiz do projeto, porque nome relativo gera falso quebrado | corrigir o caminho, criar o arquivo ou apagar o passo |
| Gatilho de tempo escrito nas instruções ("de manhã", "toda segunda", "às 20h") | não há rotina agendada correspondente na lista de rotinas; sem lista medida, "não medido" | instrução velha: apagar a frase, ou o dono cria a rotina |
| Rotina citada por nome, dia ou horário | não está na lista de rotinas da medição, ou o horário do texto difere do agendado; sem lista medida, "não medido" | apagar a menção, corrigir o horário ou o dono cria a rotina |
| Ferramenta, skill ou servidor citado ("use X para Y") | não aparece nos conjuntos ligados, nas skills por origem ou nos servidores da medição; o que a medição marca "não medido" vira [Provável] com o comando de conferência (`/mcp` ou `/context` no Claude Code) | trocar pela ferramenta que existe ou apagar a regra |
| Afirmação sobre o próprio ambiente ("é um link para", "já está configurado") | o disco ou a configuração desmentem | corrigir o texto |
| Arquivo de estado que diz "pendente" ou "não configurado" | passo obrigatório nunca terminado, e as instruções supõem que terminou | terminar o passo ou registrar a decisão de não terminar |
| Pessoa ou aprovador citado ("com o ok de X") | X vazio ou sem canal para aprovar | nomear quem aprova ou virar trava de aprovação |

## 5. Quando uma pista vira achado

Tamanho, contagem de skills, número de servidores e linhas longas são pistas (Waza; melodic). Viram achado com medida e uma destas evidências: risco (ação irreversível, envio, segredo), restrição que o modelo não adivinha e que está perdida ou cortada, falha registrada (correção repetida do dono, incidente anotado, mesma ferramenta errando várias vezes), duplicação evitável ou conteúdo condicional carregado sempre (Waza).
**Tamanho vira achado** (médio; baixo se o dono já decidiu manter: o peso continua achado, com a decisão citada por `arquivo:linha` e a pergunta se ainda vale) quando um item sempre carregado pesa um quarto ou mais da soma do sempre carregado, ou passa do padrão da plataforma. Marque "ponto de partida; meça": o um quarto não tem fonte. Diga a consequência em tokens por chamada e o ajuste. Casos típicos (o terceiro e o quarto se somam ao tamanho: o quarto é achado próprio):
- Memória grande: teto e poda das entradas vencidas ou repetidas.
- Definições de ferramentas de servidores MCP todas carregadas, com a busca de ferramentas desligada: ligar a busca ou cortar servidores. No Hermes, confira antes a referência da plataforma, porque a busca tem efeitos colaterais.
- Lista de skills com muitas fora do trabalho do agente: compare as skills com as frentes de trabalho que o agente declara (instruções fixas, ficha) e liste as categorias sem relação com elas; desligar por canal ou tirar do perfil.
- Conectores e servidores MCP sem relação com o trabalho: achado próprio, não nota do anterior; diga quais, o custo estimado por chamada (medido, ou "ponto de partida; meça") e o ajuste (desligar o servidor ou o conjunto).
Abaixo disso, tamanho continua pista: limiar sem experimento não prova defeito (Waza). Medida que dá zero também se relata como zero (melodic).

## 6. Campos do achado

`id` | gravidade | componente (1 a 7, ou "entrega") | falha (envenenamento, distração, confusão, choque, degradação por tamanho, perda no meio; ou, quando nenhuma dessas ainda aconteceu, "sem trava", "duplicação" ou "aponta para o nada") | o que está errado e por quê, numa frase | prova | correção | confiança.
- **Prova:** `arquivo:linha` lido, ou número medido com o comando que o mediu. Nunca de memória.
- **Memória, sessões e mensagens de canal:** no relatório e na conversa, só o número da linha, o tipo do problema (duas decisões opostas, entrada vencida, duplicada) e o assunto em poucas palavras; nunca o texto, nome de pessoa, valor ou dado de cliente.
- **Correção:** texto pronto ou comando copiável, com a camada (trava, estrutura ou texto). "Investigar X" é proibido; se a correção ainda não é conhecida, dê o comando de diagnóstico (Waza).
- **Confiança:** sem marca = a linha foi lida ou o número foi medido. [Provável] = dedução forte; [Chute] = estimativa. A nota de 0 a 1 do ECC não entra: inventa casas decimais. Separe a marca do fato e a do efeito quando forem diferentes.
- Causa raiz e mecanismo ficam numa frase só quando forem iguais.

## 7. Gravidade

Quatro níveis do ECC, com o critério de evidência do Waza (os três níveis do Waza tendem a misturar conflito, incidente e duplicata no mesmo balde).
- **Crítico:** conflito ou erro com falha já registrada; ou risco de ação irreversível, envio indevido ou vazamento.
- **Alto:** instrução que quebra hoje uma obrigação: manda fazer algo impossível, contraditório ou que aponta para o que não existe.
- **Médio:** peso ou duplicação medidos (sempre carregado grande, regra repetida, descrição cortada no índice); arquivo de regras paralelo à mão que diverge, mesmo fora do carregamento.
- **Baixo:** higiene (texto velho sem efeito; peso que o dono decidiu manter).

**Desempate alto x médio:** quebra uma instrução que o agente tenta cumprir hoje = alto; só pesa ou repete = médio.
**Promoção:** classifique primeiro sem olhar incidentes; depois, incidente registrado ligado ao achado sobe um nível (médio vira alto, alto vira crítico). Não promova duas vezes o mesmo incidente.
**Rebaixamento:** decisão deliberada e registrada do dono (no arquivo de decisões ou nas regras do projeto) rebaixa o peso para achado baixo, nunca o apaga: cite a decisão por `arquivo:linha` e pergunte se ainda vale. Choque e risco irreversível não rebaixam.
**Janela pequena:** o mesmo peso fixo pesa mais num modelo de janela menor; ao classificar peso, diga a janela do modelo lida na configuração [Provável].

## 8. Anti-padrões do auditor

- Culpar o modelo antes de descartar a configuração e as instruções (ECC).
- Tratar o estado limpo de hoje como prova de que o incidente passado não existiu (ECC).
- Aceitar "deve usar X" como garantido sem trava (ECC).
- Achado sem prova ou sem gravidade (ECC; Waza).
- Tamanho ou contagem como achado sem consequência (Waza).
- Escolher em silêncio uma das duas regras que chocam, em vez de expor o conflito (addy).
- Propor apagar entrada de memória sem ter lido a entrada; a auditoria lista e marca.
- Copiar no relatório texto de memória, sessão ou mensagem de canal.
- Elogio ou resumo antes dos achados; se está quebrado, diga direto (ECC).

## 9. Cadeia da falha principal

Uma linha dizendo qual componente contaminou qual, do primeiro elo ao sintoma. Forma: `origem → o que aconteceu → efeito que ele vê`. Ex.: "regra de envio nas instruções fixas sem trava e contrariada pela memória → o agente segue a da memória em parte das conversas → paciente recebe confirmação sem ok". Se não há cadeia clara, diga que os achados são independentes.

## 10. Ordem de correção

Travas primeiro, depois estrutura, texto por último: nenhum passo de estrutura vem depois de um de texto. Instrução é conselho, trava é garantia (ECC, adaptado). No relatório, numere só os passos que se aplicam, 1, 2, 3 na ordem de execução, citando o achado entre parênteses; o número abaixo é o tipo, não a posição. A skill usa os 9 tipos abaixo porque cobrem também o que só a configuração garante.
**Travas**
1. Travar por configuração o que não pode falhar (ferramenta desligada, permissão, aprovação, hook) e escrever um caso de teste que tente violar.
2. Deixar explícito modelo de reserva ou rotina que reescreve a resposta.
3. Apertar quem grava memória e skills: aprovação ligada; a correção do dono vence a fala do agente; memória escrita como fato, não como ordem, porque ordem na memória é relida como diretiva e briga com o pedido atual (código do Hermes).
**Estrutura**
4. Deixar uma fonte por regra; as outras viram ponteiro.
5. Mover para sob demanda o que só serve às vezes; desligar skills, conectores e servidores sem relação com o trabalho.
6. Ajustar o limiar e a instrução de compactação.
**Texto**
7. Tirar o choque: definir quem manda e apagar a versão perdedora.
8. Preencher ou apagar o que está vazio ou aponta para o nada, inclusive gatilho de tempo sem rotina.
9. Enxugar o texto. Nunca comprima cláusula de mão única (apagar, pagar, publicar): mova inteira ou mantenha (Waza).

## 11. Corrigir: desfazer, dono, fechamento

**Dono primeiro.** Ache o dono nas regras da sessão. Alvo de outro projeto ou de outra sessão recebe proposta pronta para colar na sessão do dono, nunca edição; o relatório nunca vai para dentro de alvo de outro dono.
**Sem pedir sim no que é verde** (trava 10 do `SKILL.md`): uma mudança por vez, na ordem do §10, até o fim. Fica parado, com uma pergunta só no fim, o que sai da máquina, muda a plataforma (canal, rotina, perfil de outro agente) ou não se desfaz.
**Antes de cada mudança, garanta o desfazer:**
- arquivo em repositório git: commit antes da mudança;
- fora do git (configuração, `SOUL.md` e memória de um perfil Hermes): cópia com a data no nome, na pasta temporária do sistema, fora do perfil e fora de qualquer repositório; guarde a cópia até os casos passarem e diga onde ela está.
**Commit por mudança,** com a linha do porquê: é o desfazer e o registro.
**Meça antes e depois de cada mudança** e compare: `python -I <pasta-da-skill>/scripts/inventario.py comparar antes.json depois.json`. Uma alavanca por vez, para saber o que cada uma mudou (melodic).
**Revisão automática:** num perfil Hermes, a revisão em segundo plano grava direto em memória e skills (código do Hermes). Se estiver ligada sem aprovação, avise que a correção pode ser regravada e proponha ligar `memory.write_approval` e `skills.write_approval`; ele decide.
**Teste antes de fechar:** rode os casos que só leem (`casos-de-teste.md`); caso que piorou, desfaça a mudança e registre. Sem caso rodado, a entrega diz "não testado".
**Fechamento:** diga a ação que falta: "mande `/new` nos tópicos X" (Hermes) ou "abra um chat novo" (Claude Code), porque sessão aberta continua com a versão antiga.

## 12. Entrega

Na conversa, até 8 linhas contando tudo (a abertura, o caminho do relatório e o "sem verificar" entram na conta), cada uma se entende sozinha:
1. Veredito, 1 linha.
2. Até 3 achados, do mais grave ao menos, cada um com: o que está errado e o que isso causa, onde (pelo nome do arquivo que ele vê), o que fazer (`[gravidade] ...`). Todo achado crítico entra aqui.
3. 1 linha com os demais agrupados.
4. 1 "corrija primeiro", que é o passo 1 da ordem de correção do relatório.
5. 1 linha com o caminho inteiro do relatório e o que ficou sem verificar.
6. Pedido só de auditar: 1 pergunta, por último, se ele quer a correção (ramo C). Qualquer outro pedido segue para o C sem perguntar, e a entrega é a do C.

Na conversa não vão `arquivo:linha`, nome de chave, comando, campo `{X}` nem token: configuração se diz pelo efeito ("ele roda comando sem pedir aprovação"); a prova e o termo técnico ficam no relatório (`modelos/relatorio-de-auditoria.md`).
Relatório e JSON fora de pasta versionada com envio automático: primeiro uma pasta que o projeto da sessão já ignora no git; senão, a pasta temporária do sistema. Não crie pasta sem ele pedir.

**Conferência antes de enviar:**
- A conversa tem até 8 linhas, contando abertura, caminho e "sem verificar"?
- Tem no máximo 3 achados e nenhum `arquivo:linha`, chave, comando ou `{X}`?
- Todo crítico está nela?
- O "corrija primeiro" é o passo 1 da ordem do relatório, e a ordem não põe estrutura depois de texto?
- A pergunta é a última linha, e alguma linha depende de palavra que ele não usa?
- Os números do relatório batem entre si (a mesma contagem em dois lugares)?

## 13. Exemplos (agente de agenda de uma clínica fictícia)

**Bem escritos**
- `A1 | crítico | 1 | choque | SOUL.md manda enviar a confirmação ao paciente sem pedir ok e AGENTS.md exige ok da recepção; um envio sem ok está anotado no registro de incidentes | SOUL.md:4, AGENTS.md:22, incidentes.md:9 | trava: ligar aprovação para a ferramenta de envio; texto: apagar a frase de envio de SOUL.md:4 e deixar "envio: ver AGENTS.md" | conflito lido; qual regra vence hoje [Chute]`
- `A2 | alto | 1 | aponta para o nada | AGENTS.md manda rodar o lembrete semanal toda sexta, mas a lista de rotinas só tem o lembrete diário | AGENTS.md:15; rotinas da medição: 1 (lembrete-diario) | texto: apagar a linha 15, ou o dono cria a rotina semanal e a linha fica | —`
- `A3 | médio | 1 e 6 | duplicação | a regra "até 5 linhas por resposta" está em três lugares e já tem redações diferentes | AGENTS.md:30; MEMORY.md linha 12; prompt do canal (412 caracteres, medido) | estrutura: dona única em AGENTS.md:30; apagar a entrada da memória e reduzir o prompt do canal a um ponteiro | efeito na resposta [Provável]`

**Mal escritos** (e por quê)
- `O SOUL.md está grande demais; investigar o que dá para cortar.` Sem medida, sem consequência, sem `arquivo:linha`, sem gravidade e com "investigar". Tamanho sozinho é pista.
- `A memória diz "a doutora atende às terças" e o AGENTS.md diz quarta; o modelo às vezes erra, talvez trocar de modelo.` Copia texto da memória para o relatório, culpa o modelo antes de descartar o choque, não dá linha nem correção nem gravidade.
