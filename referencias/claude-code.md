# Claude Code

Serve para saber o que uma sessão do Claude Code lê, de onde vem cada parte e como medir e auditar isso sem mexer em nada. Leia no Passo 0 quando o alvo for um projeto do Claude Code (tem `CLAUDE.md` ou `.claude/`) ou o próprio ambiente do dono, e no ramo Auditar para as checagens desta plataforma.
Conferido no Claude Code 2.1.312, com a documentação oficial que cita versões até 2.1.346. Várias regras mudaram entre 2.1.19x e 2.1.31x (doc do Claude Code): rode `claude --version` e confira na versão dele antes de aplicar um número; onde esta página e a documentação atual discordarem, vale a documentação.

Índice: 1 O que entra numa sessão · 2 Mapa dos 7 componentes · 3 O que é configurável · 4 Número real com `/context` · 5 Checagens específicas · 6 Sintoma → falha → onde olhar · 7 Onde as fontes discordam · 8 Permissões e desfazer

## 1. O que entra numa sessão, em que ordem

**Antes da primeira mensagem (sempre carregado)**, nesta ordem (doc, cache e memória):

| Ordem | O que entra | Observação |
|---|---|---|
| 1 | Instruções fixas embutidas do Claude Code e definições das ferramentas embutidas | Começo do prefixo do cache |
| 2 | Estilo de saída ativo, se não for o padrão | Trocado no meio da sessão, entra como mensagem |
| 3 | Texto de `--append-system-prompt` (fim) ou `--system-prompt` (substitui) | Só quando passado na linha de comando |
| 4 | Nomes das ferramentas MCP e instruções de cada servidor | O esquema completo fica adiado |
| 5 | `CLAUDE.md` da hierarquia (gerenciado → usuário → pastas acima → pasta atual; `CLAUDE.local.md` depois do `CLAUDE.md` de cada pasta), regras de `.claude/rules/` sem `paths`, imports `@` | Chega como mensagem de usuário depois das instruções embutidas, não dentro delas; o mais próximo da pasta é lido por último |
| 6 | Memória automática: começo do `MEMORY.md` (200 linhas ou 25 KB, o que vier primeiro) | Junto do contexto do projeto |
| 7 | Lista de skills (nome, `description`, `when_to_use`), dentro de um orçamento | Lembrete de sistema |
| 8 | Lista de subagentes (nome e descrição) | Lembrete de sistema |
| 9 | Ambiente e retrato do git (branch, status, commits) | Desliga com `includeGitInstructions: false` |
| 10 | Saída dos hooks `SessionStart` (texto ou `additionalContext`) | Até 10.000 caracteres por campo (doc, hooks) |

**Durante a sessão (sob demanda)** (doc, memória, skills e janela):
- Cada leitura, busca, saída de comando e resposta se acumula no histórico.
- `CLAUDE.md` de subpasta e regra com `paths:` entram quando o Claude lê ou edita arquivo daquela pasta ou padrão (ler por `cat` no terminal também conta).
- Corpo de skill entra uma vez, quando é chamada, e fica; o arquivo não é relido.
- Esquema completo de ferramenta MCP entra quando o Claude a acha pela busca de ferramentas.
- Hooks `UserPromptSubmit`, `PostToolUse` e outros podem injetar texto.
- De um subagente volta só o resumo final.

**Na compactação** (doc, janela e memória):
- Ficam: instruções embutidas e estilo; `CLAUDE.md` da raiz, regras sem `paths` e memória automática (relidos do disco); lista de skills (reconstruída); plano do modo plano (relido); até 5 arquivos recentes; corpos de skills chamadas, até 5.000 tokens cada e 25.000 no total, da mais recente para a mais antiga.
- Somem: instrução dada só na conversa; `CLAUDE.md` de subpasta e regra com `paths` (voltam quando o arquivo gatilho for tocado de novo); o fim de corpo de skill acima de 5.000 tokens.
- Gatilho padrão em modelo de janela 1M: janela de compactação `auto` = 400K, disparo perto de 367K (doc, configuração de modelo). Existe compactação ociosa: em sessão parada há tempo com mais de 200.000 tokens, pode compactar sozinha; desliga com `idleCompaction: false` (doc, configurações).

