#!/usr/bin/env python3
"""Guardião de contexto: hook do Claude Code, sem modelo, que avisa a própria sessão quando piora o que entra em
toda conversa. Instalado em ~/.claude/settings.json, vale para todo projeto da máquina, cada aviso na sessão do dono
do projeto.

  pos      PostToolUse de Edit/Write. Arquivo de contexto (CLAUDE.md, AGENTS.md, SOUL.md, SKILL.md, memória, settings,
           .mcp.json, .claude/rules|agents|commands, config.yaml de perfil do Hermes): mede com o inventario.py e avisa
           só se piorou. Avisa também quando nasce projeto, agente ou skill (Write que cria o arquivo).
  inicio   SessionStart (startup): mede o projeto e avisa só se piorou fora do Claude Code desde a última medição.
  --autoteste

Piorar = as regras de comparar (abaixo). A primeira medição só guarda a base, mas avisa uma vez se o
projeto já começa acima do alvo. O que é de ~/.claude tem base própria, para o mesmo aviso não se repetir em cada
projeto. Sessão sem ninguém olhando (claude -p, rotina) fica calada e não grava: o próximo início com gente pega.
Nunca trava a edição: falha sai 0 e vai para ~/.claude/state/guardiao-contexto-erros.json (um vigia periódico pode ler).
Estado em ~/.claude/state/guardiao-contexto.json. Só biblioteca padrão. resumir e comparar servem também a um vigia
periódico de fora, que mede com o inventario.py o que o hook não vê (o que o próprio agente grava).
"""
import json, os, sys  # o resto é importado só quando há o que medir: o caminho calado roda em todo Edit/Write
from pathlib import Path

AQUI = Path(__file__).resolve().parent
USUARIO = Path.home() / ".claude"
HERMES = (Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local") / "hermes" if sys.platform == "win32"
          else Path.home() / ".hermes") / "profiles"  # onde o Hermes põe a casa (hermes_constants.py)
ESTADO_DIR = Path(os.environ.get("GUARDIAO_ESTADO") or USUARIO / "state")  # a variável só serve ao autoteste
PRAZO = 8  # segundos de medição; o hook tem 15 no settings.json
TOTAL, ITEM, ITEM_MIN, MEMORIA = 0.10, 0.20, 200, 80
GRAVES = {"campo sem preencher", "caminho citado que não existe", "parágrafo repetido entre arquivos"}
NOMES = {"claude.md", "claude.local.md", "agents.md", "soul.md", "skill.md", "memory.md", ".hermes.md", "hermes.md",
         ".mcp.json"}
MAX_LINHAS = 6

# ---------------------------------------------------------------- comparação (serve também a um vigia periódico)

def resumir(d):
    """Só o que a comparação usa: tokens de cada peça sempre carregada, pistas graves, choques e memória."""
    itens = {t["item"]: t["tokens"][-1] for t in d["tabela"] if t.get("parte_do_sempre") is not None and t.get("tokens")}
    pistas = {f'{p["tipo"]}|{p["arquivo"]}|{p["texto"]}' for p in d["pistas"]
              if p.get("sempre_carregado") and p["tipo"] in GRAVES}
    choques = {f'{c["familia"]}|{e["manda"]["arquivo"]}|{e["proibe"]["arquivo"]}'
               for c in d["choques"] for e in c.get("entre_sempre_carregados") or []}
    import re
    memoria = {}
    for t in d["tabela"]:
        m = re.search(r"\((\d+)%\)", t.get("medida") or "")
        if m and t["item"].startswith("Memória"):
            memoria[t["item"]] = int(m.group(1))
    return {"itens": itens, "pistas": sorted(pistas), "choques": sorted(choques), "memoria": memoria}


def tok(n):
    return f"{n:,}".replace(",", ".")


