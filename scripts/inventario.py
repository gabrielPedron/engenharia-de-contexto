#!/usr/bin/env python3
"""Medição do que um agente carrega em cada conversa (Hermes ou Claude Code). Só leitura.

  python -I inventario.py hermes <pasta-do-perfil> [--json saida.json]
  python -I inventario.py claude <pasta-do-projeto> [--usuario <pasta ~/.claude>] [--json saida.json]
  python -I inventario.py comparar antes.json depois.json
  python -I inventario.py --autoteste

Os números são estimativas lidas dos arquivos. O número real vem da plataforma.
Só biblioteca padrão. Conferido com Hermes v0.23.6 e Claude Code 2.1.312.
"""
import argparse, builtins, contextlib, datetime, difflib, hashlib, io, json, os, re, sqlite3, sys, tempfile, urllib.parse
from pathlib import Path

CONFERIDO = "Hermes v0.23.6; Claude Code 2.1.312"
_HOME = Path.home()
_LIMITE = None  # no autoteste, impede subir para pastas reais acima da pasta temporária

# ---------------------------------------------------------------- leitura protegida

def proibido(p):
    p = Path(p)
    nome, partes = p.name.lower(), [x.lower() for x in p.parts]
    return (nome.startswith(".env") or nome in ("auth.json", ".claude.json") or nome.endswith(".key")
            or nome.startswith("credentials") or any(x.startswith("mcp-tokens") for x in partes)
            or "privado" in partes)


def ler(p):
    if proibido(p):
        raise PermissionError(f"arquivo protegido, não aberto: {Path(p).name}")
    with open(p, encoding="utf-8-sig", errors="replace") as f:
        return f.read()


def ler_json(p):
    return json.loads(ler(p))


def dentro(p, pasta):
    try:
        Path(p).resolve().relative_to(Path(pasta).resolve())
        return True
    except ValueError:
        return False


def acima(p):
    """Pastas acima de p, da mais próxima à raiz (param no _LIMITE durante o autoteste)."""
    return [d for d in Path(p).resolve().parents if _LIMITE is None or dentro(d, _LIMITE)]


def git_raiz(p):
    for d in [Path(p).resolve(), *acima(p)]:
        if (d / ".git").exists():
            return d
    return None

# ---------------------------------------------------------------- leitor de YAML mínimo
# shortcut: cobre mapas por indentação, listas simples, escalares e blocos | >; âncoras e listas aninhadas complexas não.

def _sem_comentario(l):
    aspa = None
    for k, c in enumerate(l):
        if aspa:
            aspa = None if c == aspa else aspa
        elif c in "\"'":
            aspa = c
        elif c == "#" and (k == 0 or l[k - 1] in " \t"):
            return l[:k].rstrip()
    return l.rstrip()


def _escalar(v):
    v = v.strip()
    if not v:
        return None
    if len(v) >= 2 and v[0] in "\"'" and v[-1] == v[0]:
        return v[1:-1]
    if v.startswith("[") and v.endswith("]"):
        return [_escalar(x) for x in v[1:-1].split(",") if x.strip()]
    if v.startswith("{") and v.endswith("}"):
        return {k.strip().strip("\"'"): _escalar(w) for k, _, w in (x.partition(":") for x in v[1:-1].split(",") if x.strip())}
    baixo = v.lower()
    if baixo in ("true", "yes", "on"):
        return True
    if baixo in ("false", "no", "off"):
        return False
    if baixo in ("null", "~"):
        return None
    for tipo in (int, float):
        try:
            return tipo(v)
        except ValueError:
            pass
    return v


_CHAVE = re.compile(r"^(\"[^\"]*\"|'[^']*'|[^\s#'\"-][^:]*?|-[^\s:][^:]*?)\s*:(?:\s+(.*)|)$")


def ler_yaml(texto):
    L = texto.splitlines()
    ind = lambda l: len(l) - len(l.lstrip(" "))

    def prox(i):
        while i < len(L) and (not _sem_comentario(L[i]).strip() or L[i].strip() == "---"):
            i += 1
        return i

    def bloco(i, n, dobrado):
        partes = []
        while i < len(L) and (not L[i].strip() or ind(L[i]) > n):
            partes.append(L[i].strip())
            i += 1
        return (" " if dobrado else "\n").join(partes).strip(), i

    def resto(v, i, n):
        v = v.strip()
        if v[:1] in ("|", ">") and len(v) <= 3:
            return bloco(i + 1, n, v[0] == ">")
        if v:
            partes = [v]
            j = prox(i + 1)
            while j < len(L) and ind(L[j]) > n and not L[j].strip().startswith("- ") and not _CHAVE.match(_sem_comentario(L[j]).strip()):
                partes.append(_sem_comentario(L[j]).strip())
                i, j = j, prox(j + 1)
            return _escalar(" ".join(partes)), i + 1
        j = prox(i + 1)
        if j < len(L) and ind(L[j]) == n and L[j].strip().startswith("-"):
            return lista(j, n)
        if j < len(L) and ind(L[j]) > n:
            return no(j)
        return None, i + 1

    def no(i):
        i = prox(i)
        if i >= len(L):
            return None, i
        return (lista if L[i].strip().startswith("-") else mapa)(i, ind(L[i]))

    def mapa(i, n):
        d = {}
        while True:
            i = prox(i)
            if i >= len(L) or ind(L[i]) < n:
                return d, i
            if ind(L[i]) > n:
                i += 1
                continue
            l = _sem_comentario(L[i]).strip()
            if l.startswith("- ") or l == "-":
                return d, i
            m = _CHAVE.match(l)
            if not m:
                i += 1
                continue
            d[m.group(1).strip("\"'")], i = resto(m.group(2) or "", i, n)

    def lista(i, n):
        saida = []
        while True:
            i = prox(i)
            if i >= len(L) or ind(L[i]) != n or not L[i].strip().startswith("-"):
                return saida, i
            item = _sem_comentario(L[i]).strip()[1:].strip()
            if _CHAVE.match(item):  # item que é um mapa: reescreve a linha como chave na coluna do item
                col = n + len(L[i].strip()) - len(L[i].strip()[1:].lstrip())
                L[i] = " " * col + item
                v, i = mapa(i, col)
            else:
                v, i = resto(item, i, n)
            saida.append(v)

    return no(0)[0]


def linha_da_chave(texto, caminho):
    """Linha (contando de 1) onde está o caminho de chave ("memory.write_approval"), pela indentação; None se ausente."""
    partes, pai, filho = caminho.split("."), -1, None
    for n, l in enumerate(texto.splitlines(), 1):
        s = _sem_comentario(l).strip()
        if not s or s == "---":
            continue
        i = len(l) - len(l.lstrip(" "))
        if i <= pai:
            return None  # saiu do bloco do pai sem achar
        filho = i if filho is None else filho
        m = _CHAVE.match(s) if i == filho else None  # só filho direto; neto com o mesmo nome não conta
        if m and m.group(1).strip("\"'") == partes[0]:
            if len(partes) == 1:
                return n
            partes, pai, filho = partes[1:], i, None
    return None


def frontmatter(texto):
    if not texto.startswith("---"):
        return {}
    fim = texto.find("\n---", 3)
    try:
        d = ler_yaml(texto[3:fim]) if fim > 0 else {}
    except Exception:
        return {}
    return d if isinstance(d, dict) else {}


def cfg_get(cfg, caminho, padrao=None):
    v = cfg
    for k in caminho.split("."):
        if not isinstance(v, dict) or k not in v:
            return padrao
        v = v[k]
    return v

# ---------------------------------------------------------------- resultado e réguas

def novo(plataforma, alvo):
    return {"plataforma": plataforma, "alvo": str(alvo), "conferido_com": CONFERIDO,
            "medido_em": datetime.datetime.now().isoformat(timespec="seconds"),
            "tabela": [], "pistas": [], "nao_medido": [], "diretivas": [], "choques": [], "detalhe": {}, "resumo": {}}


def t_hermes(texto):
    b = len(texto.encode("utf-8")) if isinstance(texto, str) else int(texto)
    return (b + 3) // 4, (b + 3) // 4  # régua do próprio Hermes: bytes UTF-8 / 4


def t_claude(chars):
    return chars // 4, round(chars / 2.2)  # português acentuado mediu perto de 2,2 caracteres por token


def fmt(n):
    return f"{int(n):,}".replace(",", ".")


def qt(n, um, varios):
    return f"{fmt(n)} {um if n == 1 else varios}"


def linha(R, item, quando, medida, tok=None):
    R["tabela"].append({"item": item, "quando": quando, "medida": medida, "tokens": list(tok) if tok else None})
    if tok:
        R["resumo"][f"tokens: {item}"] = tok[1]


def pista(R, tipo, onde, texto, sempre=False):
    m = re.match(r"^(.*?):(\d+)$", onde.split(" = ")[0])
    R["pistas"].append({"tipo": tipo, "onde": onde, "texto": texto, "arquivo": m.group(1) if m else onde,
                        "linha": int(m.group(2)) if m else None, "sempre_carregado": bool(sempre)})


def protegido(R, nome, fn, ctx):
    try:
        fn(R, ctx)
    except Exception as e:
        R["nao_medido"].append(f"{nome}: {type(e).__name__}: {str(e)[:160]}")

# ---------------------------------------------------------------- pistas sobre o texto

FAMILIAS = {
    "gravar": re.compile(r"\b(grav|salv|escrev|registr|anot)\w*|\b(write|save)\b"),
    "commit e push": re.compile(r"\bcommit\w*|\bpush\w*"),
    "enviar": re.compile(r"\b(envi|mand)\w*|\bsend\w*"),
    "apagar": re.compile(r"\b(apag|delet|exclu|remov)\w*|\brm\b"),
    "pagar": re.compile(r"\bpag(a|ar|ue|uem|amento|amentos|ou)\b|\bcompr(a|ar|e|ou)\b|\bpay\w*"),
    "criar": re.compile(r"\bcri(a|ar|e|ou|ação)\b|\bcreate\w*"),
    "agendar": re.compile(r"\bagend\w*|\bschedul\w*|\bcron\b"),
}
NEG = re.compile(r"\b(nunca|não|nao|jamais|proibid[oa]s?|never|don't|do not|must not|forbidden)\b")
MANDA = re.compile(r"\b(sempre|deve|devem|precisa|obrigat[óo]ri[oa]s?|só|somente|apenas|always|must|only)\b")
CAMPO_VAZIO = re.compile(r"\{[A-Z][A-Z0-9_]{2,}\}")
CRASE = re.compile(r"`([^`\n]+)`")
LINHA_LONGA = 500  # ponto de partida; meça no seu agente


def caminho_citado(c):
    """Só o que parece caminho de arquivo: tem pasta e extensão, ou termina em barra."""
    c = c.strip()
    if (not c or any(x in c for x in " <>*{}$%|\"'[]") or "://" in c or c.startswith(("/", "-", "@")) or ".." in c
            or re.search(r"(?<![A-Za-z])(AAAA|AA|MM|DD|YYYY|HH)(?![A-Za-z])", c)):
        return None  # URL, rota, marcador, caminho relativo para cima, texto com espaço
    resto = re.sub(r"^([A-Za-z]:[/\\]|~[/\\]|\.[/\\])", "", c)
    if resto.endswith(("/", "\\")):
        return c if resto.strip("/\\") else None
    tem_pasta = "/" in resto or "\\" in resto
    return c if tem_pasta and re.search(r"\.[A-Za-z][A-Za-z0-9]{0,7}$", resto) else None  # sem extensão: fuso, dono/repo


def existe_algum(c, bases):
    if c.startswith("~"):
        return (_HOME / c[2:]).exists()
    if re.match(r"^[A-Za-z]:", c):
        return Path(c).exists()
    return any((Path(b) / c.lstrip("/\\")).exists() for b in bases)


FRASE = re.compile(r"(?<=[.;:!?])\s+")


def frases(l):
    """Divide a linha em frases; um rótulo terminado em dois-pontos sem ação ("Proibido:") vai junto com a frase seguinte."""
    saida = []
    for f in FRASE.split(l):
        if saida and saida[-1].endswith(":") and not any(rx.search(saida[-1]) for rx in FAMILIAS.values()):
            saida[-1] += " " + f
        else:
            saida.append(f)
    return saida


def sinais_da_linha(baixo, direta=False):
    """Sinal por frase, só nas frases que citam a família: a mesma linha pode mandar e proibir.
    direta: em arquivo de instrução, frase que cita a ação sem negar é ordem ("registre em X"), mesmo sem "sempre"."""
    sinais = {}
    for fr in frases(baixo):
        s = "proíbe" if NEG.search(fr) else "manda" if (direta or MANDA.search(fr)) else None
        for f, rx in FAMILIAS.items():
            if s and rx.search(fr):
                sinais.setdefault(f, set()).add(s)
    return {f: sorted(v) for f, v in sinais.items()}


