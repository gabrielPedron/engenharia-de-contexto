# Método em fases: pesquisa, plano, implementação

Para trabalho grande demais para uma janela só (agente novo, auditoria longa, correção em vários arquivos): quebrar em fases, cada uma numa janela limpa, ligadas por um documento curto.
Leia quando for planejar ou conduzir uma tarefa longa, montar o arquivo de progresso ou a nota de passagem, ou escolher quando trocar de janela. Decidir "continuo, limpo ou abro outro chat?" numa conversa que já existe é da skill `passar-contexto`; aqui está o método que evita chegar nesse ponto.

**Índice**
1. Quando usar e quando não
2. As três fases
3. Revisão humana: onde ela rende
4. Compactação intencional e o documento de cada fase
5. Arquivo de progresso
6. Nota de passagem e retomada
7. Faixa de uso da janela
8. Como ele aplica no dia a dia
9. Checagens para auditar
10. O que não repetir como fato

## 1. Quando usar e quando não

| Situação | Decisão | Fonte |
|---|---|---|
| Tarefa cabe numa janela, poucos passos, caminho óbvio | Fazer direto; sem fases | a solução mais simples que funcione (Anthropic, agentes eficazes) |
| Tarefa pede muita leitura antes de agir (conhecer uma casa, uma pasta, um conjunto de arquivos) | Fases: a leitura bruta não pode ir para a janela de quem escreve | contaminação entre fases (vídeo; HumanLayer, método em fases) |
| Tarefa passa de umas dezenas de passos | Fases ou divisão; ponto de partida: 3 a 10 passos por janela, no máximo uns 20; meça no seu agente | 12-factor, fator 10 (heurística do autor) |
| Trabalho de vários dias ou várias sessões | Fases mais arquivo de progresso e nota de passagem | Anthropic, ferramentas de longa duração |
| Tarefa pequena, mas já num chat cheio | Não é este arquivo: é `passar-contexto` | fronteira da skill |

Fases custam janelas novas e documentos a ler. Só valem quando o ganho aparece num antes e depois (Anthropic, agentes eficazes). A fonte do método avisa que ele exige pessoa engajada e alguém que conheça o terreno, e relata um caso que falhou por pesquisa rasa (HumanLayer, método em fases).

## 2. As três fases

| Fase | O que entra na janela | O que sai (documento) | Janela | Revisão humana |
|---|---|---|---|---|
| 1. Pesquisa | O pedido e o que precisa ser lido; leitura bruta feita por subagente quando houver muita | Arquivo de pesquisa: caminhos, o que cada arquivo faz, padrões existentes, pegadinhas, perguntas em aberto | Janela própria; a bruta fica lá | Sim: checar fatos e lacunas |
| 2. Plano | Só o arquivo de pesquisa e a definição do problema | Plano: passos numerados, o que muda em cada arquivo, como conferir cada passo, o que fica de fora | Janela nova | Sim: é o ponto principal |
| 3. Implementação | Só o plano (e o arquivo de progresso, se houver) | Mudanças feitas, progresso atualizado, resultado conferido | Janela nova; nova de novo a cada bloco longo | Nos pontos de aprovação do plano |

Fontes: HumanLayer, método em fases; vídeo (pesquisa, plano e implementação, uma janela limpa entre elas). [Provável] "Janela limpa" é a leitura da skill: cada fase começa a partir do documento da anterior, não do histórico dela.

Regras de condução:
- A fase não começa antes de o documento anterior existir em arquivo e ele ter respondido a cada pergunta em aberto, ou aceitado a lacuna por escrito.
- Quem lê em volume é um ajudante com conversa própria; ele devolve um resumo curto, e o material grande fica em arquivo com o caminho (Anthropic, contexto; Anthropic, multiagente). Como escrever o pedido a ele: `estrategias.md`.
- Um só escritor por vez. Dois ajudantes alterando a mesma obra em paralelo tomam decisões que se contradizem; leitura e revisão em paralelo são seguras (Cognition 2025 e 2026).
- Mudança fora do plano volta ao plano: pare, atualize o plano, peça o sim de novo. Não "ajuste na hora".

## 3. Revisão humana: onde ela rende

A fonte do método argumenta que uma linha errada de pesquisa vira muitas linhas erradas de plano e mais ainda de execução, então revisar o plano e a pesquisa rende mais que revisar só o resultado (HumanLayer, método em fases). O texto é figura de linguagem, sem medida; a conclusão operacional é a que importa: o ponto de aprovação fica no plano, antes de qualquer gravação.

