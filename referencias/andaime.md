# Andaime em volta do modelo (harness)

Para desenhar e conferir o que fica em volta do modelo: o laço, as travas, a verificação, o estado em arquivo, os ajudantes, as rotinas, o registro do que ele fez e a coleira (liberação gradual de autonomia).
Leia ao projetar um agente que age sozinho ou fala com gente de fora, quando ele faz o errado mesmo com a regra escrita, antes de soltar autonomia e quando uma rotina falha sem ninguém ver.
Fontes pelo nome curto; links em `fontes.md`. Detalhe por plataforma em `hermes.md`, `claude-code.md` e `agente-em-codigo.md`; travas em `seguranca.md`. Hermes: conferido no código v0.23.6; a documentação pública já é da v1.0 e diverge em pontos marcados.

**Índice:** 1. O que é · 2. Guias e sensores · 3. As peças por plataforma · 4. Verificação · 5. Coleira e autonomia gradual · 6. Catraca com validade · 7. Checagens · 8. Onde as fontes discordam

## 1. O que é

Agente é modelo mais andaime: tudo o que não é o modelo (instruções, ferramentas, permissões, ganchos, ambiente isolado, verificação, ajudantes, memória em arquivo, laço e rotinas) (LangChain, andaime; Böckeler; Schmid). O laço básico: reunir contexto, agir, conferir e repetir (Anthropic, Agent SDK).

- A engenharia de contexto decide o que o modelo lê; o andaime decide o que ele pode fazer, quando para e como descobre que errou. Esta skill cuida dos dois porque um sem o outro falha: regra lida sem trava é conselho, e trava sem contexto bom só bloqueia.
- A própria documentação do Claude Code separa o que **o modelo decide** (prompt, `CLAUDE.md`, skill, o classificador do modo automático) do que **o programa garante** (hook, regra de negação, configuração gerenciada) (Claude Code, boas práticas). É a diferença entre instrução e trava, com nome oficial.
- Cada peça do andaime é uma aposta sobre o que o modelo não faz sozinho; essas apostas vencem a cada modelo novo (§6) (Anthropic, andaime de apps).

## 2. Guias e sensores

Dois eixos para olhar qualquer andaime (Böckeler):

| | Antes de agir (guia) | Depois de agir (sensor) |
|---|---|---|
| Por programa (certo, barato) | Regra de negação, ferramenta desligada, aprovação na configuração | Teste, conferidor de formato, lista de critérios conferida por script, hook de fim |
| Por modelo (incerto, caro) | Instruções fixas, skill, classificador de risco | Juiz por modelo, revisor com janela limpa |

- Só guia repete o mesmo erro sem saber; só sensor nunca previne (Böckeler).
- Para cada regra importante, pergunte: que sensor avisa quando ela falhou? Sem resposta, a falha só aparece quando alguém reclama.
- Classificador de risco é guia por modelo, não trava: o modo automático do Claude Code e a aprovação `smart` do Hermes deixam passar parte do que deviam barrar (Anthropic, modo automático; Hermes v0.23.6, `approvals.mode`).

## 3. As peças por plataforma

| Peça | Claude Code | Hermes (v0.23.6) | Sinal de problema |
|---|---|---|---|
| Laço e teto | `--max-turns` e `--max-budget-usd` só em sessão sem interface (`-p`) (Claude Code, modos de permissão) | Agente principal sem teto por padrão (`agent.max_turns` nulo); ajudante com 250 passos (`delegation.max_iterations`) (`hermes_cli/config_defaults.py`) | Rotina ou agente que pode girar sem limite e sem aviso |
| Aprovação | Modos `default`, `acceptEdits`, `plan`, `auto`, `dontAsk`, `bypassPermissions`; o automático é o padrão em sessão com interface e decide por classificador; sem interface, o que pediria aprovação é negado (Claude Code, modos de permissão). `permissions.deny` vale em todos os modos; `permissions.ask` pergunta até no `bypassPermissions` e vence um `allow` de outro arquivo (`claude-code.md` §2) | `approvals.mode` padrão `smart`: uma IA aprova o que julga de baixo risco; rotina e sessão sem pessoa negam por padrão (`cron_mode`, `unattended_mode`); `approvals.deny` bloqueia mesmo com `/yolo` (`hermes_cli/config_defaults.py`) | "Nunca" confiado ao classificador; rotina com aprovação automática |
| Gancho (hook) | Falha aberto: erro ou tempo estourado deixam a ação seguir, salvo `onFailure: "block"` (Claude Code, hooks) | Gancho de terminal falha aberto, salvo `fail_closed: true`, que só vale antes de ferramenta (`agent/shell_hooks.py`); o consentimento guarda o comando, não o conteúdo do script (Hermes, doc de hooks) | Hook tratado como trava sem teste de falha |
| Desfazer | `/rewind` não desfaz comando de terminal, edição de ajudante em segundo plano nem nada fora da máquina (Claude Code, checkpoints) | Pontos de restauração desligados por padrão (`checkpoints.enabled: false`) | Plano de correção que confia em "volta depois" |
| Envio a outra conversa | Não é plataforma de atendimento | O agente não tem ferramenta para mandar mensagem a outra conversa; só rotina, linha de comando e quadro de tarefas enviam (`gateway/outbound/send.py`) | Desenho que supõe "o agente avisa o cliente depois" |
| Rotina | `claude -p` agendado: nega o que pediria aprovação | Cada execução começa sem memória da anterior; resposta `[SILENT]` não envia; falhas seguidas contam e avisam (`cron/scheduler.py`) | Rotina que falha calada ou depende da conversa anterior |
| Registro | `/usage`, transcrições, métricas por OpenTelemetry (Claude Code, monitoramento) | Saídas de rotina em `cron/output/`, contagem por sessão no banco (só leitura, `hermes.md` §5) | Ninguém consegue dizer o que o agente fez ontem |

