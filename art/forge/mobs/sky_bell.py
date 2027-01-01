"""Sino-do-Céu (`sky_bell`): campânula que perdeu a haste, feérica, das ilhas suspensas.

Ficha: art/forge/fichas/sky_bell.md. Uma flor-sino virada para baixo, com a boca aberta: oito pétalas
em volta da boca, o núcleo dourado pendurado dentro dela (visível entre as pétalas e por baixo), três
lascas de luz em órbita, cinco fios de pólen que saem do núcleo (dois longos e farpados, que ferroam) e
duas fitas de véu nas laterais. Em cima, um botão fechado.

Fase 3 (forma): só geometria e pintura. As animações e o comportamento entram depois da aprovação.

Convenções: +Y para cima, o mob olha para −Z. Tudo em meio pixel (k=2). O chão é y=0: o sino paira
com a borda das pétalas a ~10 px do chão e os fios descem até ~2,5 px.
"""
import math

import numpy as np

from forge.core import (Model, Paint, edge_ao, face_shade, grain, fbm3, smoothstep, ragged, ramp_color, mix,
                        shade, tint, lab_of, to_rgb, follow_through, TAU)

MOB_NAME = "Sino-do-Céu"

# --------------------------------------------------------------------------- medidas (px de modelo)
RIM_Y = 15.5            # base da cúpula (onde as pétalas se prendem)
CORE_Y = 12.5           # centro do núcleo
FIO_Y = CORE_Y - 1.5    # de onde saem os fios (fundo do núcleo)
PETAL_R = 5.3           # raio em que as pétalas se prendem
TOP_Y = 22.5
DOME_H, DOME_R = 7.0, 5.5          # elipse: semi-altura e raio da boca


def dome_layers():
    """Camadas de 0,5 px de baixo para cima: (y0, y1, meia-largura), raio da elipse em múltiplos de 0,25."""
    out, y = [], RIM_Y
    while y < TOP_Y - 1e-6:
        dy = (y + 0.25 - RIM_Y) / DOME_H
        r = round(DOME_R * math.sqrt(max(1 - dy * dy, 0)) * 4) / 4
        out.append((y, y + 0.5, max(r, 1.0)))
        y += 0.5
    return out


LONG_N = 7                  # segmentos dos fios longos
FIO_LENGTHS = {"fioR": LONG_N, "fioL": LONG_N}


