"""Prévia do Arremesso (`hurl`), um vídeo por arma, mais a parede do rank 3 e a ombrada no mob grande.

    python -m forge.melee.skills.hurl [forma ...]      sem forma: todas, os extras e a página
    python -m forge.melee.skills.hurl pega             a tabela da pega para o Java (tick a tick); `pagina`: só a página

Rode antes `python -m forge.fx.v2 build hurl`. `PEGA` diz onde o corpo do mob encosta no braço esquerdo e quanto ele se inclina.
"""
from __future__ import annotations

import sys

import numpy as np

from ...fx.skills import hurl as K
from ..cena import ARMAS, LEAD, NOVE, Cena, Mob, linha, pagina, render, todas
from ..golpes import hurl as H

C = K.CONST
GRAB, UP, THROW = C["grab"], C["up"], C["throw"]
MIRA = -40                      # quanto ele gira com o mob no alto
CENTRO, FRENTE = 0.95, 0.14     # do pé ao meio do corpo; do eixo do corpo ao peito (blocos)
#: jeito -> (fração do braço onde o corpo encosta: 0.62 = palma, 0.35 = antebraço; arfagem no alto: −90 = deitado, cabeça para trás)
PEGA = {"one": (0.64, -88), "greatsword": (0.64, -88), "spear": (0.64, -88), "shield": (0.36, -66), "twin": (0.44, -52),
        "katar": (0.44, -52)}


def _i(t, *pts):
    xs, ys = zip(*pts)
    return float(np.interp(t, xs, ys))


def _passo(d):
    return lambda k: d * min(1.0, max(0.0, k / GRAB)) ** 2


