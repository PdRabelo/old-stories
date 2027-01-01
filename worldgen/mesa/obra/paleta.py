"""Escolher bloco pela cara, não pelo nome.

O usuário, das três primeiras casas de forma livre: "parece que muitas vezes você faz uma combinação semântica da função/nome daquele bloco
mais do que uma combinação estética". A conta deu razão: o telhado de palha levava bétula e carvalho porque os dois "são madeira clara", e
no olho são duas cores (15 pontos de claridade de distância), jogadas em manchas na mesma água.

- `cor(bloco)`: a cor média da textura em Lab (L claridade 0 a 100; a verde/vermelho; b azul/amarelo) e o `grao`, o quanto ela é agitada.
- `distancia(a, b)`: o quanto duas texturas se separam no olho (CIE94). Até ~7 lê como o mesmo material; de ~15 para cima lê como outro.
- `perto(bloco)`, `linha(bloco)`: o que mistura com ele sem virar mancha; o que desenha uma linha sobre ele.
- `costuras(blocos)`: onde o material muda. Na quebra da forma (quina, costela, beiral) a troca desenha a casa; no meio de uma face lisa
  ela vira remendo. `mancha` é a parte do contraste que cai no segundo caso.

As cores ficam em `cores.json` (medidas dos recursos do jogo por `python -m mesa paleta --medir`), para a conta não precisar do jar.
"""

from __future__ import annotations

import json
import math
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path

import numpy as np

ARQUIVO = Path(__file__).with_name("cores.json")
PARECIDO, OUTRO = 7.0, 15.0
APAGADO = 10.0            # o telhado aprovado de menos contraste (a ferraria) tem 11; a botica de telha nova com beiral de carvalho escuro, 9
SUFIXOS = ("_stairs", "_slab", "_wall", "_vertical_slab", "_fence_gate", "_fence", "_trapdoor", "_button", "_pressure_plate")