## 2. Mapa dos 7 componentes

| Componente | Onde vive | Quando entra | Quem escreve | Teto conhecido |
|---|---|---|---|---|
| 1. Instruções fixas | Instruções embutidas; `CLAUDE.md`, `CLAUDE.local.md`, `.claude/CLAUDE.md`; `~/.claude/rules/` e `.claude/rules/`; estilo de saída; `--append-system-prompt`; `CLAUDE.md` gerenciado | Sempre (hierarquia, regras sem `paths`, estilo); sob demanda (subpasta, regras com `paths`) | Anthropic (embutidas); dono (arquivos); TI (gerenciado) | Alvo de menos de 200 linhas por `CLAUDE.md`; aviso a partir de 40.000 caracteres por arquivo; acima de 4 MiB é ignorado; sob demanda cortado em 40.000 caracteres (janela 200K) ou 150.000 a 200.000 (janela 1M, conforme o modelo) (doc, memória) |
| 2. Definições de ferramentas | Ferramentas embutidas; MCP em `~/.claude.json` (local e usuário), `.mcp.json` (projeto), plugins, conectores do app; lista de skills e de subagentes | Embutidas: sempre. MCP: nomes e instruções do servidor no início, esquema sob demanda | Anthropic; autor do servidor; dono (o que ligar) | Instruções de servidor e descrição carregada de início: 4.096 caracteres; carregada por busca: 16.384 (doc, MCP). Lista de skills: 1% da janela; 1.536 caracteres por skill (doc, skills) |
| 3. Resultados de ferramentas | Histórico da conversa | A cada chamada | Ferramentas e hooks | Saída MCP: aviso acima de 10.000 tokens, máximo padrão 25.000; texto acima de 50.000 caracteres vai para arquivo (doc, MCP). Saída de hook: 10.000 caracteres, o resto vira arquivo com prévia de 2.000 (doc, hooks) |
| 4. Conhecimento buscado | Não há busca vetorial embutida: Read, Grep, Glob, WebFetch, MCP, skills de referência | Sob demanda | O Claude decide | Os da ferramenta usada |
| 5. Histórico da conversa | Transcrição `.jsonl` em `~/.claude/projects/<projeto>/` | Sempre, acumulando | Dono, Claude e ferramentas | Janela do modelo (200K ou 1M); janela de compactação |
| 6. Memória | `~/.claude/projects/<projeto>/memory/` (`MEMORY.md` índice + arquivos de tópico); memória de subagente em `agent-memory/<nome>/` | Índice: sempre. Tópicos: sob demanda | O Claude grava; o dono edita por `/memory` | 200 linhas ou 25 KB do índice; o excedente é descartado e o Claude Code pede reescrita (doc, memória) |
| 7. Estado e plano | Lista de tarefas; plano do modo plano (arquivo); lembretes de sistema; pontos de `/rewind` | Conforme eventos; plano relido após compactação | Claude Code e Claude | Sem número publicado |

`CLAUDE.md` e memória são contexto, não trava: o que tem de valer sempre vai para `permissions.deny` ou hook `PreToolUse` (doc, memória). O "só com OK" vai para `permissions.ask`, que pergunta até no modo sem confirmação (`bypassPermissions`) e vence um `allow` de outro arquivo (doc de permissões e de modos). Testado neste PC em 2026-12-16: a negação tira a ferramenta da sessão aberta na hora; conector do claude.ai tem nome com id no app (`mcp__<id>__`) e `mcp__claude_ai_<nome>__` no terminal, e a regra só pega o nome certo.

## 3. O que é configurável

