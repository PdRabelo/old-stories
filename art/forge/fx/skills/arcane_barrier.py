"""Barreira Arcana (`arcane_barrier`): o Mago fecha em volta de si uma casca de vidro rúnico que absorve dano; quanto menos
escudo, mais rachada; quando o dano a quebra, os cacos voam até o raio do empurrão e afastam quem está colado.
Repintura da C5 do Mago (`art/forge/fichas/mago_lote.md`): branco e violeta pálido da família do Projétil Arcano.

Visual (`fx()`): cascas e anel são luz somada; os cacos, translúcidos que brilham (a cor não muda com o chão):
- `arcane_barrier_shell`, `_shell_cracked`, `_shell_failing` (laço, presas ao conjurador): cheia, abaixo de 2/3, abaixo de
  1/3. Só a primeira fecha. O desenho base é o mesmo e tudo que gira anda pelo relógio do efeito: tocada com a idade da
  primeira (`ageTicks`) e a mesma frente, a troca não tem emenda.
- `arcane_barrier_hit` (pontual, preso ao conjurador): só as facetas do lado +X acendem (o Java vira para o atacante).
- `arcane_barrier_break` (raio 3) e `_break_wide` (raio 4, do rank 3 em diante): placas, cacos rúnicos e o anel.
"""
from __future__ import annotations

import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from forge.fx.skills import arcane_bolt as bolt
from forge.fx.v2 import Fx, cone, point, ring, smooth, sphere
from forge.sound import Sound

CONST = {
    "radius": 0.6,          # raio da casca em volta do corpo (um mob de corpo a corpo não entra nela)
    "height": 2.0,          # altura da casca: o corpo (1,8) com folga
    "close": 6,             # ticks que a casca leva para fechar
    "loop": 40,             # laço da casca fechada (respira uma vez)
    "exit": 10,             # ticks da saída quando expira sem quebrar
    "belt_spin": 0.045,     # radianos por tick da faixa de runas
    "cracked_at": 2 / 3,    # abaixo desta fração do escudo: `_shell_cracked`
    "failing_at": 1 / 3,    # abaixo desta: `_shell_failing`
    "push_ticks": 5,        # o anel chega à borda em tantos ticks (o empurrão é no tick 0)
    "break_length": 22,
    #  por rank
    "shield_power": [130, 145, 160, 170, 180],      # % do Poder Mágico
    "duration": [120, 130, 140, 150, 160],
    "mana": [25, 25, 24, 23, 22],
    "cooldown": [300, 280, 260, 240, 240],
    "push_radius": [3.0, 3.0, 4.0, 4.0, 4.0],
    "break_fx": ["arcane_barrier_break"] * 2 + ["arcane_barrier_break_wide"] * 3,
    "refund_rank": 5,       # quebrar devolve mana
    "refund": 12,
}

GLOW = "oldstories:fx_glow"
SHARD, MOTE = bolt.SHARD, bolt.MOTE
PLATE = "oldstories:arcane_shard"           # placas de vidro com beira clara
SHELLS = {"": "oldstories:arcane_shell", "_cracked": "oldstories:arcane_shell_cracked",
          "_failing": "oldstories:arcane_shell_failing"}
LIT = "oldstories:arcane_shell_hit"
BELT = "oldstories:arcane_shell_belt"
WASH = "oldstories:arcane_shell_wash"       # branco liso: o decalque do anel só revela o disco e acende a borda
HOT, LILAC, VIOLET, DEEP = bolt.HOT, bolt.LILAC, bolt.VIOLET, bolt.DEEP
GLOW_RIM = "#8a42f2"         # a borda acesa do anel, somada: sobre a grama sai violeta claro
GLASS = (0.62, 0.27, 1.0)    # corpo e halo na textura somada: o lilás pálido somado ao verde sai branco-amarelado
#  as partículas são translúcidas que brilham (`bright`), não somadas: a cor é a mesma sobre qualquer chão. Branco só no 1º tick
PALE, SOFT = "#c4a0ff", "#a47cf0"
FLASH = [[0, HOT], [0.1, PALE], [1, SOFT]]


# ================================================================================================== efeitos


def fx():
    return [shell(), shell("_cracked"), shell("_failing"), hit(), shatter(), shatter("_wide", 4.0)]