def lab(rgb) -> np.ndarray:
    c = np.asarray(rgb, float)
    c = np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
    x = c @ np.array([[.4124, .2126, .0193], [.3576, .7152, .1192], [.1805, .0722, .9505]]) / np.array([.9505, 1, 1.089])
    f = np.where(x > .008856, np.cbrt(x), 7.787 * x + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def medir(rec=None) -> dict:
    """A cor de cada bloco de cubo inteiro do jogo e do mod, da textura da face do lado."""
    from ..olho.recursos import MOD_ASSETS, Recursos, SemRecurso
    rec = rec or Recursos()
    nomes = [f"minecraft:{n.split('/')[-1][:-5]}" for n in rec._nomes if n.startswith("assets/minecraft/blockstates/")] \
        + [f"oldstories:{p.stem}" for p in (MOD_ASSETS / "oldstories" / "blockstates").glob("*.json")]
    out = {}
    for n in sorted(nomes):
        if n.endswith(SUFIXOS) or "infested" in n:                        # a peça herda a cor do bloco inteiro
            continue
        for props in ((), (("axis", "y"),), (("facing", "north"),), (("snowy", "false"),), (("type", "double"),)):
            try:
                v = rec.variantes(n, props)
                m = rec.modelo(v[0][0][0])
                el, = m["elements"]
                if el["from"] != [0, 0, 0] or el["to"] != [16, 16, 16]:
                    break
                f = el["faces"].get("south") or next(iter(el["faces"].values()))
                t = rec.textura(m["textures"][f["texture"][1:]])
            except (SemRecurso, KeyError, IndexError, TypeError, ValueError):
                continue
            t = t[:t.shape[1]]                                            # só o primeiro quadro da textura animada
            if t[..., 3].min() > .99 and not f.get("tintindex") == 0:
                out[n] = [round(float(x), 1) for x in (*lab((t[..., :3] ** 2.2).mean((0, 1)) ** (1 / 2.2)), lab(t[..., :3])[..., 0].std())]
            break
    return out


@lru_cache(1)
def cores() -> dict:
    return json.loads(ARQUIVO.read_text(encoding="utf-8"))


@lru_cache(4096)
def inteiro(nome: str) -> str | None:
    """O bloco inteiro de onde a peça sai: `minecraft:stone_brick_stairs` -> `minecraft:stone_bricks`. None: não tem cor medida."""
    nome = nome if ":" in nome else f"minecraft:{nome}"
    c = cores()
    if nome in c:
        return nome
    base = next((nome[:-len(s)] for s in SUFIXOS if nome.endswith(s)), nome)
    for t in (base, base + "s", base + "_planks", base + "_block", base.replace("waxed_", ""), base.replace("_wood", "_log"), base.replace("smooth_", "")):
        if t in c:
            return t
    return None


def cor(nome: str) -> tuple[float, float, float, float] | None:
    n = inteiro(nome)
    return tuple(cores()[n]) if n else None


@lru_cache(65536)
def distancia(a: str, b: str) -> float:
    """CIE94 entre as cores médias. 0 quando uma das duas não tem cor medida (vidro, folha, flor: não entram na conta)."""
    p, q = cor(a), cor(b)
    if p is None or q is None:
        return 0.0
    c1, c2 = math.hypot(p[1], p[2]), math.hypot(q[1], q[2])
    dl, dc = p[0] - q[0], c1 - c2
    dh2 = max(0.0, (p[1] - q[1]) ** 2 + (p[2] - q[2]) ** 2 - dc * dc)
    return math.sqrt(dl * dl + (dc / (1 + .045 * c1)) ** 2 + dh2 / (1 + .015 * c1) ** 2)


def _tem_escada(n: str) -> bool:
    from ..olho.recursos import MOD_ASSETS
    b = n.split(":")[1]
    fams = {b, b.removesuffix("_planks"), b.removesuffix("s"), b.removesuffix("_block")}
    return any(f"minecraft:{f}_stairs" in _escadas() for f in fams) or any((MOD_ASSETS / "oldstories/blockstates" / f"{f}_stairs.json").exists() for f in fams)


@lru_cache(1)
def _escadas() -> frozenset:
    from ..olho.recursos import Recursos
    return frozenset(f"minecraft:{n.split('/')[-1][:-5]}" for n in Recursos()._nomes if n.startswith("assets/minecraft/blockstates/") and n.endswith("_stairs.json"))


def perto(nome: str, ate=PARECIDO, grao=5.0) -> list[tuple[float, str]]:
    """O que se mistura com `nome` e continua lendo como um material só: cor vizinha e grão parecido."""
    c = cor(nome)
    return sorted((round(d, 1), n) for n in cores() if n != inteiro(nome) and (d := distancia(nome, n)) <= ate and abs(cores()[n][3] - c[3]) <= grao)


def linha(nome: str, de=OUTRO, ate=45.0) -> list[tuple[float, str]]:
    """O que desenha uma linha sobre `nome`: claridade bem diferente, temperatura parecida (o matiz não briga)."""
    L, a, b, _ = cor(nome)
    return sorted((round(math.hypot(n[1] - a, n[2] - b), 1), k) for k, n in cores().items() if de <= abs(n[0] - L) <= ate)


# ================================================================== a costura

FORA = ("air", "glass", "pane", "fence", "lantern", "torch", "chain", "banner", "sign", "bars", "rope", "carpet", "button", "lever", "rail", "vine", "leaves", "candle",
        "pot", "cobweb", "light", "door", "moss_carpet", "grass", "fern", "flower", "water", "ivy", "lichen", "azalea", "campfire", "plate", "chest", "barrel", "bed", "jigsaw")
CAMPO = 24                # uma região deste tamanho para cima é um campo, não um remendo


def _solidos(blocos) -> dict:
    from .detalhe import NATURAL
    from .inspetor import PLANTAS
    out = {}
    for p, s in blocos.items():
        n = s.name.split(":")[1]
        if n in NATURAL or n in PLANTAS or any(f in n for f in FORA):
            continue
        if (m := inteiro(s.name)) is not None:
            topo = 0.5 if n.endswith("_slab") and s.get("type") == "bottom" else 1.0
            out[p] = (m, n.endswith(("_stairs", "_slab", "_wall")), topo)
    return out


def costuras(blocos) -> dict:
    """Cada par de faces vizinhas de materiais que o olho separa (distância acima de PARECIDO), com o peso da distância, cai num destes:

    - `quebra`: a forma muda junto (quina, costela, rebaixo, beiral);
    - `linha`: no plano, mas uma das partes é um traço de um bloco de largura (esteio, viga, cinta);
    - `campo`: no plano, entre duas regiões grandes (a pedra de baixo e o reboco de cima);
    - `mancha`: no plano, com um remendo de um lado.

    Devolve as partes de cada um (somam 1), `manchas` (quantas há por 100 faces), `contraste` (a distância média nas costuras) e `pares`
    (os três pares de materiais que mais fazem mancha: é por eles que se começa a mexer)."""
    b = _solidos(blocos)
    if not b:
        return dict(faces=0, quebra=1.0, linha=0.0, campo=0.0, mancha=0.0, manchas=0.0, contraste=0.0, pares=[])
    cheio = {p for p, (_, peca, _) in b.items() if not peca}
    alto: dict = {}
    for (x, y, z), (_, _, t) in b.items():
        if (x, z) not in alto or y + t > alto[x, z][0]:
            alto[x, z] = (y + t, y)
    planos: list = []                                        # (face, vizinha no mesmo plano?, vizinha)
    face: dict = {}
    for (x, y, z), (m, peca, _) in b.items():                # as paredes
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if (x + dx, y, z + dz) in b:
                continue
            f = ((x, y, z), (dx, dz))
            face[f] = m
            for ex, ey, ez in ((0, 1, 0), (abs(dz), 0, abs(dx))):
                q = (x + ex, y + ey, z + ez)
                if q in b:
                    junto = (q[0] + dx, q[1], q[2] + dz) not in b and peca == b[q][1]
                    planos.append((f, junto, (q, (dx, dz))))
                    if not junto and (frente := (q[0] + dx, q[1], q[2] + dz)) in b:   # quina para dentro: o que encosta é o que avança
                        planos[-1] = (f, False, None, b[frente][0])
    H = {c: t for c, (t, _) in alto.items()}
    for (x, z), (t, y) in alto.items():                      # o alto: telhado, terraço, cornija
        face[(x, y, z), "topo"] = b[x, y, z][0]
        for ex, ez in ((1, 0), (0, 1)):
            q = (x + ex, z + ez)
            if q not in alto:
                continue
            g = H[q] - t
            if abs(g) > 2.5:
                continue
            viz = [H[c] - H[d] for c, d in (((x, z), (x - ex, z - ez)), ((q[0] + ex, q[1] + ez), q)) if c in H and d in H and abs(H[c] - H[d]) <= 2.5]
            planos.append((((x, y, z), "topo"), abs(g - (sum(viz) / len(viz) if viz else g)) < 0.6, ((q[0], alto[q][1], q[1]), "topo")))
    pai = {f: f for f in face}

    def raiz(f):
        while pai[f] != f:
            pai[f] = pai[pai[f]]
            f = pai[f]
        return f
    for p in planos:
        if p[1] and distancia(face[p[0]], face.get(p[2], face[p[0]])) <= PARECIDO and p[2] in face:
            pai[raiz(p[0])] = raiz(p[2])
    regiao = defaultdict(list)
    for f in face:
        regiao[raiz(f)].append(f)

    @lru_cache(None)
    def traco(r) -> bool:
        """Sem nenhum 2 x 2 dentro e com três faces ou mais: é um risco, não uma mancha."""
        fs = regiao[r]
        if len(fs) < 3:
            return False
        if fs[0][1] == "topo":
            uv = {(x, z) for (x, _, z), _ in fs}
        else:
            uv = {(x + z, y) for (x, y, z), _ in fs}
        return not any((u + 1, v) in uv and (u, v + 1) in uv and (u + 1, v + 1) in uv for u, v in uv)
    soma, n, peso, ruins, pares = defaultdict(float), 0, 0.0, set(), Counter()
    for p in planos:
        f, junto, q = p[0], p[1], p[2]
        outro = p[3] if q is None else face.get(q, face[f])
        d = distancia(face[f], outro)
        if d <= PARECIDO:
            continue
        n, peso = n + 1, peso + d
        if not junto:
            soma["quebra"] += d
            continue
        ra, rb = raiz(f), raiz(q)
        if traco(ra) or traco(rb):
            soma["linha"] += d
        elif min(len(regiao[ra]), len(regiao[rb])) >= CAMPO:
            soma["campo"] += d
        else:
            soma["mancha"] += d
            pares[tuple(sorted((face[f], outro)))] += d
            ruins.add(min((ra, rb), key=lambda r: len(regiao[r])))
    t = max(peso, 1e-9)
    return dict(faces=len(face), **{k: round(soma[k] / t, 2) for k in ("quebra", "linha", "campo", "mancha")}, manchas=round(100 * len(ruins) / len(face), 2),
                contraste=round(peso / max(n, 1), 1), pares=[(a, b, round(distancia(a, b))) for (a, b), _ in pares.most_common(3)])


def contraste_do_alto(blocos, acima=3) -> dict:
    """O desenho do telhado visto de longe: a distância média entre a telha e o que a risca (costela, beiral, empena). Abaixo de APAGADO os dois viram
    uma massa só, por melhor que seja a textura da telha. Conta o bloco de cima de cada coluna, `acima` blocos ou mais do chão da obra."""
    alto: dict = {}
    for (x, y, z), (m, _, t) in _solidos(blocos).items():
        if y >= acima and ((x, z) not in alto or y + t > alto[x, z][0]):
            alto[x, z] = (y + t, m)
    pares = Counter()
    for (x, z), (h, m) in alto.items():
        for q in ((x + 1, z), (x, z + 1)):
            if q in alto and alto[q][1] != m and abs(alto[q][0] - h) <= 2.5:
                pares[tuple(sorted((m, alto[q][1])))] += 1
    d = {p: distancia(*p) for p in pares}
    pares = Counter({p: k for p, k in pares.items() if d[p] > 0})
    n = sum(pares.values())
    return dict(costuras=n, contraste=round(sum(d[p] * k for p, k in pares.items()) / n, 1) if n else 0.0, pares=[(*p, round(d[p])) for p, _ in pares.most_common(2)])


def temperatura(blocos) -> dict:
    """A cor da obra por faixa de altura: L, a, b médios do que se vê de lado, no terço de baixo, do meio e de cima."""
    b = _solidos(blocos)
    ys = [y for _, y, _ in b]
    lo, hi = min(ys), max(ys) + 1
    out = {}
    for k, nome in enumerate(("pe", "corpo", "coroa")):
        v = [cores()[m] for (x, y, z), (m, _, _) in b.items() if lo + (hi - lo) * k / 3 <= y < lo + (hi - lo) * (k + 1) / 3
             and any((x + i, y, z + j) not in b for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)))]
        out[nome] = tuple(round(float(x), 1) for x in np.mean(v, 0)[:3]) if v else None
    return out
