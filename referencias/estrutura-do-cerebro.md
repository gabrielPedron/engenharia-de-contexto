# Estrutura do cérebro de um projeto

Para que serve: a forma-alvo de tudo o que um agente pode ler num projeto de qualquer tipo (código, operação, estudo, atendimento) e a receita para reorganizar um contexto que já existe.
Leia ao projetar um agente (A2), ao reorganizar o contexto de um projeto (ramo B seguido do C) e quando o agente não acha o que está escrito ou carrega coisa demais.
Síntese da skill sobre as fontes citadas pelo nome curto; links em `fontes.md`.

**Índice:** 1. O princípio · 2. As partes do cérebro · 3. Mapa de rota · 4. Áreas · 5. Procedimentos · 6. Estado por entidade · 7. Níveis de pedido · 8. Um agente, várias áreas · 9. Do dado ao contexto · 10. Coleira · 11. Receita de reorganização · 12. Checagens · 13. Exemplo inventado

## 1. O princípio

- Agente novo é estagiário: qualquer um cria. O que o torna especialista é o cérebro: o que ele sabe, como a casa raciocina, que procedimentos ele tem e como junta o contexto para chegar à resposta.
- O cérebro pode ser grande, desde que fatiado: cada tarefa abre só a área que precisa. Grande e fatiado vence pequeno e espalhado em vários agentes (Anthropic, multiagente 2026; Anthropic, contexto).
- O agente só acha o que está escrito e tem lugar: regra que mora na cabeça de alguém, ou arquivo jogado sem pasta, vira resposta inventada (`base-de-conhecimento.md` §2).

## 2. As partes do cérebro

| Parte | O que guarda | Quando entra | Onde mora (Claude Code / Hermes) | Componente |
|---|---|---|---|---|
| 1. Papel e limites | O que o agente faz, para quem, o que não faz e quem faz o resto; cada trava com uma linha de porquê | Sempre | `CLAUDE.md` / `SOUL.md` e `AGENTS.md` da casa | 1 |
| 2. Mapa de rota | Uma linha por área com "abra quando"; glossário de intenções | Sempre, curto | Seção do arquivo de regras ou mapa apontado por ele | 1 e 4 |
| 3. Áreas do saber | Pastas por assunto, cada uma com seu mapa: regra, cálculo, critério, exemplos de fronteira, com fonte e data | Sob demanda, uma por vez | Pastas do projeto ou da casa | 4 |
| 4. Procedimentos | Um por processo, do começo ao fim: passos, critério de pronto, quem aprova o quê | Pelo gatilho | Skills | 2 (lista) e 4 (corpo) |
| 5. Estado por entidade | O caderno de cada coisa que volta (cliente, conta, produto, projeto, pessoa) | Pela chave da entidade | Pasta por entidade; provedor de memória | 6 |
| 6. Memória do agente | Fato estável e preferência do dono; pequena | Sempre | Memória automática / `MEMORY.md` e `USER.md` | 6 |
| 7. Andamento | Plano e progresso da tarefa longa | Durante a tarefa | Arquivo de progresso | 7 |

- O que entra sempre (partes 1, 2 e 6) é curto; o resto chega por ponteiro. Item sem parte é candidato a sair.
- Fora do cérebro fica o dado bruto (registro, exportação, relatório): só entra por um destino (§9).
- Camadas: só o que entra em toda sessão pesa sempre, e uma nota errada ali contamina todas (Anthropic, memória 2026).

## 3. Mapa de rota

- Uma linha por área: nome, caminho e "abra quando...", com o gatilho primeiro.
- **Glossário de intenções:** a frase de quem pede aponta a área ("não sobra nada no fim do mês" → área de preço). É o remédio sem código para sinônimo (`base-de-conhecimento.md` §4).
- Índices de rota e arquivos-portão, que dizem se o pedido é do domínio, cortaram a carga por turno contra um arquivo único com busca ampla (Meta, especialistas).
- Mapa velho engana mais que mapa nenhum: quem cria, move ou apaga pasta muda a linha no mesmo commit.

