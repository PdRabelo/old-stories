"""Prévia do Redemoinho: `python -m forge.melee.skills.whirlwind [uso|fogo|fogo5|rank5|primeira|noite|ar|pagina ...]` (rode antes
`python -m forge.fx.v2 build whirlwind`). Sem nome: tudo e a página. `ar`: o estado No ar sozinho e dentro da Bolha d'Água."""
from __future__ import annotations

import sys

import numpy as np

from .. import cena as C
from .. import mago
from ...fx.skills import fireball, tornado
from ...fx.skills import water_bubble as W
from ...fx.skills import whirlwind as K
from ...fx.skills import wildfire as fire
from ...fx.skills import wind, wind_blade

ID, L, T = "whirlwind", C.LEAD, K.CONST
TEX = (tornado, wind, wind_blade, fire, fireball, W)
FX = lambda m=K: {f.ident: f for f in m.fx()}           # noqa: E731
CAST = T["cast"]
NO_AR = 40                                              # quem entra fica ~2 s no ar e depois só é puxado


def _lerp(t, *p):
    return float(np.interp(t, [a for a, _ in p], [b for _, b in p]))


def preso(x, z, nasce, fim, meio, raio=2.5, no_ar=NO_AR, entra=0, leva=()):
    """O mob: puxado em espiral, erguido ~1 bloco e girando devagar; depois do No ar, no chão, arrastado para o meio. `meio(t)` = o eixo."""
    t1 = nasce + entra

    def pos(t):
        if t < t1:
            return np.array([x, 0.0, z])
        m1 = np.asarray(meio(t1), float)
        r0, a0 = np.hypot(x - m1[0], z - m1[2]), np.arctan2(z - m1[2], x - m1[0])
        k = min(t, fim) - t1
        r = 0.62 * raio * 0.42 + (r0 - 0.62 * raio * 0.42) * np.exp(-k / 9)
        a = a0 + 0.085 * min(k, no_ar) + 0.02 * max(0, k - no_ar)
        m = np.asarray(meio(min(t, fim)), float)
        y = _lerp(k, (0, 0), (3, 0.15), (11, 1.15), (no_ar - 4, 1.05), (no_ar + 4, 0)) + (0.09 * np.sin(k * 0.35) if 8 < k < no_ar - 2 else 0)
        if t > fim:
            y = max(0.0, y - 0.03 * (t - fim) ** 2)
        return np.array([m[0] + r * np.cos(a), max(0.0, y), m[2] + r * np.sin(a)])

    def giro(t):
        k = max(0.0, min(t, fim) - t1)
        u = _lerp(k, (0, 0), (8, 1), (no_ar - 2, 1), (no_ar + 5, 0)) * (1 - min(1.0, max(0.0, t - fim) / 6))
        return 180 + 6.5 * min(k, no_ar), 20 * u * np.sin(k * 0.17), 22 * u * np.sin(k * 0.13 + 1)
    return C.Mob(x, z, pos, giro, leva)


def _golpes(nasce, fim, entra=0):
    return tuple(range(nasce + max(T["every"], entra), fim + 1, T["every"]))


def _zona(c, fx, ident, t0, dura, meio, fixo):
    f = fx[ident]
    f.hold = max(0, dura - f.sustain[1])
    if dura < f.sustain[1]:                             # solto antes do fim do laço (a troca para fogo): pula para a saída, como o Java
        b, resto = f.sustain[1], f.clock() - f.sustain[1]
        f.playtime = lambda: dura + resto
        f.effective = lambda k, release=None: (k, 0) if k < dura else (b + k - dura, 0)
    c.efeito(f, t0, fixo) if fixo is not None else c.efeito(f, t0, segue=meio)


def _conjura(c, fx, x, raio):
    fx["whirlwind_cast"].hold = 2
    c.efeito(fx["whirlwind_cast"], L)
    c.efeito(K.mark(raio), L, (x, 0, 0))                # o decalque da cena não escala com radius=


def _no_ar(c, mobs, nasce, no_ar=NO_AR):
    for m, entra in mobs:
        f = FX()["airborne_body"]
        f.hold = no_ar - f.sustain[1]
        c.efeito(f, nasce + entra + 3, segue=m.onde)