O que ele confere no plano (3 minutos, na conversa):

| O que olhar | Sinal de problema | Correção |
|---|---|---|
| Passos que escrevem, enviam, apagam ou pagam | Passo sem aprovação marcada | Marcar "pede sim" no passo; é trava, não conselho (`seguranca.md`) |
| Pesquisa por trás do plano | Plano cita arquivo ou fato que a pesquisa não trouxe | Voltar à fase 1 para aquele ponto |
| Critério de pronto | "Fica bom" no lugar de algo conferível | Escrever como conferir cada passo (número, arquivo, resposta esperada) |
| Escopo | Passo que ninguém pediu | Cortar ou mandar para uma lista "depois" |
| Ordem | Passo que depende de outro que vem depois | Reordenar |
| Desfazer | Passo sem volta | Escrever como desfazer, ou pedir o sim explícito |

Revisão de qualidade pode ser feita por um revisor em janela limpa, que vê só o resultado: ele acha mais erro justamente por não herdar o contexto do autor, e o autor filtra os achados (Cognition 2026). Nunca em lugar do sim humano em ação com efeito fora da máquina.

## 4. Compactação intencional e o documento de cada fase

Compactação intencional: em vez de esperar a plataforma resumir sozinha quando enche (compactação automática), a skill desenha o fluxo para resumir de propósito, no fim de cada fase, num documento estruturado, e recomeçar a partir dele (HumanLayer, método em fases; vídeo). A compactação automática fica como rede de segurança (vídeo).

Campos fixos do documento (qualquer esquema explícito supera resumo livre: Murat, compressão):

| Campo | O que vai |
|---|---|
| Objetivo | O pedido original, nas palavras dele, e as restrições dos primeiros turnos |
| Abordagem | O caminho escolhido e por quê |
| Feito | O que já está pronto, com `arquivo:linha` ou caminho |
| Decisões | O que foi decidido e quem decidiu (ele, ou a skill com o sim dele) |
| Falha em aberto | Erro atual, dúvida, o que não funcionou (ver regra do erro abaixo) |
| Descartado | O que foi tentado e abandonado, com "não tente de novo" (Murat, auto-gestão do contexto) |
| Literais | Identificadores, caminhos, comandos e valores exatos, copiados, nunca parafraseados |
| Próximo passo | A primeira ação da próxima janela |

Regras:
- Erro: fica no documento enquanto o problema está aberto; resolvido, sai ou vira uma linha de lição. Erro repetido 3 vezes seguidas na mesma ferramenta é sinal para parar e pedir ele, não para acumular (12-factor, fator 9; Manus). Regra adotada porque Manus manda manter o erro, a Anthropic manda tirar o que foi superado, e as duas cabem aqui.
- Identificadores literais em campo próprio: a trilha de arquivos é a parte que mais se perde nos resumos (Murat, compressão, relato do benchmark da Factory).
- Resumo pode inventar detalhe plausível: antes de descartar a janela antiga, confira caminhos, números e nomes do documento contra a fonte (Murat, compressão).
- Não resuma sob pressão: modelo com a janela quase cheia resume pior; se for tarde, peça o resumo numa conversa limpa só com o material a resumir (Murat, otimização; ponto de partida, meça).
- Teste do documento com 4 perguntas depois de escrito: qual era o erro original? que arquivos mudamos? o que vem a seguir? o que decidimos e por quê? Resposta que falta é campo que falta (Murat, compressão).

## 5. Arquivo de progresso

Serve para uma janela nova saber onde a anterior parou, sem adivinhar. Mantido pelo agente, lido por ele no começo (Anthropic, contexto; Anthropic, ferramentas de longa duração).

Campos de cada atualização (Anthropic, ferramentas de longa duração; Murat, arquivos): o que foi feito; o que foi conferido e como; problemas; próximo passo; placar (quantos itens prontos de quantos).

