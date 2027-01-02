"""Quanto assunto há em volta de quem anda, e onde o caminho esvazia (docs/LUGAR_METODO.md).

    python -m mesa densidade <lugar> [--trechos N]

Assunto é o que não é chão, capim nem folhagem comum: raiz, pedra, flor, planta de forma própria, e tudo o que alguém pôs ali. A cada
PASSO blocos de estrada, trilha e percurso, dentro de ALCANCE de quem anda:

- **cobertura**: a parte dos quadrados de 4 x 4 em que há assunto na altura dos olhos;
- **variedade**: quantos assuntos diferentes se contam;
- **de gente**: a parte da cobertura que alguém pôs ali (cena, obra, cerca).

A régua é um pedaço do próprio lugar que já está bom, dito na ficha de pontos (`densidade: {regua: [x0, z0, x1, z1]}`): a média dele é 100%. O
que fica abaixo de VAZIO da régua por mais de dois passos vira trecho, e o trecho pede cena, planta de porte ou pedra. Vazio de propósito (a
clareira que prepara a vista) se escreve na ficha: `respiro: [[x, z, raio, "motivo"]]`.

De passagem ele confere se o caminho é caminho: água que não se salta (mais de PULO blocos sem nada em que pisar) aparece como NADO, e o cubo de barro em pé
no meio da trilha, sem o meio degrau, como TROPEÇO. No fim vem a natureza do lugar (`natural.py`): fundo, quedas, mata, noite e repetição. O trecho que é a nado de propósito leva `nado: true` na linha do percurso.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

from . import externa, pontos

PASSO = 4
ALCANCE = 14
TILE = 4
FAIXA = (-1, 9)                 # do chão à altura em que ainda se olha sem levantar a cabeça
VAZIO = 0.5
BARRO = ("packed_mud", "rooted_dirt", "coarse_dirt", "mud_bricks", "dirt_path")
PULO = 3                        # o que se salta de uma margem à outra; mais do que isto é nado
MOLE = ("air", "water", "light", "vine", "river_reed", "lily_pad", "kelp", "kelp_plant", "seagrass", "tall_seagrass", "glowing_waterweed", "willow_curtain")
COMUM = ("air", "water", "grass_block", "dirt", "coarse_dirt", "rooted_dirt", "podzol", "mud", "packed_mud", "moss_block", "sand", "gravel", "clay", "stone",
         "sandstone", "farmland", "dirt_path", "short_grass", "tall_grass", "fern", "large_fern", "seagrass", "tall_seagrass", "moss_carpet", "vine", "light",
         "andesite", "tuff", "diorite", "granite", "bedrock", "kelp", "kelp_plant", "sugar_cane", "lily_pad", "white_sand", "river_reed", "willow_curtain",
         "glowing_waterweed", "giant_lily_pad", "snow")


def comum(nome: str) -> bool:
    c = nome.split(":")[-1]
    return c in COMUM or c.endswith("_leaves") or c.startswith("infested")


@dataclass
class Campo:
    x0: int
    z0: int
    tem: np.ndarray                      # [tz, tx] bool: o quadrado tem assunto
    gente: np.ndarray                    # [tz, tx] bool: e alguém o pôs ali
    nomes: list = field(repr=False, default_factory=list)          # [tz][tx] set de nomes
    seco: np.ndarray = field(repr=False, default=None)              # [z, x] bool: aqui se pisa sem molhar o pé
    barro: np.ndarray = field(repr=False, default=None)             # [z, x] int: a altura do chão de trilha nu, sem nada por cima; -99 no resto

    def em(self, x, z) -> tuple[float, int, float]:
        """(cobertura, variedade, de gente) em volta de (x, z)."""
        r = ALCANCE / TILE
        cx, cz = (x - self.x0) / TILE, (z - self.z0) / TILE
        n = tem = gente = 0
        vistos = set()
        for j in range(max(0, int(cz - r)), min(self.tem.shape[0], int(cz + r) + 1)):
            for i in range(max(0, int(cx - r)), min(self.tem.shape[1], int(cx + r) + 1)):
                if math.hypot(i + 0.5 - cx, j + 0.5 - cz) > r:
                    continue
                n += 1
                tem += self.tem[j, i]
                gente += self.gente[j, i]
                vistos |= self.nomes[j][i]
        return tem / max(n, 1), len(vistos), gente / max(n, 1)


def campo(v, montagem, caixa) -> Campo:
    c = montagem[0]
    x0, z0, x1, z1 = caixa
    tx, tz = (x1 - x0) // TILE, (z1 - z0) // TILE
    conta = np.zeros((tz, tx), int)
    gente = np.zeros((tz, tx), bool)
    nomes = [[set() for _ in range(tx)] for _ in range(tz)]
    natural = ("arvore:", "folha:", "rocha:")
    dono, b = {}, externa.blocos(v, montagem, caixa)
    seco = (c.agua <= c.y)[z0:z1, x0:x1].copy()
    nu = lambda x, y, z: (s := b.get((x, y, z))) is None or comum(s.name)
    barro = np.full(seco.shape, -99)
    for z in range(z0, z1):
        for x in range(x0, x1):
            y = int(c.y[z, x])
            if seco[z - z0, x - x0] and (s := b.get((x, y, z))) is not None and s.name.split(":")[-1] in BARRO and nu(x, y + 1, z):
                barro[z - z0, x - x0] = y
    for quem, celulas in externa.camadas(v, montagem, caixa):
        if not quem.startswith(natural):
            dono.update(dict.fromkeys(celulas, quem))
    for (x, y, z), s in b.items():
        if x0 <= x < x1 and z0 <= z < z1 and 0 <= y - int(c.agua[z, x]) <= 2 and s.name.split(":")[-1] not in MOLE:
            seco[z - z0, x - x0] = True
        i, j = (x - x0) // TILE, (z - z0) // TILE
        if not (0 <= i < tx and 0 <= j < tz) or comum(s.name) and (x, y, z) not in dono or s.name == "minecraft:air":
            continue
        chao = max(int(c.y[z, x]), int(c.agua[z, x]))
        if not FAIXA[0] <= y - chao <= FAIXA[1] or (x, y, z) in dono and comum(s.name):
            continue
        conta[j, i] += 1
        gente[j, i] |= (x, y, z) in dono
        nomes[j][i].add(s.name.split(":")[-1])
    return Campo(x0, z0, conta >= 2, gente & (conta >= 2), nomes, seco, barro)


def tropecos(f: Campo, ps) -> list[tuple]:
    """Onde quem segue a linha encontra um cubo de barro em pé: dois quadrados seguidos de trilha nua com um bloco ou mais de diferença."""
    out, ant = [], None
    for q in _fino(ps):
        x, z = int(q[0]) - f.x0, int(q[1]) - f.z0
        if (x, z) == ant:
            continue
        if ant and min(f.barro[z, x], f.barro[ant[1], ant[0]]) > -99 and f.barro[z, x] != f.barro[ant[1], ant[0]]:
            out.append((x + f.x0, z + f.z0))
        ant = x, z
    return out


def _fino(ps):
    return [(xa + (xb - xa) * k / 8, za + (zb - za) * k / 8) for (xa, za), (xb, zb) in zip(ps, ps[1:]) for k in range(8)]


def a_nado(f: Campo, ps) -> list[tuple]:
    """Os trechos da linha em que não há onde pisar nem a um bloco para o lado, compridos demais para um salto: [(de, até, blocos)]."""
    out, fila = [], []
    for q in [*_fino(ps), None]:
        if q is not None:
            x, z = int(q[0]) - f.x0, int(q[1]) - f.z0
            if not f.seco[max(0, z - 1):z + 2, max(0, x - 1):x + 2].any():
                fila.append(q)
                continue
        if fila and (d := sum(math.dist(a, b) for a, b in zip(fila, fila[1:])) + 2) > PULO:          # mais um bloco de cada lado, o da folga
            out.append((fila[0], fila[-1], round(d)))
        fila = []
    return out


def caminhos(v, p, caixa) -> dict[str, list]:
    """As linhas por onde se anda: o percurso da ficha e toda estrada e trilha da mesa dentro da caixa."""
    linhas = {t["id"]: t["linha"] for t in p["percurso"]}
    linhas |= {m["id"]: m["pontos"] for m in v.marcas if m.get("tipo") == "linha" and m.get("classe") in ("estrada", "trilha")}
    out = {}
    for nome, l in linhas.items():
        ps, sobra = [], 0.0
        for (xa, za), (xb, zb) in zip(l, l[1:]):
            d = math.dist((xa, za), (xb, zb))
            k = sobra
            while k < d:
                ps.append((xa + (xb - xa) * k / d, za + (zb - za) * k / d))
                k += PASSO
            sobra = k - d
        x0, z0, x1, z1 = caixa
        ps = [q for q in ps if x0 + ALCANCE <= q[0] < x1 - ALCANCE and z0 + ALCANCE <= q[1] < z1 - ALCANCE]
        if ps:
            out[nome] = ps
    return out


def medir(v, lugar, montagem, caixa=None) -> dict:
    p = pontos.ler(v, lugar)
    d = p.get("densidade") or {}
    if not d.get("regua"):
        raise ValueError(f"{lugar}: a ficha de pontos não diz a régua da densidade (densidade: {{regua: [x0, z0, x1, z1]}})")
    caixa = tuple(d.get("caixa") or caixa or pontos.caixa_do_lugar(v, p, 24))
    f = campo(v, montagem, caixa)
    x0, z0, x1, z1 = d["regua"]
    alvo = [f.em(x, z) for x in range(x0, x1, PASSO) for z in range(z0, z1, PASSO)]
    regua = tuple(float(np.median([a[k] for a in alvo])) for k in range(3))
    nota = lambda m: math.sqrt(min(m[0] / max(regua[0], 1e-6), 1.5) * min(m[1] / max(regua[1], 1e-6), 1.5))
    respiro = d.get("respiro") or []
    linhas, trechos = {}, []
    for nome, ps in caminhos(v, p, caixa).items():
        ms = [(q, f.em(*q)) for q in ps]
        linhas[nome] = [(q, m, nota(m)) for q, m in ms]
        fila = []
        for q, m, n in [*linhas[nome], (None, None, 9)]:
            if n < VAZIO and not any(math.dist(q, (rx, rz)) <= r for rx, rz, r, _ in respiro):
                fila.append((q, n, m))
                continue
            if len(fila) > 2:
                trechos.append(dict(linha=nome, de=fila[0][0], ate=fila[-1][0], blocos=PASSO * len(fila), nota=float(np.mean([a[1] for a in fila])),
                                    pior=min(fila, key=lambda a: a[1])[0], de_gente=float(np.mean([a[2][2] for a in fila]))))
            fila = []
    de_proposito = {t["id"] for t in p["percurso"] if t.get("nado")}
    nados = [(nome, *t) for nome, ps in linhas.items() if nome not in de_proposito for t in a_nado(f, [q[0] for q in ps])]
    pedras = sorted({(nome, t) for nome, ps in linhas.items() for t in tropecos(f, [q[0] for q in ps])})
    return dict(regua=regua, nados=nados, tropecos=pedras, linhas=linhas, trechos=sorted(trechos, key=lambda t: t["nota"] * 10 - t["blocos"] / 40), campo=f, caixa=caixa, nota=nota)


def imprimir(r, quantos=20):
    c, n, g = r["regua"]
    print(f"A régua: assunto em {c:.0%} do chão em volta, {n:.0f} coisas diferentes, {g:.0%} posto por gente")
    for nome, ps in r["linhas"].items():
        ns = [q[2] for q in ps]
        print(f"  {nome:14} {PASSO * len(ps):4} blocos   {np.mean(ns):4.0%} da régua   pior {min(ns):4.0%}   abaixo da metade em {np.mean([x < VAZIO for x in ns]):.0%} dele")
    for t in r["trechos"][:quantos]:
        a, b, p = t["de"], t["ate"], t["pior"]
        print(f"  VAZIO  {t['linha']}: {t['blocos']} blocos de ({a[0]:.0f}, {a[1]:.0f}) a ({b[0]:.0f}, {b[1]:.0f}), {t['nota']:.0%} da régua, "
              f"o pior em ({p[0]:.0f}, {p[1]:.0f})")
    for nome, a, b, n in r["nados"]:
        print(f"  NADO   {nome}: {n} blocos sem onde pisar, de ({a[0]:.0f}, {a[1]:.0f}) a ({b[0]:.0f}, {b[1]:.0f})")
    for nome, (x, z) in r["tropecos"]:
        print(f"  TROPEÇO {nome}: um bloco em pé na trilha em ({x}, {z})")
    if not r["trechos"]:
        print("  nenhum trecho vazio")


def desenhar(v, montagem, r, arq, k=4):
    """De cima: o chão, o calor da densidade em cada quadrado e as linhas pintadas pela nota (vermelho vazio, verde na régua)."""
    from PIL import Image, ImageDraw
    c, f = montagem[0], r["campo"]
    x0, z0, x1, z1 = r["caixa"]
    y = c.y[z0:z1, x0:x1].astype(float)
    luz = np.clip(0.5 + (y - np.roll(y, 1, 0)) * 0.12 + (y - np.roll(y, 1, 1)) * 0.12, 0.2, 0.9)
    base = np.where((c.agua[z0:z1, x0:x1] > y)[..., None], np.array([70, 105, 150]), np.array([105, 125, 92])) * luz[..., None] * 1.3
    im = Image.fromarray(np.clip(base, 0, 255).astype("uint8")).resize(((x1 - x0) * k, (z1 - z0) * k), 0)
    d = ImageDraw.Draw(im, "RGBA")
    for j, i in zip(*np.nonzero(f.tem)):
        a = (i * TILE * k, j * TILE * k, (i + 1) * TILE * k - 2, (j + 1) * TILE * k - 2)
        d.rectangle(a, fill=(240, 170, 60, 170) if f.gente[j, i] else (150, 200, 90, 130))
    for ps in r["linhas"].values():
        for (x, z), _, n in ps:
            t = min(n, 1.0)
            cor = (int(235 * min(1, 2 - 2 * t)), int(215 * min(1, 2 * t)), 40, 255)
            X, Z = (x - x0) * k, (z - z0) * k
            d.ellipse((X - 6, Z - 6, X + 6, Z + 6), fill=cor, outline=(20, 20, 20, 255))
    for x in range(x0 - x0 % 20 + 20, x1, 20):
        d.text(((x - x0) * k, 2), str(x), fill=(255, 255, 255, 255))
    for z in range(z0 - z0 % 20 + 20, z1, 20):
        d.text((2, (z - z0) * k), str(z), fill=(255, 255, 255, 255))
    arq.parent.mkdir(parents=True, exist_ok=True)
    im.save(arq)
    return arq


def rodar(v, a) -> int:
    from .avaliar import SAIDA
    from .terreno import guardado
    m = guardado.carregar_ou_montar(v)[:3]
    r = medir(v, a.id, m)
    imprimir(r, a.trechos)
    from . import natural
    natural.imprimir(natural.medir(v, m, r["caixa"], {k: [q[0] for q in ps] for k, ps in r["linhas"].items()}))
    print(desenhar(v, m, r, SAIDA / v.id / a.id / "densidade.png"))
    return 0