def comparar(nome, atual, reg, hoje):
    """(linhas do aviso, registro novo). Crescimento contra a base (o menor valor visto desde o último aviso);
    o resto contra a rodada anterior, para não repetir o mesmo aviso."""
    if not reg:
        return [], {"base": atual["itens"], "base_em": hoje, "ultimo": atual}
    base, ult, linhas = reg["base"], reg["ultimo"], []
    soma_b, soma_a = sum(base.values()), sum(atual["itens"].values())
    for item, n in atual["itens"].items():
        b = base.get(item, 0)
        if n - b >= ITEM_MIN and (not b or (n - b) / b >= ITEM):
            quanto = f"entrou e carrega {tok(n)} tokens" if not b else f"cresceu {round(100 * (n - b) / b)}% (+{tok(n - b)} tokens)"
            linhas.append(f"{nome}: {item} {quanto} desde {reg['base_em']}.")
    if soma_b and (soma_a - soma_b) / soma_b >= TOTAL:
        linhas.append(f"{nome}: carrega {round(100 * (soma_a - soma_b) / soma_b)}% a mais em toda conversa desde {reg['base_em']}"
                      f" ({tok(soma_b)} → {tok(soma_a)} tokens).")
    for chave in sorted(set(atual["choques"]) - set(ult["choques"])):
        familia, a, b = chave.split("|")
        linhas.append(f"{nome}: regra nova que se contradiz entre {a} e {b} (assunto: {familia}).")
    novas = {}
    for chave in set(atual["pistas"]) - set(ult["pistas"]):
        tipo, arquivo, _ = chave.split("|", 2)
        novas[(tipo, arquivo)] = novas.get((tipo, arquivo), 0) + 1
    for (tipo, arquivo), n in sorted(novas.items()):
        linhas.append(f"{nome}: {tipo}, {n} {'novo' if n == 1 else 'novos'} em {arquivo} (lido em toda conversa).")
    for item, pct in sorted(atual["memoria"].items()):
        if pct >= MEMORIA > ult["memoria"].get(item, 0):
            linhas.append(f"{nome}: {item} em {pct}% do teto; no teto o agente para de gravar memória.")
    cresceu = any(" desde " in l for l in linhas)
    # valor menor (ou peça sumida) só baixa a base quando se repete em duas medições: uma leitura no meio de uma troca
    # de arquivos (sincronização das skills, outra sessão reescrevendo) não pode virar "cresceu" na medição seguinte
    conf = {k: max(atual["itens"].get(k, 0), ult["itens"].get(k, 0)) for k in set(atual["itens"]) | set(ult["itens"])}
    nova_base = atual["itens"] if cresceu else {k: min(v, base.get(k, v)) for k, v in conf.items()}
    return linhas, {"base": nova_base, "base_em": hoje if cresceu else reg["base_em"], "ultimo": atual}


def do_usuario(rotulo):
    """Rótulo do inventário que vem de ~/.claude (vale para todo projeto)."""
    return "~/.claude" in rotulo or "(usuário)" in rotulo or "(plugin " in rotulo


def separar(snap):
    """Claude Code: (parte de ~/.claude, parte do projeto). Choque só é do usuário se os dois lados forem."""
    u = {"itens": {}, "pistas": [], "choques": [], "memoria": {}}
    p = {"itens": {}, "pistas": [], "choques": [], "memoria": dict(snap["memoria"])}
    for k, v in snap["itens"].items():
        (u if do_usuario(k) else p)["itens"][k] = v
    for x in snap["pistas"]:
        (u if do_usuario(x.split("|")[1]) else p)["pistas"].append(x)
    for x in snap["choques"]:
        _f, a, b = x.split("|")
        (u if do_usuario(a) and do_usuario(b) else p)["choques"].append(x)
    return u, p

# ---------------------------------------------------------------- qual arquivo, qual alvo

def dentro(p, pasta):
    try:
        Path(p).resolve().relative_to(Path(pasta).resolve())
        return True
    except (ValueError, OSError):
        return False


def perfil_hermes(p):
    try:
        rel = Path(p).resolve().relative_to(HERMES.resolve())
    except (ValueError, OSError):
        return None
    return HERMES / rel.parts[0] if rel.parts else None


def eh_contexto(p):
    """Arquivo que entra (ou decide o que entra) em toda conversa de um agente."""
    p = Path(p)
    nome, partes = p.name.lower(), [x.lower() for x in p.parts[:-1]]
    if nome in NOMES:
        return True
    if nome == "user.md":
        return "memories" in partes
    if nome in ("settings.json", "settings.local.json"):
        return bool(partes) and partes[-1] == ".claude"
    if nome == "config.yaml":
        pf = perfil_hermes(p)
        return pf is not None and pf.resolve() == p.parent.resolve()
    if nome.endswith(".md") and ".claude" in partes:
        i = len(partes) - 1 - partes[::-1].index(".claude")
        return i + 1 < len(partes) and partes[i + 1] in ("rules", "agents", "commands")
    return False


