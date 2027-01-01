"""A coroa: as camadas que faltavam nas obras de grande porte.

Lado a lado com Cinfras e a torre da represa, do Wynncraft (1/1/2027), a nossa torre perdia sempre no mesmo lugar: em cima. Contando de
baixo para cima, as deles trocam de corpo de 6 a 9 vezes (galeria, tambor, cornija, telhado com trapeiras, segundo tambor, torreões,
cúpula, agulha); as nossas trocavam 3. O que este arquivo dá, peça por peça:

- `perfil(...)`: a curva de qualquer corpo redondo (sino, bulbo, cone), por pontos, sem barriga onde ninguém pediu.
- `Redondo`: telhado redondo ou facetado como **volume do `Telhado`**: junta sozinho com empena, trapeira e alpendre, pela maior altura.
- `nervurar`: a nervura em relevo sobre o telhado já assentado. É ela que desenha a faceta de longe.
- `trapeiras`: fileiras de trapeira num telhado redondo, com a frente de outra cor (a luzinha que dá a escala).
- `torreao`: um corpo redondo pequeno descrito em camadas: fuste, mísula, vão aberto, anel, cúpula, agulha.
- `dentes`: o anel de peças pequenas repetidas (ameia, babado, dentilhão).
- `gaiola`: cúpula vazada, de costelas e aros, para o que fica à mostra dentro dela.
- `RampaEmVolta`: a subida por fora, em mísulas de pilar a pilar, com um canal de água na beira.
- `carimbar`: a mesma peça (uma `Obra` à parte) girada para os quatro lados, com quem mora nela; `obra_pronta` traz uma da vitrine.
- `visto`: quanto de um alvo se enxerga de um ponto. A chama da Torre do Sinal era linda de longe e invisível ao pé dela.

Regra de uso: cada camada muda **duas** coisas em relação à de baixo (o raio e o material, ou o cheio e o vazado), e a linha de cor viva
fica só no lábio que separa as duas.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, replace

from .kit import AR, DIRS, OPOSTO, Obra, S
from .lugar import girar, girar_estado
from .porte import Tambor, chanfrar, vestir
from .telhado import Telhado, cheio

LADOS4 = {"east": (1, 0), "south": (0, 1), "west": (-1, 0), "north": (0, -1)}


def perfil(*pontos):
    """f(t) pelos pontos (t, valor), em ordem crescente de t: curva suave que não passa do ponto (cúbica monotônica). Fora deles, reta."""
    xs, ys = [float(p[0]) for p in pontos], [float(p[1]) for p in pontos]
    n = len(xs)
    d = [(ys[i + 1] - ys[i]) / (xs[i + 1] - xs[i]) for i in range(n - 1)]
    m = [d[0]] + [0.0 if d[i - 1] * d[i] <= 0 else 2 * d[i - 1] * d[i] / (d[i - 1] + d[i]) for i in range(1, n - 1)] + [d[-1]]

    def f(t):
        if t <= xs[0]:
            return ys[0]
        if t >= xs[-1]:
            return ys[-1]
        i = next(k for k in range(n - 1) if t <= xs[k + 1])
        h = xs[i + 1] - xs[i]
        u = (t - xs[i]) / h
        return ((1 + 2 * u) * (1 - u) ** 2 * ys[i] + u * (1 - u) ** 2 * h * m[i] + u * u * (3 - 2 * u) * ys[i + 1] + u * u * (u - 1) * h * m[i + 1])
    f.pontos = list(zip(xs, ys))
    return f


def para_dentro(x, z, cx, cz) -> str:
    """O lado (north...) que aponta para o eixo."""
    dx, dz = cx - x, cz - z
    return ("east" if dx > 0 else "west") if abs(dx) >= abs(dz) else ("south" if dz > 0 else "north")


# ================================================================== o telhado redondo

class Redondo:
    """Um corpo de telhado em volta de (cx, cz). alto(d) -> y da superfície à distância d do eixo (use `perfil`); raio: a beirada.
    lados: 0 é redondo; 8 é facetado, com os vértices em `giro` (graus). furo: o raio do que sai pelo meio (o tambor de cima)."""
    pontas, veda_meia = False, True

    def __init__(self, nome, cx, cz, raio, alto, telha, lados=0, giro=0.0, furo=0.0, forro=None, sem_forro=1.5):
        self.nome, self.cx, self.cz, self.raio, self.alto, self._telha = nome, cx, cz, raio, alto, telha
        self.lados, self.giro, self.furo, self.forro, self.sem_forro = lados, math.radians(giro), furo, forro, sem_forro
        R = math.ceil(raio) + 1
        self.x0, self.x1, self.z0, self.z1 = round(cx) - R, round(cx) + R, round(cz) - R, round(cz) + R

    def d(self, x, z) -> float:
        dx, dz = x - self.cx, z - self.cz
        h = math.hypot(dx, dz)
        if not self.lados or h < 1e-9:
            return h
        passo = 2 * math.pi / self.lados
        a = (math.atan2(dz, dx) - self.giro) % passo - passo / 2              # 0 no meio da faceta
        return h * math.cos(a) / math.cos(passo / 2)

    def dentro(self, x, z) -> bool:
        return math.hypot(x - self.cx, z - self.cz) >= self.furo and self.d(x, z) <= self.raio + 0.2

    def altura(self, x, z) -> int:
        return math.floor(2 * self.alto(self.d(x, z)) + 0.5)

    def telha_em(self, x, z) -> str:
        return self._telha(x, z) if callable(self._telha) else self._telha

    def so_telha(self, x, z, t) -> bool:
        return self.d(x, z) > self.raio - self.sem_forro


def nervurar(o: Obra, tel: Telhado, corpo: Redondo, angulos, familia: str, meia=0.75, de=0.0, ate=None, dono=True) -> set:
    """Uma nervura em relevo em cada ângulo (graus), por cima do telhado já assentado: um bloco acima da telha, e a face do degrau na mesma
    cor. dono: pula onde outro volume (empena, trapeira) cobre o corpo. Devolve as colunas dela."""
    postas = {}
    for g in angulos:
        ux, uz = math.cos(math.radians(g)), math.sin(math.radians(g))
        for (x, z), y in tel.peca.items():
            dx, dz = x - corpo.cx, z - corpo.cz
            if dx * ux + dz * uz <= 0 or abs(dx * uz - dz * ux) > meia or not de <= corpo.d(x, z) <= (ate or corpo.raio + 1):
                continue
            if not dono or tel.dono[x, z] is corpo:
                postas[x, z] = y
    for (x, z), y in postas.items():
        for yy in range(tel.fundo[x, z], y + 1):
            if (s := o.get(x, yy, z)) is not None and s != tel.dono[x, z].forro:
                o.por(x, yy, z, S(cheio(familia)))
        d = para_dentro(x, z, corpo.cx, corpo.cz)
        o.por(x, y + 1, z, S(f"{familia}_stairs", facing=d, half="bottom", shape="straight", waterlogged=False))
    return set(postas)


@dataclass
class Trapeira:
    x: int
    z: int
    olha: str
    meia: int
    fundo: int
    alto: int
    volume: object = None


def trapeiras(tel: Telhado, corpo: Redondo, angulos, r: float, telha: str, meia=1, alto=2, perfil=(2,), forro=None) -> list[Trapeira]:
    """Junta ao telhado (antes de `assentar`) uma trapeira em cada ângulo (graus), à distância r do eixo. Cada uma olha para o lado do mapa
    mais próximo, que é o que o bloco deixa fazer direito. meia: meia largura do vão; alto: a parede da frente acima da telha."""
    out = []
    for g in angulos:
        a = math.radians(g)
        x, z = round(corpo.cx + r * math.cos(a)), round(corpo.cz + r * math.sin(a))
        olha = OPOSTO[para_dentro(x, z, corpo.cx, corpo.cz)]
        dx, dz = LADOS4[olha]
        base = math.ceil(min(corpo.alto(corpo.d(x + dz * i, z + dx * i)) for i in range(-meia, meia + 1))) - 1
        n = 2
        while n < 14 and corpo.alto(corpo.d(x - dx * n, z - dz * n)) < base + alto + meia + 2:       # entra até sumir na água
            n += 1
        w = meia + 1
        xs, zs = sorted((x, x - dx * n)), sorted((z, z - dz * n))
        if dx:
            caixa, eixo = (xs[0], xs[1], z - w, z + w), "x"
        else:
            caixa, eixo = (x - w, x + w, zs[0], zs[1]), "z"
        v = tel.volume(f"{corpo.nome}_trapeira_{round(g)}_{round(r)}", *caixa, base + alto, eixo=eixo, perfil=list(perfil), telha=telha, forro=forro)
        out.append(Trapeira(x, z, olha, meia, base, alto, v))
    return out


def frentes(o: Obra, tel: Telhado, corpo: Redondo, lista: list[Trapeira], parede: str, janela="glass_pane", peitoril=None):
    """A frente de cada trapeira, depois do `assentar`: parede clara de outra cor, janela no meio e peitoril."""
    for t in lista:
        dx, dz = LADOS4[t.olha]
        for i in range(-t.meia - 1, t.meia + 2):
            x, z = t.x + dz * i, t.z + dx * i
            if tel.dono.get((x, z)) is not t.volume:
                continue
            topo = tel.fundo[x, z]
            piso = math.floor(corpo.alto(corpo.d(x + dx, z + dz))) - 2
            for y in range(piso, topo):
                vao = abs(i) < t.meia or t.meia == 1 and i == 0
                o.por(x, y, z, S(janela) if vao and t.fundo + 1 <= y < t.fundo + 1 + t.alto + (i == 0) and y < topo else S(cheio(parede)))
        if peitoril:
            o.por(t.x + dx, t.fundo, t.z + dz, S(f"{peitoril}_stairs", facing=OPOSTO[t.olha], half="top", shape="straight", waterlogged=False), so_vazio=True)


# ================================================================== anéis e torreões

def dentes(o: Obra, cx, cz, r, y, cada: float, peca, giro=0.0, pular=None, apoio=True) -> int:
    """Um anel de peças pequenas, uma a cada `cada` blocos de volta: peca(x, y, z, para_fora) põe a peça."""
    n, postas = max(3, round(2 * math.pi * r / cada)), 0
    for k in range(n):
        a = math.radians(giro) + 2 * math.pi * k / n
        x, z = round(cx + r * math.cos(a)), round(cz + r * math.sin(a))
        if pular and pular(x, z) or apoio and not o.cheio(x, y - 1, z):
            continue
        peca(x, y, z, OPOSTO[para_dentro(x, z, cx, cz)])
        postas += 1
    return postas


def torreao(o: Obra, cx: int, cz: int, y0: int, raio: float, camadas, pilares=8, giro=22.5, oco=True) -> int:
    """Um corpo redondo pequeno, de baixo para cima. Cada camada é um dict com `tipo` e `h` (altura), e as famílias dela:

    - fuste: parede lisa (`fam`), com uma pilastra meio bloco para fora em cada eixo (`pilar`, opcional); `janela`: bloco do vão;
    - misula: o corpo cresce `mais` blocos (`fam`);
    - anel: um prato que avança `mais` (`fam`), com o lábio de outra cor (`labio`);
    - vao: só os pilares (`fam`), e dentro o escuro (`fundo`) ou nada;
    - cupula: `curva` = pontos (fração da altura, fração do raio), `fam`, e a nervura nos eixos (`nervura`);
    - agulha: a ponta fina (`fam`), com `bola` opcional.

    `raio` em uma camada troca o raio dali para cima. Devolve o y de cima."""
    y, r = y0, raio
    for c in camadas:
        t, h, fam = c["tipo"], c["h"], c["fam"]
        r = c.get("raio", r)
        T = Tambor(cx, cz, r, pilares, giro=giro, fora=0.0)
        cols = T.colunas(r + 5)
        casca = 1.6 if oco and r > 2.2 else None
        if t == "fuste":
            pil, jan = c.get("pilar"), c.get("janela")

            def material(v, yy, _, pil=pil, jan=jan, y=y, h=h, fam=fam):
                if pil and v.u <= 0.75:
                    return pil
                if jan and v.u >= math.pi * r / pilares - 0.6 and y + 1 <= yy < y + h - 1:
                    return S(jan)
                return fam
            p = vestir(o, T, cols, y, y + h - 1, lambda v, yy, pil=pil: 0.7 if pil and v.u <= 0.75 else 0.0, material, oco=casca)
            chanfrar(o, p, cima=False)
        elif t in ("misula", "anel"):
            mais, lab = c["mais"], c.get("labio")
            passo = (lambda yy, y=y, h=h, mais=mais: mais * (yy - y + 1) / h) if t == "misula" else (lambda yy, mais=mais: mais)
            p = vestir(o, T, cols, y, y + h - 1, lambda v, yy, passo=passo: passo(yy),
                       lambda v, yy, _, lab=lab, y=y, h=h, mais=mais, fam=fam: lab if lab and yy == y + h - 1 and v.n > mais - 1.05 else fam, oco=casca)
            chanfrar(o, p, cima=False, familia=lambda *a, fam=fam: fam)
            if t == "misula":
                r += mais
        elif t == "vao":
            fundo = c.get("fundo")
            p = vestir(o, T, cols, y, y + h - 1,
                       lambda v, yy, y=y, h=h: 0.3 if v.u <= 0.75 or yy == y + h - 1 or yy == y + h - 2 and v.u <= 1.5 else -1.3 if fundo else None,
                       lambda v, yy, rr, fundo=fundo, fam=fam: fam if rr > 0 else fundo, oco=1.4 if not fundo else casca)
            chanfrar(o, p, cima=False, familia=lambda *a, fam=fam: fam)
            for x, z in T.colunas(r + 0.3):                                       # o piso do vão
                o.por(x, y - 1, z, S(cheio(fam)), so_vazio=True)
            if c.get("dentro"):
                c["dentro"](o, cx, y, cz, h)
        elif t == "cupula":
            curva, nerv = perfil(*c["curva"]), c.get("nervura")
            p = vestir(o, T, cols, y, y + h - 1,
                       lambda v, yy, y=y, h=h: r * (curva((yy - y + 0.5) / h) - 1) + (0.8 if nerv and v.u <= 0.9 * (r + v.n) / r else 0.0),
                       lambda v, yy, rr, y=y, h=h, fam=fam: nerv if nerv and v.n > r * (curva((yy - y + 0.5) / h) - 1) - 0.3 and v.u <= 0.9 * (r + v.n) / r else fam)
            chanfrar(o, p)
        elif t == "agulha":
            for yy in range(y, y + h):
                o.por(cx, yy, cz, S(cheio(fam)) if yy < y + max(1, h // 3) else S(f"{fam}_wall" if c.get("muro") else "lightning_rod", **({} if c.get("muro") else dict(
                    facing="up", powered=False, waterlogged=False))))
        else:
            raise ValueError(f"camada '{t}'")
        y += h
    return y


def gaiola(o: Obra, cx, cz, raio, y0: int, y1: int, angulos, familia: str, grossura=1.2, aros=(), fam_aro=None) -> dict:
    """Uma cúpula só de costelas: raio(y) dá a curva; aros: as alturas em que um anel fino amarra todas. Devolve o que pôs."""
    postos = {}
    for g in angulos:
        ux, uz = math.cos(math.radians(g)), math.sin(math.radians(g))
        antes = None
        for k in range((y1 - y0) * 4 + 1):
            y = y0 + k / 4
            r = raio(y)
            gr = grossura * (0.65 + 0.35 * min(1.0, r / max(raio(y0), 1)))
            px, pz, yy = cx + r * ux, cz + r * uz, math.floor(y)
            cels = {(x, z) for x in range(math.floor(px - 2), math.ceil(px + 2) + 1) for z in range(math.floor(pz - 2), math.ceil(pz + 2) + 1)
                    if math.hypot(x - px, z - pz) <= gr} or {(round(px), round(pz))}
            if antes and not cels & antes:
                cels |= {min(antes, key=lambda c: math.hypot(c[0] - px, c[1] - pz))}
            antes = cels
            for x, z in cels:
                postos[x, yy, z] = familia
    for y in aros:
        r = raio(y + 0.5)
        for x in range(math.floor(cx - r - 1), math.ceil(cx + r + 1) + 1):
            for z in range(math.floor(cz - r - 1), math.ceil(cz + r + 1) + 1):
                if abs(math.hypot(x - cx, z - cz) - r) <= 0.72:
                    postos.setdefault((x, y, z), fam_aro or familia)
    for p, f in postos.items():
        o.por(*p, S(cheio(f)))
    return postos


# ================================================================== a subida por fora

class RampaEmVolta:
    """A subida que dá a volta no corpo, de (ang0, y0) até (ang0 + volta, y1), em graus (90 é o sul; volta positiva: sul -> oeste -> norte; pode
    passar de 360). De dentro para fora: a pista, de r0 a r_canal; o canal, até r1; o lábio. Por baixo, uma mísula em cada pilar do `tambor`."""

    def __init__(self, tambor: Tambor, r0, r_canal, r1, y0, y1, ang0, volta):
        self.T, self.r0, self.rc, self.r1, self.y0, self.y1 = tambor, r0, r_canal, r1, y0, y1
        self.a0, self.volta = math.radians(ang0), math.radians(volta)
        self.canal: dict = {}

    def alturas(self, x, z) -> list[float]:
        """As alturas da pista naquela coluna, uma por passada, de baixo para cima."""
        a = math.atan2(z - self.T.cz, x - self.T.cx) - self.a0
        a = (a if self.volta > 0 else -a) % (2 * math.pi)
        out = []
        while a <= abs(self.volta):
            out.append(round(2 * (self.y0 + a / abs(self.volta) * (self.y1 - self.y0))) / 2)
            a += 2 * math.pi
        return out

    def em(self, graus: float, passada=0) -> float:
        """A altura da pista naquele ângulo."""
        a = math.radians(graus)
        return self.alturas(self.T.cx + 1000 * math.cos(a), self.T.cz + 1000 * math.sin(a))[passada]

    def ao_lado(self, x, z) -> float:
        """Blocos de volta até o eixo do pilar mais próximo."""
        passo = 2 * math.pi / self.T.n
        d = (math.atan2(z - self.T.cz, x - self.T.cx) - self.T.angulos[0]) % passo
        return min(d, passo - d) * math.hypot(x - self.T.cx, z - self.T.cz)

    def no_pilar(self, x, z, h) -> float:
        """A altura da pista no eixo do pilar mais próximo, na mesma passada: a mísula inteira usa uma altura só, e o degrau sai limpo."""
        passo = 2 * math.pi / self.T.n
        a = math.atan2(z - self.T.cz, x - self.T.cx)
        eixo = self.T.angulos[0] + round((a - self.T.angulos[0]) / passo) * passo
        sobe = (self.y1 - self.y0) / self.volta                                    # por radiano, com o sinal do sentido
        return min(max(self.y0, h + (eixo - a) * sobe), self.y1)

    def colunas(self, encosta=0.0):
        R, cx, cz = math.ceil(self.r1 + 1.5), self.T.cx, self.T.cz
        for x in range(round(cx) - R, round(cx) + R + 1):
            for z in range(round(cz) - R, round(cz) + R + 1):
                r = math.hypot(x - cx, z - cz)
                if self.r0 - encosta <= r <= self.r1 + 1.05:
                    yield x, z, r

    def erguer(self, o: Obra, pista, corpo, labio: str, grosso=1.6, misula=6, meia=1.3, forro=None, livre=4, chao=None, sem_misula=None, solido=5, encosta=3.0) -> dict:
        """pista e corpo: família, ou f(x, z) -> família. livre: abre o que houver até essa altura em cima da pista. chao: o y até onde o
        corpo desce enquanto a pista está a menos de `solido` blocos dele: mais baixo que isso a fresta se vê, e não cabe ninguém. encosta: a pista
        entra até tantos blocos nos recuos da parede, para não sobrar vão entre uma e outra. sem_misula(x, z): onde a mísula não cabe (a porta). forro: a família do lado de
        baixo entre as mísulas (o escuro que faz cada uma aparecer). Devolve {posição: família} das mísulas, para o `chanfrar`."""
        postos = {}
        fam = lambda q, x, z: q(x, z) if callable(q) else q
        for x, z, r in self.colunas(encosta):
            if r < self.r0:                                                       # o recuo da parede: só o piso, onde há vão
                for h in self.alturas(x, z):
                    topo = math.ceil(h) - 1
                    if not any(o.cheio(x, y, z) for y in (topo, topo + 1)):
                        k = fam(pista, x, z)
                        o.por(x, topo, z, S(f"{k}_slab", type="bottom", waterlogged=False) if h % 1 else S(cheio(k)))
                        o.por(x, topo - 1, z, S(cheio(fam(corpo, x, z))), so_vazio=True)
                continue
            fora = (r - self.r0) / (self.r1 + 1 - self.r0)
            u = self.ao_lado(x, z)
            for h in self.alturas(x, z):
                if r <= self.rc:
                    o.passeio.add((x, math.ceil(h), z))                          # a céu aberto e longe do chão, mas é por onde se anda
                lisa = math.ceil(h) - 1 - math.ceil(grosso)
                na_misula = u <= meia and not (sem_misula and sem_misula(x, z))
                baixo = min(lisa, math.floor(self.no_pilar(x, z, h)) - 1 - round(1 + misula * max(0.0, 1 - fora))) if na_misula else lisa
                no_chao = chao is not None and lisa <= chao + solido
                if no_chao:
                    baixo = chao + 1
                topo, yw = math.ceil(h) - 1, math.floor(h) - 1                    # yw: a lâmina d'água
                e_canal, e_labio = self.rc < r <= self.r1, r > self.r1
                for y in range(topo + 1, topo + 1 + livre):
                    if not e_labio and o.cheio(x, y, z):
                        o.tirar(x, y, z)
                for y in range(baixo, (yw if e_canal else yw + 1 if e_labio else topo) + 1):
                    k = forro if forro and not na_misula and not no_chao and not e_labio and y == baixo else fam(corpo, x, z)
                    if e_labio and y == yw:
                        k = labio
                    elif not e_canal and not e_labio and y == topo:
                        k = fam(pista, x, z)
                        if h % 1:
                            o.por(x, y, z, S(f"{k}_slab", type="bottom", waterlogged=False))
                            continue
                    if e_canal and y == yw:
                        self.canal[x, z, yw] = h
                        o.por(x, y, z, S("water", level=0))
                        continue
                    if e_labio and y == yw + 1 and u > 1.2:
                        o.por(x, y, z, S(f"{fam(corpo, x, z)}_slab", type="bottom", waterlogged=False))
                        continue
                    o.por(x, y, z, S(cheio(k)))
                    if na_misula and y < lisa:
                        postos[x, y, z] = k
        for x, z, y in self.canal:                                               # o degrau da água: a de cima cai na de baixo
            if any((x + dx, z + dz, y + 1) in self.canal for dx, dz in DIRS.values()) and not o.cheio(x, y + 1, z):
                o.por(x, y + 1, z, S("water", level=1))
        return postos


def queda(o: Obra, x, z, y_de: int, y_ate: int):
    """Um fio d'água em queda livre, de y_de (inclusive) até y_ate (inclusive). Em cima dele tem de haver a fonte."""
    for y in range(y_ate, y_de + 1):
        o.por(x, y, z, S("water", level=8))


