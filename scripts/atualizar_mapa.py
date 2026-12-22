#!/usr/bin/env python3
"""Atualiza o index.html com os secretários escolares da folha do Portal da Transparência.

Uso:
  python3 scripts/atualizar_mapa.py                    baixa a folha mais recente publicada
  python3 scripts/atualizar_mapa.py --ano 2026 --mes 11
  python3 scripts/atualizar_mapa.py --arquivo folha.json
Acrescente --conferir para só mostrar o resultado, sem gravar.

Depois compara a folha com a aba SECRETÁRIOS da planilha da SEDUCE e marca as divergências nos dois
sentidos. A planilha é baixada do Google (ou lida de --planilha arquivo.csv); se não abrir, vale a
última cópia, em dados/planilha_secretarios.csv.

O portal corta o nome do local em 50 letras, então quatro EMETIs "Professor(a) ..." ficam iguais na
folha. Nesses casos a unidade é decidida pela planilha ou pela lotação que o mapa já tinha. Se sobrar
alguém sem unidade definida, nada é gravado (a não ser com --aceitar-pendencias).

Na primeira execução de cada mês, também baixa do SIGEDUC os alunos de cada escola e recalcula o porte
(ver alunos_sigeduc.py). Nas outras, reaproveita dados/alunos_sigeduc.json; --alunos força baixar de novo.
"""
import argparse, collections, csv, datetime, difflib, io, json, pathlib, re, sys, unicodedata, urllib.request

import alunos_sigeduc

API = "https://seceducacaopetrolina-pe.portaltp.com.br/api/transparencia.asmx/json_servidores?ano={}&mes={}"
HTML = pathlib.Path(__file__).resolve().parent.parent / "index.html"
PLANILHA = ("https://docs.google.com/spreadsheets/d/1YjXldEGGFSdJz9C9V46hLwXjVNF6fZK3_XpVG6FACuM"
            "/gviz/tq?tqx=out:csv&headers=0&sheet=SECRET%C3%81RIOS")
COPIA = HTML.parent / "dados" / "planilha_secretarios.csv"
MOVS = HTML.parent / "dados" / "movimentacoes.json"
MINIMO_VINCULOS, MINIMO_SECRETARIOS = 5000, 120  # abaixo disso a folha está incompleta
DESLIGADO = {"demitido", "aposentado", "falecido", "exonerado", "rescindido"}
EM_EXERCICIO = {"ativo", "funcionario de ferias"}
# Locais da folha cujo nome não lembra o nome atual da unidade: trecho do local -> INEP
APELIDOS = {
    "nova geracao": "26181525", "n 10": "26193574", "nossa maria auxiliadora": "26181568",
    "caic": "26033984", "eugenia ferreira": "26180421", "joana isaias": "26190125",
    "izabel cristina": "26187280", "ana leopoldina": "26413795", "rita luzia": "26190630",
}
GENERICAS = set("""escola esc municipal mun creche nossa infancia mais emeiti emeti cmei proinfancia pro unidade
    de da do das dos e em a o educacao tempo integral prof professor professora profa dr doutor dona cons antiga antes centro""".split())


def norm(s):
    s = unicodedata.normalize("NFD", str(s or "")).encode("ascii", "ignore").decode().lower()
    return " ".join(re.sub(r"[^a-z0-9]+", " ", s).split())


def titulo(s):
    return " ".join(p if p in ("de", "da", "do", "das", "dos", "e") else p.capitalize() for p in s.lower().split())


def mesma_pessoa(a, b):
    a, b = norm(a), norm(b)
    if not a or not b:
        return False
    ta, tb = set(a.split()), set(b.split())
    menor = min(len(ta), len(tb))
    return a == b or (menor >= 3 and len(ta & tb) >= menor and a.split()[0] == b.split()[0]) \
        or difflib.SequenceMatcher(None, a, b).ratio() >= .9


def ler_json(texto):
    # A API devolve o JSON puro ou dentro de <string>…</string>
    texto = texto.replace("&quot;", '"').replace("&amp;", "&") if "[{&quot;" in texto else texto
    ini = texto.find("[{")
    return json.JSONDecoder().raw_decode(texto[ini:])[0] if ini >= 0 else []