## 4. Verificação

Dar ao agente um jeito de conferir o próprio trabalho é a alavanca mais citada (Hashimoto; HumanLayer, andaime; Anthropic, Agent SDK; Claude Code, boas práticas). A falha mais comum é declarar vitória cedo: marcar pronto sem conferir de ponta a ponta (Anthropic, andaimes longos; LangChain, andaime).

- **Ordem dos verificadores:** regra conferida por programa primeiro; conferência visual depois; juiz por modelo por último, porque é menos certo e custa (Anthropic, Agent SDK; Böckeler).
- **Critério de pronto em arquivo,** conferido por script antes de fechar; no Claude Code, hook de fim (`Stop`) que devolve o erro e manda continuar (Claude Code, boas práticas).
- **Saída do verificador quieta no sucesso** e detalhada só na falha, para não encher a janela (HumanLayer, saída enxuta).
- **Erro que ensina:** a mensagem do verificador diz como corrigir; ela entra direto no contexto do agente (OpenAI, andaime; Böckeler).
- **Juiz separado:** quem fez avalia o próprio trabalho com otimismo; um avaliador cético à parte pega mais, e só compensa quando a tarefa está além do que o modelo faz bem sozinho (Anthropic, andaime de apps).
- **Agente que fala com cliente:** conferidor por programa antes da resposta sair (preço só da tabela, link só da lista, nenhuma promessa de prazo) [Provável]; juiz por modelo só para o tom.

## 5. Coleira e autonomia gradual

Cor por ação, não por agente: **vermelha** só observa; **amarela** prepara e pede o ok; **verde** age sozinha.
- **Verde desde o começo:** o que fica na máquina, é do dono e se desfaz (git ou cópia): organizar, reorganizar e corrigir contexto, medir, gerar relatório. A garantia é commit antes, medida antes e depois e casos de teste; aprovação humana ali vira carimbo.
- **Amarela desde o começo:** o que sai da máquina (mensagem, publicação, pagamento, escrita em sistema de fora), mexe em segredo ou não volta (apagar sem cópia). Sobe de cor por tipo de ação, só com medida.
- **Vermelha:** agente novo em domínio sem casos de teste, ou ação que voltou atrás no freio.

**Caso particular: agente que responde a terceiros.** Agente que responde cliente lê mensagem de fora, vê dado de cliente e envia para fora: tem as três propriedades da combinação perigosa (`seguranca.md` §2). Até medir o acerto, a pessoa que aprova é a trava. O caso de referência de inventar política para cliente é o suporte por IA de um editor de código que criou uma regra inexistente e gerou cancelamentos (The Register, Cursor).

| Fase | O que acontece | Sai da fase quando |
|---|---|---|
| 0. Antes de ligar | Base aprovada (`base-de-conhecimento.md`), casos de teste com instrução plantada na mensagem e com pergunta fora da base; "não sei" vira encaminhamento | Casos passam em 3 de 3 |
| 1. Sombra | O agente redige para conversas reais e ninguém do lado do cliente vê; só se mede | O dono lê a medida |
| 2. Rascunho e aprovação de tudo | Pessoa nomeada aprova cada resposta, sem meta de tempo de atendimento; mede-se, por tipo de pergunta, aprovado sem edição, editado e recusado | Num tipo, quase tudo sai sem edição (ponto de partida: 95% em 50 rascunhos; meça) |
| 3. Sozinho em 2 ou 3 tipos | Só os tipos de volume alto, risco baixo e uma resposta certa; o resto continua com aprovação | Amostra semanal relida sem erro |
| 4. Ampliar com amostra e freio | Um tipo por vez; reler amostra do que saiu sozinho | Volta uma fase em política ou preço inventado, reclamação ou alta de edição |

