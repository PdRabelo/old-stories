"""A Mácula no Campeão Caído: veios e cristais que rompem a armadura (R1 da reforma, docs/CAMPEAO_REFORMA.md, D5).

O primeiro teste mostrou que a corrupção só existia no rosto (pixels de 1 px numa cabeça 8x8) e de longe ele era o
mesmo homem nas três fases. Aqui a Mácula ganha volume e cresce por fase:
- **cristais** (`crystal`, `cluster`): ossos `corrupt_*` presos ao corpo, escondidos por escala 0; o controlador de
  fase (`phase_keys`) os faz romper no tranco da possessão (fase 2) e no vão (fase 3);
- **veios** (`veins`): pintados por cima de todo material do homem (as três texturas de fase), partindo de uma origem
  que muda com a variante e se espalhando mais a cada fase;
- comum às variantes: a capa queima em franja violeta e a lâmina escurece a partir da guarda (fases 2 e 3).

Três variantes (VARIANTS) para o usuário escolher a direção antes de seguir:
  A "Ferida à esquerda"   continua o rosto: a Mácula desce pelo lado esquerdo (ombreira, braço, peito, têmpora)
  B "Coração rachado"     estoura do esterno através do peitoral; veios irradiam do peito
  C "Espinha e coroa"     rompe pelas costas (espinha, omoplatas, rasgando a capa) e vira coroa atrás da cabeça
"""
import math

import numpy as np

from forge.core import Paint, ramp_color, mix, shade, lab_of, to_rgb, worley3, cell_rand, smoothstep, edge_ao, face_shade

# Convenções do campeão: +Y para cima, o mob olha para −Z, +X é a DIREITA dele (o lado esquerdo dele é −X).
# (base, direção, quantos, comprimento, largura, abertura em graus, semente)
VARIANTS = {
    "A": {
        "title": "A, Ferida a esquerda",
        "origin": (-5.0, 23.5, 0.0), "radius": {1: 0.0, 2: 10.0, 3: 17.0}, "side": -1,
        2: [("arm_l", "pauldron", (-7.0, 24.0, 0.0), (-0.45, 1.0, 0.15), 4, 7.0, 2.0, 28, 1),
            ("forearm_l", "gauntlet", (-8.5, 12.5, 0.0), (-1.0, 0.25, -0.1), 2, 3.5, 1.0, 30, 2)],
        3: [("chest", "breast_l", (-2.5, 21.0, -2.5), (-0.35, 0.35, -1.0), 3, 4.5, 1.5, 35, 3),
            ("head", "temple_l", (-4.0, 29.5, 0.5), (-1.0, 0.7, 0.2), 2, 4.0, 1.0, 25, 4),
            ("chest", "spine_l", (-1.5, 21.5, 2.0), (-0.25, 0.7, 1.0), 3, 5.5, 1.5, 30, 5),
            ("arm_l", "upper_l", (-8.25, 17.75, -0.75), (-1.0, -0.25, -0.4), 2, 3.0, 1.0, 30, 6)],   # sob a lâmina
    },
    "B": {
        "title": "B, Coracao rachado",
        "origin": (0.0, 21.0, -2.5), "radius": {1: 2.5, 2: 8.0, 3: 16.0}, "side": 0,
        2: [("chest", "heart", (0.5, 21.0, -2.5), (0.05, 0.3, -1.0), 5, 5.5, 2.0, 40, 11)],
        3: [("chest", "spine_hi", (0.0, 22.5, 2.0), (0.0, 0.45, 1.0), 3, 5.0, 1.5, 30, 12),
            ("body", "spine_lo", (0.0, 16.0, 2.0), (0.0, 0.2, 1.0), 2, 4.0, 1.5, 30, 13),
            ("arm_r", "shoulder_r", (6.5, 24.0, 0.0), (0.45, 1.0, 0.0), 2, 3.5, 1.0, 25, 14),
            ("arm_l", "shoulder_l", (-6.5, 24.0, 0.0), (-0.45, 1.0, 0.0), 2, 3.5, 1.0, 25, 15),
            ("forearm_r", "grip", (7.5, 11.5, 0.0), (1.0, -0.2, 0.0), 2, 3.0, 1.0, 30, 16)],
    },
    "C": {
        "title": "C, Espinha e coroa",
        "origin": (0.0, 21.0, 2.0), "radius": {1: 2.5, 2: 9.0, 3: 16.0}, "side": 0,
        2: [("chest", "spine_1", (0.0, 23.0, 2.0), (0.0, 0.75, 1.0), 3, 7.0, 2.0, 25, 21),
            ("chest", "spine_2", (0.0, 19.5, 2.0), (0.0, 0.5, 1.0), 3, 5.5, 1.5, 25, 22),
            ("chest", "blade_r", (2.5, 22.0, 2.0), (0.6, 0.8, 0.6), 2, 5.0, 1.5, 25, 23),
            ("chest", "blade_l", (-2.5, 22.0, 2.0), (-0.6, 0.8, 0.6), 2, 5.0, 1.5, 25, 24)],
        3: [("head", "crown", (0.0, 31.0, 3.0), (0.0, 1.0, 0.75), 7, 5.5, 1.5, 70, 25),
            ("body", "spine_3", (0.0, 16.5, 2.0), (0.0, 0.3, 1.0), 2, 4.5, 1.5, 25, 26),
            ("forearm_l", "wrist_l", (-8.5, 12.5, 0.0), (-1.0, 0.2, 0.3), 2, 3.0, 1.0, 30, 27)],
    },
}

