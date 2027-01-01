"""Telhado por volumes: a construção descreve os corpos do telhado e o kit assenta os blocos.

Cada volume (duas águas, quatro águas, uma água, pirâmide, cone) vira uma superfície: a altura de cada coluna em
meios blocos. As superfícies se juntam pela maior altura, e é daí que saem sozinhos os encontros (rincão, espigão,
cumeeira que cruza outra). Depois a superfície vira blocos: escada onde sobe um bloco, laje onde sobe meio, bloco
cheio na cumeeira, e por baixo o enchimento e o forro.

O que é de cada construção (a forma, o perfil, o material, onde vai o contorno) continua no arquivo dela. Aqui só
está o ofício de assentar telha.

Altura em meios blocos (T): uma escada ou bloco cheio no nível y enche até T = 2y + 2; uma laje de baixo, até
T = 2y + 1.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

from osw.build import shapes

from .kit import DIRS, OPOSTO, Obra, S

PERFIS = {
    "reto": [2],                    # 45°
    "baixo": [1],                   # meio bloco por bloco (alpendre)
    "sino": [1, 2, 2, 3, 4],        # beiral suave, sobe forte para a cumeeira
    "ingreme": [2, 3, 4],
    "torre": [3, 4, 4, 5],
}

_CHEIO = {"brick": "bricks", "deepslate_tile": "deepslate_tiles", "stone_brick": "stone_bricks",
          "mud_brick": "mud_bricks", "polished_granite": "polished_granite", "spruce": "spruce_planks",
          "dark_oak": "dark_oak_planks", "oak": "oak_planks", "cobbled_deepslate": "cobbled_deepslate",
          "cobblestone": "cobblestone", "mossy_cobblestone": "mossy_cobblestone", "andesite": "andesite",
          "polished_andesite": "polished_andesite", "tuff_brick": "tuff_bricks", "deepslate_brick": "deepslate_bricks",
          "granite": "granite", "blackstone": "blackstone", "polished_blackstone_brick": "polished_blackstone_bricks"}
_CHEIO |= {m: f"{m}_planks" for m in ("birch", "jungle", "acacia", "mangrove", "cherry", "bamboo", "crimson", "warped",
                                      "pale_oak")}
_CHEIO |= {k: f"{k}s" for k in ("end_stone_brick", "mossy_stone_brick", "nether_brick", "prismarine_brick", "red_nether_brick")}
_CHEIO |= {k: f"{k}_block" for k in ("purpur", "quartz")}


def cheio(familia: str) -> str:
    """O bloco inteiro da família (as 56 que o jogo tem; `tests/test_mesa_agua.py` confere uma a uma)."""
    return _CHEIO.get(familia, familia)


@dataclass
class Volume:
    """Um corpo de telhado. x0..x1, z0..z1: a projeção, com os beirais. beiral: o y da peça mais baixa.

    forma: duas_aguas | quatro_aguas | uma_agua | piramide | cone.
    eixo: a direção da cumeeira (duas águas), x ou z. sobe: para onde a uma água sobe (north/south/east/west).
    perfil: nome em PERFIS ou a lista de passos em meios blocos por bloco (o último se repete).
    telha: família das escadas e lajes (brick, deepslate_tile, spruce...). forro: o bloco do forro.
    pontas: levanta os cantos do beiral e as pontas da cumeeira (o remate que se lê de longe).
    teto: corta a altura (em meios blocos) para um topo plano, como uma mansarda."""
    nome: str
    x0: int
    x1: int
    z0: int
    z1: int
    beiral: int
    forma: str = "duas_aguas"
    eixo: str = "z"
    sobe: str = "north"
    perfil: str | list = "reto"
    telha: str = "brick"
    forro: object = None
    pontas: bool = False
    teto: int | None = None

    def passos(self):
        p = PERFIS[self.perfil] if isinstance(self.perfil, str) else list(self.perfil)
        return p

    def dentro(self, x, z) -> bool:
        if not (self.x0 <= x <= self.x1 and self.z0 <= z <= self.z1):
            return False
        if self.forma == "cone":
            cx, cz = (self.x0 + self.x1) / 2, (self.z0 + self.z1) / 2
            r = (self.x1 - self.x0 + 1) / 2
            return (x - cx) ** 2 + (z - cz) ** 2 <= (r + 0.15) ** 2
        return True

    def distancia(self, x, z) -> int:
        """Quantos blocos a coluna está acima do beiral, contando de fora para dentro."""
        dx = min(x - self.x0, self.x1 - x)
        dz = min(z - self.z0, self.z1 - z)
        if self.forma == "duas_aguas":
            return dx if self.eixo == "z" else dz
        if self.forma in ("quatro_aguas", "piramide"):
            return min(dx, dz)
        if self.forma == "uma_agua":
            return {"north": self.z1 - z, "south": z - self.z0, "east": x - self.x0, "west": self.x1 - x}[self.sobe]
        if self.forma == "cone":
            cx, cz = (self.x0 + self.x1) / 2, (self.z0 + self.z1) / 2
            r = (self.x1 - self.x0 + 1) / 2
            return max(0, int(math.floor(r - math.hypot(x - cx, z - cz) + 0.35)))
        raise ValueError(self.forma)

    def altura(self, x, z) -> int:
        d = self.distancia(x, z)
        p = self.passos()
        t = 2 * (self.beiral + 1)
        for i in range(d):
            t += p[min(i, len(p) - 1)]
        if self.teto is not None:
            t = min(t, self.teto)
        return t

    veda_meia = False

    def telha_em(self, x, z) -> str:
        return self.telha

    def so_telha(self, x, z, t) -> bool:
        """A fiada do beiral fica sem forro."""
        return t <= 2 * (self.beiral + 1)


@dataclass
class Telhado:
    volumes: list = field(default_factory=list)
    excluidos: set = field(default_factory=set)    # colunas (x, z) que o telhado não cobre (uma torre que o atravessa)
    T: dict = field(default_factory=dict)          # (x, z) -> meios blocos
    dono: dict = field(default_factory=dict)       # (x, z) -> Volume
    peca: dict = field(default_factory=dict)       # (x, z) -> y da peça de cima
    fundo: dict = field(default_factory=dict)      # (x, z) -> y mais baixo ocupado pelo telhado

    def volume(self, *a, **k) -> Volume:
        v = Volume(*a, **k)
        self.volumes.append(v)
        return v

    def juntar(self, v):
        """Um corpo livre (mesa/obra/forma.py) no mesmo telhado."""
        self.volumes.append(v)
        return v

    def excluir(self, colunas):
        """Tira colunas (x, z) de todos os volumes: a torre ou a chaminé que atravessa o telhado fica em pé no
        furo, e o telhado se encosta nela em vez de passar por dentro."""
        self.excluidos |= set(colunas)

    # ------------------------------------------------------------------ superfície
    def superficie(self):
        self.T.clear()
        self.dono.clear()
        for v in self.volumes:
            for x in range(v.x0, v.x1 + 1):
                for z in range(v.z0, v.z1 + 1):
                    if not v.dentro(x, z) or (x, z) in self.excluidos:
                        continue
                    t = v.altura(x, z)
                    if t > self.T.get((x, z), -10 ** 6):
                        self.T[(x, z)] = t
                        self.dono[(x, z)] = v
        return self.T

    def topo(self, x, z) -> int | None:
        """O y da peça de cima da coluna (None fora do telhado)."""
        return self.peca.get((x, z))

    # ------------------------------------------------------------------ blocos
    def assentar(self, o: Obra, contorno: str | None = None, onde=("empena", "cumeeira", "espigao"),
                 troca=None, cap=True, troca_enchimento=False):
        """Põe o telhado na obra. contorno: a família da borda (stone_brick, cobblestone...); onde: em que bordas
        ela entra (empena, cumeeira, espigao, beiral). troca(x, y, z, State) -> State para remendos; com
        troca_enchimento ela vale também para o bloco que aparece entre dois degraus de uma água íngreme."""
        T = self.superficie()
        for (x, z), t in T.items():
            v = self.dono[(x, z)]
            fam = v.telha_em(x, z)
            viz = {d: T.get((x + dx, z + dz)) for d, (dx, dz) in DIRS.items()}
            sobe = {d: tn - t for d, tn in viz.items() if tn is not None and tn > t}
            if t % 2 == 1:
                y = (t - 1) // 2
                s = S(f"{fam}_slab", type="bottom", waterlogged=False)
            else:
                y = t // 2 - 1
                if not sobe:
                    diag = self._diagonal_acima(x, z, t)
                    if diag:
                        s = S(f"{fam}_stairs", facing=diag, half="bottom", shape="straight", waterlogged=False)
                    else:
                        s = S(cheio(fam))
                elif max(sobe.values()) == 1:
                    s = S(f"{fam}_slab", type="top", waterlogged=False)
                else:
                    f = max(sobe, key=lambda d: (sobe[d], d))
                    s = S(f"{fam}_stairs", facing=f, half="bottom", shape="straight", waterlogged=False)
            if troca:
                s = troca(x, y, z, s)
            o.por(x, y, z, s)
            self.peca[(x, z)] = y
            # enchimento: desce até a peça do vizinho mais baixo (o lado íngreme fica de telha, não de forro)
            vizinhos = [T[(x + dx, z + dz)] for dx, dz in DIRS.values() if (x + dx, z + dz) in T]
            y_viz = (min(vizinhos) - 1) // 2 if vizinhos else y
            if vizinhos and v.veda_meia and min(vizinhos) % 2 and min(vizinhos) < t:       # acima da meia laje do vizinho se veria o forro
                y_viz -= 1
            fundo = y
            for yy in range(y - 1, y_viz, -1):
                if o.comodo_em(x, yy, z) is None:                        # o enchimento não entra em cômodo
                    miolo = S(cheio(fam))
                    o.por(x, yy, z, troca(x, yy, z, miolo) if troca and troca_enchimento else miolo)
                fundo = yy
            if v.forro is not None and not v.so_telha(x, z, t):          # o beiral fica só com a telha
                fundo -= 1
                if o.comodo_em(x, fundo, z) is None:                     # nem o forro
                    o.por(x, fundo, z, v.forro)
            self.fundo[(x, z)] = fundo
        self._resolver_escadas(o)
        self._esconder_forro(o, troca if troca_enchimento else None)
        if contorno:
            self._contorno(o, contorno, onde, cap)
        for v in self.volumes:
            if v.pontas:
                self._pontas(o, v, contorno or v.telha)
        return self

    def _esconder_forro(self, o: Obra, troca=None):
        """O forro que aparece por cima, no vão da escada vizinha que está de costas para ele, vira telha."""
        for (x, z), y in self.fundo.items():
            v = self.dono[(x, z)]
            if not v.veda_meia or v.forro is None or o.get(x, y, z) != v.forro:
                continue
            for d, (dx, dz) in DIRS.items():
                n = o.get(x + dx, y, z + dz)
                if self.peca.get((x + dx, z + dz)) == y and n is not None and n.name.endswith("_stairs") and dict(n.props)["facing"] != OPOSTO[d]:
                    miolo = S(cheio(v.telha_em(x, z)))
                    o.por(x, y, z, troca(x, y, z, miolo) if troca else miolo)
                    break

    def _diagonal_acima(self, x, z, t):
        """Canto de fora (espigão, canto do beiral): nenhum vizinho reto sobe, mas a diagonal sobe."""
        for (dx, dz) in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
            tn = self.T.get((x + dx, z + dz))
            if tn is not None and tn > t:
                return "south" if dz > 0 else "north"
        return None

    def _resolver_escadas(self, o: Obra):
        sub = {}
        for (x, z), y in self.peca.items():
            for yy in (y, y - 1):
                s = o.get(x, yy, z)
                if s is not None:
                    sub[(x, yy, z)] = s
        # o solver olha os vizinhos: dá a ele o telhado inteiro
        sub.update({p: s for p, s in o.b.items() if p in sub})
        shapes.solve(sub)
        for p, s in sub.items():
            o.b[p] = s

    # ------------------------------------------------------------------ bordas
    def bordas(self):
        """Classifica as colunas: empena (fim da cumeeira), beiral, cumeeira, espigao (canto de fora)."""
        out = {}
        T = self.T
        for (x, z), t in T.items():
            fora = [d for d, (dx, dz) in DIRS.items() if (x + dx, z + dz) not in T]
            sobe = [d for d, (dx, dz) in DIRS.items() if T.get((x + dx, z + dz), -1) > t]
            tipos = set()
            for d in fora:
                # fora para um lado em que a altura não muda ao longo da borda: empena; senão, beiral
                if OPOSTO[d] in sobe:
                    tipos.add("beiral")
                else:
                    tipos.add("empena")
            if not sobe and not self._diagonal_acima(x, z, t):
                tipos.add("cumeeira")
            out[(x, z)] = tipos
        return out

    def _contorno(self, o: Obra, fam: str, onde, cap: bool):
        tipos = self.bordas()
        for (x, z), ts in tipos.items():
            y = self.peca[(x, z)]
            s = o.get(x, y, z)
            quer = set(onde) & ts
            espigao = s is not None and s.name.endswith("_stairs") and (s.get("shape") or "").startswith("outer") \
                and "beiral" not in ts
            if espigao and "espigao" in onde:
                quer.add("espigao")
            if not quer:
                continue
            o.por(x, y, z, na_familia(s, fam))
            if "empena" in quer:                               # a empena é grossa: a camada de baixo também
                b = o.get(x, y - 1, z)
                if b is not None and y - 1 >= self.fundo.get((x, z), y):
                    o.por(x, y - 1, z, S(cheio(fam)))
            if "cumeeira" in quer and cap and s is not None and not s.name.endswith("_slab"):
                o.por(x, y + 1, z, S(f"{fam}_slab", type="bottom", waterlogged=False))

    def _pontas(self, o: Obra, v: Volume, fam: str):
        """Levanta os cantos do beiral e as pontas da cumeeira: uma escada virada para fora, um degrau acima."""
        cantos = []
        if v.forma in ("duas_aguas",):
            if v.eixo == "z":
                cantos = [(v.x0, v.z0, "west"), (v.x0, v.z1, "west"), (v.x1, v.z0, "east"), (v.x1, v.z1, "east")]
                xm = (v.x0 + v.x1) // 2
                pontas = [(xm, v.z0, "north"), (xm, v.z1, "south")]
                if (v.x1 - v.x0) % 2 == 1:
                    pontas += [(xm + 1, v.z0, "north"), (xm + 1, v.z1, "south")]
            else:
                cantos = [(v.x0, v.z0, "north"), (v.x1, v.z0, "north"), (v.x0, v.z1, "south"), (v.x1, v.z1, "south")]
                zm = (v.z0 + v.z1) // 2
                pontas = [(v.x0, zm, "west"), (v.x1, zm, "east")]
                if (v.z1 - v.z0) % 2 == 1:
                    pontas += [(v.x0, zm + 1, "west"), (v.x1, zm + 1, "east")]
        elif v.forma in ("quatro_aguas", "piramide"):
            cantos = [(v.x0, v.z0, "north"), (v.x1, v.z0, "east"), (v.x0, v.z1, "west"), (v.x1, v.z1, "south")]
            pontas = []
        else:
            return
        for x, z, f in cantos:
            if self.dono.get((x, z)) is not v:
                continue
            y = self.peca[(x, z)]
            o.por(x, y + 1, z, S(f"{fam}_stairs", facing=OPOSTO[f], half="bottom", shape="straight",
                                 waterlogged=False))
        for x, z, f in pontas:
            if self.dono.get((x, z)) is not v:
                continue
            y = self.peca[(x, z)]
            # a ponta substitui a laje da cumeeira e assenta em bloco cheio: sobre uma laje ela ficaria com meio
            # bloco de ar embaixo e leria como peça solta
            base = o.get(x, y, z)
            if base is not None and base.name.endswith("_slab"):
                o.por(x, y, z, S(cheio(fam)))
            o.por(x, y + 1, z, S(f"{fam}_stairs", facing=OPOSTO[f], half="bottom", shape="straight",
                                 waterlogged=False))

    # ------------------------------------------------------------------ paredes
    def empena(self, o: Obra, eixo_linha: str, linha: int, a0: int, a1: int, y0: int, material):
        """Fecha a parede sob o telhado numa linha (z = linha se eixo_linha == "z", x = linha se "x"), de y0 até
        logo abaixo do fundo do telhado."""
        for a in range(a0, a1 + 1):
            x, z = (a, linha) if eixo_linha == "z" else (linha, a)
            f = self.fundo.get((x, z))
            if f is None:
                continue
            for y in range(y0, f):
                if o.comodo_em(x, y, z) is None:
                    o.por(x, y, z, material(x, y, z) if callable(material) else material)


def na_familia(s, fam: str):
    """A mesma peça (escada, laje, bloco) em outra família."""
    if s is None:
        return S(cheio(fam))
    n = s.name.split(":")[1]
    if n.endswith("_stairs"):
        return S(f"{fam}_stairs", **dict(s.props))
    if n.endswith("_slab"):
        return S(f"{fam}_slab", **dict(s.props))
    return S(cheio(fam))