def _skin(f, name, at, texture, radius=1.0, **kw):
    """A casca no contorno do corpo: esfera esticada. Topo bem macio: em primeira pessoa a câmera fica dentro, no alto."""
    c = CONST
    return f.mesh(name, at=at, essential=True, form="sphere", segments=24, rings=14, radius=radius,
                  height=c["height"] - 2 * c["radius"], offset=(0, -0.08, 0), texture=texture, repeat=(1, 1),
                  blend="additive", bright=True, **{"fade": (0.05, 0.6), **kw})


def shell(state="", window=None):
    """Uma das três cascas. `window` = (de, até): só para a prévia, sem laço, no relógio da primeira."""
    c = CONST
    g, b = c["close"], c["close"] + c["loop"]
    k = b + c["exit"]
    name = {"": "casca", "_cracked": "casca rachada", "_failing": "casca cedendo"}[state]
    low, high = {"": (0.55, 0.68), "_cracked": (0.55, 0.7), "_failing": (0.5, 0.78)}[state]
    f = Fx(f"arcane_barrier_shell{state}", name=f"Barreira Arcana: {name}", radius=c["radius"], length=k,
           sustain=(g, b), hold=c["duration"][0] - g)
    if window:
        f.sustain, f.length = None, None
        at, T = (window[0], window[1]), None
        closes = window[0] == 0
        T = lambda t: round(t / max(1, window[1]), 4)
        alpha = [[0, 0], [T(g), high], [T(g + 6), low], [1, low]] if closes else high
        grow = [[0, 0.35], [T(g), 1], [1, 1]] if closes else 1.0
        belt = [[0, 0], [T(g), 0.6], [1, 0.6]] if closes else 0.6
    else:
        at = (0, k - 1)
        T = lambda t: round(t / (k - 1), 4)
        closes = not state
        #  respira uma vez por laço e volta ao mesmo valor
        body = [[T(g), low], [T(g + c["loop"] / 2), high], [T(b), low], [1, 0]]
        alpha = smooth([[0, 0]] + body if closes else [[0, low]] + body)
        grow = smooth([[0, 0.35], [T(g), 1.0], [1, 1.0]]) if closes else 1.0
        belt = smooth([[0, 0], [T(g), 0.6], [T(b), 0.6], [1, 0]] if closes else [[0, 0.6], [T(b), 0.6], [1, 0]])
    _skin(f, "casca", at, SHELLS[state], grow, color=HOT, alpha=alpha)
    #  a faixa de runas em volta da cintura: abaixo da vista em primeira pessoa
    f.mesh("faixa", at=at, essential=True, form="cylinder", segments=24, radius=1.14 if grow == 1.0 else
           (smooth([[0, 1.7], [T(g), 1.14], [1, 1.14]])), height=0.24, offset=(0, 0.72, 0), texture=BELT, repeat=(1, 1),
           spin=c["belt_spin"], blend="additive", bright=True, color=HOT, alpha=belt)
    if closes:
        f.particle("sobem", at=(0, g), rate=5, sprite=SHARD, frames="random", bright=True,
                   shape=ring(0.66), offset=(0, 0.05, 0), life=(6, 9), dir="up", speed=(0.16, 0.26), drag=0.94,
                   spin=(-0.3, 0.3), size=[[0, 0.07], [1, 0.03]], color=FLASH,
                   alpha=smooth([[0, 0], [0.2, 0.9], [1, 0]]))
        f.sound("som_fecha", at=0, sound="oldstories:fx.arcane_barrier_up", volume=0.5, pitch_var=0.04)
    if state == "_failing" and not window:          # lascas que já se soltam: poucas
        f.particle("soltam", at=(g, b - 1), rate=0.35, sprite=SHARD, frames="random", bright=True,
                   shape=sphere(0.6), offset=(0, 0.9, 0), life=(10, 14), dir="out", speed=(0.01, 0.03), gravity=0.012,
                   spin=(-0.3, 0.3), size=[[0, 0.06], [1, 0.03]], color=FLASH, own_view=False,
                   alpha=smooth([[0, 0], [0.2, 0.8], [1, 0]]))
    f.sound("som_laco", at=(window[0], window[1]) if window else (g if closes else 0, b), loop=True,
            sound="oldstories:fx.arcane_barrier_hum", volume=0.1)
    return f