## 4. Áreas

- Corte pelo assunto que quem pede reconhece, não pelo formato do arquivo nem pela data.
- Cada área tem três camadas: **contexto** (o que é e como funciona), **atualizações** (o que muda fora, com "vale desde" e "conferir em") e **raciocínio** (como a casa decide: critério, cálculo, ordem das perguntas). Sem o raciocínio, o agente acha o fato e erra a conclusão.
- Mapa curto em cada pasta, nome de arquivo que diz o conteúdo, regra com o porquê, exemplos de fronteira.
- Uma fonte por regra: a mesma regra em duas áreas diverge na próxima edição (`instrucoes.md` §7).
- Material grande ou sem estrutura: escolha o degrau da base antes de pensar em índice (`base-de-conhecimento.md` §1).

## 5. Procedimentos

- Processo que se repete vira skill: um por processo, com começo, fim e critério de pronto. A área diz o que é; o procedimento diz como se faz.
- A descrição começa pelo gatilho, nas palavras de quem pede. Sem ajuda, a skill dispara em cerca de metade das vezes: caso de teste "a skill certa abriu?" (`ferramentas.md` §5).
- O procedimento aponta para as áreas pelo caminho; não copia regra delas.

## 6. Estado por entidade

- Só quando o projeto tem entidades que voltam e cujo histórico muda a resposta: cliente, conta, produto, anúncio, projeto, pessoa. Visitante de passagem não ganha caderno.
- Projeto sem entidade que volta não tem esta parte, e está certo.
- Um arquivo ou espaço por entidade, aberto por chave estável (código interno, id que o sistema entrega), nunca pelo nome dito na conversa.
- O que entra, quem grava, isolamento e Hermes: `base-de-conhecimento.md` §6.

## 7. Níveis de pedido

| Nível | O que pede | O que abrir | Exemplo neutro (agenda de clínica fictícia) |
|---|---|---|---|
| Básico | Como se faz | O procedimento ou um trecho da área | "Como mudo o horário no sistema?" |
| Técnico | O que acontece se | A regra, a consequência e o porquê | "Mudar o horário afeta o que já está marcado?" |
| Estratégico | O que devo fazer | O estado da entidade, os números dela e o raciocínio da casa; sem o estado, pergunta antes | "Devo abrir aos sábados?" |

- Cérebro só de índice, como um dicionário, responde o básico; o estratégico exige o estado da entidade ou uma pergunta.
- Quando a resposta sai da máquina, o nível também regula a coleira: o básico é o primeiro a ficar verde (§10).

## 8. Um agente, várias áreas

- Ponto de partida: um agente com procedimentos, que abre uma área por vez e leva o processo de ponta a ponta (Anthropic, multiagente 2026).
- Ajudante (subagente) quando falta tempo ou a leitura é volumosa: leva o pedido completo e devolve só o resumo (`estrategias.md` §6).
- Agentes separados só pelo que cada um pode tocar: quem fala com gente de fora, quem só lê no fundo, quem coordena, quem constrói. Separar por função de trabalho (planejador, executor, revisor) vira telefone sem fio.

## 9. Do dado ao contexto

- Dado coletado não é contexto: só vira quando tem destino (fila de lacunas, área, caderno) e alguém, pessoa ou agente, lê.
- Lacuna vira contexto: "não sei", correção e exceção resolvida por gente entram na fila e viram área, glossário ou procedimento (`base-de-conhecimento.md` §7). Consolida processo por processo, em semanas ou meses.
- A organização vem antes do agente: cálculo que não está catalogado, nenhum agente monta.

## 10. Coleira (autonomia)

