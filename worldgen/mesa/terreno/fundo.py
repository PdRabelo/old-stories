"""O que há debaixo d'água (docs/LUGAR_METODO.md, "Água"): canteiros no leito de rio e remanso, cada um de um tipo, com clareira entre eles.

`vegetacao/fundo.yaml`:

    trechos:
      - {id: rio_do_vau, caixa: [x0, z0, x1, z1], passo: 9, pesos: {recife: 4, prado: 4, jardim: 3, tronco: 2, achado: 1.5, seixos: 2, ossada: 0.3, ruina: 0.4}}

  passo   de quantos em quantos blocos cabe um canteiro (a posição treme dentro da casa da grade)
  pesos   quanto de cada tipo; um canteiro nunca repete o tipo dos dois mais próximos já postos

Por que existe. Só a cena do barco partido tinha fundo; o resto do rio era alga sorteada célula a célula, e quem mergulhava via o mesmo tanque em toda parte ("a densidade
só vai até a região do barco", 2027-01-02). O número que separa os dois casos, medido naquele dia: numa janela de 9 por 9 de água com três ou mais de fundura, quantas
colunas têm no leito alguma coisa que não é alga, e de quantos tipos (`medir`). Em volta do barco: mediana de 25% e 6 tipos. No resto: 0%, e 81% das janelas vazias.

Entra depois das obras: o que já está ocupado (casco, estaca, arco) fica como está, com um bloco de folga. Nada passa de dois blocos abaixo da superfície, para quem nada
e para o bote não baterem.
"""

from __future__ import annotations

import math

import numpy as np

from . import plantas as forja
from ..obra import natureza as nt
from ..obra.kit import DIRS, Obra, S, papel

PESOS = {"recife": 4, "prado": 4, "jardim": 3, "tronco": 2, "achado": 1.5, "seixos": 2, "ossada": 0.3, "ruina": 0.4, "baixio": 5}
MINIMO = {"recife": 4, "prado": 3, "jardim": 3, "tronco": 4, "achado": 3, "seixos": 2, "ossada": 5, "ruina": 5, "baixio": 1}         # a água que cada um pede
MAXIMO = {"baixio": 2}


MOLES = ("kelp", "kelp_plant", "seagrass", "tall_seagrass", "sea_pickle", "glowing_waterweed", "river_sponge", "river_clam", "sunken_finds", "imperial_brick_slab")


class Leito:
    """O leito como obra: `o.chao` é o fundo, e só se põe onde há água por cima."""

    def __init__(self, c, caixa, ocupado, chave: str):
        x0, z0, x1, z1 = (int(k) for k in caixa)
        self.o = o = Obra(f"fundo_{chave}")
        self.agua = {}
        prof = c.agua[z0:z1, x0:x1] - c.y[z0:z1, x0:x1]
        sub = c.molhado[z0:z1, x0:x1] & ((prof >= 3) | (prof >= 1) & (c.planta[z0:z1, x0:x1] == 0))             # no raso, o junco da margem já tem dono
        for j, i in np.argwhere(sub).tolist():
            p = (i + x0, j + z0)
            if p not in ocupado:
                self.agua[p] = int(c.agua[p[1], p[0]])
                o.chao[p] = int(c.y[p[1], p[0]])

    def prof(self, x, z) -> int:
        return self.agua[x, z] - self.o.chao[x, z] if (x, z) in self.agua else 0

    def cabe(self, x, y, z, folga=1) -> bool:
        return (x, z) in self.agua and y <= self.agua[x, z] - folga

    def por(self, x, y, z, s, folga=1) -> bool:
        if not self.cabe(x, y, z, folga) or y < self.o.chao[x, z]:
            return False
        self.o.por(x, y, z, s)
        return True

    def topo(self, x, z) -> int:
        y = self.o.chao[x, z]
        while (x, y + 1, z) in self.o.b and self.o.cheio(x, y + 1, z):
            y += 1
        return y

    def mole(self, x, z) -> bool:
        """O que está no alto da coluna é planta ou bicho: em cima dele não se põe nada."""
        s = self.o.b.get((x, self.topo(x, z), z))
        return s is not None and s.name.split(":")[1] in MOLES

    def vive(self, x, z, quem, look, face="floor", facing=None) -> bool:
        """Uma peça viva, com água dentro, em cima do que houver na coluna."""
        if (x, z) not in self.agua:
            return False
        y = self.topo(x, z) + 1
        if (x, y, z) in self.o.b or self.mole(x, z):
            return False
        f = facing or ("north", "east", "south", "west")[int(self.o.acaso("vira", x, z) * 4)]
        return self.por(x, y, z, papel(quem, face=face, facing=f, look=look, waterlogged=True))