| O que olhar | Sinal de problema | Correção |
|---|---|---|
| Existe lista de itens verificáveis de pronto | Agente declara a tarefa pronta olhando em volta | Lista com passos de conferir; todos começam como "não feito" (Anthropic, ferramentas de longa duração) |
| Quem edita a lista | Agente reescreve ou apaga itens | Só o campo de situação muda; item nunca sai (mesma fonte). Formato estruturado em vez de texto livre; o motivo da regra escrito, sem maiúsculas (Anthropic, guia de prompt) |
| Uma coisa por vez | Várias frentes abertas quando a janela acaba | Uma unidade por janela, fechada e registrada |
| Ponto de retorno | Não há como voltar a um estado que funcionava | Git com mensagem descritiva a cada unidade; fora do git, cópia datada fora da pasta do alvo |
| Frequência | Quase um terço dos passos só atualiza a lista | Atualizar ao fim de cada unidade ou fase, não a cada passo (Manus, via Lance Martin; ponto de partida) |
| Confere antes de marcar pronto | Item marcado sem conferir de ponta a ponta | Conferir como o usuário usaria; o que a conferência não enxerga fica marcado "não verificado" |

Plano em arquivo, sim; reescrever o plano a cada passo, não (Manus muda de ideia entre as duas publicações). O arquivo de progresso entra no plano de contexto como componente 7 (`componentes.md`).

## 6. Nota de passagem e retomada

Passagem é o que se grava antes de sair de uma janela. Uma sessão nova é segura no fim de uma unidade concluída, não por contagem de tokens (Addy). Gravar 5 coisas (Addy):

1. Escopo e decisões aceitas.
2. Status da unidade atual e a próxima.
3. Arquivos alterados e estado da pasta (o que está sem gravar).
4. Comandos exatos de conferência e o resultado.
5. Dúvidas, riscos e aprovações pendentes.

Retomada na janela nova, nesta ordem (Anthropic, ferramentas de longa duração; Addy):
1. Ver em que pasta está e ler o progresso e o histórico de mudanças.
2. Ler a lista de itens e escolher o próximo não feito de maior prioridade.
3. Rodar a conferência básica antes de começar algo novo, para pegar estado quebrado herdado.
4. Reler o estado real da pasta; se o código mudou ou a linha de base sumiu, refazer a conferência.
5. Não inferir aprovação de conversa anterior: sim que não está escrito no documento vale como não dado, e se pede de novo (Addy).

Quando a janela nova substitui a compactação: em projeto de várias sessões, compactação sozinha não bastou, e modelos recentes recuperam bem o estado lendo arquivos; a recomendação é considerar janela nova (Anthropic, ferramentas de longa duração; Anthropic, guia de prompt). Regra adotada: conversa contínua com muito vai e vem usa compactação; projeto em fases usa arquivos mais janela nova.

Avise no texto de início da janela que o contexto pode ser resumido e que há onde salvar o estado, senão o agente tende a encerrar o trabalho ao chegar perto do limite (Anthropic, guia de prompt).

## 7. Faixa de uso da janela

| Fonte | Número | Natureza |
|---|---|---|
| HumanLayer, método em fases | Manter o uso entre 40% e 60% conforme a dificuldade | Heurística do autor; faixa de trabalho, não limite |
| Hermes, config exemplo (v0.23.6) | Gatilho em 50% da janela, com piso de 75% em modelos abaixo de 512 mil | Padrão de fábrica; a configuração real do perfil pode ser outra |
| Anthropic, edição de contexto | Limpeza de resultados de ferramenta dispara em 100 mil tokens de entrada | Valor de fábrica da plataforma |
| Claude Code, documentação de custos | Janela de autocompactação configurável; padrão `auto`, 400 mil nos modelos de 1 milhão | Padrão atual; conferir com `/context` |
| Murat, compressão e otimização | Aviso a 70%, compactar a 80%, crítico a 90% | Meta do autor, sem medida; vale como escada provisória |

Discordância: não existe número medido em comum entre as fontes; cada casa tem o seu. Regra que a skill adota: não impor faixa. Como ponto de partida, planejar a troca de fase por volta da faixa de 40% a 60% e tratar a compactação automática como rede de segurança, não como plano; confirmar o uso real com a medição da plataforma (`/context` no Claude Code; ver `hermes.md`) e ajustar por modelo, porque limiares envelhecem a cada troca de modelo (Murat, degradação).

Duas leituras para o auditor:
- Queda de qualidade é gradiente, não penhasco (Anthropic, contexto), e cresce com o tamanho antes de a janela encher (Chroma, via Anthropic, contexto). Peça medida em vez de supor: mesmo pedido com contexto curto e com contexto longo (`falhas.md`).
- O gatilho de fábrica pode ficar acima da faixa de trabalho. [Provável] No Hermes, com modelo de janela abaixo de 512 mil, o padrão (75%) fica acima de 60%; para resumir antes, os caminhos são o limiar em tokens na configuração ou o comando manual de compressão (Hermes, config exemplo; conferir na versão dele).