def geometry(m):
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 15, 0))

    # ---- cúpula: camadas finas, cada uma um quadrado alinhado e outro girado 45° (um pouco menor, 0,25 px
    # mais baixo, para não brigar com o topo da camada), que juntos dão um octógono.
    m.bone("bell", "body", (0, RIM_Y, 0))
    for i, (y0, y1, h) in enumerate(dome_layers()):
        m.box("bell", f"dome{i}", (-h, y0, -h), (h, y1, h), "dome")
        side = round(h * 2 * 0.78 * 2) / 2                 # lado do quadrado girado, múltiplo de 0,5
        if side >= 2:
            s2 = side / 2
            m.box("bell", f"dome{i}_r", (-s2, y0 - 0.25, -s2), (s2, y1 - 0.25, s2), "dome",
                  pivot=(0, (y0 + y1) / 2, 0), rot=(0, 45, 0))

    # ---- seis pétalas em volta da boca, abrindo para fora como um lírio: base e ponta. Ficam em
    # 30°+60°·i, então a frente (0°) e as costas (180°) são vãos: o núcleo aparece de frente e as costas
    # recebem a fita. A pétala de ângulo a olha para fora em (−sen a, −cos a); rot = (abrir, a, 0) abre em
    # torno do eixo local X e depois gira.
    for i in range(6):
        a = 30 + 60 * i
        px, pz = -PETAL_R * math.sin(math.radians(a)), -PETAL_R * math.cos(math.radians(a))
        px, pz = round(px, 3), round(pz, 3)
        b = m.bone(f"petal{i}", "bell", (px, RIM_Y, pz), (34, a, 0))
        m.card(b, f"petal{i}_a", (px - 2.0, 12.0, pz), (px + 2.0, RIM_Y, pz), "petal")
        t = m.bone(f"petal{i}_t", b, (px, 12.0, pz), (-14, 0, 0))
        m.card(t, f"petal{i}_b", (px - 2.0, 8.5, pz), (px + 2.0, 12.0, pz), "petal")

    # ---- botão de flor fechado no topo: haste, quatro sépalas verdes que o abraçam e, dentro delas, o botão
    # em gota feito de camadas que giram uma em relação à outra (pétalas enroladas).
    m.bone("bud", "bell", (0, TOP_Y, 0))
    m.box("bud", "bud_stem", (-0.5, TOP_Y - 0.5, -0.5), (0.5, TOP_Y + 1.5, 0.5), "stem")
    for i, (w, y0, y1, ry) in enumerate(((2.5, 1.5, 2.5, 0), (3.0, 2.5, 3.5, 20), (2.5, 3.5, 4.5, 40),
                                         (1.5, 4.5, 5.5, 60), (0.5, 5.5, 6.0, 80))):
        h = w / 2
        m.box("bud", f"bud_l{i}", (-h, TOP_Y + y0, -h), (h, TOP_Y + y1, h), "bud_core",
              pivot=(0, TOP_Y + (y0 + y1) / 2, 0), rot=(0, ry, 0))
    for i, a in enumerate((0, 90, 180, 270)):
        b = m.bone(f"bud_p{i}", "bud", (0, TOP_Y + 1.0, 0), (-10, a, 0))
        m.card(b, f"bud_p{i}_card", (-1.25, TOP_Y + 0.5, -1.5), (1.25, TOP_Y + 4.5, -1.5), "bud_petal")

    # ---- núcleo aceso (dentro da boca), halo em estrela e lascas em órbita
    m.bone("core", "body", (0, CORE_Y, 0))
    m.box("core", "core", (-2.0, CORE_Y - 2.0, -2.0), (2.0, CORE_Y + 2.0, 2.0), "core")
    m.card("core", "halo_a", (-3.5, CORE_Y - 2.5, 0), (3.5, CORE_Y + 2.5, 0), "halo")
    m.card("core", "halo_b", (0, CORE_Y - 2.5, -3.5), (0, CORE_Y + 2.5, 3.5), "halo")
    m.bone("motes", "core", (0, CORE_Y, 0))
    for i, (x, y, z) in enumerate(((3.0, CORE_Y - 1.0, 0.5), (-2.0, CORE_Y + 0.5, 2.5), (-1.0, CORE_Y, -3.0))):
        m.box("motes", f"mote{i}", (x - 0.5, y - 0.5, z - 0.5), (x + 0.5, y + 0.5, z + 0.5), "mote")

    # ---- fios soltos e fluidos: finos, com muitos segmentos e curva em S (cada segmento dobra um pouco, o
    # sinal alterna), de comprimentos diferentes. Dois longos e farpados (os que ferroam) e quatro curtos.
    def soft(name, x, z, d, n, seg, phase, amp=7.0, droop=3.0):
        names = m.taper_chain("body", name, (x, FIO_Y, z), d, [seg] * n, 0.5, 0.5, paint="fio")
        for i, b in enumerate(names[1:], start=1):
            m.bones[b].rot = (round(droop + 2 * math.sin(phase + i * 0.7), 2), 0.0,
                              round(amp * math.sin(phase + i * 0.85), 2))
        return names
    FIOS = (("fioR", 0.75, -0.5, (0.45, -1, -0.25), LONG_N, 1.5, 0.0),
            ("fioL", -0.75, -0.5, (-0.45, -1, -0.25), LONG_N, 1.5, 2.6))
    for name, x, z, d, n, seg, ph in FIOS:
        names = soft(name, x, z, d, n, seg, ph)
        last, end = names[-1], FIO_Y + n * seg
        for j, yy in enumerate((end - 2.5, end - 1.5, end - 0.5)):      # espinhos de 0,5 px, lados alternados
            s_ = 1 if j % 2 == 0 else -1
            lo, hi = sorted((x + s_ * 0.25, x + s_ * 0.75))
            m.box(last, f"{name}_barb{j}", (lo, yy - 0.5, z - 0.25), (hi, yy, z + 0.25), "barb")
        m.box(last, f"{name}_pollen", (x - 0.25, end, z - 0.25), (x + 0.25, end + 1.0, z + 0.25), "pollen")
    SHORT = ((-1.5, 1.2, (-0.9, -1, 0.5), 6, 1.5, 1.1), (1.5, 1.2, (0.9, -1, 0.5), 6, 1.5, 3.9),
             (0.6, -1.6, (0.3, -1, -0.8), 5, 1.5, 5.2), (-0.6, 1.8, (-0.2, -1, 0.9), 7, 1.5, 0.4))
    for i, (x, z, d, n, seg, ph) in enumerate(SHORT):
        FIO_LENGTHS[f"fioS{i}"] = n
        soft(f"fioS{i}", x, z, d, n, seg, ph, amp=8.0, droop=4.0)

    m.preview = {"view": (35, 14), "size": (320, 320), "scale": 6.0, "center": (0, 14, 0)}


# ======================================================================================== pintura

def _uv(c):
    """Os dois eixos (0..1) do plano de um card, ou do topo/fundo de uma caixa: (a, b), b = vertical."""
    s = c["cube"].size
    if s[0] == 0:
        return c["fz"], c["fy"]
    if s[2] == 0:
        return c["fx"], c["fy"]
    return c["fx"], c["fy"]