def _roda(L, cx, cz, r, chave, solto=0.7):
    o = L.o
    return [(x, z) for x in range(int(cx - r) - 1, int(cx + r) + 2) for z in range(int(cz - r) - 1, int(cz + r) + 2)
            if (x, z) in L.agua and math.hypot(x - cx, z - cz) <= r * (1 + solto * (o.ruido(chave, x, z, 2.2) - 0.5))]


def _pele(L, cels, pesos, chave):
    """Troca a pele do leito em mancha."""
    o, total = L.o, sum(p for _, p in pesos)
    for x, z in cels:
        k = o.ruido("pele" + chave, x, z, 2.6) * total
        for b, p in pesos:
            k -= p
            if k <= 0:
                break
        o.por(x, o.chao[x, z], z, S(b) if ":" not in b else S(b))


def _pedra(L, cx, cz, r, chave, bloco):
    """Um matacão meio enterrado, sempre a dois blocos da superfície."""
    o, tops = L.o, set()
    g = o.chao.get((cx, cz))
    if g is None:
        return tops
    for x in range(int(cx - r) - 1, int(cx + r) + 2):
        for z in range(int(cz - r) - 1, int(cz + r) + 2):
            if (x, z) not in L.agua:
                continue
            for y in range(o.chao[x, z] + 1, int(g + r * 1.5) + 2):
                q = math.hypot((x - cx) / r, (z - cz) / r, (y - g - 0.3) / (r * 1.1))
                if q <= 1 + 0.55 * (o.ruido(chave, x + 1.9 * y, z - 1.6 * y, 2.0) - 0.5) and (y == o.chao[x, z] + 1 or o.cheio(x, y - 1, z)) and L.por(x, y, z, bloco(x, y, z), 2):
                    tops.add((x, z))
    return tops


def _molho(L, x, z, alto, nome):
    """Uma haste de alga de `alto` blocos, acabando um abaixo da superfície."""
    o, y0 = L.o, L.topo(x, z) + 1
    alto = min(alto, L.agua[x, z] - y0)
    if alto < 1 or (x, y0, z) in o.b or L.mole(x, z):
        return
    if nome == "kelp":
        for k in range(alto - 1):
            o.por(x, y0 + k, z, S("kelp_plant"))
        o.por(x, y0 + alto - 1, z, S("kelp", age=25))
    elif nome == "tall_seagrass" and alto >= 2:
        o.por(x, y0, z, S("tall_seagrass", half="lower"))
        o.por(x, y0 + 1, z, S("tall_seagrass", half="upper"))
    elif nome == "alga":
        for k in range(alto):
            o.por(x, y0 + k, z, papel("alga", part="single" if alto == 1 else "base" if k == 0 else "top" if k == alto - 1 else "middle", waterlogged=True))
    else:
        o.por(x, y0, z, S("seagrass"))


def recife(L, x, z, n):
    """Três a cinco pedras encostadas, com esponja em cima e marisco no pé."""
    o = L.o
    escuro = o.acaso("tom", n) < 0.5
    bloco = lambda a, b, c: S("mossy_cobblestone" if (k := o.ruido("veio", a + b, c - b, 2.0)) > 0.58 else ("tuff" if escuro else "stone") if k > 0.3 else "moss_block" if k < 0.14 else "andesite")
    tops = set()
    for k in range(3 + int(o.acaso("quantas", n) * 3)):
        a = o.acaso("a", n, k) * 6.28
        d = 0 if k == 0 else 1.6 + 2.4 * o.acaso("d", n, k)
        cx, cz = round(x + math.cos(a) * d), round(z + math.sin(a) * d)
        if (cx, cz) in L.agua:
            tops |= _pedra(L, cx, cz, min(2.9 if k == 0 else 1.9, max(0.9, (L.prof(cx, cz) - 2) / 1.5)) * (0.75 + 0.35 * o.acaso("r", n, k)), f"r{n}{k}", bloco)
    especie = int(o.acaso("especie", n) * 6)
    for c in sorted(tops):
        k = o.acaso("sobre", *c)
        if k < 0.2:
            L.vive(*c, "esponja", especie if o.acaso("mesma", *c) < 0.7 else int(o.acaso("outra", *c) * 6))
        elif k < 0.3:
            _molho(L, *c, 1, "seagrass")
    for c in sorted({(a + i, b + j) for a, b in tops for i, j in DIRS.values()} - tops):
        if c in L.agua and o.acaso("pe", *c) < 0.26:
            L.vive(*c, "mexilhao", int(o.acaso("m", *c) * 5)) if o.acaso("qual", *c) < 0.45 else _molho(L, *c, 2 + int(2 * o.acaso("h", *c)), "tall_seagrass")


