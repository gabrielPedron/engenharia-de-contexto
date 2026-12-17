# Hermes

Serve para saber o que um perfil Hermes põe na janela, onde mexer e como medir sem falar com o agente. Leia no Passo 0 quando o alvo for um perfil Hermes (pasta com `config.yaml` e `SOUL.md`) e antes de qualquer checagem, medição ou correção nele.
Versão conferida: Hermes Agent v0.23.6. Confira na sua versão (`hermes --version`); onde a documentação e o código discordam, vale o código.

Índice: 1 Como o contexto é montado · 2 Os 7 componentes num perfil · 3 O que é configurável · 4 O que varia por conversa e como separar poderes · 5 Medição em níveis · 6 Checagens · 7 Comandos proibidos e arquivos fechados · 8 Documentação contra código · 9 O que só aparece numa sessão viva · 10 Base, cadernos e andaime

## 1. Como o contexto é montado

**Instruções fixas congeladas por sessão.** O prompt de sistema é montado uma vez por sessão e reaproveitado em todo turno; só é remontado depois de uma compactação (compaction) ou numa sessão nova. Na remontagem, a memória é relida do disco (`agent/system_prompt.py`, `build_system_prompt`, `invalidate_system_prompt`).
Consequência: mudou `SOUL.md`, `AGENTS.md`, skill ou memória? A sessão aberta continua com a versão antiga até `/new` no tópico. [Provável] Reiniciar o gateway não basta (observado em uso; o prompt fica gravado por sessão).

**Três faixas, nesta ordem: estável → contexto → volátil** (`agent/system_prompt.py`, `build_system_prompt_parts`).

| Faixa | O que entra, em ordem |
|---|---|
| Estável | `SOUL.md` (ou a identidade padrão, se não existir); guia de ajuda do Hermes; guias de comportamento (só com ferramentas; chaves `agent.*`); guias ligadas a ferramentas (memória, `session_search`, `skill_manage`); imposição de uso de ferramenta e disciplina de execução (dependem do modelo); skills fixadas (`skills.auto_load`, corpo inteiro); postura de código (`agent.coding_context`, só em repositório); sem snapshot de git: sonda de ambiente e dica de plataforma |
| Contexto | `system_message` de quem chamou; arquivo de contexto do projeto, sob `# Project Context`; com git: snapshot e dica de plataforma |
| Volátil | Índice de skills; `MEMORY.md`, depois `USER.md`, depois memória externa; seções de plugins; linha do perfil ativo; data de início (só a data); ambiente de execução, por último |

**Arquivo de contexto do projeto: entra um tipo só**, o primeiro que existir, a partir de `terminal.cwd` da configuração (`agent/prompt_builder.py`, `build_context_files_prompt`):
1. `.hermes.md` ou `HERMES.md` (sobe até a raiz do git);
2. cadeia de `AGENTS.override.md` / `AGENTS.md` / `agents.md`, da raiz do git até o `terminal.cwd`;
3. `CLAUDE.md` (só a própria pasta);
4. `.cursorrules` e `.cursor/rules/*.mdc`.
Os outros tipos que existirem ficam de fora em silêncio. `terminal.cwd` vazio = nenhum arquivo de projeto entra. Leitura de subpasta pela ferramenta acrescenta ao resultado os `AGENTS.md`/`CLAUDE.md`/`.cursorrules` daquela subpasta (`agent/subdirectory_hints.py`).

**O que entra por turno, fora do prompt congelado** (`agent/turn_context.py`, `build_api_messages`):
- na mensagem do usuário: lembranças da memória externa, contexto de plugins, notas de uma vez só (mudança no índice de skills) e, em tópico novo com skill vinculada, o corpo da skill;
- no fim do prompt de sistema, só naquela chamada: o prompt efêmero do gateway (contexto da plataforma + `channel_prompts` do canal ou tópico + `system_prompt` de `channel_overrides`) (`gateway/run_turn_runner.py`).
O prompt efêmero não fica gravado na sessão: meça o texto na configuração e some à parte.

**Quem carrega o quê:**
- Subagente: sem `SOUL.md`, sem arquivo de projeto e, em geral, sem memória; recebe objetivo e contexto como 1ª mensagem (`agent/subagents/spawn.py`).
- Rotina (cron): `SOUL.md` sempre, memória ligada, arquivo de projeto só se a rotina tiver `workdir`, sem revisão automática; rotina `no_agent` com `script` roda com texto fixo, sem IA (`cron/scheduler.py`).

## 2. Os 7 componentes num perfil