# ================================================================== a mesma peça nos quatro lados

def carimbar(o: Obra, peca: Obra, rot: int, em=(0, 0, 0), so_vazio=False, pular=None) -> int:
    """Põe a obra `peca` (feita olhando para o sul, em volta do próprio (0, 0)) girada `rot` graus (90: o sul vira oeste). Vai tudo junto: os cômodos e
    quem mora neles (`o.vida`), os postos, as faltas, os avisos aceitos e o chão que ela mexeu. Assim a casa pronta entra num lugar maior sem virar casca."""
    n = 0

    def leva(x, y, z):
        a, b = girar(x, z, rot)
        return a + em[0], y + em[1], b + em[2]

    def caixa(c):
        a, b = leva(*c[:3]), leva(*c[3:])
        return (*map(min, a, b), *map(max, a, b))
    volta = lambda x, z: girar(x - em[0], z - em[2], -rot % 360)
    nomes = {k: k if k not in o.comodos else f"{peca.id}: {k}" for k in peca.comodos}
    for k, c in peca.comodos.items():
        o.comodos[nomes[k]] = caixa(c)
    for p0, s in peca.b.items():
        p = leva(*p0)
        if pular and pular(*p):
            continue
        o.por(*p, girar_estado(s, rot), so_vazio=so_vazio, comodo=nomes.get(peca.dono.get(p0)))
        if p0 in peca.rochedo:
            o.rochedo.add(p)
        if peca.chao.get((p0[0], p0[2])) == p0[1]:
            o.chao[p[0], p[2]] = p[1]
        n += 1
    for v in peca.vidas:
        area = v.area
        if area is not None:
            dentro = area if callable(area) else (lambda x, z, c=area: c[0] <= x <= c[2] and c[1] <= z <= c[3])
            area = lambda x, z, f=dentro: f(*volta(x, z))
        o.vidas.append(replace(v, onde=leva(*v.onde), prova=v.prova and leva(*v.prova), area=area))
    for nome, onde, para in peca.faltas:
        o.falta(nome, *leva(*onde), para)
    for nome, (x, y, z, lado) in peca.postos.items():
        i, j = girar(*DIRS[lado], rot)
        o.postos[nome if nome not in o.postos else f"{peca.id}: {nome}"] = (*leva(x, y, z), next(k for k, d in DIRS.items() if d == (i, j)))
    for c, motivo, onde in peca.de_ver:
        o.de_ver.append((caixa(c), motivo, onde and (lambda x, z, f=onde: f(*volta(x, z)))))
    o.passeio |= {leva(*p) for p in peca.passeio}
    o.chegadas += [leva(*p) for p in peca.chegadas]
    for chave, motivo in peca.aceitos.items():
        o.aceitos[re.sub(r"(-?\d+),(-?\d+),(-?\d+)", lambda m: ",".join(map(str, leva(*map(int, m.groups())))), chave)] = motivo
    return n