def uso(nome="uso", noite=None):
    x, nasce = 5.0, L + CAST
    fim = nasce + T["active"][0]
    meio = lambda t: (x, 0, 0)                          # noqa: E731
    g = _golpes(nasce, fim)
    a, b = preso(x - 1.5, 1.3, nasce, fim, meio, leva=g), preso(x + 1.9, -0.9, nasce, fim, meio, leva=g)
    c = mago.cena(ID, total=fim + 30, forma=nome, nome="Redemoinho, rank 1" + (" (noite)" if noite else ""), mobs=[a, b, C.Mob(x + 1.6, 2.9, fora=True)],
                  area=C.circulo(T["radius"], x), centro=(3.4, 0.6, 0.0), vista=(16, 17), ppb=88, noite=noite,
                  fases=[(L, "conjura"), (nasce, "nasce: puxa e ergue"), (nasce + NO_AR, "só puxa"), (fim, "se desfaz")],
                  picks=[L + 7, nasce + 2, nasce + 6, nasce + 14, nasce + 26, nasce + 60, fim + 3, fim + 9], lento=(L, nasce + 44))
    fx = FX()
    _conjura(c, fx, x, T["radius"])
    _zona(c, fx, "whirlwind_zone", nasce, fim - nasce, meio, (x, 0, 0))
    _no_ar(c, [(a, 0), (b, 0)], nasce)
    return c


def fogo(nome="fogo", noite=None, rank=1):
    """Um mob Queimando é puxado: no tick em que o vento o acerta (10), o ciclone vira fogo e dá o Incêndio."""
    x, nasce = 5.0, L + CAST
    fim, vira = nasce + T["active"][rank - 1], nasce + 10
    R = T["radius_wide"] if rank == 5 else T["radius"]
    larga = "_wide" if rank == 5 else ""
    meio = (lambda t: (x + T["move_speed"] * max(0, min(t, vira + 20) - nasce), 0, 0)) if rank == 5 else (lambda t: (x, 0, 0))
    g = _golpes(nasce, fim)
    a, b = preso(x - 1.5, 1.2, nasce, fim, meio, R, leva=g), preso(x + 1.9, -0.9, nasce, fim, meio, R, leva=(*g, vira))
    c = mago.cena(ID, total=fim + 32, forma=nome, nome="Redemoinho de fogo" + (", rank 5" if rank == 5 else "") + (" (noite)" if noite else ""), mobs=[a, b], area=C.circulo(R, x),
                  centro=(3.4, 0.6, 0.0), vista=(16, 17), ppb=66 if rank == 5 else 88, noite=noite,
                  fases=[(L, "conjura; um mob está Queimando"), (nasce, "nasce"), (vira, "PEGA FOGO: dano do Incêndio na zona inteira"), (vira + 12, "fogo até o fim"), (fim, "se desfaz")],
                  picks=[nasce + 8, vira + 1, vira + 3, vira + 5, vira + 8, vira + 16, vira + 40, fim + 5], lento=(nasce, vira + 34))
    fx, ff = FX(), FX(fire)
    queima = ff["burning_body"]
    queima.hold = vira - queima.sustain[1] + 1
    c.efeito(queima, 0, segue=a.onde)
    fixo = None if rank == 5 else (x, 0, 0)
    _conjura(c, fx, x, R)
    _zona(c, fx, "whirlwind_zone" + larga, nasce, vira - nasce, meio, fixo)
    c.efeito(fx["whirlwind_ignite"], vira, meio(vira), radius=R)
    _zona(c, fx, "whirlwind_fire_zone" + larga, vira, fim - vira, meio, fixo)
    for m in (a, b):
        q = FX(fire)["burning_body"]
        q.layers = [l for l in q.layers if l["type"] != "sound"]
        q.hold = fim - vira
        c.efeito(q, vira + 4, segue=m.onde)
    _no_ar(c, [(a, 0), (b, 0)], nasce)
    return c


def rank5():
    x, nasce = 4.6, L + CAST
    fim, R = nasce + T["active"][4], T["radius_wide"]
    alvo = 8.6
    meio = lambda t: (min(alvo, x + T["move_speed"] * max(0, min(t, fim) - nasce)), 0.0, 0.0)            # noqa: E731
    chega = 30                                          # o mob de longe entra na borda
    a = preso(x + 1.2, 1.7, nasce, fim, meio, R, leva=_golpes(nasce, fim))
    b = preso(alvo + 0.9, -0.6, nasce, fim, meio, R, entra=chega, leva=_golpes(nasce, fim, chega + 5))
    c = mago.cena(ID, total=fim + 30, forma="rank5", nome="Redemoinho, rank 5: raio 3,5 e anda até o alvo", mobs=[a, b], area=C.circulo(R, x),
                  centro=(5.0, 0.6, 0.0), vista=(14, 19), ppb=66,
                  fases=[(L, "conjura"), (nasce, "nasce e anda até o inimigo mais perto"), (nasce + chega, "alcança o segundo"), (fim, "se desfaz")],
                  picks=[L + 7, nasce + 4, nasce + 14, nasce + 32, nasce + 46, nasce + 80, nasce + 110, fim + 6], lento=(L, nasce + 60))
    fx = FX()
    _conjura(c, fx, x, R)
    _zona(c, fx, "whirlwind_zone_wide", nasce, fim - nasce, meio, None)
    _no_ar(c, [(a, 0), (b, chega)], nasce)
    return c