| Alavanca | Onde | Efeito |
|---|---|---|
| Ler também o `AGENTS.md` | `/config` → Project instructions = `claude-md-and-agents-md`; ou `@AGENTS.md` dentro do `CLAUDE.md` (no Windows, import em vez de link) | Por padrão o `AGENTS.md` só entra se não houver `CLAUDE.md`, `.claude/CLAUDE.md` nem `CLAUDE.local.md` na pasta ou acima; exige 2.1.277+ (doc, memória) |
| Pular `CLAUDE.md` alheio | `claudeMdExcludes` (globs) | Não exclui o gerenciado |
| Nota para humanos sem custo | Comentário HTML em bloco no `CLAUDE.md` | Removido antes de entrar |
| Regra só para uma pasta | `.claude/rules/*.md` com `paths:` (único campo lido) | YAML inválido faz a regra carregar sempre |
| Memória automática | `/memory`, `autoMemoryEnabled`, `autoMemoryDirectory` | Liga, desliga, muda a pasta |
| Orçamento da lista de skills | `skillListingBudgetFraction` (padrão 0,01), `skillListingMaxDescChars` (1.536) | Quando estoura, caem primeiro as descrições das skills menos usadas; o nome fica (doc, skills) |
| Skill que não entra sozinha | `disable-model-invocation: true` (descrição sai da lista); `skillOverrides` com `on`, `name-only`, `user-invocable-only`, `off` (não vale para skill de plugin); `paths:` na skill | `user-invocable: false` só tira do menu, a descrição continua (doc, skills) |
| MCP adiado | `ENABLE_TOOL_SEARCH` (vazio = tudo adiado; `auto` = adia acima de 10% da janela; `false` = tudo de início); `alwaysLoad: true` por servidor | Negar `ToolSearch` faz tudo carregar de início (doc, MCP) |
| Subagente leve | `omitClaudeMd: true`, `tools` mínimas, `memory:` própria, `autoCompactWindow` | Subagente comum recebe a hierarquia de `CLAUDE.md` e o retrato do git (doc, subagentes) |
| Compactação | `/autocompact`, `autoCompactWindow`, `CLAUDE_CODE_AUTO_COMPACT_WINDOW` (número sem sufixo = tokens; vence os outros); mínimo 100K | Instruções do resumo: `/compact <foco>`, seção "Compact instructions" no `CLAUDE.md`, hook `PreCompact`; reinjetar: hook `SessionStart` com matcher `compact` |
| Instrução que duplica a embutida | `includeGitInstructions: false`, `attribution` | Tira a segunda ordem sobre commit e PR |
| Hooks | Três arquivos de configuração e plugins (`hooks/hooks.json` ou chave `hooks` do `plugin.json`) | Custo zero de contexto, salvo quando devolvem texto |

## 4. Número real com `/context`

O script mede arquivos; o número real vem da plataforma. A contagem por arquivo sai sempre menor: não enxerga skills embutidas, skills sincronizadas do app, plugins entregues pelo app, conectores e saída de hooks `SessionStart`.

**Na sessão aberta (sem custo, ele mesmo roda):** `/context` (categorias e tabelas de arquivos e skills), `/memory`, `/skills` (tecla `t` ordena por tokens), `/skill-doctor` (custo e uso por skill, aponta as nunca usadas; 2.1.252+), `/doctor` (custo da lista), `/mcp`, `/hooks`, `/usage` (acerto do cache) (doc, comandos). Custo de um plugin sem abrir sessão: `claude plugin details <nome>`.

**Sem interface, antes de rodar** (rodar executa os hooks e plugins do projeto):
1. Só em projeto do dono, com os hooks já lidos (a medição lista os eventos de hook; leia os comandos deles).
2. JSON de saída fora de repositório (pasta temporária).

**Comando** (Git Bash; `MSYS_NO_PATHCONV=1` impede que `/context` vire caminho e chegue ao modelo como pergunta paga):
```bash
cd "<pasta do projeto>"
MSYS_NO_PATHCONV=1 claude -p "/context" --no-session-persistence --output-format json \
  --strict-mcp-config --mcp-config '{"mcpServers":{}}' > "<pasta temporária>/ctx.json"
python -I -c "import json,sys;print(json.load(open(sys.argv[1],encoding='utf-8'))['result'])" "<pasta temporária>/ctx.json"
```
Fora do Git Bash, rode pelo `subprocess` do Python com os argumentos em lista (sem shell). `--no-session-persistence` evita gravar uma conversa de teste.

**Conferência de custo zero:** no JSON, `total_cost_usd` = 0 e `num_turns` = 0. Qualquer outro valor: o comando foi ao modelo; pare, não repita e diga a ele.

**Leitura do resultado:** modelo; tokens usados / janela de compactação; categorias (instruções embutidas, ferramentas, ferramentas adiadas, arquivos de memória, skills, mensagens, espaço livre, reserva da compactação); tabela de arquivos de memória (tipo, caminho, tokens); tabela de skills (nome, origem, tokens). Skill com "< 20" tokens = descrição cortada pelo orçamento, só o nome ficou [Provável].