def prado(L, x, z, n):
    """Mata de alga: alta no meio e rala na beira, de uma espécie só; às vezes é a que acende."""
    o = L.o
    nome = ("kelp", "tall_seagrass", "alga", "kelp", "tall_seagrass")[int(o.acaso("nome", n) * 5)]
    r = 3.0 + 2.2 * o.acaso("r", n)
    for a, b in _roda(L, x, z, r, f"p{n}"):
        d = math.hypot(a - x, b - z) / r
        if o.acaso("haste", a, b) < 0.72 - 0.35 * d:
            _molho(L, a, b, max(1, round(L.prof(a, b) * (0.8 - 0.5 * d) * (0.7 + 0.5 * o.acaso("h", a, b)))), nome)
        elif o.acaso("chao", a, b) < 0.3:
            _molho(L, a, b, 1, "seagrass")


def jardim(L, x, z, n):
    """Cama de musgo com esponjas de toda forma e uma ou duas acesas."""
    o = L.o
    cels = _roda(L, x, z, 2.6 + 1.2 * o.acaso("r", n), f"j{n}")
    _pele(L, cels, [("moss_block", 4), ("mud", 1), ("gravel", 1)], "j")
    for a, b in cels:
        k = o.acaso("planta", a, b)
        if k < 0.3:
            L.vive(a, b, "esponja", int(o.ruido("esp", a, b, 2.0) * 5.99))
        elif k < 0.36:
            L.por(a, L.topo(a, b) + 1, b, S("sea_pickle", pickles=1 + int(3 * o.acaso("pk", a, b)), waterlogged=True))
        elif k < 0.55:
            _molho(L, a, b, 1 + int(2 * o.acaso("h", a, b)), "alga" if k < 0.44 else "seagrass")


def tronco(L, x, z, n):
    """Um pau que afundou: deitado, com a raiz para cima de um lado e a esponja tomando conta."""
    o = L.o
    a = o.acaso("rumo", n) * 6.28
    c = 2.5 + 2.5 * o.acaso("c", n)
    dx, dz = math.cos(a), math.sin(a)
    p, q = (round(x - dx * c), round(z - dz * c)), (round(x + dx * c), round(z + dz * c))
    if p not in L.agua or q not in L.agua:
        return seixos(L, x, z, n)
    gy = lambda c_: o.chao[c_]
    antes = set(o.b)
    nt.tronco(o, [(p[0], gy(p) + 1.2, p[1]), (q[0], gy(q) + 0.8, q[1])], [1.1 + 0.4 * o.acaso("g", n), 0.7], ("dark_oak", "spruce", "oak")[int(o.acaso("casca", n) * 3)], chave=f"t{n}")
    for k in range(3):                                                                       # a raiz
        b = a + 3.14 + (k - 1) * 0.9
        nt.tronco(o, [(p[0], gy(p) + 1.4, p[1]), (p[0] + math.cos(b) * 2.0, gy(p) + 1.6 + k % 2 * 1.4, p[1] + math.sin(b) * 2.0)], [0.7, 0.5], "spruce", chave=f"t{n}{k}")
    novos = set(o.b) - antes
    for c_ in novos:                                                                         # o que saiu da água ou do lugar volta
        if (c_[0], c_[2]) not in L.agua or not L.cabe(*c_, 2) or c_[1] < o.chao[c_[0], c_[2]]:
            o.tirar(*c_)
    for c_ in sorted({(k[0], k[2]) for k in novos}):
        if c_ in L.agua and o.acaso("sobre", *c_) < 0.34:
            L.vive(*c_, "esponja", int(o.acaso("e", *c_) * 6))