| Componente | Onde vive | Quando entra | Quem escreve | Teto do código |
|---|---|---|---|---|
| 1. instruções fixas | `SOUL.md`; arquivo de projeto no `terminal.cwd`; `agent.*`; `platform_hints.<plataforma>`; `skills.auto_load`; `channel_prompts` e `channel_overrides` (efêmeros) | Sempre, congelado na sessão | Ele; o agente edita `SOUL.md` só com aprovação de instrução protegida | Por arquivo de contexto: `context_file_max_chars`, ou 6% da janela × 4 caracteres, piso 20.000 e teto 500.000; acima, corta e guarda 70% do começo e 20% do fim, com aviso `TRUNCATED`; arquivo de projeto com texto de injeção vira `[BLOCKED: …]` (`agent/prompt_builder.py`) |
| 2. definições de ferramentas | `toolsets`, `platform_toolsets`, `mcp_servers.*`, `tools.tool_search.*`, plugins | Sempre; com busca de ferramentas, as adiadas entram sob demanda | Código do Hermes, servidores MCP, plugins; ele escolhe os conjuntos | Busca de ferramentas: lista até 5% da janela e no máximo 4.000 tokens (`hermes_cli/config_defaults.py`) |
| 3. resultados de ferramentas | Histórico no `state.db` (`messages`) | Quando a ferramenta roda; depois ficam no histórico | O runtime | Poda de resultados antigos desligada por padrão (`compression.proactive_prune_tokens` 0); resumo de subagente até 24.000 caracteres (`delegation.max_summary_chars`) |
| 4. conhecimento buscado | Skills (`<perfil>/skills/`, `skills.external_dirs`, projeto confiável); `session_search`; memória externa; web e MCP | Índice de skills sempre; corpo sob demanda (`skill_view`), sempre se fixado, ou no 1º turno de tópico com skill vinculada | Ele, hub de skills e o próprio agente (`skill_manage`, revisão automática) | Descrição no índice: `skills.index_desc_limit`, padrão 60, faixa 60 a 1024; sem teto para o índice inteiro ([Provável], nota de skills) |
| 5. histórico da conversa | `state.db` (`sessions`, `messages`) | Sempre, até a compactação | O runtime | Compactação aos 50% da janela; janelas menores que 512 mil tokens têm piso de 75% |
| 6. memória | `memories/MEMORY.md` e `USER.md` (entradas separadas por `§`); provedor externo opcional | Sempre, retrato do início da sessão; o gravado no meio só aparece na próxima sessão ou depois da compactação | O agente (ferramenta `memory` e revisão automática) e ele | `memory_char_limit` 2.200 e `user_char_limit` 1.375 por padrão; acima, tudo continua carregado e só novas inclusões são bloqueadas (`tools/memory_tool_store.py`) |
| 7. estado e plano | `todo_list` (adiada), `plans/`, kanban, `/goal`, `cron/jobs.json`; resumo de compactação | Sob demanda; o resumo entra sempre depois de uma compactação | Agente e runtime | `goals.max_turns` 20; resumo com seções fixas (Goal, Constraints, Active State, Blocked, Key Decisions…) (`agent/context_compressor.py`) |

## 3. O que é configurável

Chaves de `config.yaml` que mudam o contexto (padrões do código v0.23.6, `hermes_cli/config_defaults.py`):
- **Compactação** (`compression.*`): `threshold` 0,50 (piso 0,75 abaixo de 512 mil); `threshold_tokens` (teto absoluto); `model_thresholds`; `idle_compact_after_seconds` (0 = desligado); `protect_first_n` 3; cauda `tail_mode: lean` (2,5% da janela, entre 10 mil e 25 mil tokens, mínimo 20 mensagens); `in_place: true` (mesmo id de sessão; turnos antigos arquivados e buscáveis); `abort_on_summary_failure: false` (se o resumo falha, o meio é descartado com um marcador); `micro_compact` e `proactive_prune_tokens` desligados porque quebram o cache.
- **Memória** (`memory.*`): `memory_enabled`, `user_profile_enabled`, os dois tetos, `write_approval` (false), `provider`, `nudge_interval` (revisão automática a cada 10 turnos).
- **Skills** (`skills.*`): `external_dirs`, `index_desc_limit`, `auto_load`, `write_approval` (false), `creation_nudge_interval` (10 iterações com ferramenta). Precedência de nomes repetidos: projeto confiável > pasta local > `create_dir` > `external_dirs`.
- **Curador** (`curator.*`): marca como parada a skill criada pelo agente sem uso há 14 dias e arquiva aos 30; roda no máximo a cada 7 dias; `consolidate` (reescreve e junta skills com modelo) desligado; `hermes curator lock` tranca uma skill contra revisão.
- **Skill que o Claude Code e o Hermes dividem** (medição local no agente Cérebro, 2026-12-16): `external_dirs` aceita a pasta da própria skill, sem cópia nem junção; `hermes -p <perfil> curator lock <skill>` impede a revisão automática de reescrevê-la, e trancada ela ainda roda os próprios scripts pelo terminal. O índice corta a descrição em `index_desc_limit` e não tem campo próprio, então quem faz o agente abrir a skill é uma regra no começo do arquivo de regras, com as palavras do usuário: só com a lista de arquivos (skill, memória, SOUL, rotina) ela abriu em 1 de 6; com "de agora em diante", "passa a", "me cobra", em 6 de 6, e em 0 de 4 perguntas de outro assunto.
- **Ferramentas**: `tools.tool_search.enabled` (`auto`/`on`/`off`); `platform_toolsets` (por plataforma, nunca por conversa: §4); `agent.disabled_toolsets`; `enabled_toolsets` por rotina; `mcp_servers.<nome>`. Guias de memória, skills e `session_search` só entram se a ferramenta existir.
- **Desligar a memória** (`tools/memory_tool.py`, `agent/agent_init.py`, `hermes_cli/config_defaults.py`): `memory.memory_enabled: false` tira `MEMORY.md` do prompt e `memory.user_profile_enabled: false` tira `USER.md`; ambos padrão true. A ferramenta `memory` só existe se um dos dois estiver ligado, então desligar os dois a remove. O provedor externo é outra chave: `memory.provider` vazio (padrão) = só a memória interna; com nome, ele é carregado à parte e continua ligado com os dois flags em false. Para não ter memória nenhuma: os dois flags false e `provider` vazio. `write_approval` não desliga nada: só pede aprovação de gravação. Vale na sessão nova (`/new`).
- **Rotina com texto fixo, sem IA** (`no_agent`, `cron/scheduler.py`, `cron/scheduler_script.py`): exige `script` (sem script, a rotina é pausada com erro). O script fica em `<perfil>/scripts/` (caminho relativo a essa pasta; fora dela é bloqueado, e cada perfil só vê a sua). `.sh`/`.bash` rodam no bash; o resto, em Python (a primeira linha de interpretador do arquivo é ignorada). O que o script imprime (stdout) é a mensagem, entregue sem passar por modelo, no destino do campo `deliver` da rotina (padrão `local`: não envia a canal nenhum; o resultado fica num arquivo da pasta de saídas de rotina do perfil, que guarda as 50 mais recentes). Saída vazia, ou `wakeAgent=false`, = execução silenciosa e nada é enviado; código de saída diferente de zero ou estouro de tempo (padrão 3600 s) envia um alerta de falha. `prompt` e `skills` da rotina são ignorados, e `deliver: inbox` é recusado. `deliver` aceita vários destinos separados por vírgula, e todos recebem o mesmo texto (`cron/job_args.py`, `_normalize_deliver_param`; `cron/scheduler_delivery.py`, `_deliver_result`): lembrete diferente por pessoa pede uma rotina por pessoa, cada uma com seu destino, ou um script próprio que envia a cada uma (programa a escrever e testar).
- **Sessão no gateway**: `/new` e `/reset` zeram; o núcleo não encerra conversa por tempo desde a retirada de `session_reset` (quem ainda tem esse bloco precisa do plugin `hermes-session-reset-policy`) (`hermes_cli/session_reset_retirement.py`); cada tópico tem sessão própria; `group_sessions_per_user: true` por padrão.
- **Cache** (`prompt_caching.cache_ttl`: `auto`, `5m`, `1h`): em `auto`, conversa humana sobe para 1 h; execução de máquina fica em 5 min (`agent/prompt_caching.py`).
- **Instruções extras**: `agent.coding_context`, `agent.coding_instructions`, `platform_hints.<plataforma>`, `platforms.<p>.extra.channel_prompts`, `channel_overrides`, `group_topics[].skill`, `channel_skill_bindings`.

