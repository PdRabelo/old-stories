"""Casco de barco por linhas d'água: a forma sai de quatro curvas, e o mesmo ofício faz o bote, a balsa e o naufrágio.

O casco é o lugar geométrico |w| <= meia(u, v): u vai da popa (0) à proa (1), v da quilha (0) à borda (1).

- **planta** (vista de cima): meia boca = B/2 · (1 - |2u-1|^p), com p maior na popa (cheia) que na proa (fina);
- **caverna** (o corte): a meia boca cresce com v^e; e pequeno = fundo chato (balsa), e grande = fundo em V;
- **quilha**: o fundo sobe nas pontas, mais na proa (`lanca`);
- **tosamento**: a borda sobe nas pontas (`tosa`), que é o que faz a silhueta ser de barco e não de caixote.

`assentar` põe as tábuas (a casca de um bloco), as cavernas por dentro, a borda e o piso. `quebra(x, y, z) -> bool` tira pedaços;
`banda` deita o casco para um lado, em graus; `lastro` enche o porão do barco que boia.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from .kit import Obra, S


@dataclass
class Casco:
    comprimento: int                    # em x, da popa (x0) à proa
    boca: float                         # largura maior
    pontal: float                       # da quilha à borda, no meio
    x0: int = 0
    y0: float = 0.0                     # y da quilha
    z0: float = 0.0                     # z do eixo
    popa: float = 5.0                   # expoente da planta em cada ponta: 2 é fina, 6 é quase quadrada
    proa: float = 2.1
    bojo: float = 0.42                  # expoente da caverna
    tosa: float = 1.6                   # quanto a borda sobe na proa (na popa, a metade)
    lanca: float = 1.2                  # quanto a quilha sobe na proa
    banda: float = 0.0                  # graus: tombado para +z

    def _local(self, x, y, z):
        """(u, w, h) no casco em pé, desfeita a banda."""
        a = math.radians(self.banda)
        w, h = z - self.z0, y - self.y0
        return (x - self.x0) / max(self.comprimento - 1, 1), w * math.cos(a) + h * math.sin(a), -w * math.sin(a) + h * math.cos(a)

    def borda(self, u) -> float:
        t = 2 * u - 1
        return self.pontal + self.tosa * (t * t if t > 0 else 0.5 * t * t)

    def quilha(self, u) -> float:
        t = max(2 * u - 1, 0)
        return self.lanca * t ** 3 + 0.35 * self.lanca * max(1 - 2 * u, 0) ** 3

    def meia(self, u, h) -> float:
        """A meia boca à altura h da estação u; negativa fora do casco."""
        if not -1e-9 <= u <= 1 + 1e-9:
            return -1.0
        q, b = self.quilha(u), self.borda(u)
        if h < q - 0.5 or h > b + 0.5:
            return -1.0
        t = 2 * u - 1
        planta = 1 - abs(t) ** (self.proa if t > 0 else self.popa) * (0.93 if t > 0 else 0.45)
        v = min(max((h - q + 0.35) / max(b - q, 0.5), 0.0), 1.0)
        return self.boca / 2 * planta * v ** self.bojo

    def dentro(self, x, y, z) -> bool:
        u, w, h = self._local(x, y, z)
        return abs(w) <= self.meia(u, h)

    def volume(self) -> set:
        r = int(math.ceil(self.boca / 2 + self.pontal + self.tosa)) + 1
        return {(x, y, z) for x in range(self.x0, self.x0 + self.comprimento)
                for y in range(math.floor(self.y0) - r, math.ceil(self.y0) + r + 1)
                for z in range(math.floor(self.z0) - r, math.ceil(self.z0) + r + 1) if self.dentro(x, y, z)}

    def casca(self, vol=None) -> set:
        """As tábuas: o que está dentro e encosta no lado de fora, menos por cima (o barco é aberto)."""
        vol = vol or self.volume()
        a = math.radians(self.banda)
        def aberta(p):                                          # o vizinho de fora que está acima da borda não conta
            u, _, h = self._local(*p)
            return h > self.borda(min(max(u, 0), 1)) + 0.5 and abs(a) < 1.2
        return {p for p in vol if any(q not in vol and not aberta(q) for q in
                ((p[0] + 1, p[1], p[2]), (p[0] - 1, p[1], p[2]), (p[0], p[1] - 1, p[2]), (p[0], p[1] + 1, p[2]),
                 (p[0], p[1], p[2] + 1), (p[0], p[1], p[2] - 1)))}

    def assentar(self, o: Obra, tabua, caverna=None, passo=3, piso=None, y_piso=None, quebra=None, lastro=None) -> dict:
        """Põe o casco. tabua(x, y, z), caverna e piso: State ou função. Devolve {'casca', 'vazio', 'piso'}: o que ficou em cada
        papel, para a obra mobiliar por dentro sem adivinhar a curva."""
        vol = self.volume()
        casca = self.casca(vol)
        faz = lambda m, *p: m(*p) if callable(m) else m
        quebra = quebra or (lambda x, y, z: False)
        vazio, chao, posta = vol - casca, set(), set()
        for p in sorted(casca):
            if not quebra(*p):
                o.por(*p, faz(tabua, *p))
                posta.add(p)
        if piso is not None:
            # onde a borda abre para fora, o convés vai até ela: a coluna pode estar fora do casco nesta altura e dentro na de cima
            for x, y, z in sorted(vazio | {(x, y - 1, z) for x, y, z in vol if y == y_piso + 1} - casca):
                if y == y_piso and not quebra(x, y, z):
                    o.por(x, y, z, faz(piso, x, y, z))
                    chao.add((x, y, z))
        if caverna is not None:                                 # as costelas: por dentro da tábua, de tantos em tantos
            for x, y, z in sorted(vazio - chao):
                if (x - self.x0) % passo == passo // 2 and any(q in casca for q in ((x, y, z + 1), (x, y, z - 1), (x, y - 1, z))) \
                        and (y_piso is None or y < y_piso):
                    o.por(x, y, z, faz(caverna, x, y, z))
                    posta.add((x, y, z))
        if lastro is not None and y_piso is not None:           # barco que boia: debaixo do piso não entra água nem gente
            for x, y, z in sorted(vazio - chao - posta):
                if y < y_piso:
                    o.por(x, y, z, faz(lastro, x, y, z))
        return {"casca": posta, "vazio": vazio, "piso": chao}


def madeira(o: Obra, nome: str, pesos: dict, escala=3.4):
    """Tábua corrida: cada fiada (y, z) é uma sequência de peças ao longo de x, e não um sorteio por bloco."""
    itens, total = list(pesos.items()), sum(pesos.values())

    def f(x, y, z):
        r = o.ruido(nome, x + 4 * ((y * 2 + z) % 3), (y * 3 + z) * 7.0, escala) * total
        for bloco, p in itens:
            r -= p
            if r < 0:
                return S(bloco)
        return S(itens[-1][0])
    return f