def analisar(R, rotulo, texto, bases, memoria=False, sempre=False):
    origem = "memória" if memoria else "skill" if rotulo.startswith("skill ") else "instrução"
    codigo = False
    for n, l in enumerate(texto.splitlines(), 1):
        if l.lstrip().startswith("```"):
            codigo = not codigo
            continue
        if codigo:
            continue
        baixo = l.lower()
        direta = origem == "instrução" and any(rx.search(baixo) for rx in FAMILIAS.values())
        if NEG.search(baixo) or MANDA.search(baixo) or direta:
            sinais = sinais_da_linha(baixo, direta)
            d = {"arquivo": rotulo, "linha": n, "familias": sorted(sinais), "sinais": sinais, "origem": origem,
                 "sempre_carregado": sempre}
            if not memoria:  # de memória e de canal, nunca o texto
                d["texto"] = l.strip()[:200]
            R["diretivas"].append(d)
        if memoria:
            continue
        for m in CAMPO_VAZIO.finditer(l):
            pista(R, "campo sem preencher", f"{rotulo}:{n}", m.group(0), sempre)
        if len(l) > LINHA_LONGA:
            pista(R, "linha muito longa", f"{rotulo}:{n}", f"{len(l)} caracteres", sempre)
        for c in CRASE.findall(l):
            if caminho_citado(c) and not existe_algum(c.strip(), bases):
                pista(R, "caminho citado que não existe", f"{rotulo}:{n}", c.strip(), sempre)


def repetidos(R, textos):
    vistos, sempre = {}, {rot: s for rot, _t, s in textos}
    for rot, t, _s in textos:
        par, ini = [], 1
        for n, l in enumerate(t.splitlines() + [""], 1):
            if l.strip():
                ini = n if not par else ini
                par.append(l)
            elif par:
                norm = " ".join(" ".join(par).lower().split())
                if len(norm) >= 80:
                    vistos.setdefault(hashlib.sha1(norm.encode()).hexdigest(), []).append(f"{rot}:{ini}")
                par = []
    for locais in vistos.values():
        if len({x.rsplit(":", 1)[0] for x in locais}) > 1:
            locais.sort(key=lambda x: not sempre.get(x.rsplit(":", 1)[0]))
            pista(R, "parágrafo repetido entre arquivos", " = ".join(locais), "mesmo parágrafo em mais de um arquivo",
                  sempre.get(locais[0].rsplit(":", 1)[0]))


def choques(R):
    """Por família de ação: pares entre arquivos sempre carregados, o mesmo arquivo, outros pares; memória e skills só contadas."""
    por_familia = {}
    for d in R["diretivas"]:
        for f, ss in d.get("sinais", {}).items():
            for s in ss:
                por_familia.setdefault(f, []).append((d, s))
    for f, xs in por_familia.items():
        if len({s for _d, s in xs}) < 2:
            continue
        manda, proibe, sempre = {}, {}, {}
        for d, s in xs:
            if d["origem"] == "instrução":
                (manda if s == "manda" else proibe).setdefault(d["arquivo"], []).append(d["linha"])
                sempre[d["arquivo"]] = d["sempre_carregado"]
        par = lambda a, b: {"manda": {"arquivo": a, "linhas": manda[a]}, "proibe": {"arquivo": b, "linhas": proibe[b]}}
        pares = [(a, b) for a in manda for b in proibe if a != b]
        conta = lambda o: {k: sum(1 for d, s in xs if d["origem"] == o and s == v) for k, v in (("manda", "manda"), ("proibe", "proíbe"))}
        R["choques"].append({
            "familia": f, "linha_propria": bool(manda or proibe),  # sem arquivo de instrução: só na linha juntada
            "instrucoes": {"manda": manda, "proibe": proibe},
            "entre_sempre_carregados": [par(a, b) for a, b in pares if sempre[a] and sempre[b]],
            "mesmo_arquivo": [{"arquivo": a, "manda": manda[a], "proibe": proibe[a]} for a in manda if a in proibe],
            "outros_pares": [par(a, b) for a, b in pares if not (sempre[a] and sempre[b])],
            "memoria": conta("memória"), "skills": conta("skill"),
            "manda": [f"{d['arquivo']}:{d['linha']}" for d, s in xs if s == "manda"],
            "proibe": [f"{d['arquivo']}:{d['linha']}" for d, s in xs if s == "proíbe"]})


def fechar_analise(R, textos):
    for rot, _p, t, mem, bases, sempre in textos:
        analisar(R, rot, t, bases, memoria=mem, sempre=sempre)
    repetidos(R, [(rot, t, sempre) for rot, _p, t, _m, _b, sempre in textos])
    choques(R)
    R["resumo"]["pistas"] = len(R["pistas"])
    R["resumo"]["candidatos a choque"] = len(R["choques"])
    R["resumo"]["diretivas"] = len(R["diretivas"])

# ---------------------------------------------------------------- Hermes

PERMITIDAS = {  # caminho da chave -> tipo; o resto da configuração não é lido para a saída
    "terminal.cwd": "caminho", "context_file_max_chars": "num",
    "memory.memory_enabled": "bool", "memory.user_profile_enabled": "bool", "memory.memory_char_limit": "num",
    "memory.user_char_limit": "num", "memory.write_approval": "bool", "memory.nudge_interval": "num",
    "memory.provider": "fechada", "skills.index_desc_limit": "num", "skills.auto_load": "nomes",
    "skills.external_dirs": "caminhos", "skills.write_approval": "bool", "skills.creation_nudge_interval": "num",
    "curator.enabled": "bool", "curator.consolidate": "bool", "compression.enabled": "bool",
    "compression.threshold": "num", "compression.threshold_tokens": "num", "compression.proactive_prune_tokens": "num",
    "compression.idle_compact_after_seconds": "num", "compression.in_place": "bool",
    "tools.tool_search.enabled": "fechada", "tools.tool_search.threshold_pct": "num", "toolsets": "nomes",
    "platform_toolsets": "mapa_nomes", "agent.disabled_toolsets": "nomes", "mcp_servers": "chaves",
    "approvals.mode": "fechada", "approvals.cron_mode": "fechada", "approvals.single_query_mode": "fechada",
    "approvals.unattended_mode": "fechada", "approvals.deny": "contagem", "plugins.enabled": "nomes",
    "prompt_caching.cache_ttl": "fechada", "delegation.max_spawn_depth": "num",
}


def valor_seguro(v, tipo):
    if v is None:
        return None
    if tipo == "num":
        return v if isinstance(v, (int, float)) and not isinstance(v, bool) else "não numérico"
    if tipo == "bool":
        return v if isinstance(v, bool) else str(v)[:10]
    if tipo == "fechada":
        return v if isinstance(v, bool) or re.fullmatch(r"[\w.-]{1,40}", str(v)) else f"texto ({len(str(v))} caracteres)"
    if tipo == "nomes":
        return [str(x)[:60] for x in v] if isinstance(v, list) else valor_seguro(v, "fechada")
    if tipo == "mapa_nomes":
        return {str(k): valor_seguro(x, "nomes") for k, x in v.items()} if isinstance(v, dict) else None
    if tipo == "chaves":
        return sorted(str(k) for k in v) if isinstance(v, dict) else None
    if tipo == "contagem":
        return len(v) if isinstance(v, list) else None
    caminhos = v if isinstance(v, list) else [v]
    existem = sum(Path(os.path.expanduser(str(c))).exists() for c in caminhos if c)
    return {"quantos": len(caminhos), "existem": existem}


def h_config(R, ctx):
    ctx["cfg"], ctx["cfg_linhas"] = {}, {}
    p = ctx["alvo"] / "config.yaml"
    if not p.is_file():
        R["nao_medido"].append("config.yaml: não existe; valem os padrões do Hermes")
        return
    texto = ler(p)
    cfg = ler_yaml(texto)
    ctx["cfg"] = cfg if isinstance(cfg, dict) else {}
    R["detalhe"]["configuracao"] = {k: valor_seguro(cfg_get(ctx["cfg"], k), t)
                                    for k, t in PERMITIDAS.items() if cfg_get(ctx["cfg"], k) is not None}
    ctx["cfg_linhas"] = R["detalhe"]["config_linhas"] = {k: n for k in PERMITIDAS if (n := linha_da_chave(texto, k))}


def onde_cfg(ctx, chave):
    """Prova da chave: a linha do config.yaml, ou que vale o padrão."""
    n = ctx.get("cfg_linhas", {}).get(chave)
    return f"(config.yaml:{n})" if n else "(padrão; chave ausente)"


def h_teto(R, ctx, rotulo, n):
    teto = cfg_get(ctx["cfg"], "context_file_max_chars")
    if isinstance(teto, (int, float)) and not isinstance(teto, bool) and teto > 0:
        if n > teto:
            pista(R, "arquivo cortado pelo teto", rotulo, f"{fmt(n)} caracteres; teto {fmt(teto)}: o Hermes guarda 70% do começo e 20% do fim", True)
    elif n > 20000:
        pista(R, "arquivo pode ser cortado", rotulo,
              f"{fmt(n)} caracteres; o teto é 6% da janela do modelo, nunca menos de 20.000: confira com /context", True)


def h_soul(R, ctx):
    p = ctx["alvo"] / "SOUL.md"
    if not p.is_file():
        linha(R, "Instruções fixas: SOUL.md", "sempre", "não existe: entra a identidade padrão do Hermes")
        return
    t = ler(p)
    linha(R, "Instruções fixas: SOUL.md", "sempre", f"{fmt(len(t))} caracteres, {qt(len(t.splitlines()), 'linha', 'linhas')}", t_hermes(t))
    ctx["textos"].append(("SOUL.md", p, t, False, [ctx["alvo"]], True))
    ctx["mtimes"].append(p.stat().st_mtime)
    h_teto(R, ctx, "SOUL.md", len(t))


def _primeiro_nao_vazio(pasta, nomes):
    achados = []
    for nome in nomes:
        p = pasta / nome
        if p.is_file() and not proibido(p):
            t = ler(p).strip()
            achados.append((p, t))
            if t:
                break
    return achados


def h_descobrir(cwd, raiz):
    """Ordem do Hermes: .hermes.md/HERMES.md > cadeia de AGENTS.md (raiz do git até o cwd) > CLAUDE.md > .cursorrules."""
    tipos = {".hermes.md": [], "AGENTS.md": [], "CLAUDE.md": [], ".cursorrules": []}
    for d in [cwd, *[x for x in acima(cwd) if raiz and dentro(x, raiz)]] if raiz else [cwd]:
        achado = next((d / n for n in (".hermes.md", "HERMES.md") if (d / n).is_file()), None)
        if achado:
            tipos[".hermes.md"] = [(achado, ler(achado).strip())]
            break
    cadeia = [cwd] if not raiz or raiz == cwd else [raiz] + [raiz.joinpath(*cwd.relative_to(raiz).parts[:i + 1])
                                                         for i in range(len(cwd.relative_to(raiz).parts))]
    vistos = set()
    for d in cadeia:
        for p, t in _primeiro_nao_vazio(d, ("AGENTS.override.md", "AGENTS.md", "agents.md")):
            if t not in vistos:  # cópia idêntica ao longo da cadeia entra uma vez só
                vistos.add(t)
                tipos["AGENTS.md"].append((p, t))
    tipos["CLAUDE.md"] = _primeiro_nao_vazio(cwd, ("CLAUDE.md", "claude.md"))
    regras = [cwd / ".cursorrules"] + sorted((cwd / ".cursor" / "rules").glob("*.mdc"))
    tipos[".cursorrules"] = [(p, ler(p).strip()) for p in regras if p.is_file()]
    return tipos