**Variações:** `--setting-sources project` mede só o que vem do projeto. Tirar `--strict-mcp-config ...` inclui o MCP real, mas conecta os servidores: só com o sim dele. `--bare` pula tudo, mas exige chave de API e não usa o login de assinatura (doc, sem interface).

**Régua sem a plataforma:** caracteres ÷ 4 subestima português; texto acentuado fica perto de 2,2 caracteres por token [Provável]. Use a faixa ÷4 a ÷2,2 só para localizar o peso.

## 5. Checagens específicas

Tamanho ou contagem sozinhos são pista; viram achado com medida e consequência (Waza; melodic).

**Lista de skills (orçamento)**

| O que olhar | Sinal de problema | Correção |
|---|---|---|
| Tabela de skills do `/context` | Linhas com "< 20" tokens: skill sem descrição, não entra sozinha | Encurtar descrições (uso principal primeiro); `name-only` ou `off` nas raras; subir `skillListingBudgetFraction` só se nada disso bastar (doc, skills) |
| Descrição + `when_to_use` | Acima de 1.536 caracteres: o fim é cortado | Cortar; caso principal e gatilhos no começo |
| Descrições parecidas | Skill errada abre, ou nenhuma | Gatilhos distintos com as palavras dele; frase de fronteira com a vizinha; testar o gatilho em sessão limpa |
| Skill com efeito colateral (envia, apaga, publica) | Pode abrir sozinha | `disable-model-invocation: true`; em skill de plugin, conferir na versão se funciona (Waza) |
| Skills nunca usadas | `/skill-doctor` aponta | Desligar começando pelas mais caras |
| Mesmo nome em duas origens | Uma some ou a errada vence | Precedência: corporativa > pessoal > projeto; plugin convive como `plugin:nome` (doc, skills) |
| YAML do SKILL.md | Não parseia: skill sem gatilho em silêncio | `claude plugin validate <pasta>` (2.1.233+) ou `claude --debug` |
| Corpo de skill longo | Regra importante depois de 5.000 tokens | Subir o essencial para o topo |

**`AGENTS.md` carregado ou ignorado**

| O que olhar | Sinal de problema | Correção |
|---|---|---|
| `AGENTS.md` ao lado de `CLAUDE.md` | Não aparece nos arquivos de memória do `/context`: é ignorado | Se deve valer: `@AGENTS.md` no `CLAUDE.md` ou `claude-md-and-agents-md`; se não: dizer em uma linha que é de outra ferramenta |
| Os dois arquivos com texto parecido | Cópia paralela que divergiu: choque latente | Uma fonte: o `CLAUDE.md` importa o `AGENTS.md`, ou um deles sai. Link ou import exato conta como um só (Waza) |
| Hook `SessionStart` que imprime `AGENTS.md` ou `CLAUDE.md` | Conteúdo em dobro | Tirar o hook quando a leitura nativa funciona |

**Regras por caminho e `CLAUDE.md` de subpasta**

| O que olhar | Sinal de problema | Correção |
|---|---|---|
| Regra crítica com `paths:` | Some depois da compactação (perda, não choque) | Tirar o `paths:` ou subir para o `CLAUDE.md` da raiz |
| `paths:` que não casa com arquivo nenhum | Regra nunca entra | Corrigir o padrão ou apagar |
| Arquivo sob demanda acima do teto | O Claude recebe só o começo e um aviso | Dividir em regras menores |
| Regra condicional no `CLAUDE.md` da raiz | Peso em toda sessão para uso raro | Mover para regra com `paths:` ou skill |

**Imports `@`**

| O que olhar | Sinal de problema | Correção |
|---|---|---|
| `CLAUDE.md` dividido em imports para "economizar" | Imports entram junto, até 4 saltos; não reduzem custo | Só regra com `paths` ou skill economiza |
| Import para arquivo que não existe | Pista de instrução quebrada | Corrigir ou apagar a linha |

**Memória automática**