SECTIONS = ((0.40, 1.00), (0.28, 0.75), (0.20, 0.50), (0.12, 0.25))     # (fração do comprimento, da largura)


def _snap(x):
    return max(0.5, round(x * 2) / 2)


def _aim(d):
    """Rotação de repouso que leva o +Y do osso para a direção d (a mesma conta do taper_chain)."""
    d = np.asarray(d, float)
    d = d / (np.linalg.norm(d) or 1.0)
    rx = math.degrees(math.asin(max(-1.0, min(1.0, d[2]))))
    rz = math.degrees(math.atan2(-d[0], d[1]))
    return (round(rx, 3), 0.0, round(rz, 3))


def crystal(m, parent, name, base, direction, length, width, stage):
    """Um cristal: osso próprio (escala por fase) e 4 seções que afinam até a ponta; cada seção com largura ≥ 1 ganha
    uma gêmea girada 45° (seção octogonal, não caixa), deslocada em Y para as tampas não dividirem plano."""
    b = m.bone(f"corrupt_{name}", parent, tuple(base), _aim(direction))
    bx, by, bz = base
    y = by - 0.5                      # meio px enterrado no corpo: o cristal sai DE DENTRO
    prev = None
    for i, (fl, fw) in enumerate(SECTIONS):
        L = _snap(length * fl)
        w = _snap(width * fw)
        if prev is not None and w >= prev:
            w = prev - 0.5            # afina sempre: duas seções da mesma largura dividiriam as laterais (z-fight)
        if w < 0.5:
            break
        prev = w
        m.box(b, f"{b}:s{i}", (bx - w / 2, y, bz - w / 2), (bx + w / 2, y + L, bz + w / 2), "macula_crystal")
        if i == 0 and w >= 2.0 and L >= 1.0:   # gêmea a 45° só na base (nas de cima o resolvedor entrava em cascata)
            w2 = w - 0.5
            m.box(b, f"{b}:t{i}", (bx - w2 / 2, y + 0.25, bz - w2 / 2), (bx + w2 / 2, y + L - 0.25, bz + w2 / 2),
                  "macula_crystal", pivot=(bx, y, bz), rot=(0, 45, 0))
        y += L
    m.corrupt.append((b, stage))
    return b


