"""Drusa de Corisco (docs/REFINO.md 2; ficha art/forge/fichas/item_corisco_druse.md): onde o raio caiu. Pedras escuras e lisas em forma de gota,
as mesmas do item, brotando do chão queimado; a maior rachou ao meio e o claro do raio ficou preso na rachadura. Investimento: simples.
Ponto focal: a rachadura acesa. Na chuva ela estala (`rain`): é a dica de onde procurar. Nada do verde-água do Véu nem ponta de cristal."""
import numpy as np

from forge.block.druse import stone
from forge.color import shade, srgb_to_oklab
from forge.elements import _h, surface

META = dict(name="Drusa de Corisco", name_en="Thunderstone Druse", kind="node", sound="stone", light=3, stages=1, arrangements=3,
            weights=[2, 1, 1], collision=True, sparkle="minecraft:electric_spark", texture=64, rain="oldstories:corisco_awake",
            harvest=dict(tool="#oldstories:harvest_tools/pickaxe", tier=1, channel_ticks=50, xp=2, profession="oldstories:mining", profession_xp=12,
                         gathering=dict(min_level=1, yield_=True), fx="oldstories:corisco_harvest",
                         sky=dict(chance=0.6, strike=0.7, spacing=56, radius=12, drop=4),
                         respawn=dict(radius=9, delay=(9000, 14000), faces=["floor"],
                                      hosts=["#minecraft:base_stone_overworld", "#minecraft:dirt", "oldstories:stained_rock", "minecraft:gravel",
                                             "minecraft:cobblestone", "minecraft:mossy_cobblestone"])),
            loot=[dict(item="oldstories:corisco", count=(1, 2))],
            desc="Pedra escura que nasce onde o raio caiu. Coleta com picareta.")

STONE = [(20, 20, 28), (36, 36, 46), (56, 57, 68), (84, 86, 97), (126, 128, 137), (178, 180, 183)]
BURNT = [(18, 16, 18), (32, 28, 28), (50, 44, 42), (72, 64, 58), (98, 88, 78)]
STREAK, EDGE, HEART = (246, 226, 156), (164, 130, 78), (255, 250, 226)
CORE = [(150, 108, 56), (206, 164, 92), (244, 222, 150), (255, 246, 208), (255, 252, 238)]


def _lab(rgb):
    return srgb_to_oklab(np.array(rgb, float))


def _bolt(seed, amount=1.0):
    """O caminho do raio pintado na pedra: um risco quebrado que sobe a face e se abre numa forquilha. Contínuo de uma caixa para a outra."""
    def post(c, f, lab):
        out = lab.copy()
        h, w = f.shape
        Y, X = np.mgrid[0:h, 0:w]
        out[(Y == 0)] = shade(out[Y == 0], 0.09)                  # a quina gasta
        out[(X == 0)] = shade(out[X == 0], 0.04)
        out[(X == w - 1)] = shade(out[X == w - 1], -0.05)
        if not amount or float(np.mean(f.I)) > 0.95:
            return out
        y = np.asarray(c["wy"], float)
        s = (X - (w - 1) / 2.0) / 2.0                             # px do bloco, a partir do eixo da pedra
        side = int(np.mean(np.abs(c["wx"])) * 7 + np.mean(np.abs(c["wz"])) * 13) % 3
        if side == 2:
            return out                                            # nem toda face tem o risco
        k = np.floor(y / 1.8).astype(int)
        t = y / 1.8 - k
        knee = np.vectorize(lambda i: (_h(int(i), side, seed=seed) - 0.5) * 2.6)
        way = knee(k) * (1 - t) + knee(k + 1) * t
        line = np.abs(s - way) < 0.30
        near = (s - way > 0) & (s - way < 0.80)                   # a sombra do risco, de um lado só
        fork = (np.abs(s - way - (y - 3.0) * 0.75) < 0.35) & (y > 3.0) & (y < 5.2)
        out[near & ~line] = _lab(EDGE)
        out[fork] = _lab(EDGE)
        out[line] = _lab(STREAK)
        out[line & (np.mod(k, 2) == 0) & (t < 0.4)] = _lab(HEART)
        return out
    return post


def drop(m, name, x, z, w, h, tilt=None, seed=1, bolt=1.0):
    """Uma gota: base larga, ombro e topo rombudo, cada andar um pouco menor e torto para um lado."""
    skin = surface("stone", STONE, clusters=0.12, post=_bolt(seed, bolt))
    rot, piv = (0, 0, 0), None
    if tilt:
        rot, piv = {"x": (tilt[1], 0, 0), "z": (0, 0, tilt[1])}[tilt[0]], (x, 0.0, z)
    y = 0.0
    lean = (_h(1, seed=seed) - 0.5) * 0.8
    for i, (part, k) in enumerate(((0.46, 1.0), (0.32, 0.78), (0.22, 0.48))):
        ww, dd, hh = max(1.0, round(w * k * 2) / 2), max(1.0, round(w * k * 0.9 * 2) / 2), max(1.0, round(h * part * 2) / 2)
        cx = x + lean * i
        m.box("root", f"{name}{i}", (cx - ww / 2, y, z - dd / 2), (cx + ww / 2, y + hh, z + dd / 2), skin, pivot=piv, rot=rot)
        y += hh