def _shape(c, strength=0.12, width=0.9):
    up = float(c["n"][1])
    return 1.4 * edge_ao(c, strength / 1.4, width) * (1 - 0.5 * max(up, 0.0)) + face_shade(c, 0.06, -0.14)


def paint(m):
    m.ramp("membrana", "veu", chroma=0.8, light=0.04)
    m.ramp("folha", "campo", chroma=0.75, light=0.0)
    m.ramp("ouro", "chama", chroma=0.85, light=0.06)
    GOLD = lab_of((246, 201, 92))
    fm = m.face_material

    def P(col, mask=None, glow=None):
        return Paint(rgb=to_rgb(col), mask=mask, glow=glow)

    @fm("dome")
    def _(c):
        # A cúpula é uma lanterna: toda emissiva (glowmask), então a luz do jogo não risca as camadas.
        wx, wy, wz = c["wx"], c["wy"], c["wz"]
        t = np.clip((wy - RIM_Y) / (TOP_Y - RIM_Y), 0, 1)
        ang = np.arctan2(wx, wz)
        rib = smoothstep(0.78, 1.0, 0.5 + 0.5 * np.cos(8 * ang))           # 1 sobre as costelas
        vein = fbm3(wx, wy, wz, 0.45, 3, seed=61)
        v = 0.70 - 0.30 * t ** 0.8 + 0.07 * (vein - 0.5) + 0.12 * rib
        col = ramp_color(c, "membrana", np.clip(v, 0, 1))
        col = tint(col, GOLD, 0.22 * (1 - smoothstep(0.0, 0.45, t)) ** 1.3)    # o núcleo aquece só a borda
        col = tint(col, lab_of((200, 245, 235)), 0.30 * rib)
        up = float(c["n"][1])
        if up < -0.5:                                                       # o forro da boca, quase branco-dourado
            r = np.clip(np.hypot(wx, wz) / 5.5, 0, 1)
            col = tint(ramp_color(c, "membrana", 0.75), GOLD, 0.60 * (1 - r) + 0.2)
        return P(col, glow=True)

    @fm("petal")
    def _(c):
        a, b = _uv(c)
        tip = c["cube"].name.endswith("_b")
        u = 0.5 * (1 - b) + (0.5 if tip else 0.0)                            # 0 na base, 1 na ponta
        width = 0.50 + 0.50 * np.sin(np.pi * np.clip(u, 0, 1) ** 0.75)       # lanceolada: afina na ponta
        off = np.abs(a - 0.5) * 2
        alpha = (width - off) > 0.0
        mid = smoothstep(0.22, 0.0, off)                                     # nervura central
        v = 0.55 + 0.25 * u + 0.08 * mid
        col = ramp_color(c, "membrana", np.clip(v, 0, 1))
        col = tint(col, GOLD, 0.40 * (1 - u) ** 1.5)                         # perto do núcleo, quente
        edge = smoothstep(0.55, 1.0, off / np.maximum(width, 0.05))
        col = tint(col, lab_of((225, 252, 242)), 0.45 * edge + 0.20 * u)     # fio claro na borda e na ponta
        return Paint(rgb=to_rgb(col), alpha=alpha, glow=True)          # igual nas duas faces do card

    @fm("stem")
    def _(c):
        v = 0.68 + 0.22 * c["fy"] + grain(c, 7, 0.03)
        return P(shade(ramp_color(c, "folha", v), _shape(c)))

    @fm("bud_core")
    def _(c):
        y = np.clip((c["wy"] - TOP_Y - 1.5) / 5.0, 0, 1)                    # 0 na base do botão, 1 na ponta
        col = mix(lab_of((190, 235, 150)), lab_of((255, 205, 100)), np.clip(y * 1.3 - 0.15, 0, 1))
        seam = smoothstep(0.85, 1.0, 0.5 + 0.5 * np.cos(6 * np.arctan2(c["wx"], c["wz"]) + 4 * y))
        return P(shade(col, -0.12 * seam), glow=True)

    @fm("bud_petal")
    def _(c):
        a, b = _uv(c)
        off = np.abs(a - 0.5) * 2
        alpha = (0.95 - 0.85 * b ** 1.5) - off > 0.0                          # sépala: larga embaixo, pontuda em cima
        col = ramp_color(c, "folha", np.clip(0.62 + 0.30 * b + 0.1 * smoothstep(0.3, 0.0, off), 0, 1))
        return Paint(rgb=to_rgb(col), alpha=alpha, glow=True)

    @fm("core")
    def _(c):
        a, b = _uv(c)
        d = np.clip(np.maximum(np.abs(a - 0.5), np.abs(b - 0.5)) * 2, 0, 1)
        edge, hot = lab_of((255, 205, 90)), lab_of((255, 252, 228))
        col = mix(edge, hot, (1 - d) ** 1.2) + 0 * grain(c, 11, 0.0)[..., None]
        return P(col, glow=True)

    @fm("halo")
    def _(c):
        a, b = _uv(c)
        dx, dy = np.abs(a - 0.5) * 2, np.abs(b - 0.5) * 2
        star = 1 - (dx ** 0.7 + dy ** 0.7)                                  # estrela de quatro pontas, braços cheios
        col = mix(lab_of((255, 214, 110)), lab_of((255, 246, 210)), np.clip(star, 0, 1))
        return Paint(rgb=to_rgb(col), alpha=ragged(c, star, 0.0, seed=13, roughness=0.10), glow=True)

    @fm("mote")
    def _(c):
        return P(np.broadcast_to(mix(lab_of((255, 214, 110)), lab_of((255, 246, 210)), 0.6), c["fy"].shape + (3,)),
                 glow=True)

    @fm("fio")
    def _(c):
        nm = c["cube"].name
        pre, idx = nm.split(":")[0].rsplit("_", 1)
        t = (int(idx) - 1 + (1 - c["fy"])) / FIO_LENGTHS[pre]               # 0 na raiz, 1 na ponta
        col = ramp_color(c, "folha", 0.70 + 0.20 * t + grain(c, 17, 0.03))
        col = mix(col, ramp_color(c, "ouro", 0.88 + 0.1 * t), smoothstep(0.45, 1.0, t) * 0.8)
        return P(shade(col, _shape(c, 0.10, 0.5)))

    @fm("barb")
    def _(c):
        return P(shade(ramp_color(c, "ouro", 0.88 + 0.1 * c["fy"]), _shape(c, 0.08, 0.5)))

    @fm("pollen")
    def _(c):
        return P(ramp_color(c, "ouro", np.clip(0.85 + 0.15 * c["fy"], 0, 1)), glow=True)

    @fm("ribbon")
    def _(c):
        a, b = _uv(c)
        v = 0.40 + 0.30 * b + 0.10 * (fbm3(c["wx"], c["wy"], c["wz"], 0.5, 2, seed=23) - 0.5)
        col = mix(ramp_color(c, "membrana", v), ramp_color(c, "folha", 0.5), 0.25 * (1 - b))
        alpha = ragged(c, np.minimum(b, 3.0 * (0.5 - np.abs(a - 0.5))) * 2.2, 0.20, seed=5)
        return Paint(rgb=to_rgb(col), alpha=alpha)