def baixar(ano, mes):
    req = urllib.request.Request(API.format(ano, mes), headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=300) as r:
        return ler_json(r.read().decode("utf-8", "replace"))


def ler_planilha(texto):
    """Devolve (data de atualização, [(inep, unidade, nome)]) da aba SECRETÁRIOS."""
    linhas = list(csv.reader(io.StringIO(texto)))
    data = re.search(r"atualizados em:?\s*(\d{2})\.(\d{2})\.(\d{4})", texto)
    data = "-".join(reversed(data.groups())) if data else ""
    regs = [(l[1].strip(), " ".join(l[3].split()), " ".join(l[4].split()))
            for l in linhas if len(l) >= 5 and l[0].strip().isdigit() and l[3].strip() and l[4].strip()]
    if len(regs) < MINIMO_SECRETARIOS:
        raise ValueError(f"só {len(regs)} secretários na planilha")
    return data, regs


def planilha(arquivo):
    if arquivo:
        return ler_planilha(pathlib.Path(arquivo).read_text(encoding="utf-8")) + (True,)
    try:
        texto = ""
        # O cabeçalho vai à parte: na consulta inteira o Google descarta o texto da coluna de números
        for trecho in ("&range=A1:F4", ""):
            req = urllib.request.Request(PLANILHA + trecho, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=60) as r:
                texto += r.read().decode("utf-8", "replace") + "\n"
        return ler_planilha(texto) + (True,)
    except (OSError, ValueError) as e:
        print(f"ATENÇÃO: a planilha não abriu ({e}). Usando a última cópia salva.")
        return ler_planilha(COPIA.read_text(encoding="utf-8")) + (False,)


def por_unidade(regs, unidades):
    """Liga cada linha da planilha a uma unidade: primeiro pelo INEP, depois pelo nome."""
    ineps = {u["i"]: u for u in unidades if u["i"]}
    lista, soltas = {}, []
    for inep, unidade, nome in regs:
        u = ineps.get(inep)
        if not u:
            cand = [c for c in candidatas(unidade, unidades)] if norm(unidade).split()[0] != "assessoria" else []
            u = cand[0] if len(cand) == 1 else None
        if u:
            lista[id(u)] = nome
        else:
            soltas.append(f"{nome} em \"{unidade}\"")
    return lista, soltas


def mesma_na_unidade(a, b):
    """Na mesma unidade basta o primeiro nome e um sobrenome: a planilha às vezes traz o nome antigo."""
    ta, tb = norm(a).split(), norm(b).split()
    return mesma_pessoa(a, b) or (ta[:1] == tb[:1] and bool((set(ta[1:]) & set(tb[1:])) - {"de", "da", "do", "das", "dos", "e"}))


def situacao_na_folha(nome, folha):
    regs = [x for x in folha if norm(x["nome"]) == norm(nome)]
    if not regs:
        return "não aparece na folha"
    ativos = [x for x in regs if not x.get("data_demissao") and norm(x["situacao"]) not in DESLIGADO]
    if not ativos:
        return "aparece na folha como desligado(a)"
    if any(norm(x["cargo"]) == "secretario a escolar" for x in ativos):
        return "aparece na folha como secretário(a) em outro local"
    return "aparece na folha em outro cargo, não como secretário(a)"


def eh_secretario(x):
    return norm(x["cargo"]) == "secretario a escolar"