- **Nunca sozinho:** reembolso, preço e negociação, reclamação, contrato, dado de terceiro.
- **Aprovação vira carimbo** quando quase tudo é aprovado cada vez mais rápido, ou quando quem aprova é cobrado por tempo: meça o tempo de revisão e releia uma amostra (CMSWire).
- **No Hermes a resposta em texto nunca pede aprovação:** a aprovação cobre comando perigoso, servidor MCP não confiável e o que um gancho marcar (`hermes.md` §4). Fases 1 e 2 sem programa: **copiloto interno**. O agente vive só no grupo do time; o atendente cola a mensagem e o código do cliente; o agente redige pela base e pelo caderno; o humano envia do próprio aparelho. Nesse desenho quem fala com o agente é o atendente, então o caderno precisa ser aberto pelo código do cliente escrito na mensagem, não pelo id de quem fala.
- **Agente no número do cliente com retenção** (segurar a resposta, mandar o rascunho ao time e enviar depois do sim) exige gancho de plugin que troca a resposta (`transform_llm_output` com retenção) e um envio por linha de comando: programa a escrever e testar, dito na entrega.
- **Fase 3 no Hermes** não se faz com frase no texto, porque poder é do perfil, não da conversa (`hermes.md` §4): caminho separado (perfil ou ferramenta que só envia respostas de uma lista fechada) e sem acesso a dado de outros clientes.
- **Freio:** o dono para tudo com um comando que só administradores rodam (`hermes.md` §4, comando de barra).

## 6. Catraca com validade

- **Regra nasce de falha real:** cada erro do agente vira uma linha de instrução ou, melhor, uma ferramenta ou conferidor (Hashimoto; HumanLayer, andaime). Regra sem falha que a justifique é peso (`instrucoes.md`).
- **Regra sai quando um teste sem ela passa:** a cada modelo novo, tire uma trava ou regra por vez e rode os casos; o que não segura mais falha sai (Anthropic, andaime de apps; Schmid). Muitos hooks e regras de negação costumam ser preferência, não necessidade (Claude Code, boas práticas).
- **Hook e conferidor se testam como trava:** um caso que viola a regra, rodado depois de cada atualização da plataforma; hook que nunca dispara pode estar cego (Böckeler).

## 7. Checagens para auditar

| O que olhar | Sinal de problema | Correção |
|---|---|---|
| "Nunca" e "só com ok" | Confiados ao modo automático, à aprovação `smart` ou a texto | "Nunca": regra de negação (`permissions.deny` no Claude Code) ou ferramenta fora do conjunto. "Só com ok": `permissions.ask` no Claude Code, que pergunta até no modo sem confirmação e vence um `allow` de outro arquivo (`claude-code.md` §2); aprovação manual naquele perfil no Hermes |
| Hook usado como trava | Sem `onFailure: "block"` ou `fail_closed: true`; nunca testado com caso que viola | Falhar fechado e caso de teste depois de cada atualização |
| Teto do laço | Agente ou rotina sem limite de turnos, passos ou gasto | Teto na configuração; aviso antes de estourar |
| Sensor de pronto | O agente diz "feito" sem conferência por programa | Critério em arquivo e conferidor; hook de fim no Claude Code |
| Resposta a terceiros | Sai sem aprovação antes de medir acerto; fase 3 feita por frase no texto | Fases do §5; caminho separado para o que sai sozinho |
| Aprovação humana | Quase 100% aprovado, revisão cada vez mais curta, aprovador cobrado por tempo | Medir tempo e edição; amostra relida |
| Desfazer | Correção que confia em `/rewind` ou restauração desligada | Git e cópia datada antes; aprovação antes do que sai da máquina |
| Rotina | Falha calada; depende de conversa anterior; aprovação automática | Saída e contagem de falhas conferidas; pedido completo; rotina nega por padrão |
| Ajudantes | Sem teto; recebem ferramentas e servidores do pai sem precisar | Teto e conjunto mínimo (`seguranca.md` §2) |
| Registro | Sem como ver o que saiu, para quem e com que fonte | Registro por resposta enviada: fonte usada, quem aprovou, quando |
| Regras antigas | Regra sem falha que a justifique; nunca retestada com modelo novo | Catraca com validade (§6) |

## 8. Onde as fontes discordam e a regra adotada

- **Quem cunhou o termo:** atribuído a Hashimoto, à OpenAI ou a um engenheiro da LangChain; o substantivo já era usado antes. Não importa para o uso: vale o eixo dos sensores, que é o que mais falta.
- **Acrescentar regra a cada erro x andaime leve feito para ser apagado:** Hashimoto e HumanLayer acrescentam; Schmid e a Anthropic tiram peças com modelo novo. Regra: entra depois de falha real e sai quando um teste sem ela passa (§6).
- **Pessoa ou classificador na aprovação:** pessoas aprovam quase tudo e, num teste da Anthropic, pegaram pouco do que era perigoso; o classificador pega mais, mas deixa passar uma fração (Claude, modo automático padrão; Anthropic, modo automático). Para mensagem a cliente não há classificador pronto: a pessoa continua sendo a trava, e a aprovação dela precisa ser medida (§5).
- **Portões antes de publicar:** a OpenAI usa poucos, porque corrigir é barato com muito volume; mensagem a cliente não se desfaz. Regra: portão antes de tudo o que sai da máquina.
- **Documentação do Hermes x código v0.23.6:** a doc da v1.0 diz teto de 500 turnos, ajudante sem teto e ajudante recebendo `AGENTS.md`; o código instalado tem agente sem teto, ajudante com 250 passos e sem arquivo de projeto (`hermes.md` §1). Regra: vale o código da versão instalada; reconfira depois de atualizar.