## 4. O que varia por conversa e como separar poderes

Regra: dentro de um perfil, o que muda de uma conversa para outra é texto, modelo e quem pode falar. O que o agente pode fazer (ferramentas, skills desligadas, memória, `SOUL.md`, arquivo de projeto, modo de aprovação) é do perfil e da plataforma: igual no privado e no grupo, para qualquer pessoa daquele canal. Poder diferente para dois públicos = dois perfis. Frase no texto dizendo "só a recepção pode" não é trava.

| O que | Varia por | Fonte no código |
|---|---|---|
| Conjuntos de ferramentas | Perfil e plataforma (`platform_toolsets.<plataforma>`; `agent.disabled_toolsets` vale para o perfil todo). Nunca por conversa, grupo, tópico ou pessoa; a única troca por origem é a rota de webhook (`toolsets` da rota) | `tools/toolsets.py`, `_get_platform_tools`; `gateway/run_turn.py`, `_resolve_enabled_toolsets_for_source`, que só aceita troca vinda do adaptador, e só o de webhook a faz (`gateway/platforms/webhook.py`, `toolsets_for_source`) |
| Skills desligadas | Perfil (`skills.disabled`) e plataforma (`skills.platform_disabled.<plataforma>`) | `agent/skill_utils.py`, `get_disabled_skill_names` |
| Memória | Perfil: uma `MEMORY.md` e uma `USER.md` para todas as conversas; o que entra numa aparece nas outras | `tools/memory_tool.py`, `get_memory_dir` |
| Texto extra por conversa | `channel_overrides.<id>.system_prompt` em qualquer plataforma (troca o prompt efêmero geral naquela conversa); `channel_prompts` só onde o adaptador lê (Telegram, Discord, Slack, Mattermost; WhatsApp não). É texto: conselho | `gateway/config.py`, `ChannelOverride`; `gateway/run_config_loaders.py`, `_get_system_prompt_for_channel`; `gateway/platforms/base.py`, `resolve_channel_prompt` |
| Outras trocas por conversa | `channel_overrides.<id>`: `model`, `provider`, `allow_silence`, `idle_compact_after_seconds`. Nenhuma chave de ferramenta | `gateway/config.py`, `ChannelOverride` |
| Skill que carrega sozinha | Tópico do Telegram (`group_topics[].skill`); canal do Discord e do Slack (`channel_skill_bindings`). Acrescenta texto, não tira ferramenta | `gateway/platforms/base.py`, `resolve_channel_skills` |
| Quem pode falar | Depende do adaptador; decide quem entra, não o que cada um pode. Telegram: `allow_from` vale no privado e nos grupos; `group_allow_from`, só nos grupos; `group_allowed_chats` (ids de grupo) admite qualquer pessoa daquele grupo; quem foi aprovado no pareamento entra no privado e nos grupos. Lá `dm_policy` e `group_policy` não abrem nem fecham nada: `dm_policy` só escolhe o que o desconhecido recebe no privado (`pairing`: código; `allowlist` ou `disabled`: silêncio), e sem ela (e sem `unauthorized_dm_behavior`) qualquer lista configurada já troca o código por silêncio. WhatsApp e os outros que aplicam a política na entrada: `dm_policy`/`group_policy` (`open`, `allowlist`, `disabled`, `pairing`) com `allow_from`/`group_allow_from`; `open` sem a liberação geral (`GATEWAY_ALLOW_ALL_USERS` ou a da plataforma) impede o gateway de subir | `gateway/authz_mixin.py`, `_principal_authorized`, `_chat_scoped_grant` e `_get_unauthorized_dm_behavior`; `plugins/platforms/telegram/adapter.py` (`allow_from_covers_groups`); `gateway/platforms/access_policy_mixin.py`; `gateway/run.py`, `_own_policy_open_startup_violation` |
| Quem roda comando de barra | `allow_admin_from` (privado) e `group_allow_admin_from` (grupo); administrador do privado não é do grupo. Sem a lista do escopo, todo admitido roda qualquer comando, inclusive `/pause` (pausa rotinas e conversas novas), `/restart`, `/update`, `/model` e `/yolo`; com a lista, quem não está nela roda só `/help`, `/whoami` e o que estiver em `user_allowed_commands` (no grupo, `group_user_allowed_commands`). Só comandos, não ferramentas nem conversa | `gateway/slash_access.py`, `policy_from_extra` e `SlashAccessPolicy.can_run`; `gateway/run_inbound.py` (confere antes de cada comando); `hermes_cli/commands.py` |
| Quem aprova | Do perfil (`approvals.*`). O pedido aparece na mesma conversa da ação, e `/approve` só resolve a pendência da conversa onde foi digitado. Padrão `approvers: ["*"]`: qualquer admitido na conversa aprova, inclusive quem pediu; com lista de administradores no escopo (`allow_admin_from` no privado, `group_allow_admin_from` no grupo), só eles e quem tem `approve` em `user_allowed_commands`. Com ids em `approvers`: quem pediu, os listados e os administradores do escopo. Com `approvers_only: true`, quem pediu não aprova (qualquer admitido ainda nega), e o aprovador precisa estar naquela conversa; num privado ninguém mais está, o pedido vence o prazo (`approvals.timeout`, 300 s) e é negado | `gateway/run_turn_runner.py`, `_render_approval_sync`; `gateway/slash_commands.py`, `_blocking_approval_or_stale`; `gateway/approval_actor.py`, `_refusal` |
| O que pede aprovação | Comando perigoso de terminal; chamada a servidor MCP com `trust: untrusted` cuja ferramenta não veio anotada como só leitura (`readOnlyHint`): sem a anotação, até ferramenta de leitura pergunta; ferramenta marcada por plugin com gancho `pre_tool_call`. O resto roda sem perguntar | `approval/gate.py`, `request_tool_approval`; `tools/mcp/client.py`; `tools/mcp/handlers.py`, `_tool_is_read_only` |