def obra_pronta(arq, paleta=None) -> Obra:
    """Outra obra da vitrine, construída à parte, para `carimbar`. arq: o .py dela."""
    from pathlib import Path

    from . import construir
    feita = construir(Path(arq), paleta)
    return feita[0] if isinstance(feita, tuple) else feita


# ================================================================== o que se vê dali

def visto(blocos: dict, olho, alvo, raio: float, amostras=160, ignora=()) -> float:
    """A parte (0 a 1) de uma esfera em `alvo` que se enxerga de `olho`, em linha reta pelos blocos. Vidro, água, folha rala e peça fina
    não tapam. ignora: nomes que fazem parte do próprio alvo."""
    passa = ("glass", "water", "air", "light", "fence", "bars", "pane", "chain", "lantern", "torch", "grass", "fern", "vine", "rod", "carpet", "petals", "flower")
    tapa = {p for p, s in blocos.items() if not any(k in s.name for k in passa) and not s.name.split(":")[1] in ignora}
    ve, fi = 0, math.pi * (3 - math.sqrt(5))
    olho = tuple(float(c) for c in olho)
    for i in range(amostras):
        y = 1 - 2 * (i + 0.5) / amostras
        r = math.sqrt(1 - y * y)
        p = (alvo[0] + raio * r * math.cos(i * fi), alvo[1] + raio * y, alvo[2] + raio * r * math.sin(i * fi))
        d = math.dist(olho, p)
        n = int(d * 3)
        ve += all((math.floor(olho[0] + (p[0] - olho[0]) * k / n), math.floor(olho[1] + (p[1] - olho[1]) * k / n),
                   math.floor(olho[2] + (p[2] - olho[2]) * k / n)) not in tapa for k in range(1, n))
    return ve / amostras


