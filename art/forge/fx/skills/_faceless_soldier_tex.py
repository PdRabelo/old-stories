"""As texturas de `faceless_soldier`. No soldado tudo é RETO: foi uma reta que o matou. As manchas do chão são riscos de cinza na
direção do golpe (deitados para a frente na machadada, em arco de lado na ceifa), o rastro da alabarda é pincel seco de cinza e a
rachadura é uma linha só. Mapas de chão em blocos, a frente dele para +x. Não é um efeito e não se instala sozinho."""
from __future__ import annotations

import math

import numpy as np
from PIL import Image, ImageDraw

from forge.fx.skills import _shade_blows_tex as ST
from forge.fx.skills import champion_iai as CI
from forge.fx.skills import champion_rites as CR
from forge.fx.skills import champion_strikes as CS

PX = 24
BONE = "#efe6dc"                      # o osso do elmo: a borda clara dele (a da sombra é violeta)
ASHEN = "#b9afb6"


def _bone(core, halo):
    """O fio dele: osso no meio, cinza rosada em volta. Aditivo."""
    v = np.clip(core[..., None] * CI._rgb(BONE) + (np.clip(halo, 0, 1) * (1 - core))[..., None] * CI._rgb("#7d6f86"), 0, 1)
    return CS._rgba(v, np.ones_like(core))


def _strokes(half, strokes, over=3):
    """Riscos retos: (x0, z0, x1, z1, largura no meio, em blocos). Cada um afina nas duas pontas."""
    n = int(round(half * 2 * PX))
    s = n * over
    px, c = s / (2 * half), s / 2
    img = Image.new("L", (s, s), 0)
    d = ImageDraw.Draw(img)
    for x0, z0, x1, z1, w in strokes:
        dx, dz = x1 - x0, z1 - z0
        ln = max(1e-6, math.hypot(dx, dz))
        nx, nz = -dz / ln * w / 2, dx / ln * w / 2
        k = 0.4
        mx, mz = x0 + dx * k, z0 + dz * k
        d.polygon([(c + x * px, c + z * px) for x, z in ((x0, z0), (mx + nx, mz + nz), (x1, z1), (mx - nx, mz - nz))], fill=255)
    return np.asarray(img.resize((n, n), Image.LANCZOS), np.float32) / 255


def _wedge(half, reach, arc, r0=0.3):
    """A área exata do golpe (máscara) e a distância até a borda dela, em blocos."""
    n, xs, zs = ST._grid(half, PX)
    r, a = np.hypot(xs, zs), np.arctan2(zs, xs)
    lim = math.radians(arc / 2)
    side = np.where(np.abs(a) < math.pi / 2, r * np.sin(np.clip(lim - np.abs(a), -1.5, 1.5)), -1.0) if arc < 180 else np.full_like(r, 9.0)
    if arc > 150:
        side = r * (lim - np.abs(a))
    inside = np.minimum(np.minimum(reach - r, r - r0), side)
    return xs, zs, r, a, inside


def _zone(half, reach, arc, strokes, seed, limit_w=0.045):
    """-> (a mancha: fuligem rala + riscos fortes; o aceso: os riscos por dentro + a borda exata, quebrada em traços retos)."""
    n = int(round(half * 2 * PX))
    xs, zs, r, a, d = _wedge(half, reach, arc)
    nz = CS._noise2(n, n, seed, 9)
    v = _strokes(half, strokes)
    area = np.clip(d / 0.10 + 0.5, 0, 1)
    soot = area * (0.50 + 0.22 * nz)
    dark = np.clip(np.maximum(soot, v * area * 0.98), 0, 1)
    # a borda: linha fina no limite, com falhas curtas, mais forte na frente (o alcance) que nos lados
    edge = np.clip(1.25 - np.abs(d - limit_w) / limit_w, 0, 1)
    gaps = np.clip((CS._noise2(n, n, seed + 1, 5) - 0.34) / 0.10, 0, 1)
    far = np.clip((r / reach - 0.42) / 0.45, 0, 1)                     # junto do corpo dele a borda some: não é um desenho de régua
    edge = edge * np.clip(0.2 + 0.8 * gaps, 0, 1) * far
    top = np.vstack([np.zeros((1, n)), v[:-1]])
    lit = np.clip(v - top, 0, 1) * area * np.clip(0.25 + 0.75 * r / reach, 0, 1)
    return CS._rgba(np.ones((n, n, 3)), dark), _bone(edge, 0.25 * edge), _bone(lit * 0.75, 0.55 * lit + 0.05 * v * area)