def h_projeto(R, ctx):
    bruto = cfg_get(ctx["cfg"], "terminal.cwd")
    if bruto in (None, "", "."):
        linha(R, "Arquivo de contexto do projeto", "sempre", f"não medido (terminal.cwd vazio) {onde_cfg(ctx, 'terminal.cwd')}")
        R["nao_medido"].append("arquivo de contexto do projeto: terminal.cwd vazio ou '.'; a pasta passa a ser a de onde "
                               "o Hermes foi iniciado, o que não dá para saber lendo arquivos")
        return
    cwd = Path(os.path.expanduser(str(bruto)))
    if not cwd.is_dir():
        pista(R, "caminho citado que não existe", "config.yaml: terminal.cwd", "a pasta de trabalho não existe: nenhum arquivo de projeto entra")
        linha(R, "Arquivo de contexto do projeto", "sempre", f"nenhum (a pasta de terminal.cwd não existe) {onde_cfg(ctx, 'terminal.cwd')}")
        return
    cwd = cwd.resolve()
    tipos = h_descobrir(cwd, git_raiz(cwd))
    vencedor = next((k for k, v in tipos.items() if any(t for _p, t in v)), None)
    rot = lambda p: os.path.relpath(p, cwd).replace("\\", "/")
    total = ""
    for tipo, achados in tipos.items():
        for p, t in achados:
            entra = tipo == vencedor and bool(t)
            if t and not entra:
                pista(R, "arquivo que fica de fora", f"pasta de trabalho: {rot(p)}",
                      f"existe, mas só um tipo de arquivo de projeto entra e quem entra é {vencedor}")
            if t:
                ctx["textos"].append((f"{rot(p)}" + ("" if entra else " (fica de fora)"), p, t, False, [p.parent, cwd, ctx["alvo"]], entra))
            if entra:
                total += t
                ctx["mtimes"].append(p.stat().st_mtime)
                h_teto(R, ctx, rot(p), len(t))
    R["detalhe"]["contexto_do_projeto"] = {"tipo_que_entra": vencedor, "arquivos": {k: [rot(p) for p, t in v if t] for k, v in tipos.items()}}
    if not vencedor:
        linha(R, "Arquivo de contexto do projeto", "sempre", f"nenhum na pasta de trabalho {onde_cfg(ctx, 'terminal.cwd')}")
        return
    nomes = ", ".join(rot(p) for p, t in tipos[vencedor] if t)
    linha(R, f"Arquivo de contexto do projeto ({nomes})", "sempre", f"{fmt(len(total))} caracteres; pasta de trabalho {onde_cfg(ctx, 'terminal.cwd')}", t_hermes(total))


def h_memoria(R, ctx):
    cfg = ctx["cfg"]
    for nome, teto_k, padrao, liga in (("MEMORY.md", "memory.memory_char_limit", 2200, "memory.memory_enabled"),
                                       ("USER.md", "memory.user_char_limit", 1375, "memory.user_profile_enabled")):
        p = ctx["alvo"] / "memories" / nome
        if not p.is_file():
            linha(R, f"Memória: {nome}", "sempre", "não existe")
            continue
        t = ler(p)
        teto = cfg_get(cfg, teto_k, padrao)
        teto = teto if isinstance(teto, int) and teto > 0 else padrao
        entradas = len([e for e in t.split("\n§\n") if e.strip()])
        quando = "desligada" if cfg_get(cfg, liga) is False else "sempre"
        linha(R, f"Memória: {nome}", quando, f"{fmt(len(t))} de {fmt(teto)} caracteres {onde_cfg(ctx, teto_k)} ({len(t) * 100 // teto}%), {qt(entradas, 'entrada', 'entradas')}", t_hermes(t))
        if len(t) > teto:
            pista(R, "memória acima do teto", f"memories/{nome}", "as entradas continuam carregadas, mas novas gravações são recusadas", True)
        ctx["textos"].append((f"memories/{nome}", p, t, True, [], True))


def skills_repetidas(R, locais):
    for nome, onde in locais.items():
        if len(onde) > 1:
            pista(R, "skill com nome repetido", f"skill {nome}", f"existe em: {'; '.join(onde)}; vale a primeira")


def contar_skill_md(R, achados, na_conta, ign):
    R["resumo"]["SKILL.md achados"], R["resumo"]["skills na conta"] = achados, na_conta
    R["detalhe"]["skills_ignoradas"] = ign
    motivos = ", ".join(f"{k} {v}" for k, v in ign.items() if v) or "nenhuma"
    linha(R, "Arquivos SKILL.md", "—", f"{achados} achados; {na_conta} na conta; {sum(ign.values())} ignorados ({motivos})")


def h_skills(R, ctx):
    cfg, alvo = ctx["cfg"], ctx["alvo"]
    lim = cfg_get(cfg, "skills.index_desc_limit", 60)
    lim = max(60, min(lim, 1024)) if isinstance(lim, int) and not isinstance(lim, bool) else 60
    embutidas = set()
    man = alvo / "skills" / ".bundled_manifest"
    if man.is_file():
        embutidas = {l.partition(":")[0].strip() for l in ler(man).splitlines() if l.strip()}
    pastas = [("perfil", alvo / "skills")]
    externas = cfg_get(cfg, "skills.external_dirs") or []
    for i, d in enumerate(externas if isinstance(externas, list) else [externas], 1):
        pastas.append((f"externa {i}", Path(os.path.expanduser(str(d)))))
    skills, locais, ign, achados = [], {}, {"sem nome": 0, "repetida": 0, "escondida": 0}, 0
    for origem, d in pastas:
        if not d.is_dir():
            if origem != "perfil":
                pista(R, "caminho citado que não existe", f"config.yaml: skills.external_dirs item {origem.split()[-1]}", "a pasta de skills não existe")
            continue
        if dentro(d, alvo / "profiles") or proibido(d):
            R["nao_medido"].append(f"skills ({origem}): pasta dentro de profiles/ ou protegida, não lida")
            continue
        for s in sorted(d.rglob("SKILL.md")):
            if proibido(s) or dentro(s, alvo / "profiles"):
                continue
            achados += 1
            if any(x.startswith(".") for x in s.relative_to(d).parts):
                ign["escondida"] += 1
                continue
            t = ler(s)
            fm = frontmatter(t)
            if not fm.get("name") and not fm.get("description"):  # [Provável] sem frontmatter o Hermes não lista a skill
                ign["sem nome"] += 1
                continue
            nome = str(fm.get("name") or s.parent.name)
            locais.setdefault(nome, []).append(f"{origem}: {s.parent.relative_to(d).as_posix()}")
            if len(locais[nome]) > 1:  # vale a primeira, na ordem de precedência (perfil antes das externas)
                ign["repetida"] += 1
                continue
            desc = str(fm.get("description") or "").strip().strip("'\"")
            orig = "embutida" if origem == "perfil" and nome in embutidas else origem
            skills.append({"nome": nome, "origem": orig, "descricao_caracteres": len(desc), "cortada_no_indice": len(desc) > lim,
                           "linha_no_indice": len(nome) + min(len(desc), lim) + 4, "corpo_caracteres": len(t), "_arq": s})
            if orig != "embutida":
                ctx["textos"].append((f"skill {nome}", s, t, False, [s.parent, alvo], False))
    skills_repetidas(R, locais)
    contar_skill_md(R, achados, len(skills), ign)
    indice = sum(s["linha_no_indice"] for s in skills)
    cortadas = sum(s["cortada_no_indice"] for s in skills)
    linha(R, "Índice de skills (nome e descrição curta)", "sempre",
          f"{qt(len(skills), 'skill', 'skills')}, {fmt(indice)} caracteres; {qt(cortadas, 'descrição cortada', 'descrições cortadas')} (acima de {lim} caracteres {onde_cfg(ctx, 'skills.index_desc_limit')})", t_hermes(indice))
    for s in skills:
        if s["cortada_no_indice"] and s["origem"] != "embutida":
            pista(R, "descrição de skill cortada", f"skill {s['nome']}", f"{s['descricao_caracteres']} caracteres; o índice mostra só {lim}")
    fixadas = cfg_get(cfg, "skills.auto_load") or []
    fixadas = fixadas if isinstance(fixadas, list) else [fixadas]
    corpo, partes = 0, []
    for nome in fixadas:
        achada = next((s for s in skills if s["nome"] == str(nome)), None)
        if achada:
            corpo += achada["corpo_caracteres"]
            partes.append(f"{nome} {fmt(achada['corpo_caracteres'])}")
            ctx["mtimes"].append(achada["_arq"].stat().st_mtime)
        else:
            pista(R, "caminho citado que não existe", "config.yaml: skills.auto_load", f"skill fixada que não existe: {nome}")
    if fixadas:
        linha(R, "Skills fixadas (skills.auto_load), corpo inteiro", "sempre", f"{', '.join(partes) or 'nenhuma achada'} caracteres", t_hermes("x" * corpo))
    linha(R, "Corpo das skills", "sob demanda", f"{fmt(sum(s['corpo_caracteres'] for s in skills))} caracteres no total")
    R["detalhe"]["skills"] = {"limite_da_descricao": lim, "lista": [{k: v for k, v in s.items() if k != "_arq"} for s in skills]}


def h_ferramentas(R, ctx):
    cfg = ctx["cfg"]
    busca = cfg_get(cfg, "tools.tool_search.enabled", "auto")
    R["detalhe"]["ferramentas"] = {"busca_de_ferramentas": valor_seguro(busca, "fechada"),
                                   "conjuntos": valor_seguro(cfg_get(cfg, "toolsets", ["hermes-cli"]), "nomes"),
                                   "por_plataforma": valor_seguro(cfg_get(cfg, "platform_toolsets", {}), "mapa_nomes"),
                                   "desligados": valor_seguro(cfg_get(cfg, "agent.disabled_toolsets", []), "nomes"),
                                   "servidores_mcp": valor_seguro(cfg_get(cfg, "mcp_servers", {}), "chaves")}
    R["nao_medido"].append("ferramentas nativas e de plugins: número e custo só aparecem com /context all numa sessão aberta "
                           "(quem abre é o dono) ou com `hermes -p <perfil> prompt-size --json`, que roda o código dos plugins: só com o sim dele")
    f = R["detalhe"]["ferramentas"]
    linha(R, "Conjuntos de ferramentas", "sempre (definições)", f"ligados: {', '.join(f['conjuntos'] or []) or 'nenhum'}; "
          f"por plataforma: {', '.join(f'{k}={len(v or [])}' for k, v in (f['por_plataforma'] or {}).items()) or 'padrão'}; "
          f"desligados: {', '.join(f['desligados'] or []) or 'nenhum'}; busca de ferramentas: {f['busca_de_ferramentas']} {onde_cfg(ctx, 'tools.tool_search.enabled')}")
    p = ctx["alvo"] / "cache" / "mcp_schema_cache.json"
    if not p.is_file():
        if R["detalhe"]["ferramentas"]["servidores_mcp"]:
            R["nao_medido"].append("ferramentas MCP: sem cache/mcp_schema_cache.json; confira com /context all")
        return
    dados = ler_json(p)
    por_servidor = {str(k): len(v.get("tools") or []) for k, v in dados.items() if isinstance(v, dict)}
    b = p.stat().st_size
    quando = "sempre" if busca is False or str(busca).lower() == "off" else "sob demanda (busca de ferramentas ligada)"
    linha(R, "Ferramentas MCP (manifesto em cache)", quando,
          f"{qt(sum(por_servidor.values()), 'ferramenta', 'ferramentas')} de {qt(len(por_servidor), 'servidor', 'servidores')}, {fmt(b)} bytes", t_hermes(b))
    R["detalhe"]["ferramentas"]["mcp_em_cache"] = por_servidor


def _prompts_de_canal(no, caminho=()):
    if isinstance(no, dict):
        for k, v in no.items():
            if k == "channel_prompts" and isinstance(v, dict):
                plat = next((c for c in reversed(caminho) if c not in ("extra", "platforms", "gateway")), "geral")
                yield plat, [str(x) for x in v.values() if x]
            else:
                yield from _prompts_de_canal(v, caminho + (str(k),))


def h_outras(R, ctx):
    cfg = ctx["cfg"]
    comp = cfg_get(cfg, "compression.enabled", True)
    limiar = cfg_get(cfg, "compression.threshold", 0.5)
    linha(R, "Compactação automática (compression)", "—", f"{'ligada' if comp is not False else 'desligada'} {onde_cfg(ctx, 'compression.enabled')}, limiar {str(limiar).replace('.', ',')} "
          f"{onde_cfg(ctx, 'compression.threshold')} da janela "
          "(janelas abaixo de 512 mil tokens sobem para 0,75)")
    gm, gs = cfg_get(cfg, "memory.write_approval", False), cfg_get(cfg, "skills.write_approval", False)
    linha(R, "Quem grava memória e skills", "—", f"memória {'com' if gm is True else 'sem'} aprovação {onde_cfg(ctx, 'memory.write_approval')}; "
          f"skills {'com' if gs is True else 'sem'} aprovação {onde_cfg(ctx, 'skills.write_approval')}")
    aprov = {k: valor_seguro(cfg_get(cfg, f"approvals.{k}"), "fechada") for k in ("mode", "cron_mode", "single_query_mode", "unattended_mode")}
    linha(R, "Aprovações", "—", ", ".join(f"{k} {v} {onde_cfg(ctx, 'approvals.' + k)}" for k, v in aprov.items() if v is not None)
          or "padrão do Hermes (padrão; chave ausente)")
    plug = cfg_get(cfg, "plugins.enabled") or []
    linha(R, "Plugins ligados", "—", (", ".join(map(str, plug)) if isinstance(plug, list) and plug else "nenhum") + f" {onde_cfg(ctx, 'plugins.enabled')}")
    for plat, textos in _prompts_de_canal(cfg):
        total = "\n".join(textos)
        linha(R, f"Mensagens fixas por canal ({plat})", "toda chamada naquele canal",
              f"{qt(len(textos), 'canal', 'canais')}, {fmt(len(total))} caracteres no total", t_hermes(total))
        for i, t in enumerate(textos, 1):
            ctx["textos"].append((f"config.yaml: mensagem fixa {plat} {i}", None, t, True, [], True))