def raiz(p):
    """Pasta do projeto: a do git; sem git, a mais próxima com CLAUDE.md, AGENTS.md ou .claude."""
    p = Path(p).resolve()
    cadeia = [p, *p.parents] if p.is_dir() else list(p.parents)
    for marcas in ((".git",), ("CLAUDE.md", "AGENTS.md", ".claude")):
        for d in cadeia:
            if any((d / n).exists() for n in marcas):
                return d
    return None


def valido(d):
    """Pasta que dá para medir: nem a casa do usuário, nem acima dela, nem dentro de ~/.claude."""
    if d is None or not Path(d).is_dir():
        return False
    d, casa = Path(d).resolve(), Path.home().resolve()
    return d != casa and d.parent != d and not dentro(d, USUARIO) and not dentro(casa, d)


def projeto_da_sessao(entrada):
    d = os.environ.get("CLAUDE_PROJECT_DIR") or entrada.get("cwd")
    return Path(d).resolve() if d and valido(raiz(d)) else None


def alvo_de(arquivo, projeto):
    """(plataforma, pasta) a medir depois de editar arquivo; None se não há o que medir."""
    pf = perfil_hermes(arquivo)
    if pf:
        return "hermes", pf
    a = Path(arquivo).resolve()
    if dentro(a, USUARIO) or (projeto and dentro(a, projeto)):
        return ("claude", projeto) if projeto else None
    r = raiz(a)
    return ("claude", r) if valido(r) else None


def nascendo(entrada, arquivo):
    """Rótulo do que nasce quando o Write cria um arquivo de contexto; '' se não nasce nada."""
    if entrada.get("tool_name") != "Write" or (entrada.get("tool_response") or {}).get("type") != "create":
        return ""
    p = Path(arquivo)
    nome, partes = p.name.lower(), [x.lower() for x in p.parts[:-1]]
    if nome == "skill.md":  # só onde a descrição carrega: skills de ~/.claude, de projeto ou de perfil do Hermes
        return f"skill nova ({p.parent.name})" if "skills" in partes and (".claude" in partes or perfil_hermes(p)) else ""
    if nome == "soul.md":
        return f"agente novo do Hermes ({p.parent.name})"
    if nome in ("claude.md", "agents.md", ".hermes.md", "hermes.md"):
        return f"instruções novas de projeto ({p.parent.name}/{p.name})"
    if nome.endswith(".md") and ".claude" in partes and "agents" in partes:
        return f"subagente novo ({p.stem})"
    return ""

# ---------------------------------------------------------------- medir, comparar, avisar

def medir(plataforma, pasta):
    import contextlib, io
    sys.dont_write_bytecode = True  # não deixa __pycache__ dentro da skill
    if str(AQUI) not in sys.path:
        sys.path.insert(0, str(AQUI))
    import inventario
    with contextlib.redirect_stdout(io.StringIO()):  # imprimir marca parte_do_sempre, como no JSON da linha de comando
        R = inventario.medir_hermes(Path(pasta)) if plataforma == "hermes" else inventario.medir_claude(Path(pasta), USUARIO)
        inventario.imprimir(R)
    return R


def medir_no_prazo(plataforma, pasta, prazo=PRAZO):
    import threading
    caixa = {}

    def corre():
        try:
            caixa["d"] = medir(plataforma, pasta)
        except BaseException as e:  # noqa: BLE001 — vai para o registro de erros
            caixa["e"] = e
    t = threading.Thread(target=corre, daemon=True)
    t.start()
    t.join(prazo)
    if t.is_alive():
        raise TimeoutError(f"medição passou de {prazo} s")
    if "e" in caixa:
        raise caixa["e"]
    return caixa["d"]