# ======================================================================================== luz

def halos(m):
    """O brilho de verdade: luz suave que o JOGO desenha em volta dos ossos (HaloLayer), acompanhando a
    animação. A textura só tem cor; quem faz brilhar é isto."""
    GOLD, HOT, TEAL = (255, 205, 100), (255, 248, 225), (120, 235, 220)
    # O sprite é um plano testado contra a profundidade: se ele atravessa a malha, as camadas atrás do plano
    # acendem e as da frente não, e o corte segue o contorno das camadas e pisca a cada balanço. Halo largo
    # precisa ficar À FRENTE de toda a malha que cobre (toward_camera > distância do centro à borda).
    # núcleo: uma aura larga e fraca, uma média (à frente das pétalas, que abrem até ~9 px) e um ponto quente
    # pequeno, que pode ficar atrás das pétalas (é cortado por uma pétala inteira, não por fatias).
    m.halo("core", radius=14, color=GOLD, alpha=0.20, pulse=0.20, period=2.4, toward_camera=10)
    m.halo("core", radius=7, color=GOLD, alpha=0.38, pulse=0.15, period=2.4, toward_camera=10)
    m.halo("core", radius=3.5, color=HOT, alpha=0.65, pulse=0.10, period=2.4, toward_camera=5)
    # a cúpula acesa por dentro: aura larga e fria, quase sem pulso; centro 3,5 px acima da boca, cúpula de
    # raio 5,5 e topo 7 px acima: 8 px põe o plano à frente dela vista de qualquer lado
    m.halo("bell", offset=(0, 3.5, 0), radius=13, color=TEAL, alpha=0.13, pulse=0.12, period=2.4, toward_camera=8)
    # pólen na ponta dos dois fios longos
    for b in (f"fioR_{LONG_N}", f"fioL_{LONG_N}"):
        m.halo(b, offset=(0, 2.0, 0), radius=3.0, color=GOLD, alpha=0.40, pulse=0.25, period=1.6, toward_camera=1)


# ======================================================================================== animação
# Tempos de impacto: UMA constante por golpe, usada na animação e no tick do JSON (segundos x 20).
DIVE_SWOOP = 0.60      # fim da preparação: daqui o mob se lança sobre o alvo
DIVE_HIT = 0.85
STING_HIT_1 = 0.40
STING_HIT_2 = 0.60
DIVE_LEN, STING_LEN = 1.5, 0.9
TICKS = lambda sec: int(round(sec * 20))

