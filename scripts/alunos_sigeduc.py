#!/usr/bin/env python3
"""Baixa do SIGEDUC (consulta pública) os alunos, professores e etapas de cada escola.

Grava dados/alunos_sigeduc.json. O scripts/atualizar_mapa.py chama este módulo uma vez por
mês, na primeira atualização do mês; para baixar na hora, rode este arquivo direto.
"""
import datetime
import difflib
import html
import http.cookiejar
import json
import pathlib
import re
import time
import unicodedata
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

BASE = "https://petrolina-pe.portalsigeduc.com.br"
INICIO = BASE + "/app/public/home.jsf"
CONSULTA = BASE + "/app/public/escolas/consultaEscolas.jsf"
ARQUIVO = pathlib.Path(__file__).resolve().parent.parent / "dados" / "alunos_sigeduc.json"
SESSOES = 3


def hoje():
    return datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=-3))).date()  # horário de Petrolina


def limpo(trecho):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", trecho))).strip()


def achar(padrao, texto, oque):
    m = re.search(padrao, texto, re.S)
    if not m:
        raise SystemExit(f"SIGEDUC: a página mudou, não encontrei {oque}.")
    return m


class Sessao:
    """O site só responde a quem entra pela página inicial, por isso cada sessão refaz o caminho."""

    def __init__(self):
        cookies = urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar())
        self.web = urllib.request.build_opener(cookies)
        inicio = self.pagina(INICIO)
        link = achar(r'title="Consulte as unidade[^"]*"[^>]*', inicio, "o link da consulta de escolas")
        form, item = achar(r"getElementById\('([^']+)'\),\{'([^']+)'", link.group(0), "o formulário").groups()
        filtro = self.pagina(INICIO, {form: form, item: item}, inicio)
        nome = achar(r'type="text" name="(form:[^"]+)"', filtro, "o campo de nome").group(1)
        botao = achar(r'type="submit" name="([^"]+)" value="Consultar', filtro, "o botão de consulta").group(1)
        self.lista = self.pagina(CONSULTA, {"form": "form", nome: "", botao: "Consultar Escola"}, filtro)

    def pagina(self, url, dados=None, anterior=None):
        if dados is not None:
            estado = achar(r'ViewState" value="([^"]*)', anterior, "o estado da página").group(1)
            dados = urllib.parse.urlencode({**dados, "javax.faces.ViewState": estado}).encode()
        pedido = urllib.request.Request(url, dados, {"User-Agent": "Mozilla/5.0"})
        for tentativa in range(3):
            try:
                with self.web.open(pedido, timeout=60) as resposta:
                    return resposta.read().decode("latin-1")
            except OSError:
                if tentativa == 2:
                    raise
                time.sleep(3 * (tentativa + 1))

    def escolas(self):
        total = int(achar(r"Resultado da Consulta \((\d+)", self.lista, "o resultado da consulta").group(1))
        saida = []
        for linha in re.findall(r'<tr class="linha(?:Par|Impar)">(.*?)</tr>', self.lista, re.S):
            celulas = re.findall(r"<td[^>]*>(.*?)</td>", linha, re.S)
            form, item, codigo = achar(
                r"getElementById\('([^']+)'\),\{'([^']+)':'[^']+','id':'(\d+)'", linha, "a lupa da escola").groups()
            saida.append({"id": codigo, "nome": limpo(celulas[0]), "endereco": limpo(celulas[3]),
                          "_form": form, "_item": item})
        if len(saida) != total:
            raise SystemExit(f"SIGEDUC: a consulta informa {total} escolas, mas li {len(saida)}.")
        return saida

    def detalhe(self, e):
        t = self.pagina(CONSULTA, {e["_form"]: e["_form"], e["_item"]: e["_item"], "id": e["id"]}, self.lista)
        linhas = [(limpo(a).rstrip(": "), limpo(b))
                  for a, b in re.findall(r"<th[^>]*>(.*?)</th>\s*<td[^>]*>(.*?)</td>", t, re.S)]
        campos = dict(linhas)
        if campos.get("Nome") != e["nome"]:
            raise SystemExit(f"SIGEDUC: pedi {e['nome']} e veio {campos.get('Nome')}.")
        return t, linhas