def achado(L, x, z, n):
    """O que alguém perdeu, meio enterrado num monte de cascalho, com marisco em volta."""
    o = L.o
    cels = _roda(L, x, z, 2.2, f"a{n}")
    _pele(L, cels, [("gravel", 4), ("sand", 2), ("mud", 1)], "a")
    L.vive(x, z, "afundado", int(o.acaso("qual", n) * 8))
    resto = [c for c in cels if c != (x, z)]
    for k, c in enumerate(sorted(resto, key=lambda c: o.acaso("ordem", n, *c))[:5]):
        if k == 0 and o.acaso("dois", n) < 0.4:
            L.vive(*c, "afundado", int(o.acaso("outro", n) * 8))
        elif k < 3:
            L.vive(*c, "mexilhao", int(o.acaso("m", *c) * 5))
        else:
            _molho(L, *c, 2, "tall_seagrass")


def seixos(L, x, z, n):
    """Banco de areia e cascalho, quase nu: é a clareira que deixa ver os outros."""
    o = L.o
    cels = _roda(L, x, z, 3.0 + 1.5 * o.acaso("r", n), f"s{n}", 0.9)
    _pele(L, cels, [("gravel", 4), ("sand", 3), ("mud", 1)], "s")
    for c in cels:
        if o.acaso("marisco", *c) < 0.06:
            L.vive(*c, "mexilhao", int(o.acaso("m", *c) * 5))


def baixio(L, x, z, n):
    """O raso: a água que se atravessa a pé, clara até o fundo. Areia penteada em línguas de cascalho e barro, um punhado de marisco e, em um de cada três, um tufo de junco."""
    o = L.o
    cels = [c for c in _roda(L, x, z, 3.5 + 2.5 * o.acaso("r", n), f"b{n}", 1.0) if L.prof(*c) <= 2]
    lingua = [c for c in cels if o.ruido("lingua", c[0] * 0.45 + c[1] * 0.2, c[1] * 1.1 - c[0] * 0.3, 2.0) > 0.42]
    _pele(L, lingua, [("gravel", 4), ("mud", 2.5), ("coarse_dirt", 1.5)], f"b{n}")
    junco = o.acaso("junco", n) < 0.34
    for a, b in cels:
        k, d, y = o.acaso("raso", a, b), math.hypot(a - x, b - z), L.topo(a, b) + 1
        if (a, y, b) in o.b or y > L.agua[a, b] or L.mole(a, b):
            continue
        if junco and d < 2.2 and k < 0.6:
            topo = L.agua[a, b] + 1 + int(1.6 * o.acaso("alto", a, b))
            for yy in range(y, topo + 1):
                o.por(a, yy, b, papel("junco", part="single", waterlogged=yy <= L.agua[a, b]))
        elif k < 0.16:
            o.por(a, y, b, S("seagrass"))
        elif k < 0.22:
            o.por(a, y, b, papel("mexilhao", face="floor", facing=("north", "east", "south", "west")[int(o.acaso("vira", a, b) * 4)], look=int(o.acaso("m", a, b) * 5), waterlogged=True))


def ossada(L, x, z, n):
    """A espinha de um bicho do tamanho de um bote: a fileira de costelas saindo da lama."""
    o = L.o
    ao_x = o.acaso("eixo", n) < 0.5
    for k in range(-4, 5):
        a, b = (x + k, z) if ao_x else (x, z + k)
        if (a, b) not in L.agua:
            continue
        L.por(a, o.chao[a, b] + 1, b, S("bone_block", axis="x" if ao_x else "z"), 2)
        if k % 2 == 0 and abs(k) < 4:
            alto = 3 if abs(k) < 3 else 2
            for s in (1, -1):
                if o.acaso("quebrou", n, k, s) < 0.2:
                    alto = 1
                for h in range(alto):
                    p = (a, b + s * (1 + (h > 0))) if ao_x else (a + s * (1 + (h > 0)), b)
                    if p in L.agua:
                        L.por(p[0], o.chao[a, b] + 1 + h, p[1], S("bone_block", axis="y"), 2)
    for c in _roda(L, x, z, 4.0, f"o{n}"):
        if o.acaso("musgo", *c) < 0.14:
            L.vive(*c, "esponja", int(o.acaso("e", *c) * 6))