| O que olhar | Sinal de problema | Correção |
|---|---|---|
| `MEMORY.md` | Perto de 200 linhas ou 25 KB; erro de índice acima do limite | Uma linha por entrada; detalhe em arquivo de tópico; juntar ou apagar as velhas |
| Entrada que repete ou contradiz o `CLAUDE.md` | Duas fontes da mesma regra; uma vence às cegas | Deixar só no `CLAUDE.md`; apagar da memória por `/memory` |
| Campo `modified` antigo em fato que muda | Envenenamento por fato vencido | Conferir na fonte; editar ou apagar |
| Índice apontando para tópico que não existe | Pista | Consertar o ponteiro |

**Plugins e hooks**

| O que olhar | Sinal de problema | Correção |
|---|---|---|
| Plugins ativos | Instalado em vários escopos, ligado em algum dos três arquivos de configuração: o ativo é o cruzamento | Contar sem repetição; desligar o sem uso (`/plugin`); ligar ou desligar no meio da sessão invalida o cache |
| Hooks que devolvem texto | `SessionStart` ou `UserPromptSubmit` com saída longa; acima de 10.000 caracteres vira arquivo que o Claude não é mandado ler | Manter o essencial abaixo do teto |
| Regra que precisa valer sempre só em texto | O Claude "esquece" no meio | Hook `PreToolUse` ou `permissions.deny` (ele decide; muda configuração) |
| Prova de quais regras estavam carregadas | Suspeita de choque sem saber se o par entrou junto | Hook `InstructionsLoaded` gravando caminho e motivo num log local; muda configuração: só com o sim dele |

**MCP**

| O que olhar | Sinal de problema | Correção |
|---|---|---|
| Carga de início | `ENABLE_TOOL_SEARCH=false`; `alwaysLoad` em servidor grande | Deixar adiado; `alwaysLoad` só para poucas ferramentas usadas toda rodada |
| Estado dos servidores (`/mcp`) | "Falhou" é achado; ocioso só com prova de que não é usado | Consertar ou desconectar; servidor recém-instalado ou adiado não é desperdício por falta de chamada (Waza) |
| Servidor com CLI equivalente | Peso da listagem sem ganho | Preferir a CLI (doc, custos) |
| Instruções de servidor acima de 4.096 caracteres | Cortadas | Termos de busca no começo |
| Servidores de usuário e conectores | Não ficam em arquivo legível (`~/.claude.json` não se abre) | "Não medido; confira com `/mcp` ou `/context`" |

**Histórico, compactação e sessão sem interface**

| O que olhar | Sinal de problema | Correção |
|---|---|---|
| Categoria de mensagens no `/context` | Cresce rápido; pouco espaço livre | `/clear` entre tarefas; `/compact <foco>` em pausa natural; subagente para leitura pesada |
| Transcrições `.jsonl` (só nomes de campo e números) | Várias linhas `compact_boundary` por sessão, `preTokens` alto | Tarefas menores por sessão; plano em arquivo. Formato não documentado: trate campo ausente |
| Janela de compactação fixa | Valor diferente de `auto` sem motivo; variável sem sufixo lida como tokens | Conferir com `/autocompact` sem valor |
| Cache (`/usage`) | Criação de cache alta rodada após rodada | Fixar modelo e esforço no início; não ligar plugin ou MCP no meio |
| Rotina com `claude -p` | Carrega hooks e MCP do repositório; resultado muda por máquina | `--setting-sources`, `--strict-mcp-config`, `--no-session-persistence` |
| `CLAUDE.md` editado com sessão aberta | Sessão segue a versão antiga até `/clear`, `/compact` ou reinício (doc, cache) | Ao corrigir: "abra um chat novo" |

Diagnóstico oficial complementar: `/doctor prompt-audit [caminho]` (2.1.283+) aponta instruções velhas, contraditórias ou que citam arquivo inexistente e só propõe (doc, memória). Use como segunda opinião, não como prova: o achado continua precisando de `arquivo:linha`.

## 6. Sintoma → falha → onde olhar