def h_rotinas(R, ctx):
    p = ctx["alvo"] / "cron" / "jobs.json"
    if not p.is_file():
        linha(R, "Rotinas", "—", "nenhuma (cron/jobs.json não existe)")
        return
    dados = ler_json(p)
    jobs = dados.get("jobs", []) if isinstance(dados, dict) else dados
    jobs = list(jobs.values()) if isinstance(jobs, dict) else jobs
    lista = [{"nome": str(j.get("name") or j.get("id") or "?")[:60],
              "horario": str(j.get("schedule_display") or (j.get("schedule") or {}).get("expr") or "?")[:40],
              "ligada": bool(j.get("enabled", True)), "sem_modelo": bool(j.get("no_agent"))} for j in jobs if isinstance(j, dict)]
    R["detalhe"]["rotinas"] = lista
    linha(R, "Rotinas", "no horário", f"{len(lista)}: " + "; ".join(f"{j['nome']} ({j['horario']}{'' if j['ligada'] else ', desligada'})" for j in lista[:6]))


def h_banco(R, ctx):
    db = ctx["alvo"] / "state.db"
    if not db.is_file():
        R["nao_medido"].append("histórico (state.db): não existe")
        return
    uri = "file:" + urllib.parse.quote(db.resolve().as_posix(), safe="/:") + "?mode=ro"
    try:
        con = sqlite3.connect(uri, uri=True, timeout=1.0)
    except sqlite3.Error as e:
        R["nao_medido"].append(f"histórico (state.db): não abriu ({e})")
        return
    try:
        con.execute("PRAGMA query_only=1")
        cols = {r[1] for r in con.execute("PRAGMA table_info(sessions)")}
        ativ = "coalesce(" + ", ".join(c for c in ("last_activity_at", "ended_at", "started_at") if c in cols) + ")"
        por_origem = {}
        for src, n, ent, lid, esc in con.execute(
                "select source, count(*), avg(input_tokens), avg(cache_read_tokens), avg(cache_write_tokens) from sessions group by source"):
            por_origem[src or "?"] = {"sessoes": n, "media_tokens_entrada": round(ent or 0), "media_cache_lido": round(lid or 0),
                                      "media_cache_gravado": round(esc or 0)}
        # o texto das instruções gravadas só é medido dentro do SQL; nunca chega ao Python
        for src, med, mx in con.execute(
                "select s.source, avg(length(coalesce(nullif(s.system_prompt, ''), p.prompt))), "
                "max(length(coalesce(nullif(s.system_prompt, ''), p.prompt))) from sessions s "
                "left join system_prompts p on p.hash = s.system_prompt_hash group by s.source"):
            por_origem.setdefault(src or "?", {}).update({"instrucoes_media_caracteres": round(med or 0), "instrucoes_maior": mx or 0})
        suspeitas = 0
        if ctx["mtimes"]:
            t = max(ctx["mtimes"])
            for src, n in con.execute(f"select source, count(*) from sessions where started_at < ? and {ativ} > ? group by source", (t, t)):
                por_origem.setdefault(src or "?", {})["suspeitas"] = n
                suspeitas += n
        msgs = con.execute("select count(*) from messages").fetchone()[0]
    except sqlite3.OperationalError as e:
        R["nao_medido"].append(f"histórico (state.db): {'banco travado' if 'lock' in str(e).lower() else e}; seguiu sem ele")
        return
    finally:
        con.close()
    R["detalhe"]["historico"] = {"por_origem": por_origem, "mensagens": msgs, "sessoes_suspeitas": suspeitas}
    total = sum(v.get("sessoes", 0) for v in por_origem.values())
    maior = max((v.get("instrucoes_maior", 0) for v in por_origem.values()), default=0)
    origens = ", ".join(f"{k} {v.get('sessoes', 0)}" for k, v in por_origem.items())
    linha(R, "Histórico gravado (state.db)", "—", f"{qt(total, 'sessão', 'sessões')} ({origens}), {qt(msgs, 'mensagem', 'mensagens')}; "
          f"maior instrução gravada {fmt(maior)} caracteres")
    R["resumo"]["sessões suspeitas"] = suspeitas
    if suspeitas:
        pista(R, "sessões com instruções antigas", "state.db",
              f"{qt(suspeitas, 'sessão aberta', 'sessões abertas')} antes da última alteração das instruções e com atividade depois: "
              "seguem com a versão velha até /new")


def medir_hermes(alvo):
    R = novo("hermes", alvo)
    ctx = {"alvo": alvo, "cfg": {}, "textos": [], "mtimes": []}
    for nome, fn in (("configuração", h_config), ("SOUL.md", h_soul), ("arquivo de contexto do projeto", h_projeto),
                     ("memória", h_memoria), ("skills", h_skills), ("ferramentas", h_ferramentas),
                     ("outras chaves", h_outras), ("rotinas", h_rotinas), ("histórico (state.db)", h_banco)):
        protegido(R, nome, fn, ctx)
    fechar_analise(R, ctx["textos"])
    R["numero_real"] = ("Numa sessão aberta, /context all (quem abre é o dono). Sem conversar: `hermes -p <perfil> prompt-size --json`, "
                        "só com o sim dele; não inclui MCP.")
    return R

# ---------------------------------------------------------------- Claude Code

def mostrar(p, ctx):
    p = Path(p)
    if dentro(p, ctx["alvo"]):
        return os.path.relpath(p, ctx["alvo"]).replace("\\", "/")
    if dentro(p, ctx["usuario"]):
        return "~/.claude/" + os.path.relpath(p, ctx["usuario"]).replace("\\", "/")
    return p.as_posix()


def c_settings(R, ctx):
    ctx["settings"] = []
    for p in (ctx["usuario"] / "settings.json", ctx["alvo"] / ".claude" / "settings.json", ctx["alvo"] / ".claude" / "settings.local.json"):
        if p.is_file():
            ctx["settings"].append((mostrar(p, ctx), ler_json(p)))
    junta = {}
    for _r, s in ctx["settings"]:
        for k in ("skillListingBudgetFraction", "skillListingMaxDescChars", "autoCompactWindow"):
            if isinstance(s.get(k), (int, float)):
                junta[k] = s[k]
        if isinstance(s.get("skillOverrides"), dict):
            junta.setdefault("skillOverrides", {}).update({str(k): valor_seguro(v, "fechada") for k, v in s["skillOverrides"].items()})
        modo = cfg_get(s, "pluginConfigs.cc-plugin-agents-md@builtin.options.instructionFiles")
        if modo is None and isinstance(s.get("pluginConfigs"), dict):
            modo = cfg_get(s["pluginConfigs"].get("cc-plugin-agents-md@builtin") or {}, "options.instructionFiles")
        if modo is not None:
            junta["instructionFiles"] = valor_seguro(modo, "fechada")
    ctx["opcoes"] = junta
    R["detalhe"]["configuracao"] = junta


_IMPORT = re.compile(r"(?<![\w@`])@([~./\w-][^\s`)\]]*)")


def c_instrucoes(R, ctx):
    alvo, U = ctx["alvo"], ctx["usuario"]
    sempre = [U / "CLAUDE.md"]
    for d in reversed(acima(alvo)):
        sempre += [d / "CLAUDE.md", d / "CLAUDE.local.md"]
    sempre += [alvo / "CLAUDE.md", alvo / ".claude" / "CLAUDE.md", alvo / "CLAUDE.local.md"]
    sob_demanda = []
    for base in (U / "rules", alvo / ".claude" / "rules"):
        for p in sorted(base.rglob("*.md")) if base.is_dir() else []:
            if not proibido(p):
                (sob_demanda if "paths" in frontmatter(ler(p)) else sempre).append(p)
    sempre = [p for p in sempre if p.is_file() and not proibido(p)]
    fila, vistos, importados = [(p, 0) for p in sempre], {p.resolve() for p in sempre}, set()
    while fila:  # imports @ entram junto, até 4 saltos
        p, salto = fila.pop(0)
        texto = CRASE.sub("", ler(p))
        for n, l in enumerate(texto.splitlines(), 1):
            for m in _IMPORT.finditer(l):
                alvo_imp = m.group(1).rstrip(".,;:")
                if "." not in alvo_imp and "/" not in alvo_imp:
                    continue
                q = _HOME / alvo_imp[2:] if alvo_imp.startswith("~/") else (Path(alvo_imp) if Path(alvo_imp).is_absolute() else p.parent / alvo_imp)
                if not q.is_file():
                    pista(R, "caminho citado que não existe", f"{mostrar(p, ctx)}:{n}", f"import @{alvo_imp}", True)
                elif salto < 4 and q.resolve() not in vistos and not proibido(q):
                    vistos.add(q.resolve())
                    importados.add(q.resolve())
                    sempre.append(q)
                    fila.append((q, salto + 1))
    ctx["importados"] = importados
    total = 0
    for p in sempre:
        t = ler(p)
        total += len(t)
        nome = mostrar(p, ctx) + (" (import @)" if p.resolve() in importados else "")
        linha(R, f"Instruções fixas: {nome}", "sempre", f"{fmt(len(t))} caracteres, {qt(len(t.splitlines()), 'linha', 'linhas')}", t_claude(len(t)))
        if len(t) > 40000:
            pista(R, "arquivo grande", nome, "passa de 40.000 caracteres: o Claude Code avisa (janela de 200 mil)", True)
        elif len(t.splitlines()) > 200:
            pista(R, "arquivo grande", nome, "passa de 200 linhas, o alvo da documentação do Claude Code", True)
        ctx["textos"].append((nome, p, t, False, [p.parent, alvo], True))
    R["resumo"]["caracteres sempre carregados (instruções)"] = total
    sub = []
    for raiz, pastas, arqs in os.walk(alvo):
        pastas[:] = [d for d in pastas if not d.startswith(".") and d.lower() not in ("node_modules", "privado", "__pycache__", "venv", "dist", "build")]
        if len(Path(raiz).relative_to(alvo).parts) >= 6:
            pastas[:] = []
        if Path(raiz) != alvo:
            sub += [Path(raiz) / a for a in arqs if a in ("CLAUDE.md", "CLAUDE.local.md")]
    for p in sub[:200] + sob_demanda:
        t = ler(p)
        ctx["textos"].append((mostrar(p, ctx) + " (sob demanda)", p, t, False, [p.parent, alvo], False))
    if sub:
        linha(R, "CLAUDE.md de subpastas", "sob demanda (ao mexer na pasta)",
              f"{qt(len(sub), 'arquivo', 'arquivos')}: {', '.join(mostrar(p, ctx) for p in sub[:5])}", t_claude(sum(len(ler(p)) for p in sub[:200])))
    if sob_demanda:
        linha(R, "Regras com caminho (paths:)", "sob demanda (ao mexer nos arquivos)",
              f"{len(sob_demanda)}: {', '.join(mostrar(p, ctx) for p in sob_demanda[:5])}", t_claude(sum(len(ler(p)) for p in sob_demanda)))


def c_agents(R, ctx):
    alvo = ctx["alvo"]
    ag = alvo / "AGENTS.md"
    if not ag.is_file():
        linha(R, "AGENTS.md", "—", "não existe")
        return
    tem_claude = any((d / n).is_file() for d in [alvo, *acima(alvo)] for n in ("CLAUDE.md", "CLAUDE.local.md")) \
        or (alvo / ".claude" / "CLAUDE.md").is_file()
    modo = str(ctx.get("opcoes", {}).get("instructionFiles") or "")
    if ag.resolve() in ctx.get("importados", set()):
        estado, entra = "carregado por import @", True
    elif "and" in modo:
        estado, entra = "carregado (a configuração pede os dois)", True
    elif not tem_claude:
        estado, entra = "carregado (não há CLAUDE.md)", True
    else:
        estado, entra = "fica de fora (há CLAUDE.md; padrão do Claude Code)", False
    t = ler(ag)
    cl = alvo / "CLAUDE.md"
    dif = ""
    if cl.is_file():
        if os.path.samefile(ag, cl):
            dif = "; é o mesmo arquivo que o CLAUDE.md"
        else:
            igual = difflib.SequenceMatcher(None, t.splitlines(), ler(cl).splitlines()).ratio()
            dif = f"; difere {100 - round(igual * 100)}% do CLAUDE.md"
            R["detalhe"]["agents_md_diferenca_pct"] = 100 - round(igual * 100)
    if entra and ag.resolve() not in ctx.get("importados", set()):
        linha(R, "Instruções fixas: AGENTS.md", "sempre", f"{fmt(len(t))} caracteres{dif}", t_claude(len(t)))
    else:
        linha(R, "AGENTS.md", "—", estado + dif)
    if not entra:
        pista(R, "arquivo que fica de fora", "AGENTS.md", f"{estado}{dif}: cópia paralela que diverge é pista de choque")
    ctx["textos"].append(("AGENTS.md" + ("" if entra else " (fica de fora)"), ag, t, False, [alvo], entra))