def baixar():
    primeira = Sessao()
    escolas = primeira.escolas()
    partes = [escolas[i::SESSOES] for i in range(SESSOES)]

    def parte(i):
        s = primeira if i == 0 else Sessao()
        return [(e, *s.detalhe(e)) for e in partes[i]]

    with ThreadPoolExecutor(SESSOES) as fila:
        return [x for p in fila.map(parte, range(SESSOES)) for x in p]


def resumir(series):
    """'1º ANO', '2º ANO', '3º ANO' -> '1º ao 3º ano'."""
    vistas = []
    for s in series:
        # EE marca a turma de educação especial da mesma série
        s = re.sub(r"\s*\(?\bEE\)?$", "", re.sub(r"\s+", " ", s).strip()).capitalize()
        if s and s.lower() != "sem uso" and s not in vistas:
            vistas.append(s)
    m = [re.fullmatch(r"(\d+)([ºª]) (\w+)|(Grupo) (\d+)", s) for s in vistas]
    if len(vistas) < 2 or not all(m[-2:]):
        return ", ".join(vistas)
    # junta a sequência final numerada (o berçário, quando há, vem antes)
    k = len(m)
    num = lambda x: int(x.group(1) or x.group(5))
    while k > 1 and m[k - 2] and num(m[k - 2]) == num(m[k - 1]) - 1:
        k -= 1
    a, b = m[k - 1], m[-1]
    if a is b:
        return ", ".join(vistas)
    liga = "e" if num(b) == num(a) + 1 else "a"
    if a.group(4):
        junto = f"Grupos {num(a)} {liga} {num(b)}"
    else:
        liga = "e" if liga == "e" else ("ao" if a.group(2) == "º" else "à")
        junto = f"{num(a)}{a.group(2)} {liga} {num(b)}{b.group(2)} {b.group(3)}"
    return ", ".join(vistas[:k - 1] + [junto])


def etapas(pagina):
    ini = pagina.find("Alunos:")
    trecho = pagina[ini:pagina.find("IDEB - Anos", ini)]
    partes = re.split(r'<span style="font-weight:bold">(.*?)</span>\s*:', trecho, flags=re.S)
    return {limpo(n): resumir(limpo(s).split(",")) for n, s in zip(partes[1::2], partes[2::2])}