def ja_acima(d, atual, parte):
    """Na primeira medição: o que já passa do alvo (arquivo de regras grande, pista grave, memória perto do teto)."""
    grandes = [f'{p["arquivo"]} {p["texto"].split(",")[0]}' for p in d["pistas"]
               if p["tipo"] == "arquivo grande" and p.get("sempre_carregado") and parte(p["arquivo"])]
    graves = {}
    for x in atual["pistas"]:
        tipo, arquivo, _ = x.split("|", 2)
        graves[(tipo, arquivo)] = graves.get((tipo, arquivo), 0) + 1
    return (grandes + [f"{arquivo}: {n} × {tipo}" for (tipo, arquivo), n in sorted(graves.items())]
            + [f"{item} em {pct}% do teto" for item, pct in sorted(atual["memoria"].items()) if pct >= MEMORIA])


def chave(pasta):
    return os.path.normcase(str(Path(pasta).resolve()))


def chave_usuario(d):
    """A parte de ~/.claude muda com o projeto (plugins ligados nele, skills escondidas, orçamento da lista): projetos
    com a mesma configuração dividem a base, e o mesmo aviso não se repete em cada um."""
    import hashlib
    det = d.get("detalhe") or {}
    marca = json.dumps([det.get("configuracao"), (det.get("plugins") or {}).get("ativos")], sort_keys=True, default=str)
    return "~/.claude|" + hashlib.sha1(marca.encode()).hexdigest()[:8]


def avaliar(plataforma, pasta, d, estado, hoje):
    """(linhas de piora, linhas de primeira medição, estado novo das partes medidas)."""
    snap = resumir(d)
    if plataforma == "hermes":
        partes = [(f"hermes|{chave(pasta)}", f"agente {Path(pasta).name} do Hermes", snap, lambda r: True)]
    else:
        u, p = separar(snap)
        partes = [(chave_usuario(d), "~/.claude (vale para todo projeto)", u, do_usuario),
                  (f"claude|{chave(pasta)}", f"projeto {Path(pasta).name}", p, lambda r: not do_usuario(r))]
    piora, primeira, novo = [], [], {}
    for k, nome, atual, parte in partes:
        linhas, novo[k] = comparar(nome, atual, estado.get(k), hoje)
        piora += linhas
        if k not in estado:
            primeira += [f"{nome}: {x}" for x in ja_acima(d, atual, parte)]
    return piora, primeira, novo


def lista(linhas):
    extra = [f"e mais {len(linhas) - MAX_LINHAS} no mesmo sentido."] if len(linhas) > MAX_LINHAS else []
    return "\n".join(f"- {l}" for l in linhas[:MAX_LINHAS] + extra)


def mensagem(evento, piora, primeira, nasce):
    blocos = []
    if nasce:
        blocos.append(f"Guardião de contexto: nasce {nasce}. O que entra em toda conversa segue a skill "
                      "engenharia-de-contexto: use-a agora, se ainda não está nela (agente ou projeto novo: ramo agente "
                      "novo; skill: descrição curta que não repete outra).")
    if piora and evento == "pos":
        blocos.append("Guardião de contexto: esta edição piorou o que entra em toda conversa.\n" + lista(piora)
                      + "\nSe foi pedido do usuário, diga isso a ele em uma linha e siga; se não, corrija agora pela "
                      "skill engenharia-de-contexto.")
    elif piora:
        blocos.append("Guardião de contexto: desde a última medição, piorou fora do Claude Code (à mão, Codex, Hermes "
                      "ou git) o que entra em toda conversa aqui.\n" + lista(piora)
                      + "\nOfereça ao usuário, em uma linha, revisar pela skill engenharia-de-contexto; não corrija sem o OK dele.")
    if primeira:
        blocos.append("Guardião de contexto, primeira medição: já começa acima do alvo.\n" + lista(primeira)
                      + "\nOfereça ao usuário, em uma linha, revisar pela skill engenharia-de-contexto; daqui em diante "
                      "o guardião só avisa quando piorar.")
    return "\n\n".join(blocos)

# ---------------------------------------------------------------- estado

def ler(arq):
    """JSON do estado; {} se não existe ou corrompeu. PermissionError sobe: outro processo está trocando o arquivo."""
    try:
        return json.loads(Path(arq).read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}
    except ValueError:
        return {}