class Lance:
    """A cena inteira do arremesso, com `k` = tick da skill."""

    def __init__(self, forma, dist, x_alvo=None, parede=None, extra="", total=52):
        jeito = H.FORMA[forma]
        self.desce, self.deitado = PEGA[jeito]
        passo = _passo(1.0)
        a = np.radians(MIRA)
        eixo = np.array([np.cos(a), 0, np.sin(a)])
        self.gira = lambda t: MIRA * (1 - _i(t - LEAD, (UP - 0.5, 0), (THROW - 2.5, 1)))
        g = {g.nome: g for g in H.golpes()}[f"hurl_{jeito}"]
        c = self.c = Cena("hurl", forma, total=LEAD + total, golpes=[(LEAD, g)], gira=self.gira,
                          anda=lambda t: tuple(eixo * (passo(t - LEAD) - 1.0)), centro=(2.5, 0.75, 0.0), vista=(20, 20), ppb=92,
                          area=linha(dist, 1.0),
                          fases=[(LEAD, "agarra"), (LEAD + GRAB, "ergue"), (LEAD + UP, "segura no alto e mira"),
                                 (LEAD + THROW, "JOGA"), (LEAD + C["free"], "livre")],
                          picks=[LEAD + q for q in (3, 4, 6, 9, 12, 14, 17, 21)], lento=(LEAD, LEAD + 32))
        if extra:
            c.forma, c.nome = extra, c.nome + " (" + extra + ")"
        p = np.array(c.mao(LEAD + GRAB, "e", self.onde(GRAB)))
        self.h0 = p[1]
        self.espera = np.array([p[0], 0, p[2]]) + eixo * FRENTE
        self.dist = dist
        self.sai = self.centro_na_mao(THROW)
        self.cai = np.array([dist, 0.16, 0.0])
        self.voo = (dist - self.sai[0]) / C["flight"]
        ate = min(x for x in (x_alvo and x_alvo - 0.7, parede and parede - 0.32, dist) if x)
        self.bate = (ate - self.sai[0]) / C["flight"]                   # ticks de voo até acertar
        self.t_bate = THROW + int(np.ceil(self.bate))
        self.parede = parede
        queda = 7 if parede else 4
        self.t_chao = self.t_bate + queda if ate < dist else self.t_bate
        self.fim_x = ate - 0.25 if parede else min(dist, ate + 0.4)
        self.alvo = x_alvo
        self.levanta = self.t_chao + (C["wall_stun"] - queda if parede else C["down"])
        m = Mob(0, pos=lambda t: self.pe(t - LEAD), giro=lambda t: self.giro(t - LEAD), leva=(LEAD + self.t_bate,))
        c.mobs.append(m)
        self.mob = m
        if x_alvo:
            c.mobs.append(Mob(x_alvo, 0.12, pos=lambda t: self.outro(t - LEAD)[0], giro=lambda t: self.outro(t - LEAD)[1],
                              leva=(LEAD + self.t_bate,)))

    # ---------------------------------------------------------------- o corpo preso
    def onde(self, k):
        """Onde ele encosta no braço: a palma ao agarrar e ao soltar; no alto, o `PEGA` do jeito."""
        return _i(k, (GRAB, 0.68), (UP, self.desce), (THROW - 1, self.desce), (THROW, 0.64))

    def giro(self, k):
        """(guinada, arfagem, rolagem). Arfagem −90: de bruços sobre a mão, a cabeça para trás do Guerreiro."""
        d = self.deitado
        g = 180 + self.gira(k + LEAD) + 14 * _i(k, (GRAB, 0), (UP, 1), (THROW - 1, 1), (THROW, 0.3))
        if k <= THROW:
            p = _i(k, (GRAB, 0), (GRAB + 1.2, -16), (UP, d), (UP + 1.6, d - 6), (THROW - 1.1, d - 12), (THROW, d + 10))
            pula = 5 * np.sin(k * 2.3) * _i(k, (UP, 0), (UP + 1, 1), (THROW - 1, 1), (THROW, 0))        # ele esperneia
            return g, p, pula
        u = min(1.0, (k - THROW) / self.voo)
        p0, p1 = d + 10, 90.0
        no_ar = p0 + (p1 - p0) * u
        if k > self.t_bate:
            v = min(1.0, (k - self.t_bate) / max(1, self.t_chao - self.t_bate))
            b = p0 + (p1 - p0) * min(1.0, self.bate / self.voo)
            fim = 90.0
            if self.parede:                             # de costas na parede: escorrega sentado e tomba de lado
                b, fim = 40.0, 78.0
                v = v ** 2
            no_ar = b + (fim - b) * v
        if k > self.levanta:
            no_ar *= 1 - min(1.0, (k - self.levanta) / 5)
        return 180.0, no_ar, 24 * u * (1 - min(1, max(0, k - self.levanta) / 5))

    def preso(self, k):
        """O pé do mob com o peito (ou a barriga) encostado no ponto do braço (`onde`)."""
        h = _i(k, (GRAB, self.h0), (UP, 1.0))
        p = np.array(self.c.mao(k + LEAD, "e", self.onde(k))) - Mob(0, giro=lambda t: self.giro(k)).matriz(0) @ np.array([0, h, -FRENTE])
        p[1] = max(p[1], 0.0)
        return p

    def centro_na_mao(self, k):
        return self.preso(k) + Mob(0, giro=lambda t: self.giro(k)).matriz(0) @ np.array([0, CENTRO, 0])

    def no_ar(self, k):
        u = min(1.0, (k - THROW) / self.voo)
        c = self.sai + (self.cai - self.sai) * u
        c[1] += 4 * C["arc"] * u * (1 - u)
        return c

    def pe(self, k):
        if k < GRAB:
            return self.espera
        if k <= THROW:
            return self.preso(k)
        M = Mob(0, giro=lambda t: self.giro(k)).matriz(0)
        if k <= THROW + self.bate:
            meio = self.no_ar(k)
        else:
            de = self.no_ar(THROW + self.bate)
            v = min(1.0, (k - THROW - self.bate) / max(0.5, self.t_chao - THROW - self.bate))
            meio = de + (np.array([self.fim_x, 0.17, 0]) - de) * np.array([v ** 0.6, v ** 2, v])
        p = meio - M @ np.array([0, CENTRO, 0])
        p[1] = max(p[1], 0.0) if k > self.levanta else p[1]
        return p

    def outro(self, k):
        v = min(1.0, max(0.0, (k - self.t_bate) / 5))
        volta = min(1.0, max(0.0, (k - self.t_bate - 5 - C["down"]) / 5))
        b = 90 * v ** 1.5 * (1 - volta)
        return (self.alvo + 0.75 * v ** 0.6, 0.14 * np.sin(np.radians(b)) + 0.18 * np.sin(np.pi * v), 0.12), (180, b, 0)

    # ---------------------------------------------------------------- os efeitos
    def efeitos(self):
        fx = {f.ident.removeprefix("hurl_"): f for f in K.fx()}
        c, L = self.c, LEAD
        c.efeito(fx["grab"], L + GRAB, c.anda(L + GRAB))
        def queda(t):
            a = np.radians(self.gira(t))
            d = self.parede - 0.9 if self.parede else self.dist
            return (d * np.cos(a), 0.0, d * np.sin(a))
        fx["aim"].hold = 0
        c.efeito(fx["aim"], L + GRAB + 1, segue=queda, vira=self.gira)
        c.efeito(fx["throw"], L + THROW, (0.2, 0, 0))
        fx["flight"].hold = max(0, self.t_bate - THROW - 3)
        u = self.bate / self.voo
        c.efeito(fx["flight"], L + THROW, motion={"start": tuple(self.sai), "to": tuple(self.no_ar(THROW + self.bate)),
                                                  "arc": C["arc"] * u * u, "ticks": self.t_bate - THROW})
        onde = self.no_ar(THROW + self.bate)
        if self.parede:
            c.efeito(fx["wall"], L + self.t_bate, (self.parede - 0.05, onde[1], 0), vira=lambda t: 180.0)
        elif self.alvo:
            c.efeito(fx["hit"], L + self.t_bate, (self.alvo - 0.25, 1.15, 0.05))
            c.efeito(fx["land"], L + self.t_bate + 5, (self.alvo + 1.5, 0, 0.12))
        c.efeito(fx["land"], L + self.t_chao, (self.fim_x, 0, 0))
        return self