WALK_STRIDE, WALK_CYCLE = 1.1, 1.2      # blocos por ciclo / segundos (sem pé: informados à mão)
RUN_STRIDE, RUN_CYCLE = 2.3, 0.8


def _chains(m):
    n = lambda p: [b for b in m.bones if b.startswith(p)]
    return dict(R=n("fioR_"), L=n("fioL_"), S=[n(f"fioS{j}_") for j in range(4)],
                petals=[f"petal{i}" for i in range(6)], tips=[f"petal{i}_t" for i in range(6)],
                bud=[f"bud_p{i}" for i in range(4)])


def _all_fios(ch):
    return ch["R"] + ch["L"] + [b for c in ch["S"] for b in c]


def _fio_wave(a, ch, L, amp, cycles=1, lag=0.55, long_amp=None):
    """Onda que viaja pelos fios (fase diferente em cada um): é o que os deixa soltos e fluidos."""
    chains = [(ch["R"], 0.0), (ch["L"], 2.1)] + [(c, 0.9 + 1.7 * j) for j, c in enumerate(ch["S"])]
    for k, (chain, ph) in enumerate(chains):
        big = long_amp if (long_amp and k < 2) else amp
        for i, b in enumerate(chain):
            a.add(b, "rot", lambda t, i=i, ph=ph, big=big: (
                0.45 * big * math.sin(TAU * cycles * t / L - i * lag + ph + 1.3), 0.0,
                big * math.sin(TAU * cycles * t / L - i * lag + ph)))


def _fio_follow(a, ch, driver, stiffness=55, damping=6, gain=1.0, lag=0.045):
    for chain in [ch["R"], ch["L"]] + ch["S"]:
        follow_through(a, chain, driver, stiffness=stiffness, damping=damping, gain=gain, lag=lag, axis=(1, 0, 0))


def animate(m):
    ch = _chains(m)
    idle(m, ch)
    gait_cycle(m, ch, "walk", WALK_CYCLE, tilt=-6, tilt_c=-3, rise=1.0, surge=0.9, close=9, tip_close=7,
               squeeze=(0.07, 0.05), core=0.06, wave=2.0, wave_cycles=1, trail=14)
    gait_cycle(m, ch, "run", RUN_CYCLE, tilt=-24, tilt_c=-4, rise=0.8, surge=1.4, close=22, tip_close=18,
               squeeze=(0.08, 0.10), core=0.12, wave=3.0, wave_cycles=2, trail=22, closed=True)
    dive(m, ch)
    sting(m, ch)
    hurt(m, ch)


def idle(m, ch):
    L = 3.0
    a = m.anim("idle", L, loop=True)
    w = lambda t: TAU * t / L
    a.add("body", "pos", lambda t: (0, 0.5 * math.sin(w(t)), 0.25 * math.sin(w(t) + 1.0)))
    a.add("body", "rot", lambda t: (1.5 * math.sin(w(t) + 0.8), 3 * math.sin(w(t)), 1.2 * math.sin(w(t) + 2.0)))
    a.add("bell", "scale", lambda t: (-0.02 * math.sin(w(t)), 0.04 * math.sin(w(t)), -0.02 * math.sin(w(t))))
    for i, (p, tp) in enumerate(zip(ch["petals"], ch["tips"])):
        a.add(p, "rot", lambda t, i=i: (5 * math.sin(w(t) - i * 0.5), 0, 0))
        a.add(tp, "rot", lambda t, i=i: (4 * math.sin(w(t) - i * 0.5 - 0.7), 0, 0))
    for i, b in enumerate(ch["bud"]):
        a.add(b, "rot", lambda t, i=i: (3 * math.sin(w(t) - 0.6 + i), 0, 0))
    a.add("core", "scale", lambda t: (0.06 * math.sin(2 * w(t)),) * 3)          # o núcleo bate duas vezes por ciclo
    a.add("motes", "rot", lambda t: (14 * math.sin(w(t)), 150 * math.sin(w(t)), 10 * math.sin(w(t) + 1.2)))
    _fio_wave(a, ch, L, amp=2.6, cycles=1, lag=0.55, long_amp=3.4)