def hit():
    """Um golpe absorvido: acendem só as facetas do lado +X, em cheio no primeiro tick, e caem lascas dali."""
    c = CONST
    f = Fx("arcane_barrier_hit", name="Barreira Arcana: golpe", radius=c["radius"], length=9)
    _skin(f, "facetas", (0, 7), LIT, smooth([[0, 1.1], [0.4, 1.03], [1, 1.03]]), color=[[0, HOT], [0.4, HOT], [1, VIOLET]],
          alpha=smooth([[0, 0.9], [0.25, 0.8], [1, 0]]), fade=(0.03, 0.55))
    f.particle("lascas", at=0, burst=9, sprite=SHARD, frames="random", bright=True,
               shape=cone(65, 0.15), offset=(0.62, 1.05, 0), life=(7, 11), dir="away", speed=(0.06, 0.17), drag=0.9,
               gravity=0.02, spin=(-0.5, 0.5), size=[[0, 0.08], [1, 0.035]], size_var=0.35,
               color=FLASH, alpha=[[0, 1], [0.6, 0.8], [1, 0]])
    f.particle("clarao", at=0, burst=1, sprite=GLOW, blend="additive", bright=True, shape=point(), offset=(0.6, 1.05, 0),
               life=(4, 4), size=[[0, 0.42], [1, 0.2]], color=[[0, LILAC], [1, VIOLET]], alpha=[[0, 0.6], [1, 0]],
               own_view=False)
    f.sound("som_golpe", at=0, sound="oldstories:fx.arcane_barrier_hit", volume=0.6, pitch_var=0.07)
    return f


def _reach(dist, drag):
    """Velocidade inicial para parar em `dist` (o arrasto vem antes do passo)."""
    return dist * (1 - drag) / drag


def shatter(size="", r=3.0):
    """A quebra: a casca estala para fora, as placas param no raio exato do empurrão, o anel chega junto."""
    c = CONST
    p, n = c["push_ticks"], c["break_length"]
    more = r / 3.0
    f = Fx(f"arcane_barrier_break{size}", name=f"Barreira Arcana: quebra{' larga' if size else ''}", radius=r, length=n)
    R = lambda v: round(v / r, 4)                           # raio de malha e decalque: fração do raio do efeito
    _skin(f, "estalo", (0, 3), SHELLS["_failing"], [[0, R(0.62)], [1, R(1.25)]], color=[[0, HOT], [0.3, PALE], [1, SOFT]],
          alpha=smooth([[0, 1], [1, 0]]), fade=(0.03, 0.6))
    f.decal("anel", at=(0, p + 5), essential=True,
            radius=smooth([[0, R(0.5)], [round(p / (p + 5), 4), 1.0], [1, 1.0]]),
            edge={"noise": 0.0, "soft": 0.06}, rim={"width": 0.4, "color": GLOW_RIM}, subdiv=4,
            passes=[{"texture": WASH, "map": "local", "tile": 1.0, "blend": "additive", "color": "#6a30d8",
                     "alpha": smooth([[0, 0.35], [0.5, 0.2], [1, 0]])},
                    {"texture": WASH, "map": "local", "tile": 1.0, "blend": "additive", "color": "#000000",
                     "rim": "tint", "alpha": smooth([[0, 1], [0.55, 1], [1, 0]])}])
    d = 0.7
    v = _reach(r - 0.6, d)
    f.particle("placas", at=0, burst=round(26 * more), essential=True, sprite=PLATE, frames="random", bright=True, shape=ring(0.6, height=1.7), offset=(0, 0.15, 0), life=(15, 20), dir="out",
               speed=(v * 0.9, v), drag=d, gravity=0.045, collide=True, spin=(-0.35, 0.35),
               size=[[0, 0.22], [0.5, 0.2], [1, 0.12]], size_var=0.35, own_scale=0.5, color=[[0, "#ffffff"], [1, "#e6d8ff"]],
               alpha=smooth([[0, 1], [0.6, 0.95], [1, 0]]))
    f.particle("cacos", at=0, burst=round(34 * more), sprite=SHARD, frames="random", bright=True,
               shape=sphere(0.7), offset=(0, 1.0, 0), life=(10, 17), dir="away", speed=(0.15, v * 0.75), drag=0.8,
               gravity=0.02, spin=(-0.6, 0.6), size=[[0, 0.1], [1, 0.04]], size_var=0.35, own_scale=0.5, color=FLASH,
               alpha=smooth([[0, 1], [0.6, 0.9], [1, 0]]))
    f.particle("runas", at=0, burst=round(14 * more), sprite=MOTE, frames="random", bright=True,
               shape=ring(0.6, height=1.4), offset=(0, 0.3, 0), life=(12, 18), dir="out", speed=(v * 0.5, v * 0.95), drag=d,
               spin=(-0.2, 0.2), size=[[0, 0.15], [1, 0.1]], own_scale=0.5, color=FLASH,
               alpha=smooth([[0, 1], [0.5, 0.9], [1, 0]]))
    f.particle("clarao", at=0, burst=1, sprite=GLOW, blend="additive", bright=True, shape=point(), offset=(0, 1.0, 0),
               life=(5, 5), size=[[0, 0.8], [0.3, 1.4], [1, 0.4]], color=GLOW_RIM, alpha=[[0, 0.55], [1, 0]],
               own_view=False)
    f.camera_shake("estalo_camera", at=(0, 6), intensity=smooth([[0, 0.6], [1, 0]]), range=(2, 7), freq=11, roll=0.1)
    f.sound("som_quebra", at=0, sound="oldstories:fx.arcane_barrier_shatter", volume=1.0, pitch_var=0.05)
    return f