def cena(forma):
    return Lance(forma, C["distance"][0], x_alvo=5.2).efeitos().c


def cena_parede():
    l = Lance("espada", C["distance"][2], parede=5.0, extra="parede", total=56)
    l.c.paredes = [(5, 0, -3, 6, 3, 3)]
    l.c.vista = (-24, 20)
    l.c.picks = [LEAD + q for q in (3, 9, 12, l.t_bate - 1, l.t_bate, l.t_bate + 3, l.t_chao, l.t_chao + 8)]
    l.c.lento = (LEAD, LEAD + 36)
    return l.efeitos().c


def cena_ombrada():
    b = C["shoulder"]
    anda = lambda t: (0.85 * min(1.0, max(0.0, (t - LEAD) / b)) ** 2, 0.0, 0.0)     # noqa: E731
    g = {g.nome: g for g in H.golpes()}["hurl_shoulder"]
    vai = lambda t: 1 - np.exp(-max(0.0, t - LEAD - b) / 2.2)       # noqa: E731
    mob = Mob(2.2, pos=lambda t: (2.2 + C["shoulder_push"] * vai(t), 0, 0), escala=1.6, leva=(LEAD + b,),
              giro=lambda t: (180, 13 * np.sin(np.pi * min(1.0, max(0.0, (t - LEAD - b) / 9))), 0))
    c = Cena("hurl", "espada", total=LEAD + 34, golpes=[(LEAD, g)], anda=anda, mobs=[mob], centro=(1.5, 0.8, 0), vista=(-24, 18), ppb=100,
             fases=[(LEAD, "fecha o braço"), (LEAD + b, "OMBRADA"), (LEAD + b + 3, "recuperação"), (LEAD + 16, "livre")],
             picks=[LEAD + q for q in (1, 2, 3, 4, 5, 7, 10, 14)], lento=(LEAD, LEAD + 22))
    c.forma, c.nome = "ombrada", "Ombrada (mob grande)"
    c.efeito({f.ident: f for f in K.fx()}["hurl_shoulder"], LEAD + b, (1.65, 0, 0))
    return c


EXTRA = {"parede": cena_parede, "ombrada": cena_ombrada}


def fazer(forma):
    render(EXTRA[forma]() if forma in EXTRA else cena(forma), K)


def pega():
    """A posição do meio do corpo em relação ao pé do Guerreiro, no rumo dele: frente, altura, direita; e o corpo."""
    for jeito in H.JEITO:
        forma = next(f for f, j in H.FORMA.items() if j == jeito)
        l = Lance(forma, 6)
        print(f"\n{jeito}\ntick  frente  altura  direita  arfagem")
        for k in range(GRAB, THROW + 1):
            a = np.radians(l.gira(k + LEAD))
            d = l.centro_na_mao(k) - np.array(l.c.anda(k + LEAD))
            print(f"{k:4d}  {d[0] * np.cos(a) + d[2] * np.sin(a):6.2f}  {d[1]:6.2f}  {d[2] * np.cos(a) - d[0] * np.sin(a):7.2f}  "
                  f"{l.giro(k)[1]:7.0f}")


def main(argv):
    if argv == ["pega"]:
        return pega()
    if argv != ["pagina"]:
        todas(fazer, argv or (*NOVE, *EXTRA))
    if not argv or argv == ["pagina"]:
        notas = {f: next(g.nota for g in H.golpes() if g.nome == f"hurl_{H.FORMA[f]}") for f in NOVE}
        pagina("hurl", "Arremesso: rank 1, 6 blocos", "Agarra no tick 3, segura no alto e gira 40° para a mira, joga no 12. O arco claro no "
               "chão só aparece para quem usa. Primeira pessoa, tremor e luz do mundo só no jogo.", NOVE, K, notas,
               [("Rank 3: contra a parede", "parede.mp4", "atordoa 20 ticks"), ("Rank 3, 4× mais lento", "parede_lento.gif", ""),
                ("Mob grande ou chefe: ombrada", "ombrada.mp4", "bate no tick 4 e empurra 1 bloco"),
                ("Ombrada, 4× mais lento", "ombrada_lento.gif", "")])


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