def gait_cycle(m, ch, name, L, tilt, tilt_c, rise, surge, close, tip_close, squeeze, core, wave, wave_cycles,
               trail, closed=False):
    """Marcha por pulsos, como uma medusa: o sino se contrai (as pétalas fecham, o corpo sobe e avança) e
    relaxa devagar. c(t) = 0 relaxado, 1 contraído, uma vez por ciclo."""
    a = m.anim(name, L, loop=True)
    w = lambda t: TAU * t / L
    c = lambda t: 0.5 * (1 - math.cos(w(t)))
    a.add("body", "pos", lambda t: (0, 0.5 + rise * c(t), -surge * math.sin(w(t))))
    a.add("body", "rot", lambda t: (tilt + tilt_c * c(t), 2.5 * math.sin(w(t)), 2.0 * math.sin(w(t) + 0.5)))
    a.add("bell", "scale", lambda t: (-squeeze[0] * c(t), squeeze[1] * c(t) + (0.06 if closed else 0), -squeeze[0] * c(t)))
    for i, (p, tp) in enumerate(zip(ch["petals"], ch["tips"])):
        a.add(p, "rot", lambda t, i=i: (-close * c(t - 0.02 * i) - (6 if closed else 0), 0, 0))
        a.add(tp, "rot", lambda t, i=i: (-tip_close * c(t - 0.02 * i - 0.04), 0, 0))
    a.add("core", "scale", lambda t: (core * c(t),) * 3)
    a.add("motes", "rot", lambda t: (14 * math.sin(w(t)), 160 * math.sin(2 * w(t)), 10 * math.sin(w(t) + 1.2)))
    _fio_wave(a, ch, L, amp=wave, cycles=wave_cycles, lag=0.5, long_amp=wave * 1.3)
    if closed:        # em corrida os fios correm para trás, em fila
        for b in _all_fios(ch):
            a.add(b, "rot", lambda t: (-4.5, 0, 0))
    _fio_follow(a, ch, lambda t: np.array([-trail * c(t), 0.0, 0.0]))


def dive(m, ch):
    """Mergulho em espiral. Preparação 0,00-DIVE_SWOOP (sobe e encolhe), impacto em DIVE_HIT, recuperação até DIVE_LEN."""
    a = m.anim("dive", DIVE_LEN)
    H = DIVE_HIT
    a.keys("body", "pos", {0: (0, 0, 0), 0.30: ((0, 3.0, 1.0), "out"), DIVE_SWOOP: ((0, 3.5, 2.0), "inout"),
                           H: ((0, -0.5, -4.5), "snap"), 1.15: ((0, 0.5, -1.0), "inout"), DIVE_LEN: ((0, 0, 0), "inout")})
    a.keys("body", "rot", {0: (0, 0, 0), 0.30: ((12, 0, 0), "out"), DIVE_SWOOP: ((16, -70, 0), "inout"),
                           H: ((-52, -150, -16), "snap"), 1.15: ((-12, -40, -4), "inout"), DIVE_LEN: ((0, 0, 0), "inout")})
    a.keys("bell", "scale", {0: (1, 1, 1), 0.35: ((0.84, 1.12, 0.84), "out"), DIVE_SWOOP: ((0.80, 1.15, 0.80), "inout"),
                             H: ((1.12, 0.88, 1.12), "snap"), 1.10: ((1, 1, 1), "settle")})
    a.keys("core", "scale", {0: (1, 1, 1), 0.30: ((1.35,) * 3, "out"), DIVE_SWOOP: ((1.5,) * 3, "inout"),
                             H: ((1.15,) * 3, "snap"), 1.15: ((1, 1, 1), "settle")})
    a.keys(ch["petals"], "rot", {0: (0, 0, 0), 0.35: ((-30, 0, 0), "out"), DIVE_SWOOP: ((-34, 0, 0), "inout"),
                                 H: ((16, 0, 0), "snap"), 1.10: ((0, 0, 0), "settle")})
    a.keys(ch["tips"], "rot", {0: (0, 0, 0), 0.35: ((-22, 0, 0), "out"), DIVE_SWOOP: ((-26, 0, 0), "inout"),
                               H: ((22, 0, 0), "snap"), 1.10: ((0, 0, 0), "settle")})
    a.keys(ch["bud"], "rot", {0: (0, 0, 0), 0.45: ((-14, 0, 0), "inout"), H: ((10, 0, 0), "snap"), 1.25: ((0, 0, 0), "settle")})
    a.keys(_all_fios(ch), "rot", {0: (0, 0, 0), 0.35: ((14, 0, 0), "out"), DIVE_SWOOP: ((16, 0, 0), "inout"),
                                  H: ((-5, 0, 0), "hit"), 1.10: ((0, 0, 0), "settle")})
    a.keys("motes", "rot", {0: (0, 0, 0), DIVE_SWOOP: ((0, 200, 0), "inout"), H: ((0, -160, 0), "snap"), DIVE_LEN: ((0, 0, 0), "inout")})
    _fio_follow(a, ch, lambda t: np.array([-0.35 * a.track("body", "rot").value(t)[0], 0.0, 0.0]), stiffness=45, damping=5)