def chop_strokes(reach, arc, seed=3):
    """Riscos compridos deitados na direção do cabo, mais cheios no meio: a pancada desce por ali."""
    rng = np.random.default_rng(seed)
    out = [(0.35, 0.0, reach * 0.985, 0.0, 0.15)]
    t = math.tan(math.radians(arc / 2)) * 0.96
    for _ in range(46):
        x1 = reach * rng.uniform(0.45, 0.97)
        z = rng.normal(0, 0.45) * x1 * t
        if abs(z) > x1 * t or math.hypot(x1, z) > reach:
            continue
        x0 = max(0.36, abs(z) / t, x1 - rng.uniform(0.35, 1.3))
        if x1 - x0 > 0.12:
            out.append((x0, z, x1, z, rng.uniform(0.03, 0.085)))
    return out


def reap_strokes(reach, arc, seed=5):
    """Cordas retas deitadas em leque, como o rastro da foice no restolho: cada uma atravessa um pedaço do arco, da direita dele (a
    raiz grossa) para a esquerda (a ponta)."""
    rng = np.random.default_rng(seed)
    lim = math.radians(arc / 2) * 0.99
    out = []
    for r in np.arange(0.6, reach, 0.2):
        a = lim
        while a > -lim:
            step = rng.uniform(0.28, 0.62) * min(1.5, 1.5 / r)
            b = max(-lim, a - step)
            q = min(reach * 0.99, r + rng.uniform(-0.05, 0.05))
            # o raio encolhe do começo ao fim: a corda entra
            out.append((q * math.cos(a), q * math.sin(a), 0.985 * q * math.cos(b), 0.985 * q * math.sin(b), rng.uniform(0.06, 0.15)))
            a = b - rng.uniform(0.02, 0.12)
    return out


def split_map(half, reach, seed=9):
    """A rachadura da machadada: uma reta só, da frente dos pés ao alcance, com farpas curtas que saem para os dois lados."""
    rng = np.random.default_rng(seed)
    s = [(0.5, 0.0, reach * 0.99, 0.0, 0.13), (0.8, 0.02, reach * 0.8, -0.01, 0.17)]
    for _ in range(15):
        x = rng.uniform(0.8, reach * 0.95)
        side = rng.choice([-1, 1])
        ln = rng.uniform(0.18, 0.62) * (1 - 0.45 * abs(x - 1.7))
        a = math.radians(rng.uniform(18, 48))
        s.append((x, 0.0, x + ln * math.cos(a), side * ln * math.sin(a), rng.uniform(0.045, 0.08)))
    return _strokes(half, s)