def gravar(arq, chaves):
    """Junta as chaves no arquivo, relendo antes: várias sessões gravam no mesmo estado."""
    import time
    arq = Path(arq)
    arq.parent.mkdir(parents=True, exist_ok=True)
    tmp = arq.with_name(f"{arq.name}.{os.getpid()}.tmp")
    for _ in range(10):
        try:
            estado = ler(arq)
            estado.update(chaves)
            tmp.write_text(json.dumps(estado, ensure_ascii=False, indent=1), encoding="utf-8")
            os.replace(tmp, arq)
            return
        except PermissionError:  # Windows: outra sessão gravando agora
            time.sleep(0.05)
    tmp.unlink(missing_ok=True)
    raise PermissionError("estado ocupado por outra sessão")


def anotar_erro(e, evento, pasta=None):
    """Sem caminho nem texto do erro: só tipo e linha (o estado pode ser lido por outro programa)."""
    try:
        import datetime as dt, traceback
        arq = Path(pasta or ESTADO_DIR) / "guardiao-contexto-erros.json"
        tb = traceback.extract_tb(e.__traceback__)
        onde = f"{Path(tb[-1].filename).name}:{tb[-1].lineno}" if tb else "?"
        erros = ler(arq).get("erros", [])[-19:]
        erros.append({"quando": dt.datetime.now().isoformat(timespec="seconds"), "evento": evento,
                      "erro": f"{type(e).__name__} em {onde}"})
        gravar(arq, {"erros": erros})
    except Exception:  # noqa: BLE001 — o hook nunca pode falhar alto
        pass


def tratar(evento, entrada, pasta_estado=None, hoje=None):
    """Mensagem para a sessão ('' = calado). Grava o estado das partes medidas."""
    arquivo = (entrada.get("tool_input") or {}).get("file_path")
    if evento == "pos" and not (arquivo and eh_contexto(arquivo)):
        return ""
    import datetime as dt
    pasta_estado, projeto, nasce = Path(pasta_estado or ESTADO_DIR), projeto_da_sessao(entrada), ""
    if evento == "pos":
        alvo, nasce = alvo_de(arquivo, projeto), nascendo(entrada, arquivo)
    else:
        alvo = ("claude", projeto) if projeto else None
    if not alvo:
        return mensagem(evento, [], [], nasce)
    d = medir_no_prazo(*alvo)
    arq = pasta_estado / "guardiao-contexto.json"
    piora, primeira, novo = avaliar(*alvo, d, ler(arq), hoje or dt.date.today().isoformat())
    gravar(arq, novo)
    return mensagem(evento, piora, primeira, nasce)


def main():
    evento = sys.argv[1] if len(sys.argv) > 1 else ""
    if evento == "--autoteste":
        return autoteste()
    try:
        bruto = sys.stdin.buffer.read()
        if evento not in ("pos", "inicio") or os.environ.get("CLAUDE_CODE_SESSION_ATTENDED") == "0":
            return 0
        entrada = json.loads(bruto.decode("utf-8") or "{}")
        msg = tratar(evento, entrada)
        if msg:
            nome = entrada.get("hook_event_name") or ("PostToolUse" if evento == "pos" else "SessionStart")
            sys.stdout.write(json.dumps({"hookSpecificOutput": {"hookEventName": nome, "additionalContext": msg}}))
            sys.stdout.flush()
    except Exception as e:  # noqa: BLE001 — falha não trava a sessão
        anotar_erro(e, evento)
    return 0

# ---------------------------------------------------------------- autoteste