def sting(m, ch):
    """Ferroada dupla: prepara 0,00-0,33, golpes em STING_HIT_1 (fio R) e STING_HIT_2 (fio L)."""
    a = m.anim("sting", STING_LEN)
    H1, H2 = STING_HIT_1, STING_HIT_2
    a.keys("body", "rot", {0: (0, 0, 0), 0.20: ((10, 0, 0), "inout"), 0.33: ((14, 0, 0), "inout"),
                           H1: ((-10, 3, 0), "hit"), 0.50: ((-4, 0, 0), "inout"), H2: ((-12, -3, 0), "hit"),
                           STING_LEN: ((0, 0, 0), "inout")})
    a.keys("body", "pos", {0: (0, 0, 0), 0.33: ((0, 0.8, 1.5), "inout"), H1: ((0, 0, -1.8), "hit"),
                           0.50: ((0, 0.3, -0.2), "inout"), H2: ((0, 0, -2.0), "hit"), STING_LEN: ((0, 0, 0), "inout")})
    a.keys("bell", "scale", {0: (1, 1, 1), 0.33: ((0.90, 1.06, 0.90), "inout"), H1: ((1.05, 0.95, 1.05), "snap"),
                             0.50: ((0.97, 1.02, 0.97), "inout"), H2: ((1.06, 0.94, 1.06), "snap"),
                             STING_LEN: ((1, 1, 1), "settle")})
    a.keys("core", "scale", {0: (1, 1, 1), 0.33: ((1.3,) * 3, "inout"), H1: ((1.2,) * 3, "snap"),
                             H2: ((1.25,) * 3, "snap"), STING_LEN: ((1, 1, 1), "settle")})
    a.keys(ch["petals"], "rot", {0: (0, 0, 0), 0.33: ((-14, 0, 0), "inout"), H1: ((6, 0, 0), "snap"),
                                 0.50: ((-4, 0, 0), "inout"), H2: ((8, 0, 0), "snap"), STING_LEN: ((0, 0, 0), "settle")})
    a.keys(ch["tips"], "rot", {0: (0, 0, 0), 0.33: ((-10, 0, 0), "inout"), H1: ((8, 0, 0), "snap"),
                               H2: ((10, 0, 0), "snap"), STING_LEN: ((0, 0, 0), "settle")})
    # o fio R arma e ferroa primeiro; o L arma enquanto o R acerta e ferroa depois
    a.keys(ch["R"], "rot", {0: (0, 0, 0), 0.15: ((-4, 0, 0), "in"), 0.30: ((-9, 0, 0), "inout"),
                            H1: ((7, 0, 0), "hit"), 0.52: ((-1, 0, 0), "inout"), STING_LEN: ((0, 0, 0), "settle")})
    a.keys(ch["L"], "rot", {0: (0, 0, 0), 0.30: ((-3, 0, 0), "in"), 0.50: ((-9, 0, 0), "inout"),
                            H2: ((7, 0, 0), "hit"), 0.78: ((-1, 0, 0), "inout"), STING_LEN: ((0, 0, 0), "settle")})
    a.keys([b for c in ch["S"] for b in c], "rot", {0: (0, 0, 0), 0.33: ((3, 0, 0), "inout"), H1: ((-2, 0, 0), "snap"),
                                                    STING_LEN: ((0, 0, 0), "settle")})
    _fio_follow(a, ch, lambda t: np.array([-0.3 * a.track("body", "rot").value(t)[0], 0.0, 0.0]))


def hurt(m, ch):
    a = m.anim("hurt", 0.6)
    a.keys("body", "rot", {0: (0, 0, 0), 0.06: ((-12, 4, 3), "hit"), 0.5: ((0, 0, 0), "inout")})
    a.keys("body", "pos", {0: (0, 0, 0), 0.06: ((0, -0.8, 1.2), "hit"), 0.5: ((0, 0, 0), "inout")})
    a.keys("bell", "scale", {0: (1, 1, 1), 0.06: ((0.80, 1.10, 0.80), "hit"), 0.5: ((1, 1, 1), "settle")})
    a.keys("core", "scale", {0: (1, 1, 1), 0.06: ((1.4,) * 3, "hit"), 0.5: ((1, 1, 1), "out")})
    a.keys(ch["petals"], "rot", {0: (0, 0, 0), 0.06: ((-15, 0, 0), "hit"), 0.5: ((0, 0, 0), "settle")})
    a.keys(ch["tips"], "rot", {0: (0, 0, 0), 0.06: ((-12, 0, 0), "hit"), 0.5: ((0, 0, 0), "settle")})
    _fio_follow(a, ch, lambda t: np.array([-0.8 * a.track("body", "rot").value(t)[0], 0.0, 0.0]), stiffness=40, damping=4)


# ======================================================================================== comportamento