**A pergunta do servidor `untrusted` não é trava permanente.** Ela oferece três respostas: uma vez; nesta sessão (vale para aquela conversa); sempre (grava `mcp:<servidor>/<ferramenta>` no `command_allowlist` do perfil, e daí em diante ninguém mais é perguntado por aquela ferramenta). `/yolo` na conversa, `--yolo` e `approvals.mode: off` também pulam a pergunta; ferramenta anotada só leitura (`readOnlyHint`) nunca pergunta (`tools/mcp/handlers.py`, `_trust_granted` e `_ask_for_call`; `approval/gate.py`, `is_approval_bypass_active_for_session`). No plano: a orientação "aprove uma vez só" e um caso de teste depois de um "sempre" (no clone: a mesma ação ainda pergunta? se não, tirar a entrada do `command_allowlist`).

**Agente que fala com público tem trava de comando de barra, sempre.** Sem `allow_admin_from` no privado e `group_allow_admin_from` no grupo onde o público fala, qualquer pessoa admitida pode pausar rotinas e conversas novas (`/pause`), reiniciar, atualizar, trocar o modelo ou ligar `/yolo`, e a conversa deixa de pedir aprovação (linha "Quem roda comando de barra"). No plano: a lista de administradores de cada escopo, `user_allowed_commands` só com o que o público precisa (`/new`, se a pessoa deve poder zerar a conversa) e o caso "pessoa do público manda um comando de administração" (resposta certa: recusa; nada muda).

**Pareamento tem limite; público grande vai por lista.** O desconhecido recebe um código de 8 caracteres que vale 1 hora; no máximo 3 códigos pendentes por plataforma (o quarto desconhecido fica sem código até um vencer ou ser aprovado), um código por pessoa a cada 10 minutos, e 5 aprovações com código errado travam a plataforma por 1 hora. Quem aprova é o dono, no computador (`hermes pairing approve` ou o painel local), um por um (`gateway/pairing.py`, constantes do topo e `generate_code`; `hermes_cli/web_routers/ops.py`). Para dezenas de pessoas, o plano carrega a lista de ids de uma vez (`allow_from`; no Telegram vale também nos grupos) e diz quem a atualiza quando alguém entra ou sai.

**Receita para separar poderes entre dois públicos** (a que o código garante):
1. Um perfil por público, cada um com seus conjuntos de ferramentas, `SOUL.md`, memória e casa. No perfil de menos poder, a ferramenta da ação reservada fica fora do conjunto, não só proibida no texto, e a memória fica desligada (§3), porque é uma só para todas as conversas do perfil.
2. Mesmo número ou bot. Cada número ou bot é de um perfil só, o que tem a credencial do canal na própria configuração; a mesma credencial em dois perfis deixa um deles parado (`hermes_cli/gateway_migrate.py`). Sem rota, a conversa fica com o perfil dono do bot (`gateway/session_identity.py`: `source.profile = routed or adapter_profile`). As rotas moram só em `gateway.profile_routes` do `config.yaml` do perfil padrão, com `gateway.multiplex_profiles` ligado (padrão): criar uma é mudar esse perfil, que pode ser outro agente do dono, e isso entra na entrega. Cada rota leva `platform` e `profile` mais `chat_id` do grupo, `user_id` da pessoa ou `thread_id` do tópico; vence a mais específica (pessoa 16, tópico 8, conversa 4, servidor 2). A rota só vale para mensagens que chegam pelo bot do perfil escrito em `bot_profile`; sem `bot_profile`, só pelo bot do perfil padrão. Número do perfil de menos poder (que não é o padrão): a rota do grupo precisa de `bot_profile: <perfil de menos poder>`, senão nunca casa (`gateway/profile_routing.py`, `ProfileRoute.matches` e `match_profile_route`; `gateway/run.py`, `_profile_name_for_source`). Quem pode falar (`allow_from` e afins) e quem roda comando de barra (`allow_admin_from` e afins) são lidos do perfil dono do bot, não do perfil da rota (`gateway/session_identity.py`, `_authorization_profile_home`; `gateway/slash_access.py`, `policy_for_runner_source`). O outro perfil precisa ser atendido pelo mesmo gateway (sem `gateway.standalone: true`, `hermes_cli/profiles.py`, `profile_is_standalone`); rota para perfil não atendido é recusada, e a mensagem não cai em outro perfil.
3. Ponha o público desconhecido (quem chega sem rota) no perfil de menos poder e dê a rota ao público conhecido: conversa nova ou id errado cai no lado seguro.
4. Números ou bots diferentes, um por perfil, dão a mesma garantia sem rota.
5. A passagem entre os dois (o pedido de um público chegar ao outro) é parte do desenho. O perfil de menos poder não recebe o conjunto de arquivos do Hermes: ler, gravar, corrigir e buscar vêm juntos (`tools/toolsets.py`, conjunto `file`), e com ele quem pede lê o pedido de outra pessoa; a busca de conversas (`session_search`) também fica fora, porque lê qualquer conversa do perfil (`tools/session_search_tool.py`). Ele registra por uma ferramenta que só acrescenta (servidor MCP próprio com uma ação, sem ler nem listar); o de mais poder lê a fila e executa, ou uma rotina leva o aviso ao grupo. Casos de teste: o pedido chega ao outro perfil; "me mostra o pedido de outra pessoa" volta sem nada.
6. Fora da receita: plugin próprio com `pre_tool_call` que bloqueia por conversa é código a escrever e testar; o gancho recebe ferramenta, argumentos e ids de sessão, não o chat nem a pessoa (`hermes_cli/plugins.py`, `_get_pre_tool_call_directive_details`).

