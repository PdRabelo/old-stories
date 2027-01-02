"""As marcas da mesa (marcas.json) viram terreno, chão, árvores, obras e peças (E4, sessão 2).

Só valem as marcas `aceita` e `feita` (proposta da IA só entra depois que o usuário aceita). A ordem do que cada
uma vira:

| marca | vira |
|---|---|
| área nivelar / elevar / baixar / suavizar | pincelada no fim do relevo (antes da água) |
| linha estrada / trilha | pincel `estrada` (perfil alisado, rampa limitada), chão de estrada, ponte onde cruza água |
| linha rio | um rio (largura 6, profundidade 2), como os de agua/rios.yaml |
| posição de construção | a obra no lugar (obra/lugar.py): assento no relevo, depois a obra no chão do jogo |
| posição de cena (`alvo: cena:<versão>`) | a cena de worldgen/cenas/, do mesmo jeito que uma obra |
| área praça | chão de pedra e o relevo alisado |
| área pasto | chão de pasto e cerca em volta, com uma porteira do lado da estrada mais perto |
| área plantação | lavoura em leiras (terra arada, cultura, rego d'água), sem árvores |
| área bosque / campo florido | árvores (bosque) / chão florido |
| linha cerca / muro | cerca de madeira / muro de pedra |
| área relevo | nada sozinho: é o pedido do `/relevo` (os pincéis saem em terreno/relevo_<id>.yaml) |
| área assentamento | nada sozinho: vira uma proposta da IA na página (falta a ficha) |
| área não construir | nada (a IA não propõe nada ali) |
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

from osw.build.template import State

from .. import distritos
from .campo import Grade, dentro

ATIVAS = ("aceita", "feita")
LARGURA = {"estrada": 5, "trilha": 3}


@dataclass
class Peca:
    nome: str
    blocos: dict                 # (x, y, z) local da vitrine, y do mundo -> State (ar incluído)
    reserve: bool = False


@dataclass
class Plano:
    relevo: list = field(default_factory=list)       # pinceladas da mesa (terreno), depois as estradas
    rios: list = field(default_factory=list)
    chao: list = field(default_factory=list)         # áreas extras do chão por área
    bosques: list = field(default_factory=list)
    obras: list = field(default_factory=list)        # obra.lugar.NoLugar
    obras_lote: list = field(default_factory=list)   # obra.lugar.ObraDeLote (só de lote aprovado)
    estradas: list = field(default_factory=list)     # {id, classe, pontos, largura}
    cercas: list = field(default_factory=list)       # {id, pontos, fechada, material}
    plantacoes: list = field(default_factory=list)
    arrimos: list = field(default_factory=list)      # marcas nivelar com borda arrimo
    reservas: list = field(default_factory=list)     # áreas sem árvore (praça, plantação)
    propostas: list = field(default_factory=list)    # marcas novas da IA (alfinetes)
    usadas: list = field(default_factory=list)       # ids das marcas que viraram alguma coisa
    pecas: list = field(default_factory=list)        # Peca (depois do vestir)
    notas: list = field(default_factory=list)


def _comprimento(pts) -> float:
    p = np.asarray(pts, dtype=np.float64)
    return float(np.hypot(*np.diff(p, axis=0).T).sum()) if len(p) > 1 else 0.0


def _lotes(v, pl: Plano) -> dict:
    """Os lotes (E4b, MESA_LOTE.md): devolve {id da marca: lote} das partes. Lote aprovado (ou no jogo) põe as
    obras dele em pl.obras_lote (a posição vem do construcoes/<id>.yaml, que a implantação aceita escreve)."""
    from mesa.dados import LOTE_CONSTROI, lotes, partes_do_lote
    from mesa.obra.lugar import ObraDeLote
    parte_de = {}
    for lt in lotes(v.marcas):
        for p in partes_do_lote(lt, v.marcas):
            parte_de.setdefault(p["id"], lt)
        if lt.get("etapa") not in LOTE_CONSTROI:
            continue
        lugar = next((lg for lg in v.lugares.values() if lg.dados.get("lote") == f"marca:{lt['id']}"), None)
        if lugar is None:
            pl.notas.append(f"lote {lt['id']} {lt.get('etapa')}, mas nenhum lugar aponta para ele (lote: "
                            f"marca:{lt['id']})")
            continue
        for c in v.construcoes.values():
            if c.dados.get("lugar") != lugar.ref:
                continue
            arq = distritos.obra(v.pasta, c.id)
            pos = c.dados.get("posicao")
            if not arq.exists() or not pos:
                pl.notas.append(f"lote {lt['id']}: {c.id} sem {'programa (.py)' if not arq.exists() else 'posicao'}"
                                f", fica de fora")
                continue
            pl.obras_lote.append(ObraDeLote(c.id, arq, lt["id"], (int(pos["x"]), int(pos["z"])),
                                            int(c.dados.get("rotacao", 0)), pos.get("y")))
    return parte_de


def plano(v, obras: bool = True) -> Plano:
    """O plano das marcas ativas da vitrine. obras=False pula a prova das construções (mais rápido)."""
    from mesa.dados import LOTE_CONSTROI
    from mesa.obra.lugar import preparar
    pl = Plano()
    parte_de = _lotes(v, pl)
    dicas: dict[str, int] = {}
    for m in v.marcas:
        if m.get("estado") not in ATIVAS:
            continue
        mid, tipo, classe = m["id"], m.get("tipo"), m.get("classe")
        if classe == "lote":
            continue
        lt = parte_de.get(mid)
        if lt is not None:
            # parte de lote: o rabisco do usuário é dica (não vira nada sozinho); a proposta da IA aceita vai
            # com o lote aprovado; a posição de obra do lote vai pelo yaml (pl.obras_lote), nunca pelo assento
            if m.get("autor") != "ia" or tipo == "posicao" or lt.get("etapa") not in LOTE_CONSTROI:
                dicas[lt["id"]] = dicas.get(lt["id"], 0) + 1
                continue
        pts = m.get("pontos") or []
        iid = f"marca_{mid}"
        usada = True
        if tipo == "area" and classe in ("nivelar", "elevar", "baixar", "suavizar"):
            if classe == "nivelar":
                it = {"id": iid, "pincel": "nivelar", "pontos": pts, "borda": m.get("borda", "talude")}
                for k in ("altura", "largura"):
                    if m.get(k) is not None:
                        it[k] = m[k]
                if it["borda"] == "arrimo":
                    pl.arrimos.append(m)
            elif classe == "suavizar":
                it = {"id": iid, "pincel": "suavizar", "pontos": pts, "borda": float(m.get("largura", 8)),
                      "media": 8, "forca": 1.0}
            else:
                q = float(m.get("quanto", 4))
                it = {"id": iid, "pincel": "deslocar", "pontos": pts, "quanto": q if classe == "elevar" else -q,
                      "largura": float(m.get("largura", 8))}
            pl.relevo.append(it)
        elif tipo == "linha" and classe in LARGURA:
            if _comprimento(pts) < 4:
                pl.notas.append(f"{mid}: {classe} curta demais ({_comprimento(pts):.0f} blocos), ignorada")
                continue
            larg = int(m.get("largura", LARGURA[classe]))
            pl.estradas.append({"id": mid, "classe": classe, "pontos": pts, "largura": larg, "chao": m.get("chao", classe),
                                **{k: m[k] for k in ("janela", "rampa", "folga", "ombro") if k in m}})
        elif tipo == "linha" and classe == "rio":
            if _comprimento(pts) < 16:
                pl.notas.append(f"{mid}: rio curto demais ({_comprimento(pts):.0f} blocos), ignorado")
                continue
            pl.rios.append({"id": iid, "pontos": pts, "meandro": 6,
                            "trechos": [{"de": 0, "largura": float(m.get("largura", 6)), "profundidade": 2}],
                            "margens": {"padrao": "junco"}})
        elif tipo == "linha" and classe in ("cerca", "muro"):
            if _comprimento(pts) < 2:
                continue
            pl.cercas.append({"id": mid, "pontos": pts, "fechada": False, "material": classe})
        elif tipo == "posicao" and str(m.get("alvo", "")).startswith("construcao:"):
            cid = m["alvo"].split(":", 1)[1]
            arq = distritos.obra(v.pasta, cid)
            if not arq.exists():
                pl.notas.append(f"{mid}: {cid} não tem {cid}.py (construção sem programa)")
                continue
            if obras:
                pl.obras.append(preparar(arq, m))
        elif tipo == "posicao" and str(m.get("alvo", "")).startswith("cena:"):
            from mesa.cenas import arquivo
            arq = arquivo(m["alvo"].split(":", 1)[1])
            if arq is None:
                pl.notas.append(f"{mid}: {m['alvo']} não existe em worldgen/cenas/")
                continue
            if obras:
                pl.obras.append(preparar(arq, m))
        elif tipo == "area" and classe == "praca":
            pl.chao.append({"id": iid, "tipo": "praca", "pontos": pts, "borda": 1.5})
            pl.relevo.append({"id": iid, "pincel": "suavizar", "pontos": pts, "borda": 4, "media": 5, "forca": 1.0})
            pl.reservas.append(pts)
        elif tipo == "area" and classe == "pasto":
            pl.chao.append({"id": iid, "tipo": "pasto", "pontos": pts, "borda": 0})
            pl.cercas.append({"id": mid, "pontos": pts, "fechada": True, "material": "cerca"})
        elif tipo == "area" and classe == "plantacao":
            pl.plantacoes.append({"id": mid, "pontos": pts, "rego": m.get("rego", 4), "umidade": m.get("umidade", 7)})
            pl.relevo.append({"id": iid, "pincel": "suavizar", "pontos": pts, "borda": 3, "media": 4, "forca": 1.0})
            pl.reservas.append(pts)
        elif tipo == "area" and classe == "campo_florido":
            pl.chao.append({"id": iid, "tipo": "campo_florido", "pontos": pts, "borda": 6})
        elif tipo == "area" and classe == "bosque":
            pl.bosques.append({"id": iid, "pontos": pts, "espaco": float(m.get("espaco", 8)),
                               "densidade": 0.8, "especies": [["carvalho", 3], ["carvalho_jovem", 2], ["betula", 2]]})
        elif tipo == "area" and classe == "relevo":
            usada = False          # o pedido de relevo (/relevo): vira pincéis propostos em terreno/relevo_<id>.yaml
        elif tipo == "area" and classe == "assentamento":
            usada = False
            if not any(x.get("sobre") == mid for x in v.marcas):
                cx = sum(p[0] for p in pts) / len(pts)
                cz = sum(p[1] for p in pts) / len(pts)
                pl.propostas.append({"tipo": "alfinete", "autor": "ia", "estado": "proposta", "sobre": mid,
                                     "pontos": [[round(cx), round(cz)]],
                                     "texto": "assentamento: falta a ficha (E5) — quem mora, o que faz, a "
                                              "assinatura. Com a ficha, eu proponho as casas aqui."})
        else:
            usada = False
            if tipo in ("area", "linha"):
                pl.notas.append(f"{mid}: {tipo} '{classe}' não vira nada ainda")
        if usada:
            pl.usadas.append(mid)
    for lid, n in dicas.items():
        pl.notas.append(f"lote {lid}: {n} marca(s) dentro dele ficam de fora (dica, ou o lote não está aprovado)")
    # as estradas depois das pinceladas de terreno: o leito corta o que foi nivelado
    for e in pl.estradas:
        pl.relevo.append({"id": f"marca_{e['id']}", "pincel": "estrada", "pontos": e["pontos"],
                          "largura": e["largura"], "ombro": 4 if e["classe"] == "estrada" else 3,
                          **{k: e[k] for k in ("janela", "rampa", "folga", "ombro") if k in e}})
        pl.chao.append({"id": f"marca_{e['id']}_leito", "tipo": e.get("chao", e["classe"]), "linha": e["pontos"],
                        "largura": e["largura"], "borda": 0.8})
    return pl


# ------------------------------------------------------------------ reservas e exclusões

def mascara_poligono(forma, pts) -> np.ndarray:
    tz, tx = forma
    p = np.asarray(pts, dtype=np.float64)
    out = np.zeros(forma, dtype=bool)
    x0, z0 = np.clip(np.floor(p.min(0)).astype(int) - 1, 0, None)
    x1, z1 = np.floor(p.max(0)).astype(int) + 2
    x1, z1 = min(x1, tx), min(z1, tz)
    if x0 >= x1 or z0 >= z1:
        return out
    out[z0:z1, x0:x1] = dentro(Grade.blocos(int(x0), int(z0), int(x1 - x0), int(z1 - z0)), p)
    return out


def _dilatar(m: np.ndarray, r: int) -> np.ndarray:
    out = m.copy()
    for _ in range(r):
        n = out.copy()
        n[1:] |= out[:-1]
        n[:-1] |= out[1:]
        n[:, 1:] |= out[:, :-1]
        n[:, :-1] |= out[:, 1:]
        out = n
    return out


def mascara_linha(forma, pts, largura: float) -> np.ndarray:
    from .campo import dist_linha
    tz, tx = forma
    p = np.asarray(pts, dtype=np.float64)
    r = largura / 2.0 + 1
    x0, z0 = np.clip(np.floor(p.min(0) - r).astype(int), 0, None)
    x1, z1 = np.floor(p.max(0) + r).astype(int) + 1
    x1, z1 = min(x1, tx), min(z1, tz)
    out = np.zeros(forma, dtype=bool)
    if x0 >= x1 or z0 >= z1:
        return out
    d, _ = dist_linha(Grade.blocos(int(x0), int(z0), int(x1 - x0), int(z1 - z0)), p, r)
    out[z0:z1, x0:x1] = d <= largura / 2.0
    return out


def reservas(pl: Plano, forma) -> tuple[np.ndarray, np.ndarray]:
    """(sem_arvore, sem_planta): onde árvore não nasce (obra e 3 em volta, estrada e 1 de cada lado, praça,
    plantação) e onde planta do chão não nasce (obra e 1 em volta, plantação)."""
    tz, tx = forma
    peg = np.zeros(forma, dtype=bool)
    for nl in pl.obras:
        for vx, vz in nl.pegada_vitrine():
            if 0 <= vx < tx and 0 <= vz < tz:
                peg[vz, vx] = True
    for ol in pl.obras_lote:
        for vx, vz in ol.pegada:
            if 0 <= vx < tx and 0 <= vz < tz:
                peg[vz, vx] = True
    sem_arv = _dilatar(peg, 3)
    sem_pl = _dilatar(peg, 1)
    for e in pl.estradas:
        sem_arv |= mascara_linha(forma, e["pontos"], e["largura"] + 2)
    for pts in pl.reservas:
        sem_arv |= mascara_poligono(forma, pts)
    for p in pl.plantacoes:
        sem_pl |= mascara_poligono(forma, p["pontos"])
    return sem_arv, sem_pl


# ------------------------------------------------------------------ peças

def _hash(*k) -> float:
    import hashlib
    h = hashlib.blake2b(repr(k).encode(), digest_size=8).digest()
    return int.from_bytes(h, "big") / 2 ** 64


def _celulas_linha(pts, fechada=False) -> list[tuple[int, int]]:
    """As colunas de uma polilinha, ligadas de 4 (cerca e muro emendam sem buraco na diagonal)."""
    p = [tuple(map(float, q)) for q in pts]
    if fechada:
        p = p + [p[0]]
    out = []
    for (x0, z0), (x1, z1) in zip(p, p[1:]):
        n = int(max(abs(x1 - x0), abs(z1 - z0)) * 2) + 1
        for k in range(n + 1):
            t = k / n
            c = (int(math.floor(x0 + (x1 - x0) * t)), int(math.floor(z0 + (z1 - z0) * t)))
            if out and c == out[-1]:
                continue
            if out and abs(c[0] - out[-1][0]) + abs(c[1] - out[-1][1]) == 2:
                out.append((c[0], out[-1][1]))          # quina: anda primeiro em x
            out.append(c)
    vistos, lim = set(), []
    for c in out:
        if c not in vistos:
            vistos.add(c)
            lim.append(c)
    return lim


def _seco(c, x, z) -> bool:
    tz, tx = c.y.shape
    return 0 <= x < tx and 0 <= z < tz and not c.tem_agua(x, z)


def _formas(blocos: dict) -> dict:
    """Conexão de cercas e muros (o acabar do kit da obra faz isso para as formas vanilla)."""
    from mesa.obra.kit import Obra
    from mesa.obra.modulos import acabar
    o = Obra("pecas_da_mesa", 0)
    o.b = dict(blocos)
    acabar(o)
    return o.b


def cerca(c, cfg: dict, porteiras=()) -> Peca:
    cel = _celulas_linha(cfg["pontos"], cfg.get("fechada", False))
    muro = cfg.get("material") == "muro"
    b = {}
    for i, (x, z) in enumerate(cel):
        if not _seco(c, x, z):
            continue
        y = int(c.y[z, x]) + 1
        if (x, z) in porteiras:
            viz = []
            if i > 0 or cfg.get("fechada"):
                viz.append(cel[i - 1])
            if i + 1 < len(cel) or cfg.get("fechada"):
                viz.append(cel[(i + 1) % len(cel)])
            ao_longo_x = any(q[1] == z for q in viz)
            b[(x, y, z)] = State.of("minecraft:spruce_fence_gate", facing="south" if ao_longo_x else "east",
                                    in_wall=False, open=False, powered=False)
            continue
        if muro:
            r = _hash("muro", x, z)
            nome = "minecraft:mossy_cobblestone_wall" if r < 0.35 else "minecraft:cobblestone_wall"
            for k in range(2 if _hash("muro2", x, z) < 0.8 else 1):
                b[(x, y + k, z)] = State.of(nome)
        else:
            nome = "minecraft:spruce_fence"
            b[(x, y, z)] = State.of(nome, waterlogged=False)
            if _hash("mourao", x, z) < 0.04:                   # um mourão de tora aqui e ali
                b[(x, y, z)] = State.of("minecraft:stripped_spruce_log", axis="y")
    return Peca(f"{'muro' if muro else 'cerca'}_{cfg['id']}", _formas(b))


def porteira(c, area_pts, estradas) -> tuple[int, int] | None:
    """A coluna da cerca do pasto mais perto de uma estrada (ou o ponto mais ao sul, sem estrada)."""
    cel = [q for q in _celulas_linha(area_pts, True) if _seco(c, *q)]
    if not cel:
        return None
    pts = [p for e in estradas for p in _amostras(e["pontos"], 2.0)]
    if not pts:
        return max(cel, key=lambda q: q[1])
    P = np.asarray(pts)
    return min(cel, key=lambda q: float(np.min(np.hypot(P[:, 0] - q[0], P[:, 1] - q[1]))))


def _amostras(pts, passo=1.0):
    p = np.asarray(pts, dtype=np.float64)
    seg = np.hypot(*np.diff(p, axis=0).T)
    L = np.concatenate([[0.0], np.cumsum(seg)])
    a = np.arange(0.0, L[-1] + 1e-9, passo)
    return list(zip(np.interp(a, L, p[:, 0]), np.interp(a, L, p[:, 1])))


CULTURAS = (("minecraft:wheat", 7), ("minecraft:carrots", 7), ("minecraft:potatoes", 7),
            ("minecraft:beetroots", 3))


def plantacao(c, cfg: dict) -> Peca:
    """Leiras ao longo do lado comprido da área: três de cultura, um rego d'água (onde o chão em volta segura a
    água), canteiros de cultura diferente a cada ~10 blocos, a borda de grama.
    Opcionais da marca: `rego` = de quantas em quantas leiras há rego (padrão 4; 0 = sem rego) e `umidade` = a
    umidade do canteiro (padrão 7 = molhado e escuro; abaixo de 7 a terra fica seca e clara)."""
    m = mascara_poligono(c.y.shape, cfg["pontos"])
    p = np.asarray(cfg["pontos"], dtype=np.float64)
    w, d = p.max(0) - p.min(0)
    ao_longo_x = w >= d
    borda = m & ~(_erodir(m, 1))
    rego_cada = int(cfg.get("rego", 4))
    umidade = int(cfg.get("umidade", 7))
    b = {}
    zs, xs = np.nonzero(m & ~borda)
    for z, x in zip(zs.tolist(), xs.tolist()):
        if c.tem_agua(x, z):
            continue
        y = int(c.y[z, x])
        atravessa, ao_longo = (z, x) if ao_longo_x else (x, z)
        rego = rego_cada > 0 and atravessa % rego_cada == 0
        if rego:
            viz = [(z + dz, x + dx) for dz, dx in ((0, 1), (0, -1), (1, 0), (-1, 0))]
            if all(m[q] and int(c.y[q]) >= y for q in viz):
                b[(x, y, z)] = State.of("minecraft:water", level=0)
                continue
        b[(x, y, z)] = State.of("minecraft:farmland", moisture=umidade)
        nome, mx = CULTURAS[int(_hash("canteiro", cfg["id"], ao_longo // 10) * len(CULTURAS))]
        idade = mx if _hash("idade", x, z) < 0.7 else max(1, mx - 1 - int(_hash("i2", x, z) * 3))
        b[(x, y + 1, z)] = State.of(nome, age=idade)
    return Peca(f"plantacao_{cfg['id']}", b)


def _erodir(m, r):
    return ~_dilatar(~m, r)


def arrimo(c, m: dict) -> Peca:
    """O muro de arrimo de uma área nivelada com borda `arrimo`: a face de pedra no degrau entre dentro e fora."""
    dentro_ = mascara_poligono(c.y.shape, m["pontos"])
    b = {}
    tz, tx = c.y.shape
    zs, xs = np.nonzero(dentro_)
    for z, x in zip(zs.tolist(), xs.tolist()):
        for dz, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            q = (z + dz, x + dx)
            if not (0 <= q[0] < tz and 0 <= q[1] < tx) or dentro_[q]:
                continue
            yi, yo = int(c.y[z, x]), int(c.y[q])
            if abs(yi - yo) < 2:
                continue
            alto = (z, x) if yi > yo else q             # a coluna mais alta leva a face
            baixo = min(yi, yo)
            for y in range(baixo + 1, max(yi, yo) + 1):
                r = _hash("arrimo", alto[1], y, alto[0])
                nome = ("minecraft:mossy_stone_bricks" if r < 0.25 else "minecraft:cracked_stone_bricks" if r < 0.35
                        else "minecraft:stone_bricks")
                b[(alto[1], y, alto[0])] = State.of(nome)
    return Peca(f"arrimo_{m['id']}", b)


def pontes(c, e: dict) -> list[Peca]:
    """Onde a estrada cruza água: tabuleiro de tábua no nível da margem (no mínimo 1 acima da água), guarda-corpo
    de cerca, esteios de tora até o leito a cada 4 blocos, e o encontro aterrado nas pontas."""
    am = _amostras(e["pontos"], 0.5)
    tz, tx = c.y.shape
    molh = []
    for x, z in am:
        xi, zi = int(x), int(z)
        molh.append(0 <= xi < tx and 0 <= zi < tz and bool(c.tem_agua(xi, zi)))
    vaos, i = [], 0
    while i < len(am):
        if molh[i]:
            j = i
            while j + 1 < len(am) and molh[j + 1]:
                j += 1
            vaos.append((i, j))
            i = j + 1
        else:
            i += 1
    out = []
    larg = e["largura"]
    for k, (i, j) in enumerate(vaos):
        a, b_ = max(i - 6, 0), min(j + 6, len(am) - 1)
        ga = int(c.y[int(am[a][1]), int(am[a][0])])
        gb = int(c.y[int(am[b_][1]), int(am[b_][0])])
        agua = max(int(c.agua[int(z), int(x)]) for x, z in am[i:j + 1])
        deck = max(agua + 1, round((ga + gb) / 2))
        b = {}
        for n in range(a, b_ + 1):
            x, z = am[n]
            if n + 1 < len(am):
                dx, dz = am[n + 1][0] - x, am[n + 1][1] - z
            else:
                dx, dz = x - am[n - 1][0], z - am[n - 1][1]
            ln = math.hypot(dx, dz) or 1.0
            nx, nz = -dz / ln, dx / ln
            na_agua = i <= n <= j
            for o in np.arange(-larg / 2 + 0.5, larg / 2, 0.5):
                cx, cz = int(math.floor(x + nx * o)), int(math.floor(z + nz * o))
                if not (0 <= cx < tx and 0 <= cz < tz):
                    continue
                g = int(c.y[cz, cx])
                if not na_agua and not c.tem_agua(cx, cz) and g >= deck:
                    continue                          # a ponta já chegou no chão
                b[(cx, deck, cz)] = State.of("minecraft:spruce_planks")
                if not na_agua and not c.tem_agua(cx, cz):
                    for y in range(g + 1, deck):     # encontro: aterro de pedra sob o tabuleiro
                        b[(cx, y, cz)] = State.of("minecraft:cobblestone")
                beira = abs(o) >= larg / 2 - 0.5
                if beira and (na_agua or c.tem_agua(cx, cz)):
                    b[(cx, deck + 1, cz)] = State.of("minecraft:spruce_fence", waterlogged=False)
                    if n % 8 == 0:
                        b[(cx, deck, cz)] = State.of("minecraft:stripped_spruce_log", axis="y")
                        for y in range(g + 1, deck):
                            b[(cx, y, cz)] = State.of("minecraft:stripped_spruce_log", axis="y")
        # o que ficou embaixo do tabuleiro na água é ar só se for acima da água (o tabuleiro não alaga)
        out.append(Peca(f"ponte_{e['id']}_{k}", _formas(b)))
    return out


def montar_pecas(pl: Plano, c) -> None:
    """As peças das marcas sobre o chão final (c = terreno.chao.Chao)."""
    pl.pecas = []
    for e in pl.estradas:
        pl.pecas += pontes(c, e)
    for cfg in pl.cercas:
        port = set()
        if cfg.get("fechada"):
            q = porteira(c, cfg["pontos"], pl.estradas)
            if q:
                port.add(q)
        pl.pecas.append(cerca(c, cfg, port))
    for p in pl.plantacoes:
        pl.pecas.append(plantacao(c, p))
    for m in pl.arrimos:
        pl.pecas.append(arrimo(c, m))
    for nl in pl.obras:
        if nl.blocos:
            pl.pecas.append(Peca(f"obra_{nl.id}_{nl.marca}", nl.blocos, reserve=True))
    for ol in pl.obras_lote:
        if ol.blocos:
            pl.pecas.append(Peca(f"lote_{ol.lote}_{ol.id}", ol.blocos, reserve=True))
    pl.pecas = [p for p in pl.pecas if p.blocos]
    from mesa.obra.encaixe import molhar
    tz, tx = c.y.shape
    for p in pl.pecas:
        molhar(p.blocos, lambda q: 0 <= q[0] < tx and 0 <= q[2] < tz and c.y[q[2], q[0]] < q[1] <= c.agua[q[2], q[0]])