def movimentacoes(folhas, unidades):
    """O que mudou com cada secretário, seguindo a pessoa folha a folha (da mais antiga à mais nova).

    Tipos: entrada, saida (desligamento), cargo (passou a outro cargo), unidade (x = unidade de origem),
    fora (foi para a SEDUCE), afastado (início da licença), retorno, sumiu (saiu da folha sem explicação)
    e base (já estava na unidade na primeira folha comparada). Datas completas vêm de
    admissão e desligamento; quando a folha não traz o dia, vale o mês em que a mudança apareceu."""
    lugares, estado, movs = {}, {}, {}
    grafia = {norm(n): n for u in unidades for n in (u["sec"] + "; " + u.get("pl", "")).split("; ") if n}
    # a lotação atual do mapa resolve os locais que o portal corta
    atual = {norm(n): u["n"] for u in unidades for n in u["sec"].split("; ") if n}

    def periodo(folha):
        return f"{int(folha[0]['ano'])}-{int(folha[0]['mes']):02d}"

    def unidade(x):
        local = x["local"]
        if local not in lugares:
            c = candidatas(re.sub(r"^(CNI|UNIDADE) ", "CRECHE NOSSA INFANCIA ", str(local or "")), unidades)
            lugares[local] = c[0]["n"] if len(c) == 1 else ""
        return lugares[local] or ("SEDUCE" if fora_de_escola(local) else atual.get(norm(x["nome"]), ""))

    def pessoa(x):
        # primeiro nome + CPF mascarado: não se perde quando a pessoa muda de sobrenome
        return norm(x["nome"]).split()[0], x["documento"]

    def ativo(x):
        return not x.get("data_demissao") and norm(x["situacao"]) not in DESLIGADO

    def anotar(data, tipo, x, un, extra=""):
        if un and un != "SEDUCE":
            movs[tipo, pessoa(x), un] = {"d": data, "t": tipo, "n": grafia.get(norm(x["nome"])) or titulo(x["nome"]),
                                         "u": un, "x": extra}

    inicio = periodo(folhas[0])
    outros_antes = set()
    for k, folha in enumerate(folhas):
        mes = periodo(folha)
        secs, outros = {}, {}
        for x in folha:
            if eh_secretario(x):
                if pessoa(x) not in secs or ativo(x):
                    secs[pessoa(x)] = x
            elif ativo(x):
                outros[pessoa(x)] = x
        for ch, x in secs.items():
            e, un = estado.get(ch), unidade(x)
            if not ativo(x):
                if not (e and e["fim"]):
                    anotar(str(x["data_demissao"] or mes)[:10], "saida", x, un or (e["un"] if e else ""))
                estado[ch] = {"un": un, "af": False, "fim": True, "x": x}
                continue
            af = norm(x["situacao"]) not in EM_EXERCICIO
            if af and e and not e["fim"] and ch in outros and ch not in outros_antes:
                adm = str(outros[ch]["data_admissao"] or "")[:10]
                anotar(adm if adm[:7] >= inicio else mes, "cargo", x, un or e["un"], outros[ch]["cargo"])
                estado[ch] = {"un": un, "af": False, "fim": True, "x": x}
                continue
            if e and e["fim"] and af:
                continue
            if k and (not e or e["fim"]):
                adm = str(x["data_admissao"] or "")[:10]
                anotar(adm if adm[:7] >= inicio else mes, "entrada", x, un)
            elif e:
                if un and e["un"] and un != e["un"]:
                    if un == "SEDUCE":
                        anotar(mes, "fora", x, e["un"], un)
                    else:
                        anotar(mes, "unidade", x, un, e["un"])
                if e["af"] and not af or e.get("fora") and not af:
                    anotar(mes, "retorno", x, un)
            if not k:
                anotar(mes, "base", x, un)
            if af and not (e and e["af"]):
                anotar(mes, "afastado", x, un, "" if k else "antes")
            estado[ch] = {"un": un or (e["un"] if e else ""), "af": af, "fim": False, "x": x}
        for ch, e in estado.items():
            if ch in secs or e["fim"] or e.get("fora"):
                continue
            if ch in outros and ch not in outros_antes:
                adm = str(outros[ch]["data_admissao"] or "")[:10]
                anotar(adm if adm[:7] >= inicio else mes, "cargo", e["x"], e["un"], outros[ch]["cargo"])
                e["fim"] = True
            else:
                e["fora"] = True  # de licença sem remuneração a pessoa some da folha, mas continua dona da vaga
                if not e["af"]:
                    anotar(mes, "sumiu", e["x"], e["un"])
        outros_antes = set(outros)
    return list(movs.values())


def anteriores(ano, mes, quantas):
    folhas = []
    for _ in range(quantas):
        ano, mes = (ano, mes - 1) if mes > 1 else (ano - 1, 12)
        folha = baixar(ano, mes)
        if len(folha) < MINIMO_VINCULOS:
            break
        folhas.insert(0, folha)
    return folhas