- **Vermelha:** só observa. **Amarela:** prepara e pede o ok. **Verde:** age sozinho.
- Começa verde o que fica na máquina, tem desfazer (git ou cópia) e passa nos casos de teste: organizar, reorganizar, corrigir arquivo, medir. Reorganizar o contexto de um projeto é verde (`SKILL.md`, trava 10).
- Começa amarelo o que sai da máquina ou não volta: mensagem a gente de fora, publicação, pagamento, apagar sem cópia. Sobe de cor por nível e por tipo de pedido, só com medida (`andaime.md` §5).
- A garantia do verde é a medição antes e depois e os casos de teste, não a palavra de quem mudou.

## 11. Receita de reorganização

Na sessão do dono do projeto, verde do começo ao fim (ramo B e, sem parar, ramo C):
1. Commit ou cópia, e medição antes (`SKILL.md`, Passo 0).
2. Inventário: tudo o que o agente lê, cada item marcado com uma parte do §2, "dado bruto" ou "sem parte".
3. O sempre carregado fica com papel, mapa de rota e memória pequena; o resto vai para área, procedimento ou caderno, e deixa um ponteiro.
4. Áreas por assunto, um mapa em cada pasta, glossário no mapa de rota.
5. Processo repetido vira skill; regra duplicada fica numa fonte só; versão velha sai do alcance.
6. Caderno só onde há entidade que volta.
7. Medição depois e casos: a área certa abre; área de fora não abre; regra antiga continua valendo; pedido estratégico pede o estado (3 tentativas, `casos-de-teste.md`).
8. Commit por passo, com a linha do porquê. Sessão aberta guarda a versão velha: `/new` no Hermes, chat novo no Claude Code.

## 12. Checagens

| O que olhar | Sinal de problema | Correção |
|---|---|---|
| Sempre carregado | Procedimento, área ou dado inteiro colado no arquivo de regras | Conteúdo na área ou na skill; no fixo, só a linha do mapa |
| Mapa de rota | Ausente; linha sem "abra quando"; pasta que não aparece nele | Uma linha por área, gatilho primeiro |
| Glossário | Pedido comum com palavra diferente da do arquivo não acha nada | Frase → área no mapa de rota |
| Área | Mistura assuntos; arquivo com nome que não diz nada; regra sem porquê | Fatiar por assunto; nome que diz o conteúdo; uma linha de porquê |
| Raciocínio | Só fatos, sem critério de decisão: o agente acha o dado e erra a conclusão | Escrever na área como a casa decide |
| Atualização | Regra de fora sem data | "Vale desde" e "conferir em" |
| Procedimento | O mesmo passo a passo explicado de novo em várias conversas | Skill por processo |
| Estado | Entidade que volta sem caderno; ou caderno para tudo, inclusive o que não volta | Caderno só para o que volta |
| Dado bruto | Relatório ou registro carregado sem uso, ou gerado sem ninguém ler | Destino definido, ou fora do cérebro |
| Agentes | Vários agentes por função de trabalho, cada um com um pedaço do contexto | Um agente com procedimentos; separar só pelo que cada um pode tocar |

## 13. Exemplo inventado

Loja fictícia de cadernos artesanais, operada por um agente que não fala com cliente:
- **Papel:** opera estoque, preço e pedidos; não fala com cliente; não muda preço fora do procedimento de preço.
- **Mapa de rota:** preço (abra quando falar de margem, caro, barato, "não sobra nada"); estoque; pedidos; fornecedores.
- **Áreas:** `preco/` com contexto (custos), atualizações (taxa da plataforma com data) e raciocínio (quando a casa sobe ou baixa); `estoque/`; `pedidos/`; `fornecedores/`.
- **Procedimentos:** reajustar preço; fechar o mês.
- **Estado:** um caderno por produto, porque o histórico muda a decisão de preço; nenhum por cliente, porque o agente não fala com cliente.
- **Memória:** "relatório em 5 linhas".
- **Dado bruto:** a exportação diária de vendas fica na pasta de exportação; entra só o resumo que o procedimento "fechar o mês" grava na área de preço.
- **Coleira:** tudo verde (fica na máquina, tem git); o reajuste publicado na plataforma é amarelo até a medida dizer o contrário.
