"""Casa que não é caixa: planta por uma linha que pode curvar, e telhado que é uma superfície qualquer.

O `telhado.py` sabe cinco corpos, todos de retângulo ou cone, e quem só tem isso só faz caixa com chapéu. Aqui a forma sai de curvas:

- **Espinha**: a linha do meio da casa (reta, curva, dobrada), com a meia largura mudando ao longo dela e de um lado para o outro, e cada
  ponta reta (empena) ou redonda (abside). Dela sai a planta.
- **Cobertura**: o telhado sobre a espinha. Três curvas mandam: o beiral (`base`), a cumeeira (`crista`), que sobem e descem ao longo da
  casa, e o `perfil`, o corte de lado (água reta, sino, barril, casco, mansarda). `faixas` põe costela, quilha e testeira em relevo.
- **Fatias**: um corpo de rodelas empilhadas com o centro andando: bico de chapéu torto, forno-garrafa, cúpula-cebola, agulha.
- **Planta**: as colunas de dentro, a parede, os trechos retos onde cabe uma janela.

A `Cobertura` entra no mesmo `Telhado` (`tel.juntar`): os corpos livres e os de caixa se encontram sozinhos pela maior altura. A torre de
`Fatias` que atravessa o telhado abre o furo dela com `tel.excluir(fatias.colunas())`.

Altura aqui é a da **superfície**, em blocos: 4.0 é o alto do bloco y=3. Caixa continua valendo; a forma livre é para a casa que pede.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

from .kit import DIRS, OPOSTO, Obra, S
from .telhado import cheio

# ================================================================== o corte de lado: 0 no beiral, 1 na cumeeira


def sino(u):
    """Abre no beiral e fica a pique em cima: o telhado que levanta a saia."""
    return 0.42 * u + 0.58 * u ** 2.4


def barril(u, p=2.0):
    """Abóbada: a pique no beiral, chata em cima. p maior = mais quadrada nos ombros."""
    return (1 - (1 - u) ** p) ** (1 / p)


def mansarda(u, quebra=0.34, sobe=0.66):
    """Duas inclinações: íngreme até a quebra, mansa depois."""
    return sobe * u / quebra if u < quebra else sobe + (1 - sobe) * (u - quebra) / (1 - quebra)


PERFIS = {"agua": lambda u: u, "sino": sino, "barril": barril, "mansarda": mansarda}


def _f(v, *a):
    return v(*a) if callable(v) else v


# ================================================================== a linha do meio

@dataclass
class Ponto:
    """Uma coluna vista da espinha."""
    t: float            # 0 a 1, ao longo
    a: float            # o mesmo, em blocos
    d: float            # distância à linha, em blocos
    lado: int           # -1 à esquerda de quem anda na espinha, +1 à direita
    meia: float         # a meia largura ali, desse lado
    fim: float          # quantos blocos passou da ponta reta (0 no corpo)
    resta: float = 0.0  # blocos da espinha até a outra ponta
    x: int = 0
    z: int = 0

    @property
    def beira(self) -> float:
        """Blocos para fora da planta (negativo dentro)."""
        return self.d - self.meia


class Espinha:
    def __init__(self, pontos, meia, pontas=("reta", "reta"), passo=0.125):
        """meia: número, ou f(t) -> número ou (esquerda, direita). Um ponto só = planta redonda."""
        self.controle = [tuple(map(float, p)) for p in pontos]
        self.meia, self.pontas = meia, pontas
        P = np.array(self.controle)
        if len(P) > 2:                                   # Catmull-Rom: passa por todos os pontos, sem quina
            Q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
            s = np.linspace(0, 1, 64, endpoint=False)[:, None]
            P = np.vstack([0.5 * (2 * b + (c - a) * s + (2 * a - 5 * b + 4 * c - d) * s ** 2 + (3 * b - a - 3 * c + d) * s ** 3)
                           for a, b, c, d in zip(Q, Q[1:], Q[2:], Q[3:])] + [P[-1:]])
        if len(P) > 1:
            L = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(P, axis=0).T))])
            self.comprimento = float(L[-1])
            a = np.linspace(0, self.comprimento, max(2, int(self.comprimento / passo) + 1))
            P = np.stack([np.interp(a, L, P[:, 0]), np.interp(a, L, P[:, 1])], 1)
        else:
            self.comprimento, a = 0.0, np.zeros(1)
        self.P, self.a = P, a
        T = np.gradient(P, axis=0) if len(P) > 1 else np.array([[0.0, 1.0]])
        self.T = T / np.maximum(np.hypot(*T.T), 1e-9)[:, None]
        self._visto: dict = {}

    def em(self, t: float, lado: int = 0, d: float = 0.0) -> tuple[float, float]:
        """O ponto do mundo a `t` (0 a 1) da espinha, `d` blocos para o `lado`."""
        i = int(round(t * (len(self.P) - 1)))
        (x, z), (tx, tz) = self.P[i], self.T[i]
        return float(x - tz * lado * d), float(z + tx * lado * d)

    def _meia(self, t, lado):
        m = _f(self.meia, t)
        return float(m[lado > 0]) if isinstance(m, tuple) else float(m)

    def local(self, x, z) -> Ponto:
        p = self._visto.get((x, z))
        if p is None:
            D = self.P - (x, z)
            i = int(np.argmin((D ** 2).sum(1)))
            ox, oz = x - self.P[i, 0], z - self.P[i, 1]
            tx, tz = self.T[i]
            lado = 1 if tx * oz - tz * ox >= 0 else -1
            d, fim, t = math.hypot(ox, oz), 0.0, self.a[i] / self.comprimento if self.comprimento else 0.0
            ponta = 0 if i == 0 else 1 if i == len(self.P) - 1 else None
            if ponta is not None and self.comprimento and self.pontas[ponta] == "reta":
                fim = max(0.0, (ox * tx + oz * tz) * (1 if ponta else -1))
                d = abs(tx * oz - tz * ox)
            p = self._visto[x, z] = Ponto(float(t), float(self.a[i]), d, lado, self._meia(t, lado), fim, float(self.comprimento - self.a[i]), x, z)
        return p

    def caixa(self, folga=0.0):
        m = max(max(self._meia(t, l) for l in (-1, 1)) for t in np.linspace(0, 1, 33)) + folga + 1
        (x0, z0), (x1, z1) = self.P.min(0) - m, self.P.max(0) + m
        return math.floor(x0), math.ceil(x1), math.floor(z0), math.ceil(z1)

    def colunas(self, folga=0.0, folga_fim=None) -> set:
        """As colunas a até `folga` blocos fora da planta (negativo encolhe); `folga_fim` é a das pontas retas."""
        x0, x1, z0, z1 = self.caixa(max(folga, 0) + max(folga_fim or 0, 0))
        ff = folga if folga_fim is None else folga_fim
        out = set()
        for x in range(x0, x1 + 1):
            for z in range(z0, z1 + 1):
                p = self.local(x, z)
                if p.beira <= folga and p.fim <= ff + 1e-6 and (ff >= 0 or self._da_ponta(p) >= -ff):
                    out.add((x, z))
        return out

    def _da_ponta(self, p) -> float:
        """Blocos até a ponta reta mais próxima."""
        q = [p.a if self.pontas[0] == "reta" else 1e9, self.comprimento - p.a if self.pontas[1] == "reta" else 1e9]
        return min(q)


# ================================================================== o telhado livre

@dataclass
class Faixa:
    """Um relevo no telhado: onde(ponto, u) -> bool, a família de blocos e quantos meios blocos ela sobe."""
    onde: object
    familia: str | None = None
    sobe: int = 1


def costela(a: float, familia: str, largura: float = 1.0, sobe: int = 1) -> Faixa:
    """A madeira que atravessa o telhado na altura `a` (blocos ao longo da espinha)."""
    return Faixa(lambda p, u: p.fim == 0 and abs(p.a - a) <= largura / 2, familia, sobe)


def quilha(familia: str, meia: float = 0.6, sobe: int = 1) -> Faixa:
    return Faixa(lambda p, u: p.d <= meia, familia, sobe)


def testeira(familia: str, sobe: int = 1, largura: float = 0.0) -> Faixa:
    """A borda da empena em relevo: tudo que passa da ponta reta, e mais `largura` blocos para dentro."""
    return Faixa(lambda p, u: p.fim > 0 or largura > 0 and p.a < largura or largura > 0 and p.resta < largura, familia, sobe)


def proa(cob: "Cobertura", familia: str, sobe: int = 1) -> Faixa:
    """Só o filete da empena, na linha em que o telhado acaba, mesmo que ela avance para a cumeeira."""
    return Faixa(lambda p, u: p.fim > 0 and not all(cob.dentro(p.x + i, p.z + j) for i in (-1, 0, 1) for j in (-1, 0, 1)), familia, sobe)


def beirada(cob: "Cobertura", familia: str, sobe: int = 0, largura: float = 1.0) -> Faixa:
    return Faixa(lambda p, u: p.beira > _f(cob.aba, p.t, p.lado) - largura, familia, sobe)


class Cobertura:
    """O telhado sobre uma espinha. `base` e `crista`: número ou f(t, lado), a altura da superfície no beiral e na cumeeira.
    `aba` (número ou f(t, lado)): quanto passa da parede; `aba_fim` (número ou f(u)): quanto passa da empena, e pode crescer para a
    cumeeira (a proa). `soma(x, z, ponto, u)`: o que mais mexe na altura (sobrancelha sobre a porta, palha irregular).
    `telha` e `forro`: a família, ou f(x, z, ponto, u)."""
    pontas = False                                       # quem levanta ponta aqui é a crista
    veda_meia = True

    def __init__(self, nome, espinha: Espinha, base, crista, perfil="agua", aba=1.0, aba_fim=1.0, telha="spruce", forro=None, soma=None,
                 faixas=()):
        self.nome, self.espinha, self.base, self.crista = nome, espinha, base, crista
        self.perfil = PERFIS[perfil] if isinstance(perfil, str) else perfil
        self.aba, self.aba_fim, self._telha, self.forro, self.soma, self.faixas = aba, aba_fim, telha, forro, soma, list(faixas)
        maior = max([_f(aba, t, l) for t in np.linspace(0, 1, 17) for l in (-1, 1)] + [_f(aba_fim, u) for u in np.linspace(0, 1, 9)])
        self.x0, self.x1, self.z0, self.z1 = espinha.caixa(maior)

    def u(self, p: Ponto) -> float:
        return min(1.0, max(0.0, 1 - p.d / max(p.meia + _f(self.aba, p.t, p.lado), 1e-6)))

    def dentro(self, x, z) -> bool:
        p = self.espinha.local(x, z)
        return p.beira <= _f(self.aba, p.t, p.lado) and p.fim <= _f(self.aba_fim, self.u(p))

    def altura_lisa(self, x, z) -> float:
        """A superfície em blocos, sem o relevo das faixas."""
        p = self.espinha.local(x, z)
        u = self.u(p)
        b = _f(self.base, p.t, p.lado)
        h = b + (_f(self.crista, p.t, p.lado) - b) * self.perfil(u)
        if self.soma:
            h += self.soma(x, z, p, u)
        return h

    def altura(self, x, z) -> int:
        p = self.espinha.local(x, z)
        u = self.u(p)
        return math.floor(2 * self.altura_lisa(x, z) + 0.5) + max([f.sobe for f in self.faixas if f.onde(p, u)], default=0)

    def telha_em(self, x, z) -> str:
        p = self.espinha.local(x, z)
        u = self.u(p)
        for f in reversed(self.faixas):
            if f.familia and f.onde(p, u):
                return f.familia
        return _f(self._telha, x, z, p, u)

    def so_telha(self, x, z, t) -> bool:
        """No beiral, por fora da parede, não há forro: por baixo se vê a telha."""
        p = self.espinha.local(x, z)
        return p.beira > 0 or p.fim > 0


class Fatias:
    """Rodelas empilhadas, de y0 a y1 (alturas de superfície): `raio(y)` e `centro(y)`, que pode andar. É corpo de verdade, não mapa de
    alturas: dobra para o lado, tem bojo e pescoço. Serve ao bico do chapéu, ao forno-garrafa, à cúpula-cebola e à agulha.
    A conta é feita de meio em meio bloco, e a meia camada vira laje: é o que tira o degrau grosso da curva."""

    def __init__(self, centro, raio, y0: float, y1: float):
        self.centro, self.raio, self.y0, self.y1 = centro, raio, y0, y1

    def tem(self, x, y, z, folga=0.0) -> bool:
        if not self.y0 <= y <= self.y1:
            return False
        cx, cz = _f(self.centro, y)
        return math.hypot(x - cx, z - cz) <= self.raio(y) + folga

    def celulas(self, folga=0.0) -> dict:
        """{(x, y, z): 'cheio' | 'baixo' | 'alto'}: quanto do bloco o corpo ocupa."""
        out, antes = {}, set()
        for y in range(math.floor(self.y0), math.ceil(self.y1)):
            for meio, h in (("baixo", y + 0.25), ("alto", y + 0.75)):
                if not self.y0 <= h <= self.y1:
                    continue
                cx, cz = _f(self.centro, h)
                r = self.raio(h) + folga
                camada = {(x, z) for x in range(math.floor(cx - r), math.ceil(cx + r) + 1) for z in range(math.floor(cz - r), math.ceil(cz + r) + 1)
                          if math.hypot(x - cx, z - cz) <= r} or {(round(cx), round(cz))}
                if antes and not camada & antes:          # a ponta fina que anda: uma rodela nunca perde a de baixo
                    (x, z), (a, b) = min(((c, d) for c in camada for d in antes), key=lambda q: math.dist(*q))
                    camada |= {(i, b) for i in range(min(x, a), max(x, a) + 1)} | {(x, j) for j in range(min(z, b), max(z, b) + 1)}
                antes = camada
                for x, z in camada:
                    out[x, y, z] = "cheio" if (x, y, z) in out else meio
        return out

    def colunas(self, ate: float = 1e9) -> set:
        return {(x, z) for x, y, z in self.celulas() if y < ate}

    def erguer(self, o: Obra, familia, oco=0.0, sobre=None) -> dict:
        """Assenta o corpo. familia(x, y, z) -> família de blocos. oco (número ou f(y)): casca dessa espessura, com ar dentro.
        sobre: o Telhado de onde ele nasce; o que ficaria por baixo da telha não é posto. Devolve as células postas."""
        cels = self.celulas()
        if sobre is not None:
            cels = {(x, y, z): q for (x, y, z), q in cels.items() if y > sobre.peca.get((x, z), y - 1)}
            for x, z in {(x, z) for x, _, z in cels} & set(sobre.peca):       # assenta na telha, sem fresta
                pe = min(y for a, y, b in cels if (a, b) == (x, z))
                if pe - sobre.peca[x, z] <= 3:
                    cels.update({(x, y, z): "cheio" for y in range(sobre.peca[x, z] + 1, pe + 1)})
        for (x, y, z), q in sorted(cels.items()):
            casca = _f(oco, y)
            if casca and self.raio(y + 0.5) > casca + 0.6 and self.tem(x, y + 0.5, z, -casca) and self.tem(x, min(y + 1.5, self.y1), z, -casca * 0.4):
                continue
            fam = _f(familia, x, y, z)
            solta = q != "cheio" and not any(c in cels for c in ((x, y - 1, z), (x, y + 1, z), (x + 1, y, z), (x - 1, y, z), (x, y, z + 1), (x, y, z - 1)))
            if solta:
                continue
            o.por(x, y, z, S(cheio(fam)) if q == "cheio" else S(f"{fam}_slab", type="bottom" if q == "baixo" else "top", waterlogged=False))
        return cels


def _vao(s, d: str) -> tuple[float, float]:
    """De que altura a que altura a peça encosta no vizinho do lado `d`."""
    props = dict(s.props)
    if s.name.endswith("_slab"):
        t = props.get("type")
        return (0.0, 1.0) if t == "double" else (0.5, 1.0) if t == "top" else (0.0, 0.5)
    if s.name.endswith("_stairs") and props.get("facing") == OPOSTO[d]:
        return (0.5, 1.0) if props.get("half") == "top" else (0.0, 0.5)
    return 0.0, 1.0


def firmar(o: Obra, tel) -> int:
    """A aba íngreme ou curva deixa telha presa só pela quina, ou meia laje ao lado da outra meia. Anda do corpo da casa para fora pelas
    faces que encostam mesmo; onde não encosta, desce a telha do vizinho (por baixo, onde não se vê) até encostar. Ilha sem vizinho sai."""
    def encosta(c, n, d):
        for y in range(max(tel.fundo[c], tel.fundo[n]), min(tel.peca[c], tel.peca[n]) + 1):
            s, v = o.get(c[0], y, c[1]), o.get(n[0], y, n[1])
            if s is not None and v is not None:
                (a0, a1), (b0, b1) = _vao(s, d), _vao(v, OPOSTO[d])
                if min(a1, b1) > max(a0, b0):
                    return True
        return False

    def descer(c, ate):
        fam = S(cheio(tel.dono[c].telha_em(*c)))
        for y in range(tel.fundo[c] - 1, ate - 1, -1):
            if o.comodo_em(c[0], y, c[1]) is None:
                o.por(c[0], y, c[1], fam)
        tel.fundo[c] = min(tel.fundo[c], ate)

    vizinhas = lambda c: [(d, (c[0] + dx, c[1] + dz)) for d, (dx, dz) in DIRS.items() if (c[0] + dx, c[1] + dz) in tel.peca]
    presas = {c for c in tel.peca if not tel.dono[c].so_telha(c[0], c[1], tel.T[c])}
    fila, n = sorted(presas), 0
    while True:
        while fila:
            c = fila.pop()
            for d, v in vizinhas(c):
                if v not in presas and encosta(c, v, d):
                    presas.add(v)
                    fila.append(v)
        solta = next(((c, d, v) for c in sorted(presas) for d, v in vizinhas(c) if v not in presas), None)
        if solta is None:
            break
        c, d, v = solta
        alta, baixa = (c, v) if tel.T[c] >= tel.T[v] else (v, c)
        y = tel.peca[baixa]
        if tel.fundo[alta] > y:
            descer(alta, y)
        if not encosta(c, v, d):                            # duas meias lajes desencontradas: a de cima fica inteira
            o.por(alta[0], y, alta[1], S(cheio(tel.dono[alta].telha_em(*alta))))
        presas.add(v)
        fila.append(v)
        n += 1
    for c in sorted(set(tel.peca) - presas):
        for y in range(tel.fundo[c], tel.peca[c] + 1):
            o.tirar(c[0], y, c[1])
        for m in (tel.T, tel.peca, tel.fundo, tel.dono):
            del m[c]
        n += 1
    return n


def ate_o_chao(o: Obra, tel, colunas, material):
    """Onde o telhado desce até a terra: fecha da borda dele até o chão, para não ficar fresta por baixo."""
    for x, z in sorted(colunas):
        if (x, z) in tel.fundo and any((x + dx, z + dz) not in tel.T for dx, dz in DIRS.values()):
            for y in range(o.g(x, z) + 1, tel.fundo[x, z]):
                o.por(x, y, z, _f(material, x, y, z))


# ================================================================== a planta

@dataclass
class Trecho:
    """Um pedaço reto de parede: olha para `lado`, na linha `fixo`, de a0 a a1."""
    lado: str
    fixo: int
    a0: int
    a1: int

    @property
    def tamanho(self):
        return self.a1 - self.a0 + 1

    def coluna(self, a) -> tuple[int, int]:
        return (a, self.fixo) if self.lado in ("north", "south") else (self.fixo, a)

    def meio(self) -> tuple[int, int]:
        return self.coluna((self.a0 + self.a1) // 2)


@dataclass
class Planta:
    colunas: set
    parede: set = field(init=False)
    dentro: set = field(init=False)

    def __post_init__(self):
        fora = lambda x, z: any((x + i, z + j) not in self.colunas for i in (-1, 0, 1) for j in (-1, 0, 1))
        self.parede = {c for c in self.colunas if fora(*c)}      # pelas quinas também: parede que curva sem fresta
        self.dentro = self.colunas - self.parede

    def trechos(self, minimo=3) -> list[Trecho]:
        """Onde a parede corre reta por `minimo` blocos ou mais: é ali que janela e porta assentam."""
        out = []
        for lado, (dx, dz) in DIRS.items():
            cels = sorted((c for c in self.parede if (c[0] + dx, c[1] + dz) not in self.colunas),
                          key=lambda c: (c[1], c[0]) if dz else (c[0], c[1]))
            corrida: list = []
            for c in cels + [None]:
                fixo, a = (None, None) if c is None else (c[1], c[0]) if dz else (c[0], c[1])
                if corrida and (c is None or fixo != corrida[0] or a != corrida[2] + 1):
                    if corrida[2] - corrida[1] + 1 >= minimo:
                        out.append(Trecho(lado, *corrida))
                    corrida = []
                if c is not None:
                    corrida = [fixo, corrida[1] if corrida else a, a]
        return out

    def piso(self, o: Obra, y, material, so_dentro=False):
        for x, z in sorted(self.dentro if so_dentro else self.colunas):
            o.por(x, y, z, _f(material, x, y, z))

    def erguer(self, o: Obra, y0, y1, material):
        for x, z in sorted(self.parede):
            for y in range(y0, y1 + 1):
                o.por(x, y, z, _f(material, x, y, z))

    def ate_o_telhado(self, o: Obra, tel, y0, material, colunas=None):
        """Sobe a parede até encostar no forro, qualquer que seja a curva lá em cima."""
        for x, z in sorted(self.parede if colunas is None else colunas):
            for y in range(y0, tel.fundo.get((x, z), y0)):
                if o.comodo_em(x, y, z) is None and not o.cheio(x, y, z):
                    o.por(x, y, z, _f(material, x, y, z))

    def junto(self, z: int, lado: int) -> int:
        """O x da coluna de dentro encostada na parede do lado -1 (oeste) ou +1 (leste), na linha z."""
        return (max if lado > 0 else min)(x for x, k in self.dentro if k == z)

    def mais_perto(self, x, z) -> tuple[int, int]:
        """A coluna de parede mais próxima de um ponto: onde nasce o esteio que segura a costela."""
        return min(self.parede, key=lambda c: (c[0] - x) ** 2 + (c[1] - z) ** 2)


__all__ = ["Espinha", "Cobertura", "Fatias", "Planta", "Faixa", "costela", "quilha", "testeira", "proa", "beirada", "firmar", "ate_o_chao", "PERFIS", "sino", "barril", "mansarda"]