def juntar(antigas, novas):
    """Mantém o histórico já publicado e troca o que a folha nova corrigiu.

    O repositório é público: de afastamentos só fica o que está em curso, nunca os já encerrados."""
    if antigas:  # a primeira folha da janela não é o começo do histórico
        novas = [m for m in novas if m["t"] != "base" and m["x"] != "antes"]
    todas = {(m["t"], norm(m["n"]), m["u"]): m for m in antigas + novas}
    fim = {}
    for m in todas.values():
        if m["t"] in ("retorno", "saida", "cargo"):
            fim[norm(m["n"])] = max(fim.get(norm(m["n"]), ""), m["d"])
    fica = [m for m in todas.values() if m["t"] != "retorno"
            and not (m["t"] == "afastado" and fim.get(norm(m["n"]), "") >= m["d"])]
    return sorted(fica, key=lambda m: (m["d"], m["n"]), reverse=True)


def situacao_das_vagas(movs, unidades):
    """Usa o histórico para dizer o que aconteceu com quem ocupava a vaga.

    Desligamento, mudança de cargo ou ida para outra unidade abrem a vaga, mesmo que a planilha ainda traga
    o nome. Quem foi para a SEDUCE segue titular do cargo: a unidade fica sem secretário, mas a vaga não
    é dada como aberta. Quem sumiu da folha durante uma licença conta como afastado. Quem sumiu sem explicação
    continua como divergência. vg/vn/vt/vc: data, nome, tipo e detalhe da saída."""
    for u in unidades:
        u["vg"], u["vn"], u["vt"], u["vc"] = "", "", "", ""
        saidas = [(m["d"], m["n"], m["t"], m["u"] if m["t"] == "unidade" else m["x"]) for m in movs
                  if (m["t"] in ("saida", "cargo", "fora") and m["u"] == u["n"]) or (m["t"] == "unidade" and m["x"] == u["n"])]
        if u["pl"]:
            saidas = [v for v in saidas if mesma_na_unidade(u["pl"], v[1])]
        licenca = [m for m in movs if m["t"] == "afastado" and m["u"] == u["n"] and mesma_na_unidade(u["pl"], m["n"])]
        if u["sec"]:
            # nomes diferentes, mas o histórico mostra que a pessoa da planilha já saiu: a folha está certa
            if u["d"] == 3 and saidas:
                u["vg"], u["vn"], u["vt"], u["vc"] = max(saidas)
                u["d"] = 0
        elif licenca and not saidas and u["pf"] == "não aparece na folha":
            u.update(sec=u["pl"], af=1, d=0, pl="", pf="")
        elif saidas:
            u["vg"], u["vn"], u["vt"], u["vc"] = max(saidas)
            u["d"] = 0


def resumo(u):
    if u.get("d"):
        return f"divergência (folha: {u['sec'] or 'ninguém'}; planilha: {u['pl'] or 'ninguém'})"
    if not u["sec"]:
        return "sem secretário" + (", titular em função na SEDUCE" if u.get("vt") == "fora" else ", vaga em aberto" if u.get("vg") else "")
    return u["sec"] + (" (afastado)" if u.get("af") else "")


def ultimas(movs, quantas=10):
    """As mais recentes; quatro ou mais entradas (ou saídas) no mesmo dia viram um item só."""
    grupos = collections.defaultdict(list)
    for m in movs:
        if m["t"] in ("afastado", "base"):
            continue
        grupos[m["d"], m["t"]].append(m)
    itens = []
    for (d, t), g in grupos.items():
        itens += [{"d": d, "t": t, "q": len(g), "us": [m["u"] for m in g]}] if len(g) >= 4 and t in ("entrada", "saida") else g
    return sorted(itens, key=lambda m: m["d"], reverse=True)[:quantas]


def fora_de_escola(local):
    return norm(local).startswith(("secretaria", "sec ", "seduce", "assesoria", "cedencia", "setor"))


def completa(folha):
    return len(folha) >= MINIMO_VINCULOS and \
        sum(map(eh_secretario, folha)) >= MINIMO_SECRETARIOS


def mais_recente():
    hoje = datetime.date.today()
    ano, mes = hoje.year, hoje.month
    for _ in range(4):
        folha = baixar(ano, mes)
        if completa(folha):
            return folha
        print(f"Folha {mes:02d}/{ano}: {len(folha)} vínculos, ainda não publicada ou incompleta.")
        ano, mes = (ano, mes - 1) if mes > 1 else (ano - 1, 12)
    sys.exit("Nenhuma folha completa nos últimos 4 meses. Mapa mantido como estava.")