def ar():
    """No ar em três corpos: solto, dentro da Bolha e um pequeno."""
    def boia(x, z, s=1.0):
        return C.Mob(x, z, lambda t: (x, 0.9 + 0.07 * np.sin(t * 0.3 + x), z), lambda t: (180 + 2 * t, 8 * np.sin(t * 0.15 + x), 9 * np.sin(t * 0.19)), escala=s)
    mobs = [boia(1.8, 0), boia(4.4, 0), boia(6.6, 0, 0.6)]
    c = mago.cena(ID, total=90, forma="ar", nome="Estado No ar", mobs=mobs, centro=(3.5, 0.5, 0), vista=(10, 10), ppb=110, fases=[(0, "No ar: solto, na Bolha, corpo pequeno")],
                  picks=[14, 22, 30, 38, 46, 54, 62, 70], lento=(10, 50))
    for m in mobs:
        f = FX()["airborne_body"]
        f.hold = 70
        c.efeito(f, 0, segue=m.onde, radius=m.escala)
    h = FX(W)["water_bubble_hold"]
    h.hold = 70
    c.efeito(h, 0, segue=mobs[1].onde)
    return c


def primeira():
    from ._mago_olho import primeira as olho
    c = fogo("primeira")
    c.picks = [L + 6, L + CAST + 4, L + CAST + 9, L + CAST + 12, L + CAST + 16, L + CAST + 26, L + CAST + 50, L + CAST + 86]
    olho(c, K, texturas_de=TEX, arfagem=-8)


def noite():
    """A cena escurece todo decalque; no jogo o que soma tem brilho cheio (`FxDecalLayer`). Aqui o chão aceso volta à cor dele."""
    antes = C._na_noite

    def certo(f, k):
        g = antes(f, k)
        for l, o in zip(g.layers, f.layers):
            if l["type"] == "decal":
                l["passes"] = [q if q.get("blend") == "additive" else p for p, q in zip(l["passes"], o["passes"])]
        return g
    C._na_noite = certo
    try:
        C.render(fogo("noite", (0.32, 0.36, 0.5)), K, TEX)
    finally:
        C._na_noite = antes


FAZ = {"uso": lambda: C.render(uso(), K, TEX), "fogo": lambda: C.render(fogo(), K, TEX), "rank5": lambda: C.render(rank5(), K, TEX), "primeira": primeira,
       "noite": noite, "fogo5": lambda: C.render(fogo("fogo5", rank=5), K, TEX), "ar": lambda: C.render(ar(), K, TEX)}


def fazer(nome):
    FAZ[nome]()


def pag():
    C.pagina(ID, "Redemoinho", "Rank 1 no uso: conjura 0,5 s, dura 4 s, raio 2,5, 3 blocos de altura. Quem está dentro sobe e fica uns 2 s sem agir; depois "
             "só é puxado. O mob azulado está fora do raio.", (), K,
             extras=[("Uso, rank 1", "uso.mp4", "com som"), ("Uso, 4× mais lento", "uso_lento.gif", "em vermelho, o raio de 2,5"),
                     ("Redemoinho de fogo", "fogo.mp4", "um dos mobs está Queimando: o ciclone engole o fogo e fere todos dentro dele com o dano do Incêndio"),
                     ("Redemoinho de fogo, 4× mais lento", "fogo_lento.gif", ""),
                     ("Redemoinho de fogo, rank 5", "fogo5.mp4", "raio 3,5"),
                     ("Rank 5", "rank5.mp4", "raio 3,5, 6 s, anda até o inimigo mais perto (o círculo vermelho da câmera lenta é onde ele nasce)"),
                     ("Rank 5, 4× mais lento", "rank5_lento.gif", ""), ("Primeira pessoa", "primeira.mp4", "de ar a fogo, como o Mago vê"),
                     ("Noite", "noite.mp4", "o ar escurece com o lugar; o fogo não"),
                     ("Estado No ar", "ar.mp4", "solto, dentro da Bolha d'Água e num corpo pequeno")])


def main(argv):
    nomes = [a for a in argv if a != "pagina"] or ([] if argv else list(FAZ))
    C.todas(fazer, nomes, 2) if len(nomes) > 1 else [fazer(n) for n in nomes]
    if not argv or "pagina" in argv:
        pag()


if __name__ == "__main__":
    main(sys.argv[1:])