def aparece(blocos: dict, olho, nomes) -> int:
    """Quantos blocos com um desses nomes se enxergam de `olho`: o fogo, a gota, o vitral. Zero é um foco que só existe de longe ou de cima.
    Conta o bloco que mostra ao menos uma face virada para o olho, com o caminho livre até ela."""
    passa = ("glass", "water", "air", "light", "fence", "bars", "pane", "chain", "lantern", "torch", "grass", "fern", "vine", "rod", "carpet", "petals", "flower")
    curto = {}
    def limpo(s):
        n = s.name
        if n not in curto:
            curto[n] = any(k in n for k in passa) and "shroomlight" not in n and "sea_lantern" not in n
        return curto[n]
    tapa = {p for p, s in blocos.items() if not limpo(s)}
    olho = tuple(float(c) for c in olho)
    n_ve = 0
    for p, s in blocos.items():
        if s.name.split(":")[1] not in nomes:
            continue
        for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
            f = tuple(p[i] + 0.5 + 0.52 * d[i] for i in range(3))
            if (p[0] + d[0], p[1] + d[1], p[2] + d[2]) in tapa or sum((olho[i] - f[i]) * d[i] for i in range(3)) <= 0:
                continue
            n = max(2, int(math.dist(olho, f) * 3))
            if all((math.floor(olho[0] + (f[0] - olho[0]) * k / n), math.floor(olho[1] + (f[1] - olho[1]) * k / n),
                    math.floor(olho[2] + (f[2] - olho[2]) * k / n)) not in tapa for k in range(1, n)):
                n_ve += 1
                break
    return n_ve


__all__ = ["aparece", "perfil", "para_dentro", "Redondo", "nervurar", "Trapeira", "trapeiras", "frentes", "dentes", "torreao", "gaiola", "RampaEmVolta", "queda", "carimbar", "obra_pronta",
           "visto", "AR"]