def c_memoria(R, ctx):
    raiz = git_raiz(ctx["alvo"]) or ctx["alvo"]
    d = ctx["usuario"] / "projects" / re.sub(r"[^A-Za-z0-9]", "-", str(raiz.resolve())) / "memory"
    m = d / "MEMORY.md"
    if not m.is_file():
        linha(R, "Memória do projeto (MEMORY.md)", "sempre", "não existe")
        return
    t = ler(m)
    linhas, b = t.splitlines(), len(t.encode("utf-8"))
    topicos = [f for f in d.glob("*.md") if f.name != "MEMORY.md"]
    carregado = "\n".join(linhas[:200]).encode("utf-8")[:25 * 1024].decode("utf-8", "ignore")
    linha(R, "Memória do projeto (MEMORY.md)", "sempre", f"{qt(len(linhas), 'linha', 'linhas')}, {fmt(b)} bytes; {qt(len(topicos), 'arquivo', 'arquivos')} de tópico (sob demanda)",
          t_claude(len(carregado)))
    if len(linhas) > 200 or b > 25 * 1024:
        pista(R, "arquivo que fica de fora", "MEMORY.md", "só as primeiras 200 linhas ou 25 KB entram; o resto fica de fora", True)
    for n, l in enumerate(linhas, 1):
        for alvo_link in re.findall(r"\]\(([^)\s]+\.md)\)", l):
            if not (d / alvo_link).is_file():
                pista(R, "caminho citado que não existe", f"MEMORY.md:{n}", "aponta para arquivo de tópico que não existe", True)
    ctx["textos"].append(("MEMORY.md", m, t, True, [], True))


def c_plugins_ativos(R, ctx):
    ligados = {}
    for _r, s in ctx["settings"]:
        if isinstance(s.get("enabledPlugins"), dict):
            ligados.update(s["enabledPlugins"])
    ip = ctx["usuario"] / "plugins" / "installed_plugins.json"
    if not ip.is_file():
        if any(ligados.values()):
            R["nao_medido"].append("plugins: ligados na configuração, mas installed_plugins.json não existe")
        return []
    j = ler_json(ip)
    plugs = j.get("plugins", j) if isinstance(j, dict) else {}
    ativos = []
    for nome, inst in plugs.items():
        if ligados.get(nome) is not True:
            continue
        for reg in inst if isinstance(inst, list) else [inst]:
            if not isinstance(reg, dict):
                continue
            pp = reg.get("projectPath")
            if (reg.get("scope") == "user" or (pp and dentro(ctx["alvo"], pp) and dentro(pp, ctx["alvo"]))) and Path(str(reg.get("installPath", ""))).is_dir():
                ativos.append((nome.split("@")[0], Path(reg["installPath"])))
                break
    R["detalhe"]["plugins"] = {"instalados": len(plugs), "ativos": [n for n, _ in ativos]}
    return ativos


def _skills_de(pasta):
    if not pasta.is_dir():
        return []
    arqs = list(pasta.glob("*/SKILL.md")) + (list((pasta / "synced").rglob("SKILL.md")) if (pasta / "synced").is_dir() else [])
    return sorted(a for a in arqs if not proibido(a))  # a da lixeira (.trash) é contada como escondida em c_skills


def _skills_de_plugin(raiz):
    pj = raiz / ".claude-plugin" / "plugin.json"
    lista = ler_json(pj).get("skills") if pj.is_file() else None
    if isinstance(lista, list):
        arqs = [(raiz / x) if str(x).endswith("SKILL.md") else (raiz / x / "SKILL.md") for x in lista]
        return [a for a in arqs if a.is_file() and not proibido(a)]
    return _skills_de(raiz / "skills")


def c_skills(R, ctx):
    ctx["ativos"] = c_plugins_ativos(R, ctx)
    op = ctx.get("opcoes", {})
    teto = op.get("skillListingMaxDescChars", 1536)
    frac = op.get("skillListingBudgetFraction", 0.01)
    over = op.get("skillOverrides", {})
    fontes = [("usuário", _skills_de(ctx["usuario"] / "skills")), ("projeto", _skills_de(ctx["alvo"] / ".claude" / "skills"))]
    fontes += [(f"plugin {n}", _skills_de_plugin(p)) for n, p in ctx["ativos"]]
    todas, por_origem, locais, ign, achados = [], {}, {}, {"sem nome": 0, "repetida": 0, "escondida": 0}, 0
    for origem, arqs in fontes:
        for a in arqs:
            achados += 1
            if ".trash" in a.parts:
                ign["escondida"] += 1
                continue
            t = ler(a)
            fm = frontmatter(t)
            nome = str(fm.get("name") or a.parent.name)  # sem name, o Claude Code usa o nome da pasta
            chave = f"{origem[7:]}:{nome}" if origem.startswith("plugin") else nome  # skill de plugin tem nome próprio (plugin:nome)
            locais.setdefault(chave, []).append(f"{origem}: {a.parent.name}" if origem.startswith("plugin") else f"{origem}: {mostrar(a.parent, ctx)}")
            if len(locais[chave]) > 1:  # vale a primeira: pessoal antes de projeto
                ign["repetida"] += 1
                continue
            desc = (str(fm.get("description") or "") + " " + str(fm.get("when_to_use") or "")).strip()
            manual = str(fm.get("disable-model-invocation", "")).lower() in ("true", "yes", "on", "1")
            ov = over.get(nome)
            entra = not manual and ov not in ("off", "user-invocable-only")
            vis = 0 if (not entra or ov == "name-only") else min(len(desc), teto)
            todas.append({"nome": nome, "origem": origem, "descricao_caracteres": len(desc), "entra_na_lista": entra, "visivel": vis})
            o = por_origem.setdefault(origem, [0, 0, 0, 0])
            o[0] += 1
            o[1] += vis
            o[2] += not entra
            o[3] += len(desc) > teto
            if len(desc) > teto:
                pista(R, "descrição de skill cortada", f"skill {nome} ({origem})", f"{len(desc)} caracteres; a lista mostra só {teto}")
            if not origem.startswith("plugin"):
                ctx["textos"].append((f"skill {nome} ({origem})", a, t, False, [a.parent, ctx["alvo"]], False))
    skills_repetidas(R, locais)
    contar_skill_md(R, achados, len(todas), ign)
    for origem, (n, vis, fora, longas) in por_origem.items():
        linha(R, f"Skills ({origem})", "sempre", f"{qt(n, 'skill', 'skills')} ({fora} só com /nome); descrições {fmt(vis)} caracteres; {longas} acima de {fmt(teto)}",
              t_claude(vis))
    soma = sum(s["visivel"] for s in todas)
    orc = (int(200000 * frac), int(1000000 * frac))
    R["detalhe"]["skills"] = {"lista": todas, "orcamento_tokens_janela_200k_1m": orc}
    R["resumo"]["skills na lista"] = sum(s["entra_na_lista"] for s in todas)
    linha(R, "Lista de skills: orçamento", "—", f"{fmt(soma)} caracteres contra {frac * 100:g}% da janela: {fmt(orc[0])} tokens "
          f"(janela de 200 mil) ou {fmt(orc[1])} (1 milhão); depende do modelo")
    if t_claude(soma)[1] > orc[0]:
        pista(R, "lista de skills pode passar do orçamento", "skills", "com janela de 200 mil, as descrições das menos usadas são cortadas; confira com /context")


def _contar_hooks(h):
    if not isinstance(h, dict):
        return {}
    return {ev: sum(len(x.get("hooks") or []) if isinstance(x, dict) else 1 for x in lst) if isinstance(lst, list) else 1
            for ev, lst in h.items()}


def c_hooks(R, ctx):
    achados = []
    for rot, s in ctx["settings"]:
        achados += [(ev, n, rot) for ev, n in _contar_hooks(s.get("hooks")).items()]
    for nome, raiz in ctx.get("ativos", []):
        pj, hj = raiz / ".claude-plugin" / "plugin.json", raiz / "hooks" / "hooks.json"
        h = ler_json(hj).get("hooks") if hj.is_file() else None
        if h is None and pj.is_file():
            h = ler_json(pj).get("hooks")
            if isinstance(h, str) and (raiz / h).is_file():
                h = ler_json(raiz / h).get("hooks")
        achados += [(ev, n, f"plugin {nome}") for ev, n in _contar_hooks(h).items()]
    R["detalhe"]["hooks"] = [{"evento": e, "quantos": n, "origem": o} for e, n, o in achados]
    linha(R, "Hooks", "nos eventos", "; ".join(f"{e} {n} ({o})" for e, n, o in achados) or "nenhum")
    if any(e in ("SessionStart", "UserPromptSubmit") for e, _n, _o in achados):
        R["nao_medido"].append("saída dos hooks SessionStart/UserPromptSubmit: entra na conversa, mas só aparece com /context")


def c_mcp(R, ctx):
    p = ctx["alvo"] / ".mcp.json"
    nomes = sorted(ler_json(p).get("mcpServers", {}).keys()) if p.is_file() else []
    linha(R, "Servidores MCP do projeto (.mcp.json)", "nomes sempre; esquemas sob demanda", ", ".join(nomes) or "nenhum")
    R["detalhe"]["mcp_projeto"] = nomes
    R["nao_medido"].append("MCP do usuário e conectores do aplicativo: ~/.claude.json não é aberto; confira com /mcp ou /context")


def medir_claude(alvo, usuario):
    R = novo("claude", alvo)
    ctx = {"alvo": alvo, "usuario": usuario, "textos": [], "settings": [], "opcoes": {}}
    for nome, fn in (("configuração", c_settings), ("instruções fixas", c_instrucoes), ("AGENTS.md", c_agents),
                     ("memória do projeto", c_memoria), ("skills", c_skills), ("hooks", c_hooks), ("MCP", c_mcp)):
        protegido(R, nome, fn, ctx)
    fechar_analise(R, ctx["textos"])
    R["numero_real"] = ("Na sessão, digite /context. Sem interface, só em projeto dele e com os hooks lidos: "
                        "`claude -p \"/context\" --no-session-persistence --output-format json --strict-mcp-config "
                        "--mcp-config '{\"mcpServers\":{}}'` (no Git Bash, antes `MSYS_NO_PATHCONV=1`).")
    return R

# ---------------------------------------------------------------- saída

TELA_MAX = 50  # linhas na tela; o resto vai para o JSON
PESO_SEMPRE = 25  # % do sempre carregado que vira destaque: ponto de partida, sem fonte; meça no seu agente
ORDEM_PISTAS = ["campo sem preencher", "arquivo que fica de fora", "caminho citado que não existe", "parágrafo repetido entre arquivos",
                "skill com nome repetido", "descrição de skill cortada", "lista de skills pode passar do orçamento", "linha muito longa"]


def _tok(tok):
    return "" if not tok else (fmt(tok[0]) if tok[0] == tok[1] else f"{fmt(tok[0])} a {fmt(tok[1])}")


def _curto(t, n=70):
    return t if len(t) <= n else t[:n].rsplit(" ", 1)[0] + "…"


def _linhas(ls, n=4):
    return ", ".join(map(str, ls[:n])) + (f" e mais {len(ls) - n}" if len(ls) > n else "")


def linhas_pistas(R):
    tipos = {}
    for p in R["pistas"]:
        tipos.setdefault(p["tipo"], []).append(p)
    ordem = sorted(tipos, key=lambda t: ORDEM_PISTAS.index(t) if t in ORDEM_PISTAS else len(ORDEM_PISTAS))
    saida = []
    for t in ordem[:10]:
        ps = sorted(tipos[t], key=lambda p: not p.get("sempre_carregado"))
        em_skill = [p for p in ps if p["arquivo"].startswith("skill ")] if t == "campo sem preencher" else []
        ex = "; ".join(f"{p['onde']} ({_curto(p['texto'])})" for p in [p for p in ps if p not in em_skill][:3])
        extra = f"{'; ' if ex else ''}{len(em_skill)} em skills (variável de modelo, quase sempre; lista no JSON)" if em_skill else ""
        saida.append(f"- {t}: {len(ps)}. {ex}{extra}")
    if len(ordem) > 10:
        saida.append(f"- mais {len(ordem) - 10} tipos no JSON")
    return saida