def autoteste():
    global USUARIO, HERMES
    import subprocess, tempfile, time

    def snap(itens, pistas=(), choques=(), memoria=None):
        return {"itens": dict(itens), "pistas": sorted(pistas), "choques": sorted(choques), "memoria": memoria or {}}
    # 1. comparar
    a = snap({"Instruções fixas: CLAUDE.md": 3000, "Skills (usuário)": 10000}, ["campo sem preencher|AGENTS.md|{X}"],
             ["gravar|CLAUDE.md|~/.claude/CLAUDE.md"], {"Memória: MEMORY.md": 59})
    linhas, reg = comparar("A", a, None, "2026-12-14")
    assert not linhas and reg["base_em"] == "2026-12-14", "primeira rodada só guarda a base"
    linhas, reg = comparar("A", a, reg, "2026-12-21")
    assert not linhas, "nada mudou: calado"
    b = snap({"Instruções fixas: CLAUDE.md": 3700, "Skills (usuário)": 10000}, a["pistas"], a["choques"], a["memoria"])
    linhas, reg2 = comparar("A", b, reg, "2026-12-21")
    assert len(linhas) == 1 and "CLAUDE.md cresceu 23%" in linhas[0] and reg2["base_em"] == "2026-12-21", linhas
    c = snap({"Instruções fixas: CLAUDE.md": 3150, "Skills (usuário)": 10000}, a["pistas"], a["choques"], a["memoria"])
    assert not comparar("A", c, reg, "2026-12-21")[0], "5% e 150 tokens: abaixo dos dois limites"
    d = snap({**a["itens"], "Skills (plugin novo)": 2500}, a["pistas"], a["choques"], a["memoria"])
    linhas, _ = comparar("A", d, reg, "2026-12-21")
    assert any("entrou e carrega 2.500" in l for l in linhas) and any("19% a mais" in l for l in linhas), linhas
    e = snap(a["itens"], a["pistas"] + ["campo sem preencher|AGENTS.md|{Y}", "campo sem preencher|AGENTS.md|{Z}"],
             a["choques"] + ["commit e push|SOUL.md|AGENTS.md"], {"Memória: MEMORY.md": 82})
    linhas, reg3 = comparar("A", e, reg, "2026-12-21")
    assert len(linhas) == 3 and "entre SOUL.md e AGENTS.md" in linhas[0] and "2 novos em AGENTS.md" in linhas[1]
    assert "82% do teto" in linhas[2], linhas
    assert not comparar("A", snap(e["itens"], e["pistas"], e["choques"], {"Memória: MEMORY.md": 85}), reg3, "x")[0], \
        "memória que já tinha passado do teto não avisa de novo"
    menor = snap({"Instruções fixas: CLAUDE.md": 2500, "Skills (usuário)": 10000}, a["pistas"], a["choques"], a["memoria"])
    _, reg4 = comparar("A", menor, reg, "2026-12-21")
    assert not comparar("A", a, reg4, "2026-12-21")[0], "leitura baixa isolada (troca de arquivos no meio) não baixa a base"
    _, reg5 = comparar("A", menor, reg4, "2026-12-21")
    linhas, _ = comparar("A", a, reg5, "2026-12-28")
    assert len(linhas) == 1 and "cresceu 20% (+500" in linhas[0], "enxugou e se manteve: a base desce e voltar a crescer avisa"
    sumiu = snap({"Instruções fixas: CLAUDE.md": 3000}, a["pistas"], a["choques"], a["memoria"])
    _, reg6 = comparar("A", sumiu, reg, "2026-12-21")
    assert not comparar("A", a, reg6, "2026-12-21")[0], "peça que some numa leitura só e volta não vira 'entrou'"
    # 2. separar: ~/.claude de um lado, projeto do outro; choque misto fica com o projeto
    u, p = separar(snap({"Instruções fixas: ~/.claude/CLAUDE.md": 900, "Skills (usuário)": 1, "Skills (plugin x)": 2,
                         "Instruções fixas: CLAUDE.md": 3, "Skills (projeto)": 4},
                        ["campo sem preencher|~/.claude/CLAUDE.md|{A}", "campo sem preencher|CLAUDE.md|{B}"],
                        ["gravar|~/.claude/CLAUDE.md|CLAUDE.md", "apagar|~/.claude/CLAUDE.md|~/.claude/rules/x.md"]))
    assert set(u["itens"]) == {"Instruções fixas: ~/.claude/CLAUDE.md", "Skills (usuário)", "Skills (plugin x)"}
    assert set(p["itens"]) == {"Instruções fixas: CLAUDE.md", "Skills (projeto)"}
    assert u["choques"] == ["apagar|~/.claude/CLAUDE.md|~/.claude/rules/x.md"] and p["choques"] == ["gravar|~/.claude/CLAUDE.md|CLAUDE.md"]
    assert len(u["pistas"]) == 1 and len(p["pistas"]) == 1
    cfg = lambda *ativos: {"detalhe": {"configuracao": {"autoCompactWindow": 1}, "plugins": {"instalados": 9, "ativos": list(ativos)}}}
    assert chave_usuario(cfg("a")) == chave_usuario(cfg("a")) != chave_usuario(cfg("a", "b")), \
        "projeto que liga outro plugin tem base própria de ~/.claude; o resto divide uma só"
    # 3. o que é arquivo de contexto
    sim = ["x/CLAUDE.md", "x/AGENTS.md", "x/.claude/rules/a/b.md", "x/.claude/agents/revisor.md", "x/.claude/settings.json",
           "h/memories/USER.md", "x/.claude/skills/s/SKILL.md", "x/.mcp.json", "x/memory/MEMORY.md"]
    nao = ["x/notas.txt", "x/docs/rules/a.md", "x/docs/USER.md", "x/package/settings.json", "x/config.yaml", "x/README.md"]
    assert all(eh_contexto(x) for x in sim), [x for x in sim if not eh_contexto(x)]
    assert not any(eh_contexto(x) for x in nao), [x for x in nao if eh_contexto(x)]
    # 4. ponta a ponta em pastas de mentira (USUARIO e HERMES trocados; o inventário não sobe acima da pasta temporária)
    guarda_u, guarda_h, guarda_pd = USUARIO, HERMES, os.environ.get("CLAUDE_PROJECT_DIR")
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(AQUI))
    import inventario
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp).resolve()
        inventario._LIMITE = t
        USUARIO, HERMES = t / "casa" / ".claude", t / "hermes" / "profiles"
        est = t / "estado"
        try:
            USUARIO.mkdir(parents=True)
            (USUARIO / "CLAUDE.md").write_text("Regra do usuário.\n", encoding="utf-8")
            proj, proj2 = t / "proj", t / "proj2"
            for x in (proj, proj2):
                (x / ".git").mkdir(parents=True)
            (proj / "CLAUDE.md").write_text("# Projeto\n" + "Regra curta.\n" * 5, encoding="utf-8")

            def roda(evento, cwd, **extra):
                os.environ["CLAUDE_PROJECT_DIR"] = str(cwd)
                return tratar(evento, {"cwd": str(cwd), **extra}, est, "2026-12-14")

            def edicao(arq, ferramenta="Edit", tipo=None):
                return {"tool_name": ferramenta, "tool_input": {"file_path": str(arq)},
                        "tool_response": {"type": tipo} if tipo else {}}
            assert roda("inicio", proj) == "", "primeira medição de projeto enxuto: calado"
            ks = set(ler(est / "guardiao-contexto.json"))
            assert f"claude|{chave(proj)}" in ks and any(k.startswith("~/.claude|") for k in ks), ks
            antes = (est / "guardiao-contexto.json").read_text(encoding="utf-8")
            assert roda("pos", proj, **edicao(proj / "notas.txt")) == "", "arquivo comum: calado"
            assert (est / "guardiao-contexto.json").read_text(encoding="utf-8") == antes, "arquivo comum não mexe no estado"
            (proj / "CLAUDE.md").write_text("# Projeto\n" + "Regra curta.\n" * 5 + "Regra nova e comprida. " * 80, encoding="utf-8")
            m = roda("pos", proj, **edicao(proj / "CLAUDE.md"))
            assert "esta edição piorou" in m and "Instruções fixas: CLAUDE.md cresceu" in m, m
            assert roda("pos", proj, **edicao(proj / "CLAUDE.md")) == "", "mesma medida: não repete"
            with open(proj / "CLAUDE.md", "a", encoding="utf-8") as f:
                f.write("\nO nome do cliente é {NOME_CLIENTE}.\n")
            m = roda("inicio", proj)
            assert "fora do Claude Code" in m and "campo sem preencher, 1 novo em CLAUDE.md" in m, m
            (proj2 / "CLAUDE.md").write_text("Projeto dois.\n", encoding="utf-8")
            m = roda("pos", proj, **edicao(proj2 / "CLAUDE.md", "Write", "create"))
            assert "nasce instruções novas de projeto (proj2/CLAUDE.md)" in m and "piorou" not in m, m
            assert f"claude|{chave(proj2)}" in ler(est / "guardiao-contexto.json"), "arquivo de outro projeto mede o projeto dele"
            (USUARIO / "CLAUDE.md").write_text("Regra do usuário longa. " * 120, encoding="utf-8")
            m = roda("pos", proj, **edicao(USUARIO / "CLAUDE.md"))
            assert "~/.claude (vale para todo projeto): Instruções fixas: ~/.claude/CLAUDE.md cresceu" in m, m
            assert roda("inicio", proj2) == "", "o que é de ~/.claude avisa uma vez, não em cada projeto"
            proj3 = t / "proj3"
            (proj3 / ".git").mkdir(parents=True)
            (proj3 / "CLAUDE.md").write_text("\n".join(f"Regra {i}." for i in range(250)), encoding="utf-8")
            m = roda("inicio", proj3)
            assert "primeira medição" in m and "200 linhas" in m and "projeto proj3" in m, m
            perfil = HERMES / "teste"
            (perfil / "memories").mkdir(parents=True)
            (perfil / "config.yaml").write_text("model: x\n", encoding="utf-8")
            (perfil / "SOUL.md").write_text("Você é o agente de teste.\n", encoding="utf-8")
            assert roda("pos", proj, **edicao(perfil / "SOUL.md")) == "", "perfil do Hermes: primeira medição calada"
            (perfil / "SOUL.md").write_text("Você é o agente de teste. " * 200, encoding="utf-8")
            m = roda("pos", proj, **edicao(perfil / "SOUL.md"))
            assert "agente teste do Hermes: Instruções fixas: SOUL.md cresceu" in m, m
            assert eh_contexto(perfil / "config.yaml") and not eh_contexto(perfil / "sub" / "config.yaml")
            m = roda("pos", proj, **edicao(perfil / "skills" / "nova" / "SKILL.md", "Write", "create"))
            assert "nasce skill nova (nova)" in m, m
            os.environ.pop("CLAUDE_PROJECT_DIR")
            assert projeto_da_sessao({"cwd": str(t)}) is None, "pasta sem marca de projeto não é medida"
            assert projeto_da_sessao({"cwd": str(Path.home())}) is None, "a casa do usuário não é medida"
            # 5. o hook de verdade, como o Claude Code chama: calado, rápido, nunca falha alto
            amb = {**os.environ, "GUARDIAO_ESTADO": str(est / "sub"), "CLAUDE_PROJECT_DIR": str(proj)}

            def hook(evento, entrada, **env):
                ini = time.perf_counter()
                r = subprocess.run([sys.executable, "-I", str(Path(__file__).resolve()), evento], capture_output=True,
                                   input=entrada if isinstance(entrada, bytes) else json.dumps(entrada).encode(),
                                   env={**amb, **env}, timeout=60)
                return r, time.perf_counter() - ini
            r, s_comum = hook("pos", {"cwd": str(proj), **edicao(proj / "app.py")})
            assert r.returncode == 0 and not r.stdout and s_comum < 2, (r, s_comum)
            r, _ = hook("pos", b"{isto nao e json")
            assert r.returncode == 0 and not r.stdout, "entrada quebrada: sai 0, calado"
            assert ler(est / "sub" / "guardiao-contexto-erros.json")["erros"][-1]["erro"].startswith("JSONDecodeError")
            r, _ = hook("pos", {"cwd": str(proj), **edicao(proj / "CLAUDE.md")}, CLAUDE_CODE_SESSION_ATTENDED="0")
            assert r.returncode == 0 and not r.stdout and not (est / "sub" / "guardiao-contexto.json").exists(), \
                "sem ninguém olhando: calado e sem gravar"
            r, s_ctx = hook("pos", {"cwd": str(proj), "hook_event_name": "PostToolUse",
                                    **edicao(proj / "CLAUDE.md", "Write", "create")})
            saida = json.loads(r.stdout)["hookSpecificOutput"]
            assert r.returncode == 0 and saida["hookEventName"] == "PostToolUse" and "nasce" in saida["additionalContext"], r
        finally:
            USUARIO, HERMES, inventario._LIMITE = guarda_u, guarda_h, None
            if guarda_pd is None:
                os.environ.pop("CLAUDE_PROJECT_DIR", None)
            else:
                os.environ["CLAUDE_PROJECT_DIR"] = guarda_pd
    print(f"autoteste ok; hook calado em arquivo comum {s_comum:.2f} s, em arquivo de contexto {s_ctx:.2f} s")
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
