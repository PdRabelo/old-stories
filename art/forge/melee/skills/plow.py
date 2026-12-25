"""Prévia do Arrastão (`plow`), um vídeo por arma, mais o rank 5 (sulco que fica e o cone).

    python -m forge.melee.skills.plow [forma ...]      sem forma: todas, o rank 5 e a página
    python -m forge.melee.skills.plow ponta            onde a ponta da arma fica em relação ao pé do Guerreiro
    python -m forge.melee.skills.plow pagina           só a página

Rode antes `python -m forge.fx.v2 build plow`.
"""
from __future__ import annotations

import copy
import sys

import numpy as np

from ...fx.skills import crushing_blow
from ...fx.skills import plow as K
from ...fx.v2 import sim
from ..cena import ARMAS, LEAD, NOVE, Cena, Mob, arco, linha, pagina, render, todas
from ..esmagador import _arma
from ..golpes import plow as H

sim.BladeLayer.SUB = 20          # o jogo amostra o rastro por quadro; 6 por tick quebravam o arco (só nesta prévia)

C = K.CONST
PLANT, DRAG, RIP = C["plant"], C["drag"], C["rip"]
PARA = PLANT + DRAG             # 17: o último tick andando
PORTE = 0.42                    # quanto um mob encosta no outro na fila
V0, G0 = 0.49, 0.08             # o lançamento: sobe 1,5 bloco


def _altura(k):
    """Altura do mob lançado há `k` ticks (as contas do jogo: gravidade 0,08 e atrito 0,98)."""
    y, v = 0.0, V0
    for _ in range(max(0, int(k))):
        y += v
        v = (v - G0) * 0.98
    return max(0.0, y)


NO_AR = next(k for k in range(3, 40) if _altura(k) == 0)


def _mudo(f):
    f = copy.copy(f)
    f.layers = [c for c in f.layers if c["type"] != "sound"]
    return f


