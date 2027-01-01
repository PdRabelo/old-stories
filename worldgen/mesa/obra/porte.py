"""Obra de grande porte: muralha, ponte, torre, farol. O que muda em relação à casa é que ninguém vê a obra inteira de perto.

Medido nas obras grandes do Wynncraft (a represa, a torre de tambor, a torre da amnésia, as de Cinfras, a grande ponte):

1. **Uma ideia só**, que se lê num segundo de longe (uma tocha de pedra, um dorso com uma torre em cima).
2. **Metade da altura é calma.** Um fuste escuro e liso; a riqueza fica nas passagens: o pé, a cornija, a coroa.
3. **Vão repetido com fundo de verdade.** Pilar claro de 3 blocos a cada 5 a 7, e a parede escura 2 atrás dele.
4. **A cornija ondula em volta de cada pilar**, com uma linha de cor viva só no lábio. Três famílias de material e um acento.
5. **O que é do tamanho de gente fica pendurado nela** (a casinha, o guincho, a escada): é o que dá a escala e quebra a simetria.
6. **O pé se desfaz em rocha**, e o piso grande é de manchas largas de tons vizinhos, nunca bloco sorteado.

O jeito de fazer: uma **pele**. Cada coluna (x, z) sabe onde está ao longo da face (`s`), quanto está para fora da linha (`n`) e a que
distância está do pilar mais próximo (`u`). A obra diz o relevo, `relevo(v, y) -> até que n há bloco`, e o material; `vestir` enche e
`chanfrar` põe a escada onde um degrau sobra ou falta. Muralha, ponte e torre redonda são a mesma conta com outra pele.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from osw.build import shapes

from .kit import DIRS, Obra, S
from .telhado import cheio


@dataclass
class Vista:
    """Uma coluna vista da face."""
    x: int
    z: int
    s: float            # ao longo da face, em blocos
    n: float            # para fora da linha nominal (negativo: para dentro)
    lado: int           # -1 / +1 numa pele de dois lados (ponte, muralha); +1 no tambor
    i: int              # o pilar mais próximo
    u: float            # a distância do eixo desse pilar, em blocos


class Tambor:
    """A face de um corpo redondo. `pilares`: quantos, igualmente espaçados a partir de `giro` (graus; 0 = leste, 90 = sul), com o eixo no
    raio `raio + fora`. O eixo de cada um é arredondado para o bloco: o pilar sai igual e a prumo em qualquer ângulo."""

    def __init__(self, cx, cz, raio, pilares, giro=0.0, fora=1.0):
        self.cx, self.cz, self.raio, self.n = cx, cz, raio, pilares
        self.angulos = [math.radians(giro + 360 * i / pilares) for i in range(pilares)]
        self.eixos = [(round(cx + (raio + fora) * math.cos(a)), round(cz + (raio + fora) * math.sin(a))) for a in self.angulos]
        self._visto: dict = {}

    def ler(self, x, z) -> Vista:
        v = self._visto.get((x, z))
        if v is None:
            dx, dz = x - self.cx, z - self.cz
            i = min(range(self.n), key=lambda k: (x - self.eixos[k][0]) ** 2 + (z - self.eixos[k][1]) ** 2)
            v = self._visto[x, z] = Vista(x, z, math.atan2(dz, dx) % (2 * math.pi) * self.raio, math.hypot(dx, dz) - self.raio, 1, i,
                                          math.hypot(x - self.eixos[i][0], z - self.eixos[i][1]))
        return v

    def vao(self, i) -> float:
        """O ângulo (rad) do meio do vão entre o pilar i e o seguinte."""
        return self.angulos[i % self.n] + math.pi / self.n

    def em(self, ang, r) -> tuple[int, int]:
        return round(self.cx + r * math.cos(ang)), round(self.cz + r * math.sin(ang))

    def colunas(self, r) -> list:
        R = math.ceil(r)
        return [(x, z) for x in range(round(self.cx) - R, round(self.cx) + R + 1) for z in range(round(self.cz) - R, round(self.cz) + R + 1)
                if math.hypot(x - self.cx, z - self.cz) <= r]


class Lados:
    """As duas faces de um corpo comprido sobre uma `Espinha` (ponte, muralha, aqueduto). `pilares`: as posições ao longo dela, em blocos."""

    def __init__(self, espinha, pilares):
        self.espinha, self.pilares = espinha, list(pilares)

    def ler(self, x, z) -> Vista:
        p = self.espinha.local(x, z)
        i = min(range(len(self.pilares)), key=lambda k: abs(self.pilares[k] - p.a))
        return Vista(x, z, p.a, p.beira if p.fim == 0 else max(p.beira, p.fim), p.lado, i, abs(p.a - self.pilares[i]))

    def colunas(self, folga) -> list:
        return sorted(self.espinha.colunas(folga, 0))


class Quadra:
    """As quatro faces de um corpo de quina (torre, casa de portão). `em_x`: onde ficam os pilares nas faces que olham para leste e oeste
    (deslocamento em z do centro); `em_z`: nas que olham para norte e sul. As quinas entram sozinhas."""

    def __init__(self, cx, cz, hx, hz, em_x=(), em_z=()):
        self.cx, self.cz, self.hx, self.hz = cx, cz, hx, hz
        self.em_x, self.em_z = sorted({-hz, hz, *em_x}), sorted({-hx, hx, *em_z})

    def ler(self, x, z) -> Vista:
        dx, dz = x - self.cx, z - self.cz
        nx, nz = abs(dx) - self.hx, abs(dz) - self.hz
        face_x = nx >= nz                                       # a face de leste ou oeste
        ao_longo, eixos = (dz, self.em_x) if face_x else (dx, self.em_z)
        i = min(range(len(eixos)), key=lambda k: abs(eixos[k] - ao_longo))
        return Vista(x, z, ao_longo, max(nx, nz), (1 if dx > 0 else -1) if face_x else (2 if dz > 0 else -2), i, abs(eixos[i] - ao_longo))

    def colunas(self, folga) -> list:
        f = math.floor(folga)
        return [(x, z) for x in range(self.cx - self.hx - f, self.cx + self.hx + f + 1) for z in range(self.cz - self.hz - f, self.cz + self.hz + f + 1)]


# ================================================================== encher e chanfrar

def vestir(o: Obra, pele, colunas, y0: int, y1: int, relevo, material, oco: float | None = None) -> dict:
    """Enche a pele de y0 a y1. relevo(v, y) -> até que n há bloco (None: nada ali). material(v, y, r) -> família, ou State (o que não chanfra).
    oco: a grossura da casca; para dentro dela não põe nada. Devolve {posição: família}, que é o que o `chanfrar` lê."""
    postos = {}
    for x, z in colunas:
        v = pele.ler(x, z)
        if oco is not None and v.n <= -oco:
            continue
        for y in range(y0, y1 + 1):
            r = relevo(v, y)
            if r is None or v.n > r:
                continue
            m = material(v, y, r)
            if m is None:
                continue
            o.por(x, y, z, S(cheio(m)) if isinstance(m, str) else m)
            postos[x, y, z] = m if isinstance(m, str) else None
    return postos


def na_beira(pele, relevo, x, z, y) -> bool:
    """A última fiada antes do vazio, sem falha na curva: é onde vai a linha de cor viva, e o parapeito."""
    for dx, dz in DIRS.values():
        v = pele.ler(x + dx, z + dz)
        r = relevo(v, y)
        if r is None or v.n > r:
            return True
    return False


SEM_ESCADA = ("glass", "lantern", "_log", "_wood", "froglight", "concrete")     # o jogo não tem escada destes: a peça sairia como buraco


def chanfrar(o: Obra, postos: dict, onde=None, baixo=True, cima=True, familia=None) -> int:
    """O degrau de um bloco vira escada: de ponta-cabeça onde a cornija avança sobre a parede (a mísula), de pé onde o pé recua (a água
    escorre). Só no canto que tem bloco nos dois lados. onde(x, y, z) -> bool limita; familia(x, y, z, fam) troca a cor da peça."""
    novos = {}
    for (x, y, z), fam in postos.items():
        for dy, half in ((-1, "top"), (1, "bottom")):
            if not (baixo if dy < 0 else cima):
                continue
            p = (x, y + dy, z)
            if p in o.b or p in novos or onde and not onde(*p) or o.comodo_em(*p):
                continue
            encosto = [(postos.get((x + dx, y + dy, z + dz)), d) for d, (dx, dz) in DIRS.items() if o.cheio(x + dx, y + dy, z + dz)]
            livres = [d for d, (dx, dz) in DIRS.items() if not o.cheio(x + dx, y + dy, z + dz)]
            if not encosto or not livres or o.cheio(x, y + 2 * dy, z):
                continue
            dele = fam or next((f for f, _ in encosto if f), None)
            if dele is None:
                continue
            d = next((d for _, d in encosto if OPOSTOS[d] in livres), encosto[0][1])
            if familia:
                dele = familia(*p, dele)
            if dele and not any(k in dele for k in SEM_ESCADA):
                novos[p] = S(f"{dele}_stairs", facing=d, half=half, shape="straight", waterlogged=False)
    for p, s in novos.items():
        o.por(*p, s)
    sub = {p: s for p, s in o.b.items() if s.name.endswith("_stairs") and (p in novos or any((p[0] + dx, p[1], p[2] + dz) in novos for dx, dz in DIRS.values()))}
    shapes.solve(sub)
    for p, s in sub.items():
        o.b[p] = s
    return len(novos)


OPOSTOS = {"north": "south", "south": "north", "east": "west", "west": "east"}


# ================================================================== as peças

def remate(o: Obra, x, y, z, fam: str, alto: int = 2, ponta=None):
    """O pináculo de cor viva sobre o pilar: um degrau de escadas em volta, o miolo, e a ponta fina."""
    for dx in (-1, 0, 1):
        for dz in (-1, 0, 1):
            if not dx and not dz:
                continue
            f = ("east" if dx < 0 else "west") if dx and not dz else ("south" if dz < 0 else "north")
            if o.cheio(x + dx, y - 1, z + dz):
                o.por(x + dx, y, z + dz, S(f"{fam}_stairs", facing=f, half="bottom", shape="straight", waterlogged=False), so_vazio=True)
    for k in range(alto):
        o.por(x, y + k, z, S(cheio(fam)))
    o.por(x, y + alto, z, ponta or S(f"{fam}_slab", type="bottom", waterlogged=False))


def manchas(o: Obra, nome: str, tons, tamanho=6.0):
    """Piso grande em placas: cada pedaço de `tamanho` blocos é de um tom só, com a borda irregular. tons: {família: peso}, todos vizinhos
    na cor (`mesa paleta perto`). Devolve f(x, z) -> família."""
    pesos = dict(tons)

    def em(x, z):
        gx, gz = math.floor(x / tamanho), math.floor(z / tamanho)
        perto = min(((gx + i, gz + j) for i in (-1, 0, 1) for j in (-1, 0, 1)),
                    key=lambda c: math.hypot((c[0] + o.acaso(nome, "x", *c)) * tamanho - x, (c[1] + o.acaso(nome, "z", *c)) * tamanho - z))
        return o.escolhe(pesos, nome, *perto)
    return em


def degrade(o: Obra, nome: str, faixas, dente=1.6):
    """A parede alta muda de tom de baixo para cima, em línguas e não em linha reta. faixas: [(y de onde começa, família)], de baixo para
    cima. Devolve f(x, y, z) -> família."""
    faixas = sorted(faixas)

    def em(x, y, z):
        yy = y + dente * 2 * (o.ruido(nome, x + z * 0.7, y * 0.35 + z, 2.6) - 0.5)
        return [f for y0, f in faixas if yy >= y0 or y0 == faixas[0][0]][-1]
    return em


def rocha(o: Obra, cx, cz, raio, topo: int, material, nome="rocha", plano=None, fundo=3) -> dict:
    """O pé que se desfaz em pedra: um morro baixo e quebrado em volta de (cx, cz), em patamares, que chega a y = `topo`.
    plano(x, z) -> bool: onde ele fica chato nessa altura (o assento da torre). Sobe o chão da obra (`o.chao`) e devolve {(x, z): y}."""
    alto, R = {}, math.ceil(raio * 1.5)
    for x in range(round(cx) - R, round(cx) + R + 1):
        for z in range(round(cz) - R, round(cz) + R + 1):
            a, g = math.atan2(z - cz, x - cx), o.g(x, z)
            r = raio * (0.78 + 0.62 * o.ruido(nome + "_contorno", 9 * math.cos(a), 9 * math.sin(a), 3.2))
            d = math.hypot(x - cx, z - cz) / r
            if plano and plano(x, z):
                y = topo
            elif d < 1:
                h = (topo - g) * min(1.0, 1.55 * (1 - d) ** 0.8) + 2.2 * (o.ruido(nome, x, z, 3.0) - 0.5)
                y = g + round(round(h / 2) * 2 if o.ruido(nome + "_lasca", x, z, 5) > 0.45 else h)
            else:
                continue
            if y > g:
                alto[x, z] = min(y, topo)
    for (x, z), y in alto.items():
        g = o.g(x, z)
        for yy in range(g - fundo + 1, y + 1):
            o.por(x, yy, z, material(x, yy, z))
            o.rochedo.add((x, yy, z))
    o.chao.update(alto)
    return alto


def patamar(perfil, a: float, meia: float, alto: float, sobe=0.4):
    """O perfil de uma pista com um trecho plano no meio (debaixo de uma torre, na frente de uma porta), emendado no resto sem degrau: fora do patamar a
    pista volta ao perfil dela subindo ou descendo no máximo `sobe` por bloco. Foi o patamar sem emenda que cortou a Ponte do Pedágio em duas."""
    def f(s):
        fora = max(0.0, abs(s - a) - meia)
        return min(max(perfil(s), alto - sobe * fora), alto + sobe * fora)
    return f


def caracol(o: Obra, cx, cz, r0, r1, y0, y1, fam: str, passo=9.0, giro=0.0, sentido=1, comodo=None, pular=None, espelho=True) -> dict:
    """Escada de caracol em meias lajes, larga, para dentro de uma torre: sobe `passo` blocos por volta, de y0 (o piso) até y1. Devolve
    {(x, z): [alturas da superfície]}, para pôr a janela e a porta na altura de quem passa. espelho: cada pisada desce até a de baixo, sem fresta entre
    elas. Se dos lados dela há vão, e não parede, chame `corrimao` depois de postos os pisos onde ela chega."""
    alturas = _caracol(o, cx, cz, r0, r1, y0, y1, fam, passo, giro, sentido, comodo, pular)
    if espelho:
        for (x, z), hs in alturas.items():
            for h in hs:
                baixo = [q for dx, dz in DIRS.values() for q in (*alturas.get((x + dx, z + dz), ()), y0) if h - 1.5 <= q < h]   # mais que isso ninguém sobe, e taparia a volta de baixo
                fundo = min(h - 1, min(baixo, default=h - 1))                         # um bloco de grossura: meia laje só encosta na seguinte pela quina
                y = math.ceil(h) - 1
                if fundo <= h - 1:
                    o.por(x, y, z, S(f"{fam}_slab", type="double", waterlogged=False) if h == y + 1 else S(f"{fam}_slab", type="bottom", waterlogged=False), comodo=comodo)
                    solo = h - 1 if h == y + 1 else y                                # até onde a pisada já desce
                    yy = y - 1
                    while solo > fundo and yy >= y0:
                        if not o.cheio(x, yy, z):
                            o.por(x, yy, z, S(f"{fam}_slab", type="top" if solo - fundo <= 0.5 else "double", waterlogged=False), comodo=comodo)
                        solo, yy = solo - (0.5 if solo - fundo <= 0.5 else 1), yy - 1
    return alturas


def corrimao(o: Obra, cx, cz, alturas: dict, longarina, guarda: str, lados=("dentro", "fora"), livre=()) -> int:
    """O corrimão de um caracol aberto: por dentro e por fora, uma longarina que acompanha o degrau e a cerca em cima dela. Onde já há piso na altura do
    degrau a escada chega a um andar, e ali ele abre. livre: colunas onde não se põe nada (o fio d'água, a porta)."""
    n, postos = 0, {}
    for (x, z), hs in alturas.items():
        r = math.hypot(x - cx, z - cz)
        for dx, dz in DIRS.values():
            q = (x + dx, z + dz)
            if q in alturas or q in livre or ("dentro" if math.hypot(q[0] - cx, q[1] - cz) < r else "fora") not in lados:
                continue
            for h in hs:
                y = math.ceil(h) - 1
                piso = o.cheio(q[0], y - 1, q[1]) and sum(o.cheio(q[0] + i, y - 1, q[1] + j) for i, j in DIRS.values()) >= 3      # a viga sozinha não é piso
                if not piso and not o.cheio(q[0], y, q[1]) and not o.cheio(q[0], y + 1, q[1]):                                   # parede ou piso ali: não há vão
                    postos.setdefault(q, set()).add(y)
    for (x, z), ys in postos.items():
        for y in sorted(ys):
            if y + 1 in ys:                                                       # a coluna serve a dois degraus: fica o de cima
                continue
            o.por(x, y, z, longarina if not isinstance(longarina, str) else S(longarina))
            o.por(x, y + 1, z, S(guarda, waterlogged=False))
            n += 1
    return n


def _caracol(o, cx, cz, r0, r1, y0, y1, fam, passo, giro, sentido, comodo, pular) -> dict:
    alturas: dict = {}
    R = math.ceil(r1)
    for x in range(round(cx) - R, round(cx) + R + 1):
        for z in range(round(cz) - R, round(cz) + R + 1):
            r = math.hypot(x - cx, z - cz)
            if not r0 <= r <= r1 or pular and pular(x, z):
                continue
            f = ((math.atan2(z - cz, x - cx) - giro) * sentido / (2 * math.pi)) % 1.0
            k = 0
            while True:
                h = round(2 * (y0 + (f + k) * passo)) / 2
                if h > y1:
                    break
                if h > y0:
                    y = math.ceil(h) - 1
                    o.por(x, y, z, S(f"{fam}_slab", type="top" if h == y + 1 else "bottom", waterlogged=False), comodo=comodo)
                    alturas.setdefault((x, z), []).append(h)
                k += 1
    return alturas


def arco(y_nasce: float, flecha: float, meia: float, pontudo=0.0):
    """O vão de um arco, como conta: f(ds, y) < 0 dentro do vão, e o valor é quanto falta (em blocos, aproximado) até a borda. ds: a
    distância do eixo do vão. pontudo: 0 redondo, 0.3 ogiva."""
    def f(ds, y):
        ds = abs(ds)
        if y < y_nasce:
            return ds - meia
        c = pontudo * meia                                   # dois centros afastados fazem a ogiva
        a, h = meia + c, max(flecha, 0.5) / math.sqrt(1 - (c / (meia + c)) ** 2)
        q = math.hypot((ds + c) / a, (y - y_nasce) / h)
        return (q - 1) * min(a, h)
    return f


__all__ = ["Vista", "Tambor", "Lados", "Quadra", "vestir", "na_beira", "chanfrar", "remate", "manchas", "degrade", "rocha", "caracol", "corrimao", "patamar", "arco"]