# ================================================================================================== jogo


def skill():
    from forge.fx.skills import _mage_skills
    return _mage_skills.arcane_barrier(CONST)


def sounds():
    return [
        Sound("arcane_barrier_up", "arcane_glass", kind="close", variants=3,
              subtitle=("Barreira arcana fecha", "Arcane barrier closes")),
        Sound("arcane_barrier_hum", "arcane", kind="hum", variants=1, seconds=2.0, brightness=0.8,
              subtitle=("Barreira arcana zumbe", "Arcane barrier hums")),
        Sound("arcane_barrier_hit", "arcane_glass", kind="hit", variants=4, gain_db=-4.0,
              subtitle=("Barreira arcana absorve", "Arcane barrier absorbs")),
        Sound("arcane_barrier_shatter", "arcane_glass", kind="shatter", variants=4, gain_db=-2.5,
              subtitle=("Barreira arcana estilhaça", "Arcane barrier shatters")),
    ]


_VIEW = {"yaw": 30, "pitch": 14, "ppb": 90, "center": (0.0, 1.0, 0.0)}
_WIDE = {"yaw": 30, "pitch": 40, "ppb": 34, "center": (0.0, 0.0, 0.5)}
PREVIEW = {
    **{f"arcane_barrier_shell{s}": {"seed": 9, "view": _VIEW, "ground": "#6f8a4a"} for s in SHELLS},
    "arcane_barrier_hit": {"seed": 9, "view": _VIEW, "ground": "#6f8a4a"},
    "arcane_barrier_break": {"seed": 9, "view": _WIDE, "ground": "#6f8a4a", "area": 3.0},
    "arcane_barrier_break_wide": {"seed": 9, "view": _WIDE, "ground": "#6f8a4a", "area": 4.0},
}


# ================================================================================================== texturas

W, H, NX, NY = 256, 160, 9, 6       # a volta (3,8 blocos) por a altura da pele (2,4): faceta quase equilátera


def _lattice(seed=81):
    """Triângulos do vidro lapidado (pontos em 0..1, a volta fecha): rede de linhas alternadas com os vértices tortos."""
    rng = np.random.default_rng(seed)
    jit = rng.uniform(-0.24, 0.24, (NY + 1, NX, 2))

    def p(i, j):
        dx, dy = jit[j, i % NX]
        if j in (0, NY):
            dy = 0
        return ((i + 0.5 * (j % 2) + dx) / NX, (j + dy) / NY)
    out = []
    for j in range(NY):
        for i in range(NX):
            if j % 2 == 0:
                out += [(p(i, j), p(i + 1, j), p(i, j + 1)), (p(i + 1, j), p(i + 1, j + 1), p(i, j + 1))]
            else:
                out += [(p(i, j), p(i + 1, j + 1), p(i, j + 1)), (p(i, j), p(i + 1, j), p(i + 1, j + 1))]
    return out


#  onde a casca trinca, na ordem em que as trincas aparecem (u em volta, v para baixo)
CENTERS = [(0.12, 0.5), (0.48, 0.42), (0.79, 0.6), (0.3, 0.68), (0.64, 0.7), (0.95, 0.34)]


def _near(q, centers):
    if not centers:
        return 9.0
    return min(math.hypot((abs(q[0] - a) if abs(q[0] - a) < 0.5 else 1 - abs(q[0] - a)) * W / H, q[1] - b)
               for a, b in centers)