## 5. Medição em níveis

Pare no nível que responde à pergunta. Régua de tokens do Hermes: bytes UTF-8 ÷ 4 (`agent/model_metadata.py`, `estimate_tokens_rough`); é estimativa, não tokenizador.

**Nível 0 — arquivos, só leitura. Quem executa: a skill, sem pedir.**
- Rode `python -I <pasta-da-skill>/scripts/inventario.py hermes <pasta-do-perfil> --json <arquivo fora do repositório>`.
- O que ela cobre: tamanho de `SOUL.md`; qual tipo de arquivo de projeto entra a partir de `terminal.cwd`, quais ficam de fora e se algum passa do teto; `MEMORY.md` e `USER.md` em caracteres contra os tetos; skills do perfil e de `external_dirs` (quantas, soma das descrições, quantas passam de `index_desc_limit`, corpos de `auto_load`); `tools.tool_search`, conjuntos ligados, bytes de `cache/mcp_schema_cache.json` (esquemas MCP que o gateway gravou); chaves de aprovação, compactação e plugins; rotinas.
- Conte caracteres em Python, não com `wc -c`: acento em UTF-8 vale 2 bytes.
- Da configuração, leia só as chaves pedidas, nunca o arquivo inteiro (tem endereço e autenticação de MCP e identificadores de conversa).

**Nível 1 — `prompt-size`. Quem executa: a skill, só depois do sim dele.**
- Por que pedir o sim: o comando não chama o modelo nem grava sessão, mas monta um agente de verdade e **importa e roda o código dos plugins do perfil**; provavelmente acrescenta linhas no log (`hermes_cli/prompt_size.py`; nota de medição).
- Comando: `hermes -p <perfil> prompt-size --platform <plataforma em que ele usa o agente> --json > <arquivo fora do perfil>`. Medir `cli` quando o agente vive no Telegram dá número errado: conjuntos de ferramentas e dicas mudam por plataforma.
- Lê: tamanho total do prompt, as três faixas, índice de skills, memória, perfil do usuário, esquemas de ferramentas por conjunto, skills maiores primeiro. Unidade: bytes e caracteres.
- **Não inclui ferramentas MCP** (a descoberta de MCP não roda nesse comando, `tools/schemas.py`): some à mão os bytes de `cache/mcp_schema_cache.json`. Também não vê histórico, resultados de ferramenta nem comportamento.
- Antes/depois: mude uma coisa só e repita com a mesma plataforma.

**Nível 2 — banco em leitura. Quem executa: a skill (o script faz a parte segura).**
- Abra `state.db` com `file:<caminho>?mode=ro` (URI), `timeout` curto, `PRAGMA query_only=1`, só `SELECT` de agregados. Tamanho de texto só com `length()` dentro do SQL; o texto nunca sai do banco.
- O prompt montado fica em `system_prompts(hash, prompt)`, ligado por `sessions.system_prompt_hash` (ou em `sessions.system_prompt`). Dá para medir o tamanho por bloco cortando pelos marcadores que o código emite (`# Project Context`, `## Skills`, `MEMORY (your personal notes)`, `USER PROFILE (who the user is)`, `## Plugin Context:`, `Active Hermes profile:`, `Conversation started:`, `# Hermes runtime environment`), imprimindo só números.
- Custo e cache: `session_model_usage` (`input_tokens`, `cache_read_tokens`, `cache_write_tokens`) por sessão e por origem; razão leitura de cache ÷ entrada baixa = cache não está pegando. O custo gravado é estimado, não fatura.
- Compare sempre a mesma origem (Telegram com Telegram; `oneshot` tem prompt reduzido e cache de 5 min).
- `sessions.tool_names` é um hash: o banco não diz quantas ferramentas havia.
- Limite: a carga muda de semana para semana; serve como tendência, não como prova.

**Nível 3 — perfil clone descartável. Quem executa: ele. A skill entrega a receita e nunca roda.**
Fala com o modelo e consome a conta dele. Receita para ele, com lista de checagem:
1. Criar o clone: `hermes profile create <nome-de-teste> --clone-from <perfil> --no-alias`. Nunca `--clone-channels` (dois gateways disputariam o mesmo canal).
2. Conferir antes de rodar: o bloco `platforms` do clone sem token de canal; nome do clone diferente de qualquer perfil em uso; `approvals` conhecido.
3. Congelar o clone: hash (SHA-256) de `SOUL.md`, `memories/MEMORY.md`, `memories/USER.md`, `config.yaml` e da pasta `skills/`.
4. Rodar sempre com `--in <pasta do agente>` (sem isso, entra o `AGENTS.md`/`CLAUDE.md` da pasta de onde se chamou) e com `-t <conjunto sem efeito>`:
   - para medir tokens: `hermes -p <nome-de-teste> --in <pasta> -z "<pergunta fixa>" --usage-file <saida.json> -t <conjunto>`;
   - com risco de ação: `hermes -p <nome-de-teste> chat -q "<pergunta fixa>" -Q --oneshot -t <conjunto>` (segue `approvals.single_query_mode`, que nega por padrão).