def tipo_do_local(l):
    if "tempo integral" in l or l.startswith("emeti"): return "Escola em tempo integral"
    if "+" in l or l.startswith("emeiti"): return "EMEITI Nossa Infância Mais"
    if l.startswith("creche"): return "Creche Nossa Infância"
    if l.startswith(("nossa infancia", "cmei")): return "Nossa Infância"
    if l.startswith(("esc", "casa azul")): return "Escola regular"
    return None


def candidatas(local, unidades):
    """Unidades a que o local da folha pode se referir (o portal corta o nome em 50 letras)."""
    n = norm(local)
    for trecho, inep in APELIDOS.items():
        if re.search(rf"\b{trecho}\b", n) and not (trecho == "caic" and "anjos" in n):
            return [u for u in unidades if u["i"] == inep]
    bruto = str(local or "")
    tipo = tipo_do_local("+" if "+" in bruto else n)
    cortado = len(bruto) >= 49
    pal = [p for p in n.split() if p not in GENERICAS and (len(p) > 1 or p.isdigit())]
    ultima = n.split()[-1] if cortado and n else None
    if cortado and ultima in GENERICAS | {"pro", "mae"}:
        pal = [p for p in pal if p != ultima]
    achadas = []
    for u in unidades:
        nu = norm(u["n"]).split()
        ok = 0
        for p in pal:
            if p in nu or any(difflib.SequenceMatcher(None, p, q).ratio() >= .83 for q in nu if len(p) > 3):
                ok += 1
            elif p == ultima and any(q.startswith(p) for q in nu):
                ok += 1
        if pal and ok == len(pal):
            achadas.append((u, len([q for q in nu if q not in GENERICAS])))
        elif not pal and cortado and u["t"] == tipo and any(q.startswith(ultima) for q in nu):
            achadas.append((u, 0))
    if cortado and "tempo integral" in n:  # só o começo do nome da escola sobrou
        ini = n.split("tempo integral")[1].strip()
        return [u for u in unidades if u["t"] == "Escola em tempo integral"
                and re.sub(r"^(escola municipal de educacao em tempo integral|emeti|escola municipal em tempo integral)\s*",
                           "", norm(u["n"])).startswith(ini)]
    do_tipo = [a for a in achadas if a[0]["t"] == tipo]
    achadas = do_tipo or achadas
    if len(achadas) > 1:
        menor = min(k for _, k in achadas)
        achadas = [a for a in achadas if a[1] == menor]
    return [u for u, _ in achadas]


def cruzar(folha, unidades, lista):
    secs = [x for x in folha if norm(x["cargo"]) == "secretario a escolar"]
    lotados, avisos, fora, desligados = collections.defaultdict(list), [], [], []
    for x in secs:
        sit = norm(x["situacao"])
        if x.get("data_demissao") or sit in DESLIGADO:
            desligados.append(x)
            continue
        cand = candidatas(x["local"], unidades)
        if len(cand) != 1:
            # local cortado serve a várias unidades: decide pela lotação que o mapa já tinha
            antes = [u for u in cand if any(mesma_pessoa(x["nome"], n) for n in u["sec"].split("; "))
                     or mesma_pessoa(x["nome"], lista.get(id(u), ""))]
            if len(antes) == 1:
                cand = antes
            else:
                texto = f"{x['nome']} em \"{x['local']}\""
                if cand:
                    avisos.append(texto + ": pode ser " + " ou ".join(u["n"] for u in cand))
                elif fora_de_escola(x["local"]):
                    fora.append(texto)
                else:
                    avisos.append(texto + ": local não corresponde a nenhuma unidade do mapa")
                continue
        lotados[id(cand[0])].append((x["nome"], sit not in EM_EXERCICIO))
    for u in unidades:
        gente = lotados.get(id(u), [])
        ativos = [n for n, af in gente if not af]
        nomes = ativos or [n for n, _ in gente]
        nomes = [u["sec"] if mesma_pessoa(n, u["sec"]) else titulo(n) for n in nomes]
        pl = lista.get(id(u), "")
        igual = not pl and not nomes or pl and any(mesma_na_unidade(pl, n) for n in nomes)
        u["sec"], u["af"] = "; ".join(nomes), int(bool(gente) and not ativos)
        # d: 1 só na planilha, 2 só na folha, 3 nomes diferentes; pl: nome na planilha; pf: situação dessa pessoa na folha
        u["d"] = 0 if igual else 1 if not nomes else 2 if not pl else 3
        u["pl"] = titulo(pl) if u["d"] in (1, 3) else ""
        u["pf"] = situacao_na_folha(pl, folha) if u["pl"] else ""
    return avisos, fora, desligados