## 8. Como ele aplica no dia a dia

Receita curta, para o Claude Code, em pedidos que ele mesmo digita:

| Passo | O que ele faz | Frase que serve |
|---|---|---|
| 1. Pesquisa | Pede só leitura e um arquivo | "Leia X e Y, não altere nada, grave o que achou em um arquivo de pesquisa com caminhos e pegadinhas." |
| 2. Confere | Lê o arquivo e corrige o que está errado | "A pesquisa deixou de fora Z; leia Z e atualize." |
| 3. Plano | Chat novo, só com o arquivo | "Leia o arquivo de pesquisa e escreva o plano em passos, dizendo como conferir cada um e o que pede meu sim." |
| 4. Aprova | Lê o plano, corta, reordena, dá o sim | "Aprovado até o passo 4; o 5 espera." |
| 5. Executa | Chat novo, só com o plano | "Siga o plano, um passo por vez, e atualize o arquivo de progresso a cada passo concluído." |
| 6. Passa | Perto do fim de uma unidade, pede a nota | "Escreva a nota de passagem no arquivo de progresso." |

No Hermes, o chat é o tópico no canal e recomeça com `/new`; o agente conversa com ele, a skill não. Para tarefa longa num agente do Hermes, a skill entrega as mensagens prontas para ele colar (uma por fase, com `/new` entre elas) e o que a resposta certa precisa ter; ela não conversa com o agente (`casos-de-teste.md`). Mudar instruções ou memória no meio de uma conversa só vale na seguinte (Hermes, AGENTS.md).

Ao projetar um agente novo, o método vira regra do plano de contexto: onde ficam o arquivo de pesquisa, o plano e o progresso, quem escreve cada um, e em que passo ele aprova (`projetar.md`).

## 9. Checagens para auditar

| O que olhar | Sinal de problema | Correção |
|---|---|---|
| Tarefa longa feita de uma vez, numa conversa só | Leitura bruta e escrita no mesmo chat; resumo automático no meio | Dividir em fases com documento entre elas |
| Pesquisa e implementação na mesma janela | Resultados de busca antigos ainda na janela de quem escreve | Pesquisa por ajudante com janela própria, devolvendo resumo e caminho |
| Plano que só existe na conversa | Some ao resumir ou ao trocar de chat | Plano em arquivo, escrito no começo |
| Aprovação | Ele só vê o resultado final | Ponto de aprovação no plano e em cada ação com efeito |
| Documento de fase em texto livre | Falta objetivo, decisão ou falha em aberto | Campos fixos (seção 4) |
| Sessão nova que começa do zero | Agente refaz o que já estava pronto ou declara pronto cedo | Roteiro de retomada e lista de itens (seções 5 e 6) |
| Dois escritores na mesma obra | Dois ajudantes editando em paralelo | Um só escritor; os outros leem ou revisam |
| Aprovação herdada | Agente age com base num sim de conversa anterior | Registrar o sim no documento e pedir de novo se não estiver lá |
| Lotes repetitivos | Muitos ciclos iguais na mesma janela; qualidade cai nos últimos itens | Dividir o lote em execuções separadas (Manus; [Provável] correção) |
| Uso real da janela | Ninguém mediu | Medir com a plataforma antes de opinar sobre troca de fase |

## 10. O que não repetir como fato

- "Pesquisa bruta de 60% a 80% da janela reduzida a 15% a 20%" (vídeo): origem não achada na fonte (vídeo; ver `fontes.md`). Se citar, só como ilustração.
- "35 mil linhas em 7 horas" e "3 a 5 dias por recurso": caso único, contado por quem vende a ferramenta, e o próprio autor diz que o fluxo provavelmente não serve à maioria das equipes (HumanLayer, método em fases). Não prometer como resultado.
- "Zona burra a partir de 40%" e "janela útil de 170 mil tokens": heurísticas vistas só em segunda mão (HumanLayer; baixa confiança).
- "Auto-compactação a 95%": vem de um post de 2025 e é datado; a documentação atual fala em janela de autocompactação configurável (Claude Code, documentação de custos).
- Os cortes 70/80/90% e as metas de redução do Murat: metas do autor, sem experimento citado. Ponto de partida; meça no seu agente.
- "Os 5 arquivos mais recentes mantidos na compactação" e "25 mil tokens por resposta de ferramenta": vieram do Claude Code de 2025-09 e a documentação atual confirma os dois (`claude-code.md`); confira na versão dele.