def trail(w=48, h=48, seed=21):
    """O rastro da alabarda (u do cabo à ponta, v na idade): pincel seco de cinza, cheio perto da ponta, falhado para dentro. Volta duas:
    o corpo e o fio."""
    rng = np.random.default_rng(seed)
    v = ((np.arange(h) + 0.5) / h)[:, None]
    rows = np.interp(np.arange(w), np.arange(0, w + 2, 2), rng.uniform(0, 1, w // 2 + 1))
    u = (np.arange(w) + 0.5) / w
    full = np.clip(0.15 + 1.1 * u ** 1.4, 0, 1)
    ln = np.clip(full * (0.45 + 0.75 * rows), 0, 1.1)                # até que idade cada risco dura
    a = np.clip((ln[None, :] - v) / 0.12, 0, 1) * np.clip(0.35 + 0.75 * rows[None, :], 0, 1) * full[None, :]
    a *= np.clip(np.minimum(u / 0.08, (1 - u) / 0.04 + 0.4), 0, 1)[None, :]
    edge = np.clip(1 - np.abs(u - 0.93) / 0.07, 0, 1)[None, :] * np.clip(1 - v * 1.1, 0, 1)
    return CS._rgba(np.ones((h, w, 3)), a), _bone(edge, 0.5 * edge)


def heap(half=1.5, seed=33):
    """O montinho de cinza que fica: duas manchas alongadas (as duas metades), claras no miolo, de beira comida pelo vento."""
    n, xs, zs = ST._grid(half, PX)
    nz = CS._noise2(n, n, seed, 7) * 0.6 + CS._noise2(n, n, seed + 1, 3) * 0.4
    d1 = np.hypot(xs / 0.62, zs / 0.50)
    x, z = xs + 0.05, zs - 0.80
    c, s = math.cos(0.5), math.sin(0.5)
    d2 = np.hypot((x * c + z * s) / 0.40, (-x * s + z * c) / 0.66)
    d = np.minimum(d1, d2)
    rng = np.random.default_rng(seed)
    grain = rng.random((n, n))
    a = np.clip((1.12 - d - 1.1 * (nz - 0.5)) / 0.30, 0, 1)
    a = np.where(a > 0.72, a, np.where(grain < a * 1.1, 0.85, 0.0))      # a beira é grão solto, não névoa
    tone = np.clip(0.50 + 0.40 * (1 - d) + 0.45 * (nz - 0.5) + 0.22 * (grain - 0.5), 0.28, 1.0)
    rgb = tone[..., None] * CI._rgb("#cfc6cb")
    return CS._rgba(rgb, a * 0.92)


def grave(half=1.4, seed=17):
    """A cova: um rasgo de lado a lado (a direção do corte), de beiras quebradas em retas, com três ou quatro rachaduras retas saindo dele."""
    rng = np.random.default_rng(seed)
    n = int(round(half * 2 * PX))

    def outline(grow):
        zs = np.linspace(-0.62 - grow, 0.62 + grow, 11)
        w = 0.36 * np.clip(1 - (zs / (0.66 + grow)) ** 2, 0, 1) ** 0.5 + grow
        r2 = np.random.default_rng(seed)
        a = [(w[i] * r2.uniform(0.7, 1.15), zs[i]) for i in range(11)]
        b = [(-w[i] * r2.uniform(0.7, 1.15), zs[i]) for i in range(10, -1, -1)]
        return a + b
    s = n * 3
    px, c = s / (2 * half), s / 2

    def fill(grow):
        img = Image.new("L", (s, s), 0)
        ImageDraw.Draw(img).polygon([(c + x * px, c + z * px) for x, z in outline(grow)], fill=255)
        return np.asarray(img.resize((n, n), Image.LANCZOS), np.float32) / 255
    cracks = []
    for a in (0.35, 1.15, 2.0, 2.75, 3.6, 4.5, 5.4):
        a += rng.uniform(-0.15, 0.15)
        r0, r1 = 0.22, rng.uniform(0.7, 1.25)
        cracks.append((r0 * math.cos(a), r0 * math.sin(a), r1 * math.cos(a), r1 * math.sin(a), rng.uniform(0.07, 0.12)))
    hole, lines = fill(0.0), _strokes(half, cracks)
    dark = np.maximum(hole, lines * 0.95)
    rim = np.clip(hole - fill(-0.05), 0, 1)
    return CS._rgba(np.ones((n, n, 3)), dark), CI._razor(rim * 0.8, 0.6 * rim)


def world_textures(K, margin):
    out = {}
    for k, strokes in (("chop", chop_strokes), ("reap", reap_strokes)):
        reach, arc = K[k]["reach"], K[k]["arc"]
        dark, limit, lit = _zone(reach * margin, reach, arc, strokes(reach, arc), {"chop": 41, "reap": 43}[k])
        out[f"fx/soldier_{k}"], out[f"fx/soldier_{k}_limit"], out[f"fx/soldier_{k}_lit"] = dark, limit, lit
    out.update(CR._crack_pair("soldier_split", split_map(K["chop"]["reach"] * margin, K["chop"]["reach"])))
    out["fx/soldier_trail"], out["fx/soldier_trail_edge"] = trail()
    out["fx/soldier_heap"] = heap()
    out["fx/soldier_grave"], out["fx/soldier_grave_rim"] = grave()
    return out