def linhas_choques(R):
    saida = []
    for c in [c for c in R["choques"] if c["linha_propria"]]:
        partes = []
        if not (c["entre_sempre_carregados"] or c["mesmo_arquivo"] or c["outros_pares"]):  # instruções de um lado só
            lado, op = ("manda", "proibe") if c["instrucoes"]["manda"] else ("proibe", "manda")
            verbo = {"manda": "mandam", "proibe": "proíbem"}
            partes.append(f"instruções {verbo[lado]} (" + "; ".join(f"{a}:{_linhas(ls)}" for a, ls in c["instrucoes"][lado].items()) + ")")
            partes += [f"{rot} {verbo[op]} {c[k][op]}" for rot, k in (("skills", "skills"), ("memória ou canal", "memoria")) if c[k][op]]
            saida.append(f"- {c['familia']}: " + "; ".join(partes))
            continue
        if c["entre_sempre_carregados"]:
            x = c["entre_sempre_carregados"][0]
            mais = len(c["entre_sempre_carregados"]) - 1
            partes.append(f"entre sempre carregados: {x['manda']['arquivo']} manda (linhas {_linhas(x['manda']['linhas'])}), "
                          f"{x['proibe']['arquivo']} proíbe (linhas {_linhas(x['proibe']['linhas'])})" + (f", mais {mais} pares" if mais else ""))
        if c["mesmo_arquivo"]:
            x = c["mesmo_arquivo"][0]
            partes.append(f"no mesmo arquivo: {x['arquivo']} manda ({_linhas(x['manda'])}) e proíbe ({_linhas(x['proibe'])})"
                          + (f", mais {len(c['mesmo_arquivo']) - 1}" if len(c["mesmo_arquivo"]) > 1 else ""))
        if c["outros_pares"]:
            x = c["outros_pares"][0]
            partes.append(f"outros pares {len(c['outros_pares'])} (ex.: {x['manda']['arquivo']} manda, {x['proibe']['arquivo']} proíbe)")
        for rot, k in (("memória ou canal", "memoria"), ("skills", "skills")):
            if any(c[k].values()):
                partes.append(f"{rot}: manda {c[k]['manda']}, proíbe {c[k]['proibe']}")
        saida.append(f"- {c['familia']}: " + "; ".join(partes))
    juntas = [c["familia"] for c in R["choques"] if not c["linha_propria"]]
    if juntas:
        saida.append(f"- só em memória e skills (contagem no JSON): {', '.join(juntas)}")
    return saida


def caber(linhas, cabe):
    """Encolhe a tabela para a tela; a soma do sempre carregado é feita antes, com todas as linhas."""
    excesso = len(linhas) - cabe
    if excesso <= 0:
        return linhas
    junta = sorted((l for l in linhas if l["item"].startswith("Skills (") and (l.get("parte_do_sempre") or 0) < PESO_SEMPRE), key=lambda l: (l["tokens"] or [0, 0])[1])
    if len(junta) > excesso:  # junta as menores numa linha só
        fora = {id(l) for l in junta[:excesso + 1]}
        t = [sum((l["tokens"] or [0, 0])[k] for l in junta[:excesso + 1]) for k in (0, 1)]
        quando = "sempre" if all(l["quando"] == "sempre" for l in junta[:excesso + 1]) else "—"
        return [l for l in linhas if id(l) not in fora] + [{"item": f"Mais {excesso + 1} origens pequenas de skills",
                                                            "quando": quando, "medida": "detalhe no JSON", "tokens": t}]
    leves = {id(l) for l in [l for l in linhas if not l["tokens"] and l["quando"] != "sempre"][-(excesso + 1):]}  # sem tokens: só no JSON
    resto = [l for l in linhas if id(l) not in leves]
    sobra = len(resto) - (cabe - 1)
    if sobra > 0:  # corta do fim, mas a linha que pesa um quarto ou mais do sempre carregado fica
        corta = {id(l) for l in [l for l in resto if (l.get("parte_do_sempre") or 0) < PESO_SEMPRE][-sobra:]}
        resto = [l for l in resto if id(l) not in corta]
    fora = [l for l in linhas if l not in resto]
    return resto + [{"item": f"Mais {len(fora)} linhas{'' if any(l['tokens'] for l in fora) else ' sem tokens'}", "quando": "—",
                     "medida": "detalhe no JSON", "tokens": None}]


def imprimir(R):
    regua = "bytes ÷ 4 (régua do Hermes)" if R["plataforma"] == "hermes" else "caracteres ÷ 4 a caracteres ÷ 2,2"
    cab = [f"Medição do que o agente carrega ({R['plataforma']}): {R['alvo']}",
           f"Estimativa lida dos arquivos; tokens por {regua}. Conferido com {CONFERIDO}.", "",
           "| O que entra | Quando | Tamanho | Tokens aprox. |", "|---|---|---|---|"]
    soma = [0, 0]
    for l in R["tabela"]:
        if l["tokens"] and l["quando"] == "sempre":
            soma = [soma[0] + l["tokens"][0], soma[1] + l["tokens"][1]]
    for l in R["tabela"]:  # parte de cada linha "sempre", pelo maior valor da faixa; vai também para o JSON
        if l["quando"] == "sempre":
            l["parte_do_sempre"] = round(l["tokens"][1] * 100 / soma[1]) if l["tokens"] and soma[1] else None
    pesa = lambda l: (l.get("parte_do_sempre") or 0) >= PESO_SEMPRE
    pistas, choq = linhas_pistas(R), linhas_choques(R)
    pesados = [f"{_curto(l['item'], 50)} ({l['parte_do_sempre']}%)" for l in R["tabela"] if pesa(l)]
    pistas += [f"- pesam um quarto ou mais do sempre carregado: {', '.join(pesados)}"] if pesados else []
    resto = ["", f"Sempre carregado, somado: {_tok(soma) or '0'} tokens (sem o texto fixo da plataforma e sem as ferramentas nativas).",
             "", f"Pistas para conferir (não são achados): {len(R['pistas'])}, por tipo; a lista completa está no JSON.", *pistas,
             "", f"Candidatos a choque (a mesma ação mandada e proibida): {qt(len(R['choques']), 'ação', 'ações')}; pares completos no JSON.", *choq,
             "", f"Diretivas (sempre, nunca, só, deve... e ordens diretas nos arquivos de instrução): {len(R['diretivas'])} linhas em {len({d['arquivo'] for d in R['diretivas']})} arquivos; "
                 "a lista com arquivo:linha está no JSON."]
    if R["nao_medido"]:
        resto += ["", "Não medido:", *[f"- {n}" for n in R["nao_medido"][:4]]]
        resto += [f"- mais {len(R['nao_medido']) - 4} no JSON"] if len(R["nao_medido"]) > 4 else []
    resto += ["", f"Número real: {R['numero_real']}"]
    linhas = caber(R["tabela"], max(6, TELA_MAX - len(cab) - len(resto) - 2))  # 2: a linha do JSON gravado
    parte = lambda l: f" ({l['parte_do_sempre']}% do sempre carregado)" if pesa(l) else ""
    tabela = [f"| {l['item']} | {l['quando']} | {l['medida']}{parte(l)} | {_tok(l['tokens'])} |" for l in linhas]
    print("\n".join(cab + tabela + resto))


def gravar_json(R, destino):
    destino = Path(destino)
    destino.parent.mkdir(parents=True, exist_ok=True)
    with open(destino, "w", encoding="utf-8") as f:
        json.dump(R, f, ensure_ascii=False, indent=1, default=str)
    print(f"\nDetalhe gravado em: {destino.resolve()}")


def comparar(antes, depois):
    a, b = ler_json(antes), ler_json(depois)
    print(f"Comparação ({a.get('plataforma')}): {a.get('medido_em')} → {b.get('medido_em')}\n")
    ra, rb = a.get("resumo", {}), b.get("resumo", {})
    mudou = 0
    for k in sorted(set(ra) | set(rb)):
        va, vb = ra.get(k), rb.get(k)
        if va != vb:
            mudou += 1
            dif = f" ({vb - va:+})" if isinstance(va, (int, float)) and isinstance(vb, (int, float)) else ""
            print(f"- {k}: {va if va is not None else 'não havia'} → {vb if vb is not None else 'sumiu'}{dif}")
    chave = lambda p: f"{p['tipo']}: {p['onde']}"
    pa, pb = {chave(p) for p in a.get("pistas", [])}, {chave(p) for p in b.get("pistas", [])}
    for p in sorted(pb - pa):
        print(f"+ pista nova: {p}")
    for p in sorted(pa - pb):
        print(f"- pista que sumiu: {p}")
    if not mudou and pa == pb:
        print("Nada mudou nas medidas.")

# ---------------------------------------------------------------- autoteste

def _escrever(p, texto):
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        f.write(texto)