def mob_json(ident, name):
    # sons próprios (art/forge/sound/receitas/sky_bell.py): `oldstories:fx.mob_sky_bell_<gesto>`; tom 1.0, o volume acerta o conjunto
    snd = lambda name, volume=1.0, pitch=1.0, jitter=0.04: {"sound": f"oldstories:fx.mob_sky_bell_{name}", "volume": volume,
                                                           "pitch": pitch, "pitch_jitter": jitter}
    mote = lambda tick, n, spread: {"tick": tick, "particle": {"type": "minecraft:end_rod"}, "count": n,
                                    "offset": [0, 0.7, 0], "spread": spread, "speed": 0.03}
    return {
        "name": name, "level": 12, "behavior": "melee", "scale": 0.85,
        "texture": f"oldstories:textures/entity/{ident}.png",
        "size": "small", "health": 38, "damage": 8, "defense": 1, "speed": 0.20, "follow_range": 16, "xp": 30,
        "coins_min": 2, "coins_max": 5,
        "drops": [{"item": "oldstories:corisco", "chance": 0.1, "min": 1, "max": 1}],
        # o canto (raro, só parado) e as vozes de dor e morte; no combate falam os golpes
        "sounds": {"ambient": snd("ambient", 0.7, 1.0, 0.03), "ambient_interval_ticks": 520,
                   "hurt": snd("hurt", 0.9, 1.0, 0.04), "death": snd("death", 1.0, 1.0, 0.02)},
        "model": {
            "geo": f"oldstories:{ident}", "width": 0.9, "height": 1.8, "hurt_ticks": 12,
            "flight": {"hover_height": 1.3, "max_height": 4.5, "climb_speed": 0.06, "combat_height": 0.6,
                       "flying_speed": 0.32},
            "attacks": [
                {"anim": "dive", "weight": 1, "min_range": 2.2, "max_range": 5.5, "length_ticks": TICKS(DIVE_LEN),
                 "cooldown_ticks": 50, "turn_speed": 14, "sound": snd("dive_warn", 1.0, 1.0, 0.02),
                 "effects": [mote(2, 6, [0.25, 0.2, 0.25]), mote(8, 8, [0.3, 0.3, 0.3]), mote(11, 10, [0.15, 0.4, 0.15])],
                 "lunges": [{"tick": 3, "up": 0.12}, {"tick": TICKS(DIVE_SWOOP), "forward": 1.0}],
                 "hits": [{"tick": TICKS(DIVE_HIT), "damage": 1.0, "reach": 0.9, "arc": 120, "knockback": 0.6,
                           "lift": 0.15, "sound": snd("dive_hit", 1.0),
                           "particles": [{"particle": {"type": "minecraft:end_rod"}, "count": 14, "anchor": "mob",
                                          "offset": [0, 0.6, 0.5], "spread": [0.35, 0.3, 0.35], "speed": 0.12}]}]},
                {"anim": "sting", "weight": 1, "min_range": 0, "max_range": 2.4, "length_ticks": TICKS(STING_LEN),
                 "cooldown_ticks": 24, "turn_speed": 20,
                 "sound": snd("sting_warn", 0.9),
                 "sounds": [dict(snd("sting_lash", 1.0), tick=TICKS(STING_HIT_1)), dict(snd("sting_lash", 1.0), tick=TICKS(STING_HIT_2))],         # o fio corta o ar mesmo esquivado; o contato é do acerto
                 "effects": [mote(3, 4, [0.2, 0.2, 0.2])],
                 "hits": [{"tick": TICKS(STING_HIT_1), "damage": 0.55, "reach": 1.8, "arc": 80, "knockback": 0.1,
                           "sound": snd("sting_hit", 1.0)},
                          {"tick": TICKS(STING_HIT_2), "damage": 0.55, "reach": 1.8, "arc": 80, "knockback": 0.3,
                           "sound": snd("sting_hit", 1.0)}]},
            ],
            "ambient": [
                {"particle": {"type": "minecraft:end_rod"}, "count": 1, "anchor": "mob", "offset": [0, 0.7, 0],
                 "spread": [0.3, 0.25, 0.3], "speed": 0.004, "every_ticks": 9},
                {"particle": {"type": "minecraft:dust", "color": [1.0, 0.82, 0.4], "scale": 0.8}, "count": 1,
                 "anchor": "mob", "offset": [0, 0.5, 0], "spread": [0.4, 0.4, 0.4], "speed": 0.0, "every_ticks": 6},
            ],
        },
        "movement": {"stroll": 0.8, "chase": 1.15, "return_home": 1.2},
    }


# ======================================================================================== build

def build(ident="sky_bell", name=MOB_NAME):
    m = Model(ident, texture=128, nature="feerico", k=2, color="free", body="floating", focus="core")
    m.glow_keys = set()          # em modo free o brilho vem de Paint(glow=True), não de âncora
    geometry(m)
    paint(m)
    halos(m)
    m.mob_json = mob_json(ident, name)
    animate(m)
    m.gait("walk", stride=WALK_STRIDE)       # sem pé no chão: blocos por ciclo informados à mão
    m.gait("run", stride=RUN_STRIDE)
    return m