def _canvas():
    S = 3
    im = Image.new("L", (W * S, H * S), 0)
    return im, ImageDraw.Draw(im), S


def _wrapped(draw, pts, kind, fill, width=1):
    for o in (-1, 0, 1):
        q = [((x + o) * W * 3, y * H * 3) for x, y in pts]
        if kind == "poly":
            draw.polygon(q, fill=fill)
        else:
            draw.line(q, fill=fill, width=width, joint="curve")


def _down(im):
    return np.asarray(im.resize((W, H), Image.LANCZOS), np.float32) / 255.0


def _glow_wrap(v, blur):
    t = np.tile(v, (1, 3))
    g = Image.fromarray((np.clip(t, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(blur))
    return np.asarray(g, np.float32)[:, W:2 * W] / 255.0


def _strokes_at(im, x, y, size, which, turn, width):
    """Uma runa da família numa máscara `L`, centrada em (x, y), girada `turn` graus."""
    m = (bolt._strokes(size, bolt.RUNES[which], width, scale=2) * 255).astype(np.uint8)
    im.paste(255, (int(x - size / 2), int(y - size / 2)), Image.fromarray(m).rotate(turn, resample=Image.BILINEAR))


def shell_texture(level=0):
    """Vidro lapidado com runas em algumas facetas. `level` 1 e 2: as mesmas facetas, com trincas e buracos."""
    rng = np.random.default_rng(5)
    centers = CENTERS[:(0, 3, 6)[level]]
    hole = (0, 0.09, 0.17)[level]
    fill, df, S = _canvas()
    line, dl, _ = _canvas()
    for n, tri in enumerate(_lattice()):
        q = tuple(np.mean(tri, 0))
        tone = int(rng.choice([20, 38, 66, 112, 170], p=[0.25, 0.3, 0.25, 0.13, 0.07]))
        rune = rng.random() < 0.26 and 0.15 < q[1] < 0.9
        turn, which = rng.uniform(-25, 25), int(rng.integers(len(bolt.RUNES)))
        if _near((q[0] % 1, q[1]), centers) < hole:
            continue                                        # faceta que já caiu
        _wrapped(df, tri, "poly", tone)
        _wrapped(dl, [*tri, tri[0]], "line", 165, 2)
        if rune:
            m = bolt._strokes(54, bolt.RUNES[which], 0.13, scale=2)
            m = Image.fromarray((m * 235).astype(np.uint8)).rotate(turn, resample=Image.BILINEAR)
            for o in (-1, 0, 1):
                line.paste(255, (int((q[0] + o) * W * S) - 27, int(q[1] * H * S) - 27), m)
    crack, dc, _ = _canvas()
    rc = np.random.default_rng(31)
    for a, b in centers:                                    # vidro estalado: raios quase retos e voltas partidas entre eles
        n = 9
        angs = [k * math.tau / n + rc.uniform(-0.22, 0.22) for k in range(n)]
        size = rc.uniform(0.75, 1.15) * (0.85, 0.85, 1.05)[level]
        P = lambda ang, r: (a + math.cos(ang) * r * H / W, b + math.sin(ang) * r)
        reach = [rc.uniform(0.14, 0.34) * size for _ in range(n)]
        rings = [rc.uniform(0.05, 0.07) * size, rc.uniform(0.11, 0.15) * size]
        for k in range(n):
            kink = angs[k] + rc.uniform(-0.12, 0.12)
            _wrapped(dc, [(a, b), P(angs[k], reach[k] * 0.45), P(kink, reach[k])], "line", 255, 4)
            for r in rings:
                j = (k + 1) % n
                if reach[k] > r and reach[j] > r and rc.random() < 0.75:
                    _wrapped(dc, [P(angs[k], r * rc.uniform(0.9, 1.1)), P(angs[j] + (math.tau if j == 0 else 0), r)], "line", 235, 3)
    v_fill, v_line, v_crack = _down(fill), _down(line), _down(crack)
    core = np.maximum(v_line * (0.72, 0.55, 0.42)[level], np.clip(v_crack * 1.25, 0, 1))
    halo = np.clip(v_fill * 1.0 + _glow_wrap(v_line, 1.8) * 0.9 + _glow_wrap(v_crack, 2.6) * 1.1, 0, 1)
    return bolt._additive(core, (1.0, 1.0, 1.0), GLASS, halo)


def lit_texture():
    """As facetas de um lado (u = 0 é a frente, na emenda), cada uma acesa por inteiro: a do meio em cheio."""
    fill, df, _ = _canvas()
    line, dl, _ = _canvas()
    for tri in _lattice():
        q = np.mean(tri, 0)
        k = max(0.0, 1 - (_near((q[0] % 1, q[1]), [(0.0, 0.55)]) / 0.34) ** 1.5)
        if k > 0.04:
            _wrapped(df, tri, "poly", int(215 * k))
            _wrapped(dl, [*tri, tri[0]], "line", int(255 * min(1, k * 1.6)), 4)
    v_line = _down(line)
    return bolt._additive(v_line, (1.0, 1.0, 1.0), GLASS, np.clip(_down(fill) + _glow_wrap(v_line, 2) * 0.7, 0, 1))


def belt_texture(w=256, h=16, count=10):
    """A faixa de runas (u dá a volta): `count` runas soltas, espaço desigual, sem linha que as ligue."""
    rng = np.random.default_rng(3)
    v = np.zeros((h, w), np.float32)
    for k in range(count):
        x = int((k + rng.uniform(-0.12, 0.12)) * w / count) % (w - h)
        v[:, x:x + h] = np.maximum(v[:, x:x + h], bolt._strokes(h, bolt.RUNES[k % len(bolt.RUNES)], 0.13))
    halo = np.asarray(Image.fromarray((v * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.5)), np.float32) / 255
    return bolt._additive(v, (1.0, 1.0, 1.0), GLASS, np.clip(halo * 1.8, 0, 1) * 0.8)


def plate_frames(n=5, s=24, seed=83):
    """Placas do vidro: triângulos irregulares, miolo ralo, beira clara; duas levam um pedaço de runa."""
    rng = np.random.default_rng(seed)
    out = []
    for k in range(n):
        S = s * 8
        im = Image.new("L", (S, S), 0)
        d = ImageDraw.Draw(im)
        a0, thin = rng.uniform(0, math.tau), rng.uniform(0.38, 0.75)
        n_, pts = (3, 4, 4, 5, 3)[k % 5], []                # estilhaço comprido e torto: triângulo parelho lê como botão
        for i in range(n_):
            a = i * math.tau / n_ + rng.uniform(-0.45, 0.45)
            x, y = math.cos(a) * 0.47 * rng.uniform(0.75, 1), math.sin(a) * 0.47 * thin
            pts.append((S / 2 + (x * math.cos(a0) - y * math.sin(a0)) * S, S / 2 + (x * math.sin(a0) + y * math.cos(a0)) * S))
        d.polygon(pts, fill=135)
        if k % 2:
            m = Image.fromarray((bolt._strokes(S // 2, bolt.RUNES[k % 4], 0.12, scale=1) * 255).astype(np.uint8))
            full = Image.new("L", (S, S), 0)
            full.paste(m, (S // 4, S // 4))
            keep = np.asarray(im) > 0
            im = Image.fromarray(np.where(keep, np.maximum(np.asarray(im), np.asarray(full)), 0).astype(np.uint8))
            d = ImageDraw.Draw(im)
        d.line([*pts, pts[0]], fill=255, width=7, joint="curve")
        v = np.asarray(im.resize((s, s), Image.LANCZOS), np.float32) / 255.0
        w = np.clip((v - 0.62) / 0.38, 0, 1)[..., None]     # a beira e o traço: branco; o miolo: violeta
        rgb = (1 - w) * np.array([0.66, 0.45, 1.0]) + w * np.array([0.95, 0.9, 1.0])
        out.append(Image.fromarray((np.dstack([rgb, np.clip(v * 1.15, 0, 1)]) * 255).astype(np.uint8), "RGBA"))
    return out


def textures():
    return {"rune_shard": bolt.shard_frames(), "rune_mote": bolt.mote_frames(), "arcane_shard": plate_frames()}


def world_textures():
    return {"fx/arcane_shell": shell_texture(0), "fx/arcane_shell_cracked": shell_texture(1),
            "fx/arcane_shell_failing": shell_texture(2), "fx/arcane_shell_hit": lit_texture(),
            "fx/arcane_shell_belt": belt_texture(), "fx/arcane_shell_wash": Image.new("RGBA", (8, 8), (255,) * 4)}