def cluster(m, parent, name, base, direction, n, length, width, spread, stage, seed):
    """n cristais da mesma raiz: o primeiro é o maior e segue a direção; os outros abrem em leque, menores, com
    comprimento e ângulo sorteados (irregular, nunca em fila)."""
    rng = np.random.default_rng(seed)
    d0 = np.asarray(direction, float)
    d0 /= np.linalg.norm(d0)
    ref = np.array([0.0, 0.0, 1.0]) if abs(d0[2]) < 0.9 else np.array([1.0, 0.0, 0.0])
    u = np.cross(d0, ref)
    u /= np.linalg.norm(u)
    v = np.cross(d0, u)
    for i in range(n):
        if i == 0:
            d, L, w, off = d0, length, width, np.zeros(3)
        else:
            a = rng.uniform(0, 2 * math.pi)
            t = math.radians(spread) * rng.uniform(0.45, 1.0)
            d = d0 * math.cos(t) + (u * math.cos(a) + v * math.sin(a)) * math.sin(t)
            L = length * rng.uniform(0.5, 0.85)
            w = max(1.0, width * rng.uniform(0.55, 0.8))
            off = (u * math.cos(a) + v * math.sin(a)) * rng.uniform(1.0, 1.8)
        b = tuple(np.round(np.asarray(base, float) + off, 2))
        crystal(m, parent, f"{name}_{i + 1}", b, d, L, w, stage)


def corruption(m, variant):
    """A geometria da variante (cristais das fases 2 e 3)."""
    spec = VARIANTS[variant]
    m.corrupt = []
    m.corruption_variant = variant
    for stage in (2, 3):
        for (parent, name, base, d, n, L, w, spread, seed) in spec[stage]:
            # o desenho dos números é o "tamanho de caderno"; no corpo eles precisam ler de longe
            cluster(m, parent, name, base, d, n, L * 1.4, w + 0.5, spread, stage, seed)


def phase_keys(a, phase, burst=None, end=None):
    """Escala dos cristais no controlador de fase. phase: 'phase1', 'break2', 'phase2', 'break3', 'phase3'.
    burst/end: nas trocas, o instante em que os cristais da fase nova rompem (passam de 1,15 e assentam em 1)."""
    m = a.m
    for bone, stage in getattr(m, "corrupt", []):
        if phase == "phase1" or (phase in ("break2", "phase2") and stage == 3):
            a.keys(bone, "scale", {0.0: 0.0, a.length: 0.0})
        elif phase in ("phase2", "phase3") or (phase == "break3" and stage == 2):
            a.keys(bone, "scale", {0.0: 1.0, a.length: 1.0})
        else:                         # a troca em que este cristal nasce
            t0 = max(0.0, burst - 0.12)
            a.keys(bone, "scale", {0.0: 0.0, t0: 0.0, burst: 1.15, min(end, burst + 0.25): 1.0, a.length: 1.0},
                   "inout")


# ------------------------------------------------------------------------------------------------- pintura
def ramps(m):
    m.ramp("cristal", "macula", chroma=1.0, light=0.20)
    m.ramp("cristal_fundo", "macula", chroma=0.85, light=0.02)
    m.ramp("veio", "macula", chroma=0.60, light=-0.10)


def paint_crystal(m):
    @m.face_material("macula_crystal")
    def _(c):
        # posição ao longo do cristal inteiro: 0 na raiz, 1 na ponta (a seção vem do nome do cubo)
        name = c["cube"].name
        sec = int(name.rsplit(":", 1)[1][1:])
        t = np.clip((sec + c["fy"]) / len(SECTIONS), 0, 1)
        col = mix(ramp_color(c, "cristal_fundo", 0.40), ramp_color(c, "cristal", 0.62), t)
        # facetas: cada face com o seu valor (vidro lapidado), aresta mais escura
        facet = {"north": 0.06, "east": 0.16, "south": -0.04, "west": -0.12, "up": 0.22, "down": -0.2}[c["face"]]
        col = shade(col, facet)
        rim = c["edge"] < 1
        col = np.where(rim[..., None], ramp_color(c, "cristal_fundo", 0.24), col)
        # um reflexo claro numa diagonal da face (lê como vidro, não como pedra)
        streak = (~rim) & (np.abs((c["fx"] - c["fy"]) - 0.1) < 0.12) & (c["face"] in ("north", "east"))
        col = np.where(streak[..., None], ramp_color(c, "cristal", 0.85), col)
        # o miolo acende só perto da ponta, e fino (luz dentro do vidro, não lâmpada)
        glow = (~rim) & (t > 0.6) & (np.abs(c["fx"] - 0.5) < 0.3)
        col = np.where(glow[..., None], ramp_color(c, "cristal", 0.95), col)
        return Paint(rgb=to_rgb(col), glow=glow)