def atualizar():
    """Baixa tudo e grava o arquivo. Só grava se a leitura vier completa."""
    escolas = []
    for e, pagina, linhas in baixar():
        campos = dict(linhas)
        numero = lambda c: int(campos[c]) if campos.get(c, "").isdigit() else None
        escolas.append({"nome": e["nome"], "endereco": e["endereco"], "alunos": numero("Alunos"),
                        "professores": numero("Professores"), "etapas": etapas(pagina)})
    com = sum(x["alunos"] is not None for x in escolas)
    if com < len(escolas) * .8:
        raise SystemExit(f"SIGEDUC: só {com} de {len(escolas)} escolas vieram com alunos. Dados anteriores mantidos.")
    escolas.sort(key=lambda x: x["nome"])
    dados = {"baixado_em": hoje().isoformat(), "escolas": escolas}
    ARQUIVO.parent.mkdir(exist_ok=True)
    ARQUIVO.write_text(json.dumps(dados, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return dados


def do_mes(forcar=False):
    """Dados do mês: baixa na primeira chamada do mês e depois reaproveita. Devolve (dados, aviso)."""
    dados = json.loads(ARQUIVO.read_text(encoding="utf-8")) if ARQUIVO.exists() else None
    if dados and not forcar and dados["baixado_em"][:7] == hoje().isoformat()[:7]:
        return dados, ""
    try:
        return atualizar(), ""
    except (OSError, SystemExit) as erro:
        return dados, f"SIGEDUC não atualizado ({erro}). " + (
            f"Continuam os alunos de {dados['baixado_em']}." if dados else "Mapa sem dados de alunos.")


# palavras que não distinguem uma escola da outra
COMUNS = set("""escola municipal de educacao em tempo integral infantil centro creche nossa infancia mais emeiti
    emeti cmei professora professor prof dr doutor e da do dos das""".split())


def sem_acento(s):
    s = unicodedata.normalize("NFD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", s).split()


def tipo(nome):
    n = " ".join(sem_acento(nome))
    if "emeiti" in n or "educacao infantil" in n: return "EMEITI Nossa Infância Mais"
    if "tempo integral" in n or n.startswith("emeti"): return "Escola em tempo integral"
    if n.startswith("creche"): return "Creche Nossa Infância"
    if n.startswith("nossa infancia"): return "Nossa Infância"
    return "Escola regular"


def ligar(unidades, escolas):
    """Unidade do mapa -> escola do SIGEDUC, pelo nome e, quando há dúvida, pelo tipo."""
    chave = lambda n: {p for p in sem_acento(re.sub(r"\(.*?\)", "", n)) if p not in COMUNS}
    chaves = [(e, chave(e["nome"])) for e in escolas]
    parecida = lambda p, q: p == q or len(p) > 4 and difflib.SequenceMatcher(None, p, q).ratio() >= .85
    pares, usadas = {}, set()
    # primeiro nomes iguais; depois os que diferem só por um sobrenome a mais ou pela grafia
    for exato in (True, False):
        for u in unidades:
            if id(u) in pares:
                continue
            k = chave(u["n"])
            if exato:
                ops = [e for e, c in chaves if c == k]
            else:
                ops = [e for e, c in chaves if len(k & c) >= 2 and tipo(e["nome"]) == u["t"] and id(e) not in usadas
                       and all(any(parecida(p, q) for q in max(k, c, key=len)) for p in min(k, c, key=len))]
            if len(ops) > 1:
                ops = [e for e in ops if tipo(e["nome"]) == u["t"]] or ops
            if len(ops) > 1:  # cadastro antigo da mesma escola fica no SIGEDUC sem alunos
                ops = [e for e in ops if e["alunos"] is not None] or ops
            if len(ops) == 1 and id(ops[0]) not in usadas:
                pares[id(u)] = ops[0]
                usadas.add(id(ops[0]))
    return pares, [e for e in escolas if id(e) not in usadas and e["alunos"]]


def porte(alunos, etapas_da_escola):
    """(porte pelo número de alunos, porte final, motivo da subida), segundo a Lei 3.534/2022.

    A lei sobe um porte, uma única vez, a unidade com EJA noturno ou com educação infantil e
    fundamental I e II (art. 2º, §1º). O SIGEDUC não informa o turno: todo EJA conta como noturno.
    Escola de tempo integral não sobe: a lei não prevê, e o secretário de EMETI tem gratificação própria
    de dedicação integral (Lei 3.971/2026). A nucleação (inciso I) não está no SIGEDUC e não é aplicada.
    """
    base = 1 if alunos >= 800 else 2 if alunos >= 500 else 3 if alunos >= 200 else 4
    # olha as séries, porque há turmas "unificadas" e "multietapa" que juntam infantil e fundamental
    regular = " ".join(s.lower() for e, s in etapas_da_escola.items() if not e.startswith("EJA"))
    anos = [int(n) for n in re.findall(r"(\d+)º", regular)]
    infantil = re.search(r"berçário|grupo|\bpré\b", regular)
    motivos = []
    if any(e.startswith("EJA") for e in etapas_da_escola):
        motivos.append("EJA")
    if infantil and any(a <= 5 for a in anos) and any(a >= 6 for a in anos):
        motivos.append("educação infantil com fundamental I e II")
    return base, max(1, base - bool(motivos)), motivos


def aplicar(unidades, dados):
    """Preenche al (alunos), pr (professores), et (etapas), pb (porte pelos alunos), po (porte) e pm (motivos)."""
    pares, sobras = ligar(unidades, dados["escolas"])
    sem = []
    for u in unidades:
        e = pares.get(id(u))
        u.update(al=None, pr=None, et=[], pb=0, po=0, pm=[])
        if e:
            u["pr"] = e["professores"]
            u["et"] = [[n.capitalize().replace("Eja", "EJA"), s] for n, s in e["etapas"].items()]
        if e and e["alunos"]:
            u["al"] = e["alunos"]
            u["pb"], u["po"], u["pm"] = porte(e["alunos"], e["etapas"])
        else:
            sem.append(u["n"] + (": sem alunos cadastrados no SIGEDUC" if e else ": não encontrada no SIGEDUC"))
    return sem, sobras


if __name__ == "__main__":
    d = atualizar()
    print(f"{len(d['escolas'])} escolas gravadas em {ARQUIVO}. Rode scripts/atualizar_mapa.py para levar ao mapa.")