class Lavra:
    def __init__(self, forma, rank=1):
        j = H.FORMA[forma]
        self.rank, self.dist = rank, C["distance"][rank - 1]
        gs = {g.nome: g for g in H.golpes()}
        c = self.c = Cena("plow", forma, total=LEAD + RIP + 32, golpes=[(LEAD, gs[f"plow_drag_{j}"]), (LEAD + PARA, gs[f"plow_rip_{j}"])],
                          anda=lambda t: (self.x(t - LEAD), 0.0, 0.0), vista=(20, 22), ppb=92,
                          fases=[(LEAD, "crava"), (LEAD + PLANT + 1, "arrasta"), (LEAD + PARA + 1, "afunda"), (LEAD + RIP, "ARRANCA"),
                                 (LEAD + RIP + 5, "recuperação"), (LEAD + C["free"], "livre")],
                          picks=[LEAD + q for q in (1, 2, 7, 13, 18, 19, 21, 25)], lento=(LEAD, LEAD + RIP + 18))
        fino = {}                                       # `Cena.mats` arredonda a 1/8 de tick, e a arrancada anda 1 bloco nisso

        def mats(t):
            k = round(t * 40) / 40
            if k not in fino:
                fino[k] = H.P.matrizes(c.pose(k))
            return fino[k]
        c.mats = mats
        self.lados = ("d", "e") if c.itens else ("d",)
        self.p = {lado: self.ponta(PLANT + 3, lado) - [self.x(PLANT + 3), 0, 0] for lado in self.lados}       # relativa ao pé
        self.px = float(np.mean([p[0] for p in self.p.values()]))
        self.frente = max(0.95, self.px + 0.12) + (0.15 if forma == "escudo" else 0)       # onde o primeiro mob encosta
        c.centro = (2.9 + 0.35 * self.frente + (0.7 if self.px > 0 else 0.0), 0.1, 0.0)
        c.area = linha(self.dist, C["width"], x0=self.px)
        self.fila = [self.frente + 0.7, self.frente + 2.0, self.frente + 3.3]
        for i, x in enumerate(self.fila):
            c.mobs.append(Mob(x, pos=lambda t, i=i: self.mob(i, t - LEAD)[0], giro=lambda t, i=i: self.mob(i, t - LEAD)[1],
                              leva=(LEAD + self.pega(i), *((LEAD + RIP,) if i == 0 or rank == 5 else ()))))

    def x(self, k):
        return self.dist * min(1.0, max(0.0, (k - PLANT) / DRAG))

    def ponta(self, k, lado="d"):
        """A ponta de verdade: o meio da face do modelo mais longe do punho, no sentido da lâmina."""
        c, t = self.c, k + LEAD
        m = c.mats(t)
        fim, punho = (v[:3] for v in H.P.ponta(m, lado))
        so = {a: b for a, b in m.items() if a != "item_" + ("e" if lado == "d" else "d")}
        V = np.concatenate([f[0] for f in _arma(c.modelo, so, c.pose(t))]).reshape(-1, 3)
        u = (fim - punho) / np.linalg.norm(fim - punho)
        R, o = c.corpo(t)
        longe = (V - punho) @ u
        return R @ V[longe > longe.max() - 0.04].mean(axis=0) + o

    def sai(self, lado="d"):
        """O instante em que a ponta sai da terra na arrancada."""
        return max((k for k in np.arange(RIP - 1.5, RIP + 1, 0.02) if self.ponta(k, lado)[1] < 0.02), default=RIP - 1.5) + 0.02

    def rastro(self, lado):
        """O rastro da arrancada: só do que está fora da terra, e até a ponta de verdade do modelo."""
        c, sai = self.c, LEAD + max(self.sai(lado), RIP - 0.5)         # antes disso o pulso ainda está virando: o arco quebra
        t0, fim = int(sai), LEAD + RIP + 2
        a, b = map(np.array, c.lamina(sai, 0, 1, lado))
        k = np.linalg.norm(self.ponta(sai - LEAD, lado) - a) / np.linalg.norm(b - a)
        c.rastro(t0, fim, lado, som=lado == "d")
        c.fx[-1][4]["blade_ends"] = lambda t, i, o: c.lamina(min(fim, max(sai, t0 + t)), i * k, o * k, lado)

    def pega(self, i):
        """O tick em que a arma alcança o mob `i` (ele leva o dano da passagem aí)."""
        return next((k for k in range(PLANT, PARA + 1) if self.x(k) + self.frente + PORTE * i >= self.fila[i]), PARA)

    def mob(self, i, k):
        x = max(self.fila[i], self.x(k) + self.frente + PORTE * i)
        levado = k >= self.pega(i)
        z = 0.1 * (i - 1)
        treme = np.sin(k * 2.1 + i) * 4 if levado and k < PARA else 0.0
        tomba = -15.0 * min(1.0, max(0, k - self.pega(i)) / 2) if levado else 0.0      # o pé é empurrado, o corpo cai por cima da arma
        if k <= RIP:
            return (x, 0.0, z), (180, tomba, treme)
        d = k - RIP
        if i == 0 or self.rank == 5:
            y = _altura(d) * (1 - 0.12 * i)
            u = min(1.0, d / NO_AR)
            b = tomba + (90 - tomba) * u ** 0.8
            volta = min(1.0, max(0.0, (d - NO_AR - C["stun"]) / 5))
            return (x + (0.9 + 0.45 * i) * u, max(y, 0.14 * u * (1 - volta)), z * (1 + 6 * u)), (180, b * (1 - volta), 0)
        u = min(1.0, d / 5)                             # os outros só são empurrados
        return (x + 0.9 * u, 0.1 * np.sin(np.pi * u), z), (180, tomba * (1 - u) + 12 * np.sin(np.pi * u), 0)

    def efeitos(self):
        fx = {f.ident.removeprefix("plow_"): f for f in K.fx()}
        c, L = self.c, LEAD
        v = self.dist / DRAG
        fx["tip"].hold = DRAG - 3
        fx["drag"].hold = DRAG - 6
        for lado, p in self.p.items():
            c.efeito(fx["plant"] if lado == "d" else _mudo(fx["plant"]), L + PLANT, (p[0], 0, p[2]))
            c.efeito(fx["tip"], L + PLANT, motion={"start": (p[0], 0, p[2]), "velocity": (v, 0, 0), "ticks": DRAG})
        c.efeito(fx["drag"], L + PLANT, motion={"start": (0, 0, 0), "velocity": (v, 0, 0), "ticks": DRAG})
        for i in range(int(np.ceil(self.dist / C["step"]))):
            andou = min(self.dist - 0.4, (i + 0.5) * C["step"])
            c.efeito(fx[f"furrow_{'deep_' if self.rank >= 3 else ''}{i % 3}"], L + PLANT + int(np.ceil(andou / v)), (self.px + andou, 0, 0))
        if self.px < 0:                                 # o espadão passa por baixo do corpo na arrancada: o sulco vai com a ponta
            for i, k in ((0, RIP - 1), (1, RIP)):
                c.efeito(fx[f"furrow_{'deep_' if self.rank >= 3 else ''}{(i + 2) % 3}"], L + k, (self.px + self.dist + 0.5 + i, 0, 0))
        fam = c.fam
        for i in range(3):
            a = self.mob(i, self.pega(i))[0]
            c.efeito("melee_hit_blunt" if fam == "mace" else f"melee_hit_{fam}", L + self.pega(i), (a[0] - 0.3, 0.7, a[2]))
        fim = self.dist + self.frente - 0.1
        c.efeito(fx["rip_wide" if self.rank == 5 else "rip"], L + RIP, (fim, 0, 0))
        forte = {"greatsword": "crushing_blow_hit_greatsword", "mace": "crushing_blow_hit_mace"}.get(fam, f"melee_heavy_{fam}")
        c.efeito(forte, L + RIP, (fim, 1.0, 0))
        for lado in self.lados:
            self.rastro(lado)
        for i in range(3 if self.rank == 5 else 1):
            a = self.mob(i, RIP + NO_AR)[0]
            c.efeito(fx["land"], L + RIP + NO_AR, (a[0] + 0.6, 0, a[2]))
        return self