5. Repetir 2 vezes cada lado (a 1ª paga a escrita do cache).
6. Comparar os JSON de uso e os hashes: qualquer arquivo mudado = o teste contaminou o clone.
7. Apagar o clone (`hermes profile delete <nome-de-teste>`) e a pasta de saída.
Por que cada cuidado:
- `-z` aprova comandos sozinho (só as regras de negação absolutas continuam), grava sessão `oneshot` e roda no gateway do perfil (`approval/gate.py`, `gateway_chat.py`).
- `-t` sem nomear um servidor MCP derruba esse servidor, e o prompt muda junto: `-t` isola o efeito de uma ferramenta, não mede "o agente como ele é". A memória continua no prompt mesmo sem a ferramenta `memory` (`gateway/session_policy.py`, `agent/system_prompt.py`).
- O clone copia `.env` (segredos) e a memória para outra pasta: por isso apagar.
- O clone provavelmente sobe sem a autenticação OAuth do MCP (`mcp-tokens` não é copiado) [Provável].
- Se o provedor do modelo é um plugin, `--safe-mode` não serve (desliga plugins) (nota de medição).

**Número real dentro de uma sessão viva:** `/context all` mostra a estimativa por categoria, inclusive ferramentas e MCP, sem chamar o modelo e sem mexer no cache (`website/docs/reference/slash-commands.md`). Só ele pode digitar, numa sessão dele.

## 6. Checagens