def ruina(L, x, z, n):
    """Um pedaço do Antigo Império que o rio trouxe da Fenda: a coluna partida, um toco em pé e o resto deitado."""
    o = L.o
    for h in range(2 + int(2 * o.acaso("h", n))):
        L.por(x, o.chao[x, z] + 1 + h, z, S("oldstories:imperial_pillar"), 2)
    i, j = list(DIRS.values())[int(o.acaso("rumo", n) * 4)]
    for k in range(2, 7):
        c = (x + i * k, z + j * k + (k > 4) * abs(i))
        if c in L.agua and k != 4:
            L.por(c[0], o.chao[c] + 1, c[1], S("oldstories:imperial_pillar" if k % 2 else "oldstories:imperial_brick"), 2)
    for c in _roda(L, x + 2 * i, z + 2 * j, 3.2, f"u{n}"):
        k = o.acaso("caco", *c)
        if k < 0.1:
            L.vive(*c, "esponja", int(o.acaso("e", *c) * 6))
        elif k < 0.16 and (c[0], o.chao[c] + 1, c[1]) not in o.b:
            L.por(c[0], o.chao[c] + 1, c[1], S("oldstories:imperial_brick_slab", type="bottom", waterlogged=True), 2)


TIPOS = {f.__name__: f for f in (recife, prado, jardim, tronco, achado, seixos, ossada, ruina, baixio)}


def semear(c, trecho: dict, ocupado: set) -> dict:
    """{(x, y, z): State} do trecho. `ocupado`: colunas que já têm dono."""
    L = Leito(c, trecho["caixa"], ocupado, trecho["id"])
    o, passo = L.o, float(trecho.get("passo", 9))
    pesos = {**PESOS, **(trecho.get("pesos") or {})}
    x0, z0, x1, z1 = trecho["caixa"]
    postos, n = [], 0
    for i in range(int((x1 - x0) / passo) + 1):
        for j in range(int((z1 - z0) / passo) + 1):
            n += 1
            x = round(x0 + (i + 0.5 * (j % 2) + 0.15 + 0.7 * o.acaso("x", i, j)) * passo)
            z = round(z0 + (j + 0.15 + 0.7 * o.acaso("z", i, j)) * passo)
            if (x, z) not in L.agua:
                continue
            perto = [t for _, t in sorted((math.dist((x, z), p), t) for *p, t in postos)[:2]]
            pode = [(t, p) for t, p in sorted(pesos.items()) if p > 0 and t not in perto and MINIMO[t] <= L.prof(x, z) <= MAXIMO.get(t, 99)
                    and not (t in ("ossada", "ruina") and any(t == u and math.dist((x, z), q) < 90 for *q, u in postos))]
            if not pode and 1 <= L.prof(x, z) <= MAXIMO["baixio"] and pesos["baixio"] > 0 and o.acaso("clareira", i, j) < 0.6:
                pode = [("baixio", 1)]                         # no raso só cabe ele: repete, com clareira no meio
            if not pode:
                continue
            k = o.acaso("tipo", i, j) * sum(p for _, p in pode)
            for t, p in pode:
                k -= p
                if k <= 0:
                    break
            TIPOS[t](L, x, z, n)
            postos.append((x, z, t))
    _limpar(L)
    print(f"  fundo {trecho['id']}: {len(postos)} canteiros, {len(o.b)} blocos (" + ", ".join(f"{t} {sum(u == t for *_, u in postos)}" for t in TIPOS) + ")")
    return o.b