def _inside(c, f, lab):
    """O miolo da rachadura, como o de um geodo: casca escura, beira de âmbar torta e o claro do raio no meio, com um veio que sobe."""
    out = lab.copy()
    h, w = f.shape
    Y, X = np.mgrid[0:h, 0:w]
    deep = np.minimum(np.minimum(X, w - 1 - X), np.minimum(Y, h - 1 - Y) * 0.8 + 0.6) + (f.hash(5) - 0.5) * 1.5
    knee = np.array([(_h(int(k), 2, seed=w) - 0.5) * w * 0.34 for k in range(h // 3 + 3)])
    k, t = Y // 3, (Y % 3) / 3.0
    vein = np.abs(X - (w - 1) / 2.0 - (knee[k] * (1 - t) + knee[k + 1] * t)) < 0.8
    out[:] = _lab(CORE[1])
    out[deep > 2.6] = _lab(CORE[2])
    out[deep < 1.7] = _lab(CORE[0])
    out[deep < 0.9] = _lab(STONE[1])
    out[vein & (deep > 0.9)] = _lab(HEART)
    return out


def half(m, name, side, x, z, w, d, h, seed, ang=22.5):
    """Metade da pedra rachada: dois andares, e o miolo aceso no lado de dentro."""
    skin = surface("stone", STONE, clusters=0.12, post=_bolt(seed, 1.0))
    plain = surface("stone", STONE, clusters=0.12, post=_bolt(seed, 0.0))
    r2 = lambda v: round(v * 2) / 2                                          # noqa: E731
    rot, piv, mid = (0, 0, -ang * side), (x, 0.0, z), r2(h * 0.55)

    def slab(tag, a, b, y0, y1, dz0, dz1, paint):
        lo, hi = sorted((x + a * side, x + b * side))
        return m.box("root", name + tag, (lo, y0, z + dz0), (hi, y1, z + dz1), paint, pivot=piv, rot=rot)

    slab("a", 0.5, 0.5 + w, 0.0, mid, -r2(d / 2), r2(d / 2), skin)
    slab("b", 0.5, 0.5 + r2(w * 0.7), mid, r2(h * 0.86), -r2(d * 0.4), r2(d * 0.34), skin)
    slab("t", 0.0, 0.5 + r2(w * 0.35), r2(h * 0.86), h, -r2(d * 0.1), r2(d * 0.3), plain)
    slab("o", 1.0, 1.0 + r2(w * 0.8), 0.0, r2(h * 0.3), r2(d / 2), r2(d / 2) + 1.0, plain)          # o ombro que quebra a caixa
    slab("e", 0.5 + w, 1.5 + w, 0.0, r2(h * 0.36), -r2(d * 0.3), r2(d * 0.2), plain)
    amber = surface("crystal", CORE, span=(0, h), core=0.3, edges=False, post=_inside)
    for tag, y0, y1, a, b in (("ca", 0.0, mid, -r2(d / 2) + 0.5, r2(d / 2) - 0.5), ("cb", mid, r2(h * 0.86), -r2(d * 0.4) + 0.5, r2(d * 0.34) - 0.5)):
        slab(tag, 0.0, 0.5, y0, y1, a, b, amber).tags.add("glow")


def scorch(m, seed, n=5, radius=5.2):
    """Cascalho queimado em volta, mais aberto na frente."""
    for i in range(n):
        a = 2 * np.pi * (i + 0.6 * _h(i, 3, seed=seed)) / n
        w = 1.5 + round(_h(i, 4, seed=seed) * 3) / 2
        stone(m, f"q{i}", round(radius * np.cos(a) * 2) / 2, round(radius * 0.85 * np.sin(a) * 2) / 2, w, max(1.0, w - 0.5),
              0.5 + round(_h(i, 5, seed=seed) * 2) / 2, y=0.011 * i, tilt=("y", (-22.5, 22.5, -45.0)[i % 3]), ramp=BURNT)


def arrangements(m, stage, index):
    if index == 0:                                               # a rachada ao meio: uma metade em pé, a outra tombou
        half(m, "l", -1, -0.4, 0.4, 3.5, 6.0, 10.0, 3, 0.0)
        half(m, "r", 1, 0.8, -0.2, 3.5, 5.5, 8.0, 8, 45.0)
        drop(m, "p", -2.6, -4.2, 3.0, 3.5, ("x", -22.5), 21, 0.0)
        scorch(m, 5)
    elif index == 1:                                             # a gota inteira, com a filha partida no pé
        drop(m, "g", -1.4, 1.2, 6.0, 11.0, ("z", 22.5), 12)
        half(m, "l", -1, 2.6, -2.6, 2.0, 3.5, 5.0, 14, 0.0)
        half(m, "r", 1, 3.2, -2.8, 1.5, 3.0, 4.0, 15, 45.0)
        scorch(m, 17, 4)
    else:                                                        # baixa e aberta, com uma gota tombada
        half(m, "l", -1, -2.0, -0.8, 3.0, 5.0, 6.5, 31, 22.5)
        half(m, "r", 1, -1.2, -0.6, 2.5, 4.5, 5.5, 32, 22.5)
        drop(m, "g", 3.6, 2.4, 4.0, 7.0, ("z", -22.5), 33)
        scorch(m, 29, 5, 5.6)