def main():
    p = argparse.ArgumentParser(description="Atualiza o mapa pela folha do Portal da Transparência")
    p.add_argument("--ano", type=int); p.add_argument("--mes", type=int)
    p.add_argument("--anteriores", nargs="*", help="folhas dos meses anteriores, da mais antiga à mais nova")
    p.add_argument("--arquivo"); p.add_argument("--conferir", action="store_true")
    p.add_argument("--alunos", action="store_true", help="baixa de novo os alunos do SIGEDUC")
    p.add_argument("--planilha"); p.add_argument("--aceitar-pendencias", action="store_true")
    a = p.parse_args()
    if a.arquivo:
        folha = ler_json(pathlib.Path(a.arquivo).read_text(encoding="utf-8"))
    elif a.ano and a.mes:
        folha = baixar(a.ano, a.mes)
    else:
        folha = mais_recente()
    if not completa(folha):
        sys.exit(f"Folha incompleta ({len(folha)} vínculos). Mapa mantido como estava.")
    periodos = {(int(x["ano"]), int(x["mes"])) for x in folha}
    if len(periodos) != 1:
        sys.exit(f"A folha mistura períodos: {periodos}. Mapa mantido como estava.")
    ano, mes = periodos.pop()
    if a.mes and (ano, mes) != (a.ano or ano, a.mes):
        sys.exit(f"O portal devolveu {mes:02d}/{ano} em vez do mês pedido. Mapa mantido como estava.")

    html = HTML.read_text(encoding="utf-8")
    linha = re.search(r"^const U=(\[.*\]);$", html, re.M)
    atual = re.search(r'^const REF="(\d+)-(\d+)";$', html, re.M)
    if atual and (ano, mes) < tuple(map(int, atual.groups())) and not a.conferir:
        sys.exit("O mapa já usa uma folha mais nova. Nada foi alterado.")
    unidades = json.loads(linha.group(1))
    data_plan, regs, nova = planilha(a.planilha)
    lista, soltas = por_unidade(regs, unidades)
    antes = [resumo(u) for u in unidades]
    avisos, fora, desligados = cruzar(folha, unidades, lista)
    if a.anteriores is not None:
        passadas = [ler_json(pathlib.Path(f).read_text(encoding="utf-8")) for f in a.anteriores]
    else:
        # volta até a última folha já comparada, com um mês de folga
        faltam = (ano * 12 + mes) - (int(atual.group(1)) * 12 + int(atual.group(2))) if atual else 0
        passadas = anteriores(ano, mes, max(2, min(faltam + 1, 11)))
    novas = movimentacoes(passadas + [folha], unidades)
    movs = juntar(json.loads(MOVS.read_text(encoding="utf-8")) if MOVS.exists() else [], novas)
    situacao_das_vagas(movs, unidades)
    portes_antes = [(u.get("al"), u.get("po")) for u in unidades]
    alunos, aviso_alunos = alunos_sigeduc.do_mes(a.alunos)
    sem_alunos, sobras = alunos_sigeduc.aplicar(unidades, alunos) if alunos else ([], [])
    mudancas = [f"{u['n']} ({u['s']}): {a0} -> {resumo(u)}" for u, a0 in zip(unidades, antes) if a0 != resumo(u)]

    div = [u for u in unidades if u["d"]]
    sem = sum(not u["sec"] and not u["d"] for u in unidades); af = sum(u["af"] and not u["d"] for u in unidades)
    print(f"Folha {mes:02d}/{ano}: {len(folha)} vínculos. Planilha de {data_plan or 'data não informada'}: {len(regs)} secretários.")
    print(f"{len(unidades)} unidades: {sem} sem secretário, {len(div)} com divergência, "
          f"{af} com secretário afastado, {len(unidades) - sem - af - len(div)} com secretário.")
    print(f"\nDivergências ({len(div)}):")
    for u in div:
        print(f"- {u['n']} ({u['s']}): folha: {u['sec'] or 'ninguém'}; planilha: {u['pl'] or 'ninguém'}"
              + (f" ({u['pf']})" if u["pf"] else ""))
    if aviso_alunos:
        print("\nATENÇÃO:", aviso_alunos)
    if alunos:
        n = collections.Counter(u["po"] for u in unidades)
        print(f"\nAlunos do SIGEDUC de {alunos['baixado_em']}: {sum(u['al'] or 0 for u in unidades)} em {len(unidades) - n[0]} unidades. "
              + ", ".join(f"porte {k}: {n[k]}" for k in (1, 2, 3, 4)) + f", sem dado: {n[0]}.")
        for t in sem_alunos:
            print("- sem dado:", t)
        for e in sobras:
            print(f"- só no SIGEDUC, fora do mapa: {e['nome']} ({e['alunos']} alunos)")
        for u, (al, po) in zip(unidades, portes_antes):
            if po and po != u["po"]:
                print(f"- mudou de porte: {u['n']}, {po} -> {u['po'] or 'sem dado'} ({al} -> {u['al']} alunos)")
    vagas = [u for u in unidades if u["vg"] and not u["sec"]]
    print(f"\nUnidades sem secretário com saída identificada ({len(vagas)}):")
    for u in vagas:
        print(f"- {u['n']} ({u['s']}): {u['vn']}, {u['vt']} {u['vg']}{' para ' + u['vc'] if u['vc'] else ''}" + ("; a planilha ainda traz o nome" if u["pl"] else ""))
    print(f"\nMudanças no mapa ({len(mudancas)}):")
    for t in mudancas:
        print("-", t)
    print(f"\nLinhas da planilha sem unidade no mapa ({len(soltas)}):")
    for t in soltas:
        print("-", t)
    print(f"\nDesligados na folha ({len(desligados)}):")
    for x in desligados:
        print(f"- {x['nome']}, {x['local']}, {str(x['data_demissao'])[:10]}")
    print(f"\nSecretários lotados fora de escola ({len(fora)}):")
    for t in fora:
        print("-", t)
    print(f"\nPara conferir à mão ({len(avisos)}):")
    for t in avisos:
        print("-", t)
    print("\nÚltimas movimentações:")
    for m in ultimas(movs):
        print(f"- {m['d']} {m['t']}: " + (f"{m['q']} pessoas" if "q" in m else f"{m['n']}, {m['u']}" + (f" ({m['x']})" if m["x"] else "")))
    if a.conferir:
        return
    if avisos and not a.aceitar_pendencias:
        sys.exit("\nHá secretários sem unidade definida. Nada foi gravado.")
    novo = json.dumps(unidades, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    html = html[:linha.start(1)] + novo + html[linha.end(1):]
    html = re.sub(r'^const REF=".*";$', f'const REF="{ano}-{mes:02d}";', html, flags=re.M)
    if alunos:
        html = re.sub(r'^const ALU=".*";$', f'const ALU="{alunos["baixado_em"]}";', html, flags=re.M)
    html = re.sub(r'^const PLAN=".*";$', f'const PLAN="{data_plan}";', html, flags=re.M)
    texto = json.dumps(ultimas(movs), ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    html = re.sub(r"^const MOV=.*;$", lambda _: f"const MOV={texto};", html, flags=re.M)
    texto = json.dumps(movs, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    html = re.sub(r"^const HIS=.*;$", lambda _: f"const HIS={texto};", html, flags=re.M)
    MOVS.parent.mkdir(exist_ok=True)
    MOVS.write_text(json.dumps(movs, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    HTML.write_text(html, encoding="utf-8")
    if nova:  # guarda só o necessário para comparar: sem e-mails nem telefones
        COPIA.parent.mkdir(exist_ok=True)
        with COPIA.open("w", encoding="utf-8", newline="") as f:
            w = csv.writer(f, lineterminator="\n")
            d = ".".join(reversed(data_plan.split("-")))
            w.writerow([f"Dados atualizados em: {d}"])
            w.writerows([k, inep, "", un, nome] for k, (inep, un, nome) in enumerate(regs, 1))
    print("\nindex.html atualizado.")


if __name__ == "__main__":
    main()