def cena(forma):
    return Lavra(forma).efeitos().c


def cena_rank5():
    lavra = Lavra("espadao", 5).efeitos()
    c = lavra.c
    c.forma, c.nome, c.total = "rank5", "Espadão, rank 5", LEAD + RIP + 62
    c.centro, c.ppb = (5.3, 0.0, 0), 70
    c.area = [(x + lavra.dist + lavra.frente - 0.2, z) for x, z in arco(*C["cone"])]
    c.picks = [LEAD + q for q in (7, 15, 19, 21, 24, 28, 38, 60)]
    c.lento = (LEAD + 10, LEAD + 50)
    return c


EXTRA = {"rank5": cena_rank5}


def fazer(forma):
    render(EXTRA[forma]() if forma in EXTRA else cena(forma), K, (crushing_blow,))


def ponta():
    for f in NOVE:
        lavra = Lavra(f)
        for lado in lavra.lados:
            ys = [lavra.ponta(k, lado)[1] for k in np.arange(PLANT, PARA + 0.01, 0.5)]
            p = lavra.p[lado]
            print(f"{ARMAS[f][0]:16s} {lado}: frente {p[0]:5.2f}  direita {p[2]:5.2f}  fundo {-max(ys):.2f} a {-min(ys):.2f}   "
                  f"mob encosta a {lavra.frente:.2f}")


def main(argv):
    if argv == ["ponta"]:
        return ponta()
    if argv != ["pagina"]:
        todas(fazer, argv or (*NOVE, *EXTRA))
    if not argv or argv == ["pagina"]:
        notas = {f: H.JEITO[H.FORMA[f]]["nota"] for f in NOVE}
        pagina("plow", "Arrastão: rank 1, 5 blocos em 15 ticks", "Crava no tick 2, empurra até o 17, arranca no 19. Três mobs em fila são levados "
               "pela ponta; o da frente sobe 1,5 bloco com a terra. Primeira pessoa, tremor e o modelo do bloco de verdade só no jogo.",
               NOVE, K, notas,
               [("Rank 5: o sulco fica 3 s e o cone joga todos", "rank5.mp4", "6 blocos; cone de 60° × 3,5"),
                ("Rank 5, 4× mais lento", "rank5_lento.gif", "em vermelho, o cone")])


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