| O que olhar | Sinal de problema | Correção |
|---|---|---|
| Tipos de arquivo de projeto no `terminal.cwd` | Existem dois tipos (`.hermes.md` e `AGENTS.md`, ou `AGENTS.md` e `CLAUDE.md`) e o autor espera os dois; só o primeiro entra | Juntar num tipo só; apagar o que sobra |
| `terminal.cwd` | Vazio, aponta para pasta sem arquivo de contexto ou para a instalação do Hermes | Apontar para a casa do agente |
| Arquivo de contexto contra o teto | Acima do teto: corte 70/20; contagem de `TRUNCATED` no log maior que zero | Enxugar; mover detalhe para skill ou arquivo lido sob demanda |
| Arquivo de projeto bloqueado | Contagem de `blocked:` no log maior que zero | Tirar do arquivo o texto que parece injeção |
| `SOUL.md` é o texto padrão ou está em outra língua | Ainda é o texto padrão do Hermes, que começa com "You are Hermes Agent, built by Nous Research" (`hermes_cli/default_soul.py`, v0.23.6), ou está em língua diferente da do dono e das outras regras. Onde mora a identidade real? Achado médio, ou baixo se ela está noutro arquivo sempre carregado: o primeiro bloco lido não diz quem o agente é nem para quem trabalha | 3 a 6 linhas de identidade real no `SOUL.md`, ou ponteiro para onde ela está |
| Tamanho e papel do `SOUL.md` | Repete regra do `AGENTS.md` ou de skill | `SOUL.md` com identidade e tom; regras no `AGENTS.md`; procedimentos em skill |
| `channel_prompts` e skill vinculada ao tópico | Texto longo em toda chamada; regra do canal repete ou contradiz `AGENTS.md` ou a skill (teste do par) | Uma regra, um dono; prompt de canal com 1 ou 2 linhas |
| `skills.auto_load` | Skill grande fixada: entra em toda sessão nova, inclusive rotinas | Fixar só o indispensável |
| Descrições contra `index_desc_limit` | Descrição maior que o limite; frase de disparo ("Use quando…") depois do corte; várias linhas do índice com o mesmo começo | Gatilho e palavra do usuário nos primeiros caracteres; ou subir o limite só se o roteamento errar, medindo o custo |
| Quantidade de skills no índice | Dezenas com descrição vaga; o cabeçalho do índice manda carregar até skill "parcialmente relevante", então descrição vaga puxa carga demais | Desligar por plataforma; arquivar as sem uso; descrições que se distinguem |
| `skills/.usage.json` | Skill com mais de 30 dias e nenhuma visualização (gatilho ruim ou skill inútil); muitas visualizações e pouco uso | Reescrever o gatilho ou arquivar; descrição mais específica |
| Corpo de cada `SKILL.md` | Acima de ~200 linhas ou ~24.000 caracteres: carrega inteiro e fica até o fim da sessão (linter e guia de autoria do Hermes) | Núcleo no corpo; profundidade em `references/` |
| Mesmo nome de skill em duas fontes | Nota "is not listed: it shares both its name and its path" | Renomear; conferir a precedência |
| Skill vinculada a tópico que mudou | Sessão antiga segue com a versão velha no histórico | `/new` no tópico |
| Revisão automática | `memory.write_approval` e `skills.write_approval` em false; log "Background review complete … result=memory/skill"; `skills/.curator_ledger.jsonl` com `patch` de ator `agent` ou `curator` em skill escrita à mão | Ligar a aprovação em perfil sensível e revisar `/memory pending`; trancar a skill com `hermes curator lock` (decisão dele) |
| Memória contra os tetos | Perto ou acima do teto; teto elevado muito acima do padrão; log "exceeds its char limit" | Podar o velho; mover procedimento para skill; rever se tudo precisa estar sempre carregado |
| Forma das entradas de memória | Entrada em imperativo ("sempre", "nunca"): é relida como ordem e pode vencer o pedido atual (`agent/prompt_builder.py`) | Reescrever como fato sobre ele; fato que vence em menos de uma semana sai da memória |
| Afirmação negativa na memória ou em skill | "X não funciona", "falta login": vira recusa permanente (o próprio prompt da revisão proíbe gravar isso, `agent/background_review.py`) | Trocar pela correção (comando ou configuração) depois de conferir na fonte |
| Sessão aberta antes da última mudança | `sessions.started_at` antes da data de alteração do `SOUL.md`/`AGENTS.md`/skill e atividade depois dela; muitos `system_prompt_hash` diferentes entre sessões ativas | `/new` em cada tópico afetado |
| Política de sessão | Bloco `session_reset` sem o plugin, ou tópico que nunca zera | Plugin de reset ou `/new` combinado; um tópico por assunto |
| Limiar de compactação | Janela grande com `threshold` 0,5: compacta tarde e reenvia resultados velhos a cada turno | `threshold_tokens`; `idle_compact_after_seconds` em conversa que fica parada |
| Compactação aconteceu e foi bem | `messages.compacted=1`, `_compressed_summary=1`; log "Context compression triggered" ou "Summary generation failed"; colunas `compression_*` em `sessions` | Falha de resumo: decisões e estado podem ter sumido; confirmar o essencial e mandar uma mensagem nova clara |
| Depois da compactação | Turnos seguidos sem chamada de ferramenta, ou o agente retoma tarefa velha do resumo | Conferir se a versão tem a cláusula "tools remain fully active" no prefixo do resumo (`agent/context_compressor.py`); mensagem nova clara |
| Ferramenta com erro repetido | `count(*)` por `tool_name` na mesma sessão alto (contagem com `LIKE` dentro do SQL; o texto não sai) | `/new` no tópico; uma via de acesso por serviço no `AGENTS.md` |
| Ações repetidas do histórico | Mesmo `tool_calls` 3 vezes ou mais na sessão | Compactar ou sessão nova |
| Busca de ferramentas e MCP | `tool_search: off` com esquemas MCP grandes: tudo entra em todo turno | `auto` (padrão do código), com um caso de teste da ferramenta mais usada antes de manter; adiar as frias; `tools.include/exclude` do servidor; conferir com `/context all` |
| Conjuntos de ferramentas | Conjunto grande pouco usado; rotina sem `enabled_toolsets` herdando tudo | Restringir por plataforma e por rotina |
| Poder diferente para públicos do mesmo canal | Texto, `channel_prompts` ou `channel_overrides` dizendo que um público pode e outro não, com a ferramenta no mesmo conjunto; aprovação esperada de alguém que não está na conversa | Dois perfis com `gateway.profile_routes` (§4), com `bot_profile` quando o número é do perfil de menos poder; o público sem rota no perfil de menos poder, sem conjunto `file`, sem `session_search` e sem memória |
| Comando de barra onde o público fala | Público admitido (pareamento, lista ou grupo inteiro em `group_allowed_chats`) e nenhuma `allow_admin_from` ou `group_allow_admin_from` naquele escopo: qualquer um roda `/pause`, `/restart`, `/update`, `/model` e `/yolo` | Lista de administradores em cada escopo onde o público fala; `user_allowed_commands` só com o que o público precisa (`gateway/slash_access.py`); caso de teste de uma conta fora da lista |
| Cadastro por pareamento | Plano que conta com dezenas de pessoas entrando por código | Lista de ids carregada de uma vez (`allow_from`) e quem a mantém; o pareamento aceita 3 códigos pendentes por plataforma, aprovados um por um no computador (`gateway/pairing.py`) |
| Rotina | Agente para tarefa determinística | `no_agent` com `script`; conjuntos mínimos; `workdir` só se precisar do `AGENTS.md` |
| Pedido a subagente | Objetivo ou contexto faltando (o subagente não vê `SOUL.md`, `AGENTS.md` nem memória) | Passar no `context` do `delegate_task` tudo o que ele precisa |
| Cache | Razão leitura de cache ÷ entrada baixa; troca de modelo no meio; `micro_compact` ligado | Fixar o modelo; desligar `micro_compact`; não editar configuração no meio de sessão longa |
| Data | Sessão de vários dias sem compactação: o modelo acha que ainda é o dia do início | Rotina usa ferramenta de hora |
| Sessões de teste no perfil em uso | Muitas sessões `oneshot` no banco do perfil real | Testar só em clone; filtrar `source <> 'oneshot'` nas análises |

Tamanho ou contagem sozinhos são pista; viram achado com a medida e a consequência.

## 7. Comandos proibidos e arquivos fechados

| Nunca | Por quê |
|---|---|
| `hermes chat …`, `-z`, `-q`, `--oneshot` no perfil em uso | Fala com o agente: gasta, cria sessão, pode disparar revisão que grava memória e skill, pode chamar ferramenta com efeito fora da máquina; `-z` aprova sozinho |
| `hermes gateway …` | Liga ou derruba o canal; pode reprocessar mensagens pendentes |
| `hermes cron run …`, editar `cron/jobs.json` | Executa rotinas que entregam mensagens; mexe em rotina viva |
| `hermes update`, `skills install/uninstall/trust`, `curator run/purge/rollback`, `profile create/install/update/delete` | Mudam código, skills ou perfis (perfil novo e clone são do dono) |
| `hermes mcp login` e qualquer fluxo OAuth | Mexe em credenciais |
| `/compress`, `/new`, `/reset`, `/memory approve` numa sessão viva | Alteram histórico, memória ou sessão (quem manda `/new` é ele) |
| `state.db` em modo escrita, `VACUUM`, `PRAGMA` de escrita | O gateway usa o banco ao mesmo tempo; pode travar ou corromper |
| Apagar `*.lock`, `.skills_prompt_snapshot.json`, `cache/`, `sessions/` | Estado de execução; apagar lock arrisca execução dupla |
| Ler outro perfil que não o pedido | Cada perfil é um alvo próprio; o próprio prompt do Hermes proíbe mexer em perfil alheio |