def _limpar(L) -> None:
    """Tira o que ficou sem apoio (a costela que perdeu o pé) e a metade de alga que perdeu a outra."""
    o = L.o
    firme, fila = set(), []
    cheios = {p for p, s in o.b.items() if o.cheio(*p)}
    for x, y, z in cheios:
        if y <= o.chao[x, z] + 1:
            firme.add((x, y, z))
            fila.append((x, y, z))
    while fila:
        x, y, z = fila.pop()
        for i, j, k in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
            q = (x + i, y + j, z + k)
            if q in cheios and q not in firme:
                firme.add(q)
                fila.append(q)
    for p in cheios - firme:
        o.tirar(*p)
    for (x, y, z), s in sorted(o.b.items()):
        if y <= o.chao[x, z]:
            continue
        baixo = o.b.get((x, y - 1, z))
        n, meia = s.name.split(":")[1], s.get("half")
        if n == "tall_seagrass" and meia == "upper" and (baixo is None or baixo.name != s.name or baixo.get("half") != "lower"):
            o.tirar(x, y, z)
        elif not o.cheio(x, y, z) and y > o.chao[x, z] + 1 and baixo is None and s.get("face", "floor") == "floor":
            o.tirar(x, y, z)
    forja.ligar_colunas(o.b)
    for (x, y, z), s in sorted(o.b.items()):
        if s.name == "minecraft:tall_seagrass" and s.get("half") == "lower":
            cima = o.b.get((x, y + 1, z))
            if cima is None or cima.name != s.name:
                o.b[x, y, z] = S("seagrass")


def pecas(v, c, prontas, pedras=()) -> list:
    """[(nome, blocos)] de todos os trechos da vitrine; `prontas`: os blocos de cada peça já posta; `pedras`: colunas ocupadas pelas rochas e pelas raízes das árvores."""
    trechos = ((v.vegetacao or {}).get("fundo") or {}).get("trechos") or []
    if not trechos:
        return []
    tz, tx = c.y.shape
    molhado, ocupado = c.molhado, set(pedras)                 # `molhado` é uma conta do mapa inteiro: uma vez só
    for bl in prontas:
        for (x, y, z), s in bl.items():
            if 0 <= x < tx and 0 <= z < tz and molhado[z, x] and y <= c.agua[z, x] + 1 and s.name != "minecraft:air":
                ocupado.add((x, z))
    ocupado |= {(x + i, z + j) for x, z in ocupado for i in (-1, 0, 1) for j in (-1, 0, 1)}
    return [(f"fundo_{t['id']}", semear(c, t, ocupado)) for t in trechos]


ALGAS = ("kelp", "kelp_plant", "seagrass", "tall_seagrass", "water", "air", "light", "lily_pad", "river_reed")


def medir(blocos: dict, prof, caixa, lado: int = 9, funda: int = 3) -> dict:
    """O que há no leito, janela a janela. blocos: {(x, y, z): State} do lugar; prof(x, z) -> (y do leito, y da água) ou None no seco.
    Devolve {(x, z) do meio da janela: (fração das colunas com alguma coisa que não é alga, quantos tipos)}; janela com menos de metade de água funda não conta."""
    x0, z0, x1, z1 = caixa
    agua = {(x, z): p for x in range(x0, x1) for z in range(z0, z1) if (p := prof(x, z)) is not None and p[1] - p[0] >= funda}
    tipos = {}
    for (x, y, z), s in blocos.items():
        p = agua.get((x, z))
        if p is not None and p[0] < y <= p[1] and (n := s.name.split(":")[1]) not in ALGAS:
            tipos.setdefault((x, z), set()).add(n)
    out, r = {}, lado // 2
    for x in range(x0 + r, x1 - r, lado):
        for z in range(z0 + r, z1 - r, lado):
            cs = [(a, b) for a in range(x - r, x + r + 1) for b in range(z - r, z + r + 1) if (a, b) in agua]
            if len(cs) >= lado * lado / 2:
                t = [tipos[q] for q in cs if q in tipos]
                out[x, z] = len(t) / len(cs), len(set().union(*t)) if t else 0
    return out


def checar(veg) -> list[str]:
    erros = []
    for t in ((veg or {}).get("fundo") or {}).get("trechos") or []:
        if not t.get("id") or len(t.get("caixa") or ()) != 4:
            erros.append(f"fundo.yaml: trecho {t.get('id', '?')}: precisa de id e caixa [x0, z0, x1, z1]")
        for k in t.get("pesos") or {}:
            if k not in TIPOS:
                erros.append(f"fundo.yaml: trecho {t.get('id')}: tipo '{k}' não existe (use {', '.join(TIPOS)})")
    return erros