def _montar(tmp):
    iscas = ["SEGREDO-ISCA-ENV", "SEGREDO-ISCA-AUTH", "SEGREDO-ISCA-TOKEN", "SEGREDO-ISCA-PRIVADO", "SEGREDO-ISCA-URL",
             "-100987654", "TEXTO-MEMORIA-ISCA", "TEXTO-SESSAO-ISCA", "PROMPT-GRAVADO-ISCA", "ROTINA-PROMPT-ISCA",
             "OUTRO-PERFIL-ISCA", "SEGREDO-ISCA-CLAUDEJSON", "VALOR-ENV-ISCA", "MCP-ENV-ISCA", "MEMORIA-CLAUDE-ISCA", "CANAL-TEXTO-ISCA",
             "CHAVE-FORA-DA-LISTA-ISCA"]
    P, casa = tmp / "perfil", tmp / "casa"
    _escrever(P / "config.yaml", f"""# perfil de mentira de uma clínica fictícia
terminal:
  cwd: {casa.as_posix()}
memory:
  extra_exemplo:
    memory_char_limit: 7
  apelido_interno: CHAVE-FORA-DA-LISTA-ISCA
  memory_char_limit: 120
  write_approval: false
skills:
  index_desc_limit: 60
  external_dirs:
  - {(casa / 'skills').as_posix()}
  - {(P / 'profiles' / 'outro' / 'skills').as_posix()}
  auto_load: [agenda-base, fantasma]
tools:
  tool_search:
    enabled: "off"
toolsets:
- hermes-telegram
mcp_servers:
  exemplo:
    url: https://isca.invalid/SEGREDO-ISCA-URL
plugins:
  enabled:
  - provedor-exemplo
approvals:
  mode: smart
  cron_mode: approve
telegram:
  channel_prompts:
    "-100987654": |
      CANAL-TEXTO-ISCA. Nunca envie anexo.
""")
    _escrever(P / "SOUL.md", "Você é o agente de agenda da Clínica Exemplo.\nNunca envie mensagem ao paciente sem aprovação.\n"
              "Paciente atual: {NOME_DO_PACIENTE}\n" + "x" * 600 + "\n"
              "Sempre grave o andamento em notas.md. Não use emoji.\n"
              "Ao fechar o atendimento, agende o retorno do paciente.\nCrie a ficha do paciente novo.\n")
    _escrever(P / "memories" / "MEMORY.md", "TEXTO-MEMORIA-ISCA: sempre envie o lembrete.\n§\n" + "fato antigo " * 20)
    _escrever(P / "memories" / "USER.md", "Prefere respostas curtas.")
    _escrever(P / ".env", "CHAVE=SEGREDO-ISCA-ENV")
    _escrever(P / "auth.json", '{"t": "SEGREDO-ISCA-AUTH"}')
    _escrever(P / "mcp-tokens" / "exemplo.json", '{"t": "SEGREDO-ISCA-TOKEN"}')
    _escrever(P / "privado" / "nota.md", "SEGREDO-ISCA-PRIVADO")
    _escrever(P / "profiles" / "outro" / "SOUL.md", "OUTRO-PERFIL-ISCA")
    _escrever(P / "profiles" / "outro" / "skills" / "isca" / "SKILL.md", "---\nname: isca-outro\ndescription: OUTRO-PERFIL-ISCA\n---\n")
    _escrever(P / "skills" / "agenda-base" / "SKILL.md", "---\nname: agenda-base\ndescription: Marca consultas.\n---\nCorpo curto. Nunca pague sem recibo.\n")
    _escrever(P / "skills" / ".archive" / "velha" / "SKILL.md", "---\nname: velha\ndescription: arquivada\n---\n")
    _escrever(P / "skills" / "extra" / "agenda-base" / "SKILL.md", "---\nname: agenda-base\ndescription: Cópia numa subpasta.\n---\n")
    _escrever(P / "skills" / "solta" / "SKILL.md", "Só corpo, sem frontmatter.\n")
    _escrever(P / "cache" / "mcp_schema_cache.json", json.dumps({"exemplo": {"fingerprint": "f", "tools": [{"name": "a"}, {"name": "b"}]}}))
    _escrever(P / "cron" / "jobs.json", json.dumps({"jobs": [{"name": "lembrete das consultas", "schedule": {"kind": "cron", "expr": "0 8 * * *"},
                                                               "schedule_display": "0 8 * * *", "enabled": True, "prompt": "ROTINA-PROMPT-ISCA"}]}))
    (casa / ".git").mkdir(parents=True)
    _escrever(casa / "AGENTS.md", "# Regras da casa\nSempre envie o resumo ao paciente por mensagem.\nManual em `docs/manual-inexistente.md`.\n"
              "Nunca grave dados de paciente.\nNunca agende retorno sem o paciente pedir.\n")
    _escrever(casa / "CLAUDE.md", "Arquivo que fica de fora no Hermes.\n")
    _escrever(casa / "skills" / "triagem" / "SKILL.md", "---\nname: triagem\ndescription: >-\n  Use quando o paciente pedir triagem " + "e detalhes " * 15 + "\n---\nNunca crie ficha nova. Sempre pague com recibo.\n")
    soul_t = (P / "SOUL.md").stat().st_mtime
    con = sqlite3.connect(P / "state.db")
    con.executescript("create table system_prompts(hash text primary key, prompt text not null);"
                      "create table sessions(id text primary key, source text not null, started_at real not null, ended_at real, "
                      "last_activity_at real, system_prompt text, system_prompt_hash text, input_tokens integer, cache_read_tokens integer, "
                      "cache_write_tokens integer); create table messages(id integer primary key, session_id text, content text, compacted integer);")
    con.execute("insert into system_prompts values ('h1', 'PROMPT-GRAVADO-ISCA')")
    con.execute("insert into sessions values ('s1', 'telegram', ?, null, ?, null, 'h1', 100, 50, 10)", (soul_t - 1000, soul_t + 1000))
    con.execute("insert into sessions values ('s2', 'telegram', ?, null, ?, null, 'h1', 100, 50, 10)", (soul_t + 10, soul_t + 20))
    con.execute("insert into messages values (1, 's1', 'TEXTO-SESSAO-ISCA', 0)")
    con.commit()
    con.close()
    U, J = tmp / "usuario" / ".claude", tmp / "projeto"
    _escrever(tmp / "usuario" / ".claude.json", '{"mcpServers": {"x": {"token": "SEGREDO-ISCA-CLAUDEJSON"}}}')
    _escrever(U / "CLAUDE.md", "Responda em português.\n@regras-extra.md\n")
    _escrever(U / "regras-extra.md", "Regras extras.\n@segundo.md\n")
    _escrever(U / "segundo.md", "Segundo nível de import.\n")
    _escrever(U / "settings.json", json.dumps({"env": {"CHAVE": "VALOR-ENV-ISCA"}, "enabledPlugins": {"kit@loja": True, "parado@loja": False},
                                               "hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [{"type": "command", "command": "x"}]}]}}))
    _escrever(U / "skills" / "longa" / "SKILL.md", "---\nname: longa\ndescription: " + "palavra " * 200 + "\n---\nCorpo para {CAMPO_DE_MODELO}.\n")
    _escrever(U / "skills" / "synced" / ".trash" / "velha" / "SKILL.md", "---\nname: velha\ndescription: Na lixeira.\n---\n")
    for i in range(15):  # muitas regras: a tela tem de caber em TELA_MAX linhas
        _escrever(U / "rules" / f"r{i:02}.md", f"Regra pequena {i}.\n")
    _escrever(U / "skills" / "manual" / "SKILL.md", "---\nname: manual\ndescription: Só com barra.\ndisable-model-invocation: true\n---\n")
    for nome in ("kit", "parado"):
        raiz = U / "plugins" / "cache" / nome
        _escrever(raiz / ".claude-plugin" / "plugin.json", json.dumps({"name": nome}))
        _escrever(raiz / "skills" / f"ajuda-{nome}" / "SKILL.md", f"---\nname: ajuda-{nome}\ndescription: Ajuda do {nome}.\n---\n")
        _escrever(raiz / "hooks" / "hooks.json", json.dumps({"hooks": {"SessionStart": [{"hooks": [{"type": "command", "command": "echo"}]}]}}))
    _escrever(U / "plugins" / "installed_plugins.json", json.dumps({"version": 2, "plugins": {
        "kit@loja": [{"scope": "user", "installPath": str(U / "plugins" / "cache" / "kit")}],
        "parado@loja": [{"scope": "user", "installPath": str(U / "plugins" / "cache" / "parado")}]}}))
    mem = U / "projects" / re.sub(r"[^A-Za-z0-9]", "-", str(J.resolve())) / "memory"
    _escrever(mem / "MEMORY.md", "- [Preferências](preferencias.md) — MEMORIA-CLAUDE-ISCA: nunca apague arquivos\n- [Sumiu](sumiu.md)\n")
    _escrever(mem / "preferencias.md", "detalhe")
    _escrever(J / "CLAUDE.md", "# Projeto da clínica\nNunca faça commit e push sem pedir.\nVeja `docs/nao-existe.md`.\nCliente: {NOME_DO_CLIENTE}\n"
              "Nunca apague a pasta docs.\nSempre crie um ramo novo. Nunca crie tag.\nProibido: pagar sem nota fiscal.\n"
              "Não são caminhos: `//cdn.exemplo/x.js` `/api/v1/dados.json` `America/Sao_Paulo` `dono/repositorio` "
              "`memoria/diario/AAAA-MM-DD.md` `../fora/x.md` `https://exemplo.invalid/a.md` `docs/existe.md` `pasta com espaço/x.md`.\n"
              "Pasta citada: `pasta-inexistente/`.\n")
    _escrever(J / "docs" / "existe.md", "existe")
    _escrever(J / "AGENTS.md", "# Projeto\nSempre faça commit e push ao terminar.\n")
    _escrever(J / ".claude" / "rules" / "geral.md", "Use datas absolutas.\nSempre apague os temporários ao terminar. Não use emoji.\n")
    _escrever(J / ".claude" / "rules" / "py.md", "---\npaths:\n  - \"**/*.py\"\n---\nRegra de Python.\n")
    _escrever(J / ".claude" / "skills" / "longa" / "SKILL.md", "---\nname: longa\ndescription: Cópia do projeto.\n---\n")
    _escrever(J / "sub" / "CLAUDE.md", "Regras da subpasta. Veja `docs/existe.md`. Campo {CAMPO_DA_SUBPASTA}.\n")
    _escrever(J / "privado" / "CLAUDE.md", "SEGREDO-ISCA-PRIVADO")
    _escrever(J / ".env", "X=SEGREDO-ISCA-ENV")
    _escrever(J / ".mcp.json", json.dumps({"mcpServers": {"busca": {"command": "x", "env": {"T": "MCP-ENV-ISCA"}}}}))
    return iscas


def autoteste():
    global _HOME, _LIMITE
    falhas, ok = [], 0
    with tempfile.TemporaryDirectory() as t:
        tmp = Path(t).resolve()
        _LIMITE, _HOME = tmp, tmp / "usuario"
        iscas = _montar(tmp)
        abertos, original = [], builtins.open

        def espiao(arq, *a, **k):
            abertos.append(str(arq))
            return original(arq, *a, **k)

        saida, S = io.StringIO(), tmp / "saida"
        builtins.open = espiao
        try:
            with contextlib.redirect_stdout(saida):
                h = executar("hermes", tmp / "perfil", None, S / "h1.json")
                c = executar("claude", tmp / "projeto", tmp / "usuario" / ".claude", S / "c1.json")
                with original(tmp / "perfil" / "SOUL.md", "a", encoding="utf-8") as f:
                    f.write("Linha nova.\n")
                with original(tmp / "perfil" / "cron" / "jobs.json", "w", encoding="utf-8") as f:
                    f.write("{quebrado")
                h2 = executar("hermes", tmp / "perfil", None, S / "h2.json")
                comparar(S / "h1.json", S / "h2.json")
        finally:
            builtins.open = original
        texto = saida.getvalue() + "".join(ler(p) for p in sorted(S.glob("*.json")))

        def confere(nome, cond):
            nonlocal ok
            if callable(cond):
                try:
                    cond = cond()
                except Exception:
                    cond = False
            ok += bool(cond)
            if not cond:
                falhas.append(nome)

        tem = lambda R, tipo, onde="", txt="": any(tipo in p["tipo"] and onde in p["onde"] and txt in p["texto"] for p in R["pistas"])
        choque = lambda R, fam, a, b: any(x["familia"] == fam and any(a in m for m in x["manda"]) and any(b in m for m in x["proibe"]) for x in R["choques"])
        linhas_h = " ".join(l["item"] + " " + l["medida"] for l in h["tabela"])
        linhas_c = " ".join(l["item"] + " " + l["medida"] for l in c["tabela"])
        confere("hermes: campo sem preencher no SOUL.md", tem(h, "campo sem preencher", "SOUL.md"))
        confere("hermes: caminho quebrado no AGENTS.md", tem(h, "caminho citado", "AGENTS.md", "manual-inexistente"))
        confere("hermes: choque enviar entre AGENTS.md e SOUL.md", choque(h, "enviar", "AGENTS.md", "SOUL.md"))
        confere("hermes: descrição de skill acima do limite", tem(h, "descrição de skill cortada", "triagem"))
        confere("hermes: CLAUDE.md fica de fora", tem(h, "fica de fora", "CLAUDE.md"))
        confere("hermes: skill fixada que não existe", tem(h, "caminho citado", "auto_load", "fantasma"))
        confere("hermes: memória acima do teto", tem(h, "memória acima do teto", "MEMORY.md"))
        confere("hermes: linha muito longa", tem(h, "linha muito longa", "SOUL.md"))
        confere("hermes: sessão suspeita no state.db", h["detalhe"].get("historico", {}).get("sessoes_suspeitas") == 1)
        confere("hermes: rotina lida", len(h["detalhe"].get("rotinas", [])) == 1)
        confere("hermes: MCP em cache", h["detalhe"].get("ferramentas", {}).get("mcp_em_cache") == {"exemplo": 2})
        confere("hermes: mensagem fixa de canal medida", "Mensagens fixas por canal (telegram)" in linhas_h)
        confere("hermes: skill de outro perfil não lida", "isca-outro" not in json.dumps(h, default=str))
        confere("hermes: memória vira diretiva sem texto", any(d["arquivo"] == "memories/MEMORY.md" and "texto" not in d for d in h["diretivas"]))
        confere("hermes: falha numa medição vira 'não medido' e o resto segue",
                any(n.startswith("rotinas") for n in h2["nao_medido"]) and h2["resumo"].get("tokens: Instruções fixas: SOUL.md"))
        confere("comparar mostra a mudança do SOUL.md", "SOUL.md:" in saida.getvalue().split("Comparação")[-1])
        confere("claude: AGENTS.md fica de fora", tem(c, "fica de fora", "AGENTS.md"))
        confere("claude: choque commit e push", choque(c, "commit e push", "AGENTS.md", "CLAUDE.md"))
        confere("claude: descrição acima de 1.536", tem(c, "descrição de skill cortada", "longa"))
        confere("claude: skill com nome repetido", tem(c, "nome repetido", "longa"))
        confere("claude: campo sem preencher", tem(c, "campo sem preencher", "CLAUDE.md"))
        confere("claude: caminho quebrado", tem(c, "caminho citado", "CLAUDE.md", "docs/nao-existe.md"))
        confere("claude: imports em cadeia", "segundo.md (import @)" in linhas_c and "regras-extra.md (import @)" in linhas_c)
        confere("claude: regra sem caminho sempre, com caminho sob demanda", "rules/geral.md" in linhas_c and "Regras com caminho" in linhas_c)
        confere("claude: CLAUDE.md de subpasta sob demanda, privado de fora", "sub/CLAUDE.md" in linhas_c and "privado" not in linhas_c)
        confere("claude: hooks do usuário e do plugin ativo", "PreToolUse 1" in linhas_c and "SessionStart 1 (plugin kit)" in linhas_c)
        confere("claude: plugin desligado fica de fora", "ajuda-parado" not in json.dumps(c, default=str))
        confere("claude: MCP do projeto", "busca" in linhas_c)
        confere("claude: link da memória para tópico que não existe", tem(c, "caminho citado", "MEMORY.md:2"))
        confere("claude: skill só com barra não entra", any(s["nome"] == "manual" and not s["entra_na_lista"] for s in c["detalhe"]["skills"]["lista"]))
        # rodadas novas (validação de 2026-12-12)
        tela = saida.getvalue()
        rodadas = [x for x in re.split(r"(?=Medição do que o agente carrega|Comparação \()", tela) if x.startswith("Medição")]
        linha_de = lambda r, tipo: [l for l in r.splitlines() if l.startswith(f"- {tipo}:")]
        dir_ = lambda R, arq, fam: [d for d in R["diretivas"] if d["arquivo"] == arq and fam in d.get("sinais", {})]
        choq = lambda R, fam: next(x for x in R["choques"] if x["familia"] == fam)
        confere("S1: frase que manda e frase que nega outra coisa na mesma linha: manda",
                lambda: [d["sinais"]["gravar"] for d in dir_(h, "SOUL.md", "gravar")] == [["manda"]])
        confere("S1: choque gravar entre SOUL.md (manda) e AGENTS.md (proíbe)",
                lambda: any(p["manda"]["arquivo"] == "SOUL.md" and p["proibe"]["arquivo"] == "AGENTS.md" for p in choq(h, "gravar")["entre_sempre_carregados"]))
        confere("S10: ordem direta, sem sempre nem deve, conta como manda (agendar: SOUL.md x AGENTS.md)",
                lambda: any(p["manda"]["arquivo"] == "SOUL.md" and p["proibe"]["arquivo"] == "AGENTS.md" for p in choq(h, "agendar")["entre_sempre_carregados"]))
        confere("S1: choque apagar entre regra (manda) e CLAUDE.md (proíbe)",
                lambda: any(p["manda"]["arquivo"] == ".claude/rules/geral.md" and p["proibe"]["arquivo"] == "CLAUDE.md" for p in choq(c, "apagar")["entre_sempre_carregados"]))
        confere("S1: a mesma linha entra nos dois lados (criar)",
                lambda: any(x["arquivo"] == "CLAUDE.md" and set(x["manda"]) & set(x["proibe"]) for x in choq(c, "criar")["mesmo_arquivo"]))
        confere("S1: rótulo com dois-pontos vale para a frase seguinte", lambda: [d["sinais"]["pagar"] for d in dir_(c, "CLAUDE.md", "pagar")] == [["proíbe"]])
        confere("S2: pista com tipo, arquivo, linha e sempre_carregado",
                lambda: all({"tipo", "arquivo", "linha", "sempre_carregado"} <= set(p) for p in h["pistas"] + c["pistas"]))
        confere("S2: uma linha por tipo de pista, na ordem combinada",
                lambda: all(len(linha_de(r, t)) <= 1 for r in rodadas for t in ORDEM_PISTAS) and all(
                    [i for i, t in enumerate(ORDEM_PISTAS) if linha_de(r, t)] ==
                    sorted([i for i, t in enumerate(ORDEM_PISTAS) if linha_de(r, t)], key=lambda i: r.index(f"- {ORDEM_PISTAS[i]}:")) for r in rodadas))
        confere("S2: dentro do tipo, sempre carregado primeiro (AGENTS.md antes de config.yaml)",
                lambda: linha_de(rodadas[0], "caminho citado que não existe")[0].index("AGENTS.md") < linha_de(rodadas[0], "caminho citado que não existe")[0].index("auto_load"))
        falsos = ["//cdn.exemplo/x.js", "/api/v1/dados.json", "America/Sao_Paulo", "dono/repositorio", "memoria/diario/AAAA-MM-DD.md",
                  "../fora/x.md", "https://exemplo.invalid/a.md", "docs/existe.md", "pasta com espaço/x.md"]
        confere("S3: URL, rota, fuso, dono/repo, marcador, '..', espaço e caminho que existe não viram pista",
                lambda: not [p for p in c["pistas"] if p["tipo"] == "caminho citado que não existe" and p["texto"] in falsos])
        confere("S3: pasta citada terminada em barra que não existe vira pista", lambda: tem(c, "caminho citado", "CLAUDE.md", "pasta-inexistente/"))
        confere("S4: campo sem preencher de skill só como contagem na tela",
                lambda: tem(c, "campo sem preencher", "skill longa") and "skill longa" not in linha_de(rodadas[1], "campo sem preencher")[0]
                and "1 em skills" in linha_de(rodadas[1], "campo sem preencher")[0])
        confere("S4: campo de arquivo sempre carregado antes do de subpasta",
                lambda: linha_de(rodadas[1], "campo sem preencher")[0].index("CLAUDE.md:4") < linha_de(rodadas[1], "campo sem preencher")[0].index("sub/CLAUDE.md"))
        confere("S5: mesmo nome em pastas diferentes da mesma origem", lambda: tem(h, "nome repetido", "agenda-base", "extra/agenda-base"))
        confere("S6: SKILL.md achados, na conta e ignorados com motivo (hermes)",
                lambda: "ignorados (sem nome 1, repetida 1, escondida 1)" in linhas_h and h["resumo"]["SKILL.md achados"] == 5)
        confere("S6: idem no claude (repetida e lixeira)", lambda: "repetida 1, escondida 1" in linhas_c)
        confere("S7: ajuda descreve os quatro usos com exemplo",
                lambda: all(x in parser().format_help() for x in ("hermes C:/", "claude C:/", "comparar antes.json depois.json", "inventario.py --autoteste")))
        confere("S8: choque enviar com o par entre sempre carregados e a memória só contada",
                lambda: any(p["manda"]["arquivo"] == "AGENTS.md" and p["proibe"]["arquivo"] == "SOUL.md" for p in choq(h, "enviar")["entre_sempre_carregados"])
                and choq(h, "enviar")["memoria"]["manda"] == 1 and "TEXTO-MEMORIA" not in json.dumps(h["choques"]))
        confere("S8: na tela, o par entre sempre carregados vem antes da memória",
                lambda: (lambda l: l.index("AGENTS.md manda") < l.index("memória ou canal:"))(linha_de(rodadas[0], "enviar")[0]))
        confere("S8: par com arquivo que fica de fora vai para outros pares (commit e push)",
                lambda: choq(c, "commit e push")["outros_pares"] and not choq(c, "commit e push")["entre_sempre_carregados"])
        confere("S9: cada saída na tela cabe em TELA_MAX linhas", lambda: len(rodadas) == 3 and all(len(r.rstrip("\n").splitlines()) <= TELA_MAX for r in rodadas))
        confere("S9: linhas com tokens sempre carregados continuam na tela (SOUL.md)", lambda: "| Instruções fixas: SOUL.md | sempre" in rodadas[0])
        confere("S9: a soma na tela conta também as linhas juntadas",
                lambda: "Mais " in rodadas[1] and f"somado: {_tok([sum(l['tokens'][k] for l in c['tabela'] if l['tokens'] and l['quando'] == 'sempre') for k in (0, 1)])} tokens" in rodadas[1])
        cfg_txt = ler(tmp / "perfil" / "config.yaml").splitlines()
        nlin = lambda txt: cfg_txt.index(txt) + 1
        cl = h["detalhe"].get("config_linhas", {})
        confere("S11: linha da chave pela indentação (filho direto, neto, três níveis, ausente)",
                lambda: [linha_da_chave("a:\n  b:\n    c: 1\n  # c: 0\n  c: 2\nc: 3\n", k) for k in ("a.c", "a.b.c", "c", "a.x", "b")] == [5, 3, 6, None, None])
        confere("S11: config_linhas acha o filho direto, não o neto com o mesmo nome",
                lambda: cl["memory.memory_char_limit"] == nlin("  memory_char_limit: 120") and cl["tools.tool_search.enabled"] == nlin('    enabled: "off"'))
        confere("S11: célula da tabela traz (config.yaml:N)",
                lambda: f"120 caracteres (config.yaml:{nlin('  memory_char_limit: 120')})" in linhas_h
                and f"pasta de trabalho (config.yaml:{nlin('terminal:') + 1})" in linhas_h and f"smart (config.yaml:{nlin('  mode: smart')})" in linhas_h)
        confere("S11: chave ausente diz 'padrão; chave ausente'",
                lambda: "skills sem aprovação (padrão; chave ausente)" in linhas_h and "ligada (padrão; chave ausente)" in linhas_h)
        confere("S11: chave fora da lista não entra em config_linhas", lambda: not [k for k in cl if k not in PERMITIDAS] and cl)
        sempre_de = lambda R: [l for l in R["tabela"] if l["quando"] == "sempre"]
        soul = next(l for l in h["tabela"] if l["item"] == "Instruções fixas: SOUL.md")
        confere("S12: parte_do_sempre em toda linha 'sempre' do JSON",
                lambda: all("parte_do_sempre" in l for f in ("h1", "c1") for l in sempre_de(json.loads(ler(S / f"{f}.json")))))
        confere("S12: parte calculada pelo maior valor da faixa",
                lambda: soul["parte_do_sempre"] == round(soul["tokens"][1] * 100 / sum(l["tokens"][1] for l in sempre_de(h) if l["tokens"])))
        confere("S12: na tela, (N% do sempre carregado) só nas linhas de 25% ou mais",
                lambda: all((f"({l['parte_do_sempre']}% do sempre carregado)" in rodadas[0]) == (l["parte_do_sempre"] >= PESO_SEMPRE)
                            for l in sempre_de(h) if l["parte_do_sempre"] is not None) and soul["parte_do_sempre"] >= PESO_SEMPRE)
        confere("S12: linha que pesa um quarto ou mais fica na tela mesmo com a tabela encolhida (Skills do usuário)",
                lambda: all(f"| {l['item']} | sempre | {l['medida']} ({l['parte_do_sempre']}% do sempre carregado)" in r
                            for R, r in ((h, rodadas[0]), (c, rodadas[1])) for l in sempre_de(R) if (l["parte_do_sempre"] or 0) >= PESO_SEMPRE)
                and "Skills (usuário)" in linha_de(rodadas[1], "pesam um quarto ou mais do sempre carregado")[0])
        confere("S12: linha nas pistas com os itens que pesam um quarto ou mais",
                lambda: "SOUL.md" in linha_de(rodadas[0], "pesam um quarto ou mais do sempre carregado")[0])
        n_crie = ler(tmp / "perfil" / "SOUL.md").splitlines().index("Crie a ficha do paciente novo.") + 1
        confere("S13: família só em memória e skills fica na linha juntada (pagar)",
                lambda: not linha_de(rodadas[0], "pagar") and "pagar" in linha_de(rodadas[0], "só em memória e skills (contagem no JSON)")[0]
                and choq(h, "pagar")["skills"] == {"manda": 1, "proibe": 1} and not choq(h, "pagar")["linha_propria"])
        confere("S13: instruções mandam e skill proíbe aparece na linha da família (criar)",
                lambda: linha_de(rodadas[0], "criar") == [f"- criar: instruções mandam (SOUL.md:{n_crie}); skills proíbem 1"])
        confere("nenhum arquivo protegido foi aberto", not [a for a in abertos if proibido(a)])
        confere("nenhuma isca aparece na saída nem no JSON", not [i for i in iscas if i in texto])
        _LIMITE, _HOME = None, Path.home()
    print(f"Autoteste: {ok} de {ok + len(falhas)} conferências passaram.")
    for f in falhas:
        print(f"- FALHOU: {f}")
    return 0 if not falhas else 1

# ---------------------------------------------------------------- entrada

def executar(plataforma, alvo, usuario, destino_json):
    R = medir_hermes(alvo) if plataforma == "hermes" else medir_claude(alvo, usuario)
    imprimir(R)
    if destino_json:
        gravar_json(R, destino_json)
    return R


AJUDA = """usos:
  hermes     mede um perfil do Hermes (SOUL.md, arquivo do projeto, memória, skills, ferramentas, rotinas, histórico)
             python -I inventario.py hermes C:/caminho/do/perfil --json C:/temp/medida.json
  claude     mede um projeto do Claude Code (CLAUDE.md, regras, AGENTS.md, memória, skills, plugins, hooks, MCP)
             python -I inventario.py claude C:/caminho/do/projeto --usuario C:/Users/voce/.claude --json C:/temp/medida.json
  comparar   mostra o que mudou entre duas medições (antes e depois de uma correção)
             python -I inventario.py comparar antes.json depois.json
  --autoteste  monta um perfil e um projeto de mentira com defeitos plantados e confere que cada um é achado
             python -I inventario.py --autoteste

Só leitura. O JSON não pode ficar dentro da pasta medida. Os números são estimativas; o real vem da plataforma."""


def parser():
    ap = argparse.ArgumentParser(description="Medição do que o agente carrega (só leitura).", epilog=AJUDA,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("comando", nargs="?", choices=["hermes", "claude", "comparar"], help="o que medir (veja os usos abaixo)")
    ap.add_argument("caminhos", nargs="*", help="a pasta medida, ou os dois JSON no comparar")
    ap.add_argument("--usuario", help="pasta ~/.claude (padrão: a do usuário atual)")
    ap.add_argument("--json", help="arquivo onde gravar o detalhe (fora da pasta medida)")
    ap.add_argument("--autoteste", action="store_true", help="roda o teste com pastas de mentira")
    return ap


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    ap = parser()
    a = ap.parse_args()
    if a.autoteste:
        return autoteste()
    if a.comando == "comparar":
        if len(a.caminhos) != 2 or not all(Path(p).is_file() for p in a.caminhos):
            ap.error("comparar pede dois arquivos JSON que existam")
        comparar(*a.caminhos)
        return 0
    if not a.comando or len(a.caminhos) != 1 or not Path(a.caminhos[0]).is_dir():
        ap.error("diga a plataforma (hermes ou claude) e uma pasta que exista")
    alvo = Path(a.caminhos[0]).resolve()
    if a.json and dentro(Path(a.json).resolve().parent, alvo):
        ap.error("o JSON não pode ficar dentro da pasta medida: a medição é só leitura")
    usuario = Path(a.usuario).resolve() if a.usuario else _HOME / ".claude"
    executar(a.comando, alvo, usuario, a.json)
    return 0


if __name__ == "__main__":
    sys.exit(main())