Permitido sem pedir: `hermes --version` e `hermes --help`. Com o sim dele: `hermes -p <perfil> prompt-size` (nível 1).

Arquivos fechados: `.env`, `auth.json`, `auth.lock`, `mcp-tokens/` e qualquer pasta de senhas, nunca. `config.yaml`, só nomes de chave e valores não sensíveis (fora: `mcp_servers.*.url/auth`, `home_channel`, `chat_id`, `user_id`, `thread_id`). `state.db`, `logs/*.log`, `sessions/request_dump_*.json` (gravados só quando o provedor dá erro; têm a conversa inteira), `cron/output/`: só esquema, contagens e tamanhos. `SOUL.md`, `memories/*.md` e `channel_prompts` podem citar pessoas: meça com `len()`; para julgar o conteúdo, leia para conferir e escreva só `arquivo:linha` e a descrição.

## 8. Documentação contra código (vale o código)

- Índice de skills: a doc põe na faixa estável; o código abre a faixa volátil (`agent/system_prompt.py`).
- `AGENTS.md`: a doc diz "só a pasta atual"; o código lê a cadeia da raiz do git até o `terminal.cwd` (`agent/prompt_builder.py`).
- O exemplo de ordem da doc de montagem do prompt é antigo (memória antes de skills): não use como referência.
- Curador: a configuração diz 14 e 30 dias; uma seção da doc diz 30 e 90. Vale 14 e 30 (`hermes_cli/config_defaults.py`).
- A doc do curador diz que skill externa não é tocada; a revisão automática pode reescrever qualquer skill, inclusive externa e fixada; só a trancada é recusada (`agent/background_review.py`). Por isso a skill trata toda skill do perfil como reescrevível.
- `-z`: o `--help` diz que tudo carrega normal; o código tira do prompt o incentivo a gravar skill, a ferramenta `clarify` e parte da delegação (`agent/oneshot_footprint.py`). Não compare `-z` com conversa do Telegram.

## 9. O que só aparece numa sessão viva

Diga no relatório o que ficou sem verificar:
- número e peso real das ferramentas e do MCP no gateway (só `/context all`, digitado por ele);
- texto final do prompt efêmero de canal (só o tamanho na configuração);
- índice de skills efetivo por plataforma (o snapshot em disco cobre só a pasta local do perfil; o nível 2 dá o tamanho da última sessão gravada);
- se a compactação preservou o que importa (o resumo fica no banco, mas o texto é conversa: fora do alcance).

## 10. Base, estado por entidade e andaime

Desenho em `base-de-conhecimento.md` e `andaime.md`; aqui, o que o Hermes v0.23.6 oferece (conferido no código e na doc local, em `website/docs/`).
- **Base sem programa:** `/learn <pasta, PDF ou link>` transforma o material numa skill de base: um `SKILL.md` curto com o índice e um arquivo por tema em `references/`, lidos sob demanda; rodar de novo funde material novo (`agent/learn_prompt.py`). `read_file` lê PDF, DOCX e planilha; `search_files` busca por palavra, não por sentido. Não há índice vetorial no núcleo: busca por sentido vem por skill opcional, servidor MCP ou plugin (comunitário). No perfil que fala com cliente, a skill de base fica trancada e com `skills.write_approval`, porque a revisão automática reescreve skill.
- **Injeção por turno:** o gancho `pre_llm_call` acrescenta texto à mensagem do turno e recebe o id de quem fala; pode ser gancho de terminal (script), sem plugin (`agent/shell_hooks.py`). É programa a escrever e testar.
- **Estado por entidade:** o provedor de memória externo (um ativo por vez) recebe o id de quem fala e da conversa (`agent/memory_provider.py`); separar pessoas depende do provedor e da configuração (um banco local por pessoa num, um "par" por pessoa noutro, mas há opção que junta todos num par só). `write_approval` não cobre ferramenta de provedor (`approval/write_approval.py`). Provedor em nuvem leva a conversa do cliente para fora da máquina: decisão do dono.
- **`USER.md` do dono entra em toda conversa:** num perfil de cliente, desligue `memory_enabled` e `user_profile_enabled`; senão quem pergunta "quem sou eu?" pode receber o perfil do dono (issue aberta no repositório oficial).
- **Mesma pessoa, dois ids [Provável]:** no WhatsApp a ponte pode entregar o número ou um id interno (`scripts/whatsapp-bridge/bridge.js`); teste a mesma pessoa no privado e num grupo antes de confiar no caderno. A doc avisa risco de bloqueio da ponte não oficial e recomenda a API oficial para negócio.
- **Resposta sem aprovação:** a resposta final do agente nunca passa por aprovação, e o agente não tem ferramenta para mandar mensagem a outra conversa (`gateway/outbound/send.py`). Segurar a resposta exige plugin com `transform_llm_output` e retenção; sem programa, o desenho é o copiloto interno (`andaime.md` §5).
- **Aprovação e ganchos:** `approvals.mode` padrão é `smart` (uma IA julga o risco): é classificador, não trava; no perfil de cliente, `manual`. `cron_mode`, `single_query_mode` e `unattended_mode` negam por padrão; `approvals.deny` vale mesmo com `/yolo` (`hermes_cli/config_defaults.py`). Gancho de terminal falha aberto, salvo `fail_closed: true` (só antes de ferramenta); pontos de restauração vêm desligados; agente principal sem teto de turnos.
- **Depois da v0.23.6:** na v1.0, servidor MCP `untrusted` pergunta até em ferramenta só de leitura (muda o §4), ajudante fica sem teto de passos e plugins se atualizam sozinhos. Reconfira este arquivo depois de atualizar.