| O agente fez | Falha provável | Onde olhar |
|---|---|---|
| Seguiu ora uma regra, ora a oposta | Choque: "se duas instruções se contradizem, o Claude pode escolher uma arbitrariamente" (doc, memória) | Arquivos de memória do `/context`; cruzar usuário x projeto x subpasta x regras x memória |
| Repetiu o erro depois de duas correções | Envenenamento pela conversa | `/clear` e pedido novo com o que se aprendeu (doc, boas práticas); se o erro está na memória, editar por `/memory` |
| Esqueceu regra depois do resumo automático | Perda, não choque | A regra estava só na conversa, em `paths:` ou em subpasta? Subir para o `CLAUDE.md` da raiz |
| Abriu a skill errada | Confusão | Campo `attributionSkill` na transcrição (só o nome); descrições sobrepostas |
| Ignora descrições de skills | Orçamento estourado | Linhas "< 20" no `/context` |
| Ficou lento e repetitivo em sessão longa | Distração ou degradação por tamanho | Categoria de mensagens; número de compactações |
| Subagente agiu sem uma regra crítica | Pedido de delegação sem a regra; ou `omitClaudeMd` | O pedido ao subagente é o único canal: incluir arquivos, decisões e regras críticas |

## 7. Onde as fontes discordam e o que a skill adota

- Tamanho do `CLAUDE.md`: a doc pede menos de 200 linhas; o Waza diz para não exigir teto. A skill trata tamanho como pista e só vira achado com consequência medida.
- Limite da descrição: a especificação de skills diz 1.024 caracteres; o Claude Code corta em 1.536. A skill usa 1.536 no Claude Code e 1.024 só para skill que vai também ao app ou à API.
- Memória automática: uma página da doc a põe no contexto do projeto, outra nas instruções fixas. A skill trata como sempre carregada, junto do `CLAUDE.md`; o rótulo não muda a checagem.
- Unidade do orçamento de 1%: a doc não diz. [Provável] tokens da janela (a linha de skills do `/context` fica perto de 1% da janela); a skill confere no `/context`, não calcula.
- Corte de arquivo sob demanda: o Waza fala em corte silencioso perto de 150.000 caracteres; a doc fala em corte com aviso, com teto por janela e modelo. Vale a doc.
- `disable-model-invocation` em skill de plugin: o Waza diz para não confiar; a doc não registra a falha. A skill recomenda e manda conferir no `/context` se a descrição sumiu.

## 8. Permissões e desfazer

O que o andaime do Claude Code trava e o que só parece travar. Desenho geral em `andaime.md`.

| O que olhar | Sinal de problema | Correção |
|---|---|---|
| Modo de permissão | Tratar o modo automático como trava: ele é o padrão nas sessões interativas (versões de 2026) e é um classificador, que deixou passar cerca de 17% das ações exageradas num teste real (Anthropic, modo automático) | Todo "nunca" vira regra de negação (`permissions.deny`), que vale em todos os modos, ou hook; todo "só com OK" vira `permissions.ask`, que pergunta até no modo sem confirmação e vence um `allow` de outro arquivo (§2) |
| Hook usado como trava | Falha aberto: saída diferente de 0 e 2, quebra ou estouro de tempo deixam a ação seguir; hook do tipo `prompt` ou `agent` usa modelo (Claude Code, hooks) | `"onFailure": "block"` no hook que trava (não vale para `Stop`); um caso de teste que viola a regra, rodado depois de cada atualização |
| Rotina com `claude -p` | Esperar que alguém aprove: sem interface, o que pediria aprovação é negado sem regra de permitir (versões recentes) e o modo automático encerra depois de bloqueios seguidos (Claude Code, modos de permissão) | Regras de permitir só para o que a rotina precisa; o resto falha fechado, de propósito |
| Ambiente isolado | Contar com negação de leitura para proteger arquivo: sem ambiente isolado (Windows nativo, por exemplo [Provável]), um script ou `curl` lê o que a regra nega | Segredo fora da pasta do projeto; isolamento onde a plataforma oferece |
| Desfazer | Confiar no `/rewind`: não desfaz o que foi feito por comando de terminal, edição de subagente em segundo plano nem nada fora da máquina (Claude Code, checkpoints) | Desfazer de verdade é git; o que sai da máquina passa por aprovação antes |
| Pedido de aprovação demais | A pessoa aprova quase tudo (93% a 97% medidos) e vira carimbo (Claude, modo automático padrão; Anthropic, modo automático) | Menos pedidos, mais regra fixa; pedir aprovação só no que não tem volta |