def _px(c):
    return {a: np.floor(c[a] + 1e-4) + 0.5 for a in ("wx", "wy", "wz")}


def vein_field(c, variant, stage):
    """(veio, núcleo aceso, mancha 0..1) em pixel de 1 px (como a skin): rachaduras finas e espaçadas partindo da origem
    da variante, mais densas perto dela e ralas na borda do alcance da fase; perto da origem a pele e o pano tomam uma
    mancha violeta suave (misturada com a cor de baixo, não um borrão)."""
    spec = VARIANTS[variant]
    R = spec["radius"].get(stage, 0.0)
    h, w = c["h"], c["w"]
    if R <= 0:
        z = np.zeros((h, w), bool)
        return z, z, np.zeros((h, w))
    q = _px(c)
    ox, oy, oz = spec["origin"]
    d = np.sqrt((q["wx"] - ox) ** 2 + (q["wy"] - oy) ** 2 * 0.8 + (q["wz"] - oz) ** 2)
    if spec["side"]:
        # a variante de um lado só: passando 2 px para o outro lado, o alcance cai rápido
        d = d + 1.6 * np.maximum(0.0, -spec["side"] * (q["wx"] - ox) - 2.0)
    f1, f2, _ = worley3(q["wx"], q["wy"] * 0.7, q["wz"], 0.17, seed=71)
    line = (f2 - f1) < 0.09
    reach = d < R * (0.8 + 0.4 * cell_rand(q["wx"], q["wy"], q["wz"], 3.0, seed=72))
    vein = line & reach
    core = vein & (d < R * 0.25) & (stage >= 3) & (cell_rand(q["wx"], q["wy"], q["wz"], 1.0, seed=73) > 0.8)
    stain = 0.45 * np.clip(1.0 - d / (R * 0.45), 0, 1) ** 1.5
    return vein, core, stain


def veins(m, variant, stage_of, skip_prefixes=("shade_", "macula_", "ribbon")):
    """Embrulha todo material do homem: a mancha mistura a cor pronta, e o veio entra por cima (mesmo alfa). stage_of()
    diz a fase da textura sendo pintada (o STATE do campeão). A fita da filha fica de fora: é a única coisa dele que a
    Mácula nunca toca."""
    for name, fn in list(m.face_paints.items()):
        if name.startswith(skip_prefixes):
            continue

        def wrapped(c, fn=fn, name=name):
            res = fn(c)
            paints = [res] if isinstance(res, Paint) else list(res)
            # o rosto tem a própria possessão pintada (FACES do campeão) e o cabelo não leva veio
            if name.startswith("hair") or (name == "face" and c["face"] == "north"):
                return paints
            stage = stage_of()
            vein, core, stain = vein_field(c, variant, stage)
            if not vein.any() and not stain.any():
                return paints
            alpha = paints[0].alpha
            h, w = c["h"], c["w"]
            target = np.broadcast_to(to_rgb(ramp_color(c, "veio", 0.30)), (h, w, 3)).astype(float)
            out = []
            for p in paints:
                if p.rgb is not None and stain.any():
                    base = np.broadcast_to(np.asarray(p.rgb, float), (h, w, 3))
                    p = p._replace(rgb=base * (1 - stain[..., None]) + target * stain[..., None])
                out.append(p)
            col = np.broadcast_to(ramp_color(c, "veio", 0.18), (h, w, 3)).copy()
            col = np.where(core[..., None], ramp_color(c, "cristal", 0.75), col)
            col = shade(col, face_shade(c, 0.05, -0.14))
            op = np.ones((h, w), bool) if alpha is None else np.broadcast_to(np.asarray(alpha, float), (h, w)) >= 0.5
            mask = vein & op
            return out + [Paint(rgb=to_rgb(col), mask=mask, glow=core & mask, alpha=alpha)]
        m.face_paints[name] = wrapped
