"""As texturas de `shade_blows`: as sombras que se arrastam no chão (uma forma por golpe, com a borda exata do alcance), o talho do
Eco, o pano da varrida e o fio da lâmina. Mapas de chão em blocos, a frente dela para +x. Só este módulo é usado pelo `shade_blows`; não é um
efeito e não se instala sozinho."""
from __future__ import annotations

import math

import numpy as np
from PIL import Image, ImageDraw

from forge.fx.skills import champion_iai as CI
from forge.fx.skills import champion_rites as CR
from forge.fx.skills import champion_strikes as CS

PX = 24                      # texels por bloco no chão
OVER = 3


def _grid(half, px=PX):
    n = int(round(half * 2 * px))
    ax = ((np.arange(n) + 0.5) / n - 0.5) * 2 * half
    return n, *np.meshgrid(ax, ax)


def _draw(n, half, polys, shift=0.0, polar=True, discs=()):
    """Polígonos (ângulo, raio) ou (x, z) em blocos -> máscara. `shift`: desloca de lado (blocos), para achar o fio de um lado só."""
    s = n * OVER
    px, c = s / (2 * half), s / 2
    img = Image.new("L", (s, s), 0)
    d = ImageDraw.Draw(img)
    for p, q in polys:
        if polar:
            p = p + shift / np.maximum(q, 0.3)
            xs, zs = np.cos(p) * q, np.sin(p) * q
        else:
            xs, zs = np.asarray(p) + shift, np.asarray(q)
        d.polygon([(c + x * px, c + z * px) for x, z in zip(xs, zs)], fill=255)
    for r in discs:
        d.ellipse([c - r * px, c - r * px, c + r * px, c + r * px], fill=255)
    return np.asarray(img.resize((n, n), Image.LANCZOS), np.float32) / 255


def _lit(n, half, polys, polar=True, discs=()):
    """-> (máscara, fio do lado da luz, fio do outro lado)."""
    v = _draw(n, half, polys, 0.0, polar, discs)
    return v, np.clip(v - _draw(n, half, polys, 0.045, polar, discs), 0, 1), np.clip(v - _draw(n, half, polys, -0.03, polar, discs), 0, 1)


def _pair(name, v, lit, dim):
    """-> a sombra (com um texel a mais de borda macia) e o fio aceso dela; a ponta acende mais que a raiz."""
    ax = np.linspace(-1, 1, v.shape[0])
    far = np.clip(0.35 + 0.9 * np.hypot(*np.meshgrid(ax, ax)), 0, 1)
    return {f"fx/{name}": CS._rgba(np.ones((*v.shape, 3)), np.clip(CI._spread(v, 1), 0, 1)),
            f"fx/{name}_edge": CI._razor(np.clip(lit * 1.3, 0, 1) * far, np.clip(0.8 * lit + 0.45 * dim, 0, 1) * far)}


def tongues(half, reach, arc, n, base, lean, seed, short=(0.55, 0.85), long_=(0.9, 1.0), r0=0.28, curl=0.0):
    """Línguas de sombra: cada uma sai de perto do meio, afina e se curva para o mesmo lado (o do movimento)."""
    rng = np.random.default_rng(seed)
    lim = math.radians(arc) / 2 - 0.02
    step = math.radians(arc) / n
    polys = []
    for i in range(n):
        tip = reach * (rng.uniform(*long_) if (i % 2 == 0 or i == n - 1) else rng.uniform(*short))
        a = -math.radians(arc) / 2 + step * (i + 0.5) + rng.uniform(-0.12, 0.12) * step
        r = np.linspace(r0, tip, 20)
        q = (r - r0) / (tip - r0)
        mid = a + lean * rng.uniform(0.6, 1.3) * q ** 1.4 + curl * np.sin(q * math.pi) * (1 if i % 2 else -1)
        hw = base * rng.uniform(0.75, 1.25) * (1 - q ** 1.7) * (0.8 + 0.35 * np.sin(q * 9 + rng.uniform(0, 6)) * (1 - q)) / np.maximum(r, 0.35)
        lo, hi = mid - hw, mid + hw
        if arc < 360:                                                  # nada passa do arco do golpe: o que fica livre é livre mesmo
            lo, hi = np.clip(lo, -lim, lim), np.clip(hi, -lim, lim)
        polys.append((np.concatenate([lo, hi[::-1]]), np.concatenate([r, r[::-1]])))
    m = int(round(half * 2 * PX))
    return _lit(m, half, polys, discs=(r0 * 1.25,))


def fingers(half, reach):
    """Quatro dedos: raiz na mão, nós marcados, a ponta virando para dentro como garra."""
    polys = []
    for deg, tip, w, hook in ((-24, 0.93, 0.15, 0.13), (-9, 1.0, 0.17, 0.05), (8, 0.98, 0.17, -0.06), (24, 0.9, 0.14, -0.14)):
        q = np.linspace(0, 1, 28)
        r = 0.35 + (reach * tip - 0.35) * q
        a = math.radians(deg) * np.clip(0.35 + 0.9 * q, 0, 1.12) + hook * np.clip((q - 0.62) / 0.38, 0, 1) ** 1.6 + 0.035 * np.sin(q * 7.5 + deg)
        joint = 1 + 0.45 * (np.exp(-((q - 0.36) / 0.045) ** 2) + np.exp(-((q - 0.66) / 0.04) ** 2))
        hw = w * (1 - q ** 2.6) * (1 - 0.35 * q) * joint / r
        polys.append((np.concatenate([a - hw, (a + hw)[::-1]]), np.concatenate([r, r[::-1]])))
    palm = np.array([(-0.1, -0.2), (0.5, -0.42), (0.85, -0.2), (0.9, 0.18), (0.5, 0.42), (-0.1, 0.2)])
    polys.append((np.arctan2(palm[:, 1], palm[:, 0]), np.hypot(palm[:, 0], palm[:, 1])))
    return _lit(int(round(half * 2 * PX)), half, polys)


def limit(half, reach, arc, seed):
    """A borda do golpe: um arco fino e falhado no alcance, e as duas laterais, que somem para o meio."""
    rng = np.random.default_rng(seed)
    n, x, z = _grid(half)
    r, a = np.hypot(x, z), np.degrees(np.arctan2(z, x))
    px = 2 * half / n
    knots = rng.uniform(0, 1, 48)
    nz = np.interp((a + 180) / 360 * 48, np.arange(49), np.r_[knots, knots[:1]])
    inside = np.abs(a) <= arc / 2
    line = np.clip(1.4 - np.abs(r - reach) / (0.8 * px), 0, 1) * inside * np.clip(0.35 + 1.1 * nz, 0, 1)
    glow = np.clip(1 - np.abs(r - reach + 0.08) / 0.2, 0, 1) ** 2 * inside * 0.55
    if arc < 360:
        for side in (-1, 1):
            t = math.radians(arc / 2) * side
            along, off = x * math.cos(t) + z * math.sin(t), -x * math.sin(t) + z * math.cos(t)
            ray = (along > 0.3) & (along < reach)
            k = np.clip(along / reach, 0, 1) ** 1.5 * ray
            line = np.maximum(line, np.clip(1.4 - np.abs(off) / (0.8 * px), 0, 1) * k * 0.8)
            glow = np.maximum(glow, np.clip(1 - np.abs(off) / 0.14, 0, 1) ** 2 * k * 0.4)
    return CI._razor(line, glow)


def jaws(half, reach, shut, seed=5):
    """Uma boca redonda no chão, a gengiva comida e os dentes para dentro (aberta) ou cruzados no meio (fechada)."""
    rng = np.random.default_rng(seed)
    cx, rad = reach * 0.56, reach * 0.42
    polys = []
    t = np.linspace(0, math.tau, 73)
    wob = 1 + 0.05 * np.sin(5 * t + 1) + 0.03 * np.sin(11 * t)
    for a0, a1 in ((0.12, math.pi - 0.12), (math.pi + 0.12, math.tau - 0.12)):          # dois maxilares, com o canto da boca aberto
        s = (t >= a0) & (t <= a1)
        o, i = rad * wob[s], rad * (wob[s] - 0.17 - 0.04 * np.sin(7 * t[s]))
        polys.append((np.concatenate([cx + np.cos(t[s]) * o, (cx + np.cos(t[s]) * i)[::-1]]),
                      np.concatenate([np.sin(t[s]) * o, (np.sin(t[s]) * i)[::-1]])))
    for side in (0, 1):
        for k in range(6):
            a = math.pi * side + 0.36 + (math.pi - 0.72) * (k + (0.5 if side else 0.0) * 0.5) / 5.25
            w = 0.2 * rng.uniform(0.85, 1.15)
            root = np.array([math.cos(a), math.sin(a)]) * rad * 0.92
            # os dentes descem em pé (para o eixo da boca), não para o centro: é maxilar, não ralo
            tip = np.array([root[0] * 0.8, (-0.22 if shut else 0.42) * root[1]]) * np.array([1.0, rng.uniform(0.9, 1.1)])
            along = np.array([-math.sin(a), math.cos(a)]) * w
            mid = root + (tip - root) * 0.5
            tooth = np.array([root - along, mid - along * 0.55, tip, mid + along * 0.4, root + along])
            polys.append((cx + tooth[:, 0], tooth[:, 1]))
    return _lit(int(round(half * 2 * 32)), half, polys, polar=False)


def gash(half=2.1):
    """O talho do Eco: uma foice deitada, atravessada na frente, a barriga para longe dele; borda de pedra lascada."""
    rng = np.random.default_rng(41)
    n, x, z = _grid(half, 32)
    c0, rad, open_ = -2.3, 2.35, math.radians(39)                      # o centro da varrida: ela está a uns 2,3 blocos
    r, a = np.hypot(x - c0, z), np.arctan2(z, x - c0)
    q = np.clip(np.abs(a) / open_, 0, 1)
    off = r - rad + 0.1 * q
    wide = 0.30 * (1 - q ** 2.2) + 0.09 * (CS._noise2(n, n, 61, 7) - 0.5) * (1 - q)
    v = np.clip((wide - np.abs(off)) / 0.05 + 0.5, 0, 1) * (np.abs(a) < open_)
    edge = np.clip((off - wide * 0.55) / 0.08, 0, 1) * v               # o gume é a borda de fora
    s = n * OVER
    img = Image.new("L", (s, s), 0)
    d = ImageDraw.Draw(img)
    for ang in np.linspace(-0.55, 0.55, 8):                            # lascas curtas saindo do talho
        bx, bz = c0 + rad * math.cos(ang), rad * math.sin(ang)
        for turn in (0, math.pi):
            b, far = ang + turn + rng.normal(0, 0.5), rng.uniform(0.25, 0.75)
            pts = [(bx + math.cos(b + rng.normal(0, 0.15)) * t * far, bz + math.sin(b + rng.normal(0, 0.15)) * t * far) for t in (0, 0.4, 0.75, 1)]
            pts = [((px / (2 * half) + 0.5) * s, (pz / (2 * half) + 0.5) * s) for px, pz in pts]
            for k in range(3):
                d.line(pts[k:k + 2], fill=255, width=max(1, int((3 - k) * 0.02 / (2 * half) * s)))
    cr = np.asarray(img.resize((n, n), Image.LANCZOS), np.float32) / 255
    return np.maximum(v, 0.9 * cr), np.clip(edge + 0.55 * cr * (1 - v), 0, 1), 0.35 * v * (1 - edge)


def lash(w=384, h=64):
    """O pano da varrida (u em volta, v = 0 em cima): seis tiras rasgadas, cada uma com a sua cabeça em ponta, umas na frente das outras; a
    cauda se desfia e tem buracos."""
    u, v = (np.arange(w) + 0.5) / w, ((np.arange(h) + 0.5) / h)[:, None]
    rng = np.random.default_rng(67)
    body, lit = np.zeros((h, w)), np.zeros((h, w))
    nz = CS._noise2(h, w, 73, 6)
    for i, (late, ln) in enumerate(((0.05, 0.40), (0.0, 0.52), (0.09, 0.34), (0.03, 0.58), (0.12, 0.30), (0.07, 0.44))):
        back = (0.5 - late - u[None, :]) % 1.0                         # 0 na cabeça da tira, cresce para trás
        q = back / ln
        c0 = 0.10 + 0.16 * i + rng.uniform(-0.02, 0.02) + (0.02 + 0.05 * q) * np.sin(back * 34 + 2.1 * i)
        wd = (0.10 - 0.012 * i) * np.clip(back / 0.05, 0, 1) ** 0.7 * np.clip(1 - q, 0, 1) ** 0.55
        k = np.clip((wd - np.abs(v - c0)) / 0.022 + 0.4, 0, 1) * (back < ln) * (wd > 0.004)
        k = k * np.clip((nz - 0.12 - 0.45 * np.clip(q, 0, 1)) / 0.1 + 1.0, 0, 1)
        rim = np.clip(1 - np.abs(v - c0 + wd * 0.85) / 0.02, 0, 1) * k * np.clip(1 - q * 1.5, 0, 1)
        body, lit = np.maximum(body, k), np.maximum(lit, rim)
    return CS._rgba(np.ones((h, w, 3)), body), CI._razor(lit * 0.9, 0.6 * lit + 0.04 * body)


def shell(w=96, h=24):
    """A casca de ar do grito: véu mais denso na borda de fora, com falhas (u em volta, v = 0 fora)."""
    v = ((np.arange(h) + 0.5) / h)[:, None]
    gaps = np.interp(np.arange(w), np.arange(0, w + 3, 3), np.random.default_rng(3).uniform(0.35, 1, w // 3 + 1))[None, :]
    return CS._rgba(np.ones((h, w, 3)), np.clip(1.2 * (1 - v) ** 1.6 * (0.55 + 0.45 * CS._noise2(h, w, 87, 4)) * gaps, 0, 1))


def howl(w=256, h=48):
    """A coroa do grito em polar (v = 0 fora): lascas deitadas, desiguais, que apontam para fora; a ponta acende."""
    rng = np.random.default_rng(101)
    s = OVER
    img = Image.new("L", (w * s, h * s), 0)
    tip = Image.new("L", (w * s, h * s), 0)
    d, dt = ImageDraw.Draw(img), ImageDraw.Draw(tip)
    x = 0.0
    while x < w:
        wide = rng.uniform(3, 9)
        far = rng.choice([rng.uniform(0.0, 0.08), rng.uniform(0.15, 0.4), rng.uniform(0.45, 0.65)])     # 0 = chega na borda
        root = min(1.0, far + rng.uniform(0.3, 0.75))
        lean = rng.uniform(-3, 3)
        for off in (-w, 0, w):
            c = x + wide / 2 + off
            d.polygon([((c + lean) * s, far * h * s), ((c + wide / 2) * s, (far + 0.35 * (root - far)) * h * s), (c * s, root * h * s),
                       ((c - wide / 2) * s, (far + 0.45 * (root - far)) * h * s)], fill=255)
            dt.line([((c + lean) * s, far * h * s), ((c - wide / 2) * s, (far + 0.45 * (root - far)) * h * s)], fill=255, width=max(2, int(1.1 * s)))
        x += wide * rng.uniform(0.6, 1.5)
    v, t = (np.asarray(i.resize((w, h), Image.LANCZOS), np.float32) / 255 for i in (img, tip))
    out = 1 - (np.arange(h) + 0.5)[:, None] / h
    return CS._rgba(np.ones((h, w, 3)), v), CI._razor(np.clip(t * 1.2, 0, 1) * np.clip(out * 1.4, 0.2, 1), 0.7 * t + 0.12 * v)


def gale(w=192, h=64):
    """A frente do grito, em pé: riscos de ar que correm deitados, mais densos embaixo, comidos em cima."""
    rng = np.random.default_rng(113)
    v = np.zeros((h, w))
    for _ in range(46):
        y, x, ln, th = rng.uniform(2, h - 2), rng.uniform(0, w), rng.uniform(18, 80), rng.uniform(0.7, 2.6)
        dx = (np.arange(w) - x + w / 2) % w - w / 2
        yy = y + 1.6 * np.sin(np.arange(w) / w * math.tau * 3 + x)
        k = np.clip(1 - np.abs(dx) / ln, 0, 1) ** 0.6
        v = np.maximum(v, np.clip(th * k - np.abs(np.arange(h)[:, None] - yy[None, :]) + 0.5, 0, 1) * (0.55 + 0.45 * k))
    up = (np.arange(h) + 0.5)[:, None] / h                             # 0 em cima
    veil = np.clip(up, 0, 1) ** 1.3 * (0.35 + 0.35 * CS._noise2(h, w, 97, 5))
    a = np.maximum(v * np.clip(up * 2.2, 0, 1), veil)
    top = np.vstack([np.zeros((1, w)), v[:-1]])
    lit = np.clip(v - top, 0, 1) * np.clip(up * 1.6, 0, 1)
    return CS._rgba(np.ones((h, w, 3)), a), CI._razor(lit * 0.75, 0.6 * lit)


def strap(w=96, h=16):
    """Tira de pano que aperta: beiras comidas, dobras, um fio claro em cima."""
    u, v = (np.arange(w) + 0.5) / w, ((np.arange(h) + 0.5) / h)[:, None]
    nz = CS._noise2(h, w, 91, 5)
    top = 0.12 + 0.10 * np.sin(u * math.tau * 2 + 0.6)[None, :] + 0.12 * nz
    low = 0.86 - 0.12 * np.sin(u * math.tau * 3)[None, :] - 0.16 * nz
    a = np.clip((v - top) / 0.05 + 0.5, 0, 1) * np.clip((low - v) / 0.05 + 0.5, 0, 1)
    edge = np.clip(1 - np.abs(v - top) / 0.09, 0, 1) * (0.5 + 0.5 * nz)
    return CS._rgba(np.ones((h, w, 3)), a), CI._razor(edge * 0.8, 0.6 * edge)


def wire(w=64, h=12):
    """O fio da lâmina acesa (u do punho à ponta, v na largura) e o escuro em volta dele."""
    v = np.abs((np.arange(h) + 0.5)[:, None] / h * 2 - 1)
    u = (np.arange(w) + 0.5)[None, :] / w
    ends = np.clip(np.minimum(u / 0.12, (1 - u) / 0.05), 0, 1)
    return (CI._razor(np.clip(1 - v / 0.28, 0, 1) * ends, (1 - v) ** 1.8 * ends * 0.8),
            CS._rgba(np.ones((h, w, 3)), (1 - v) ** 1.2 * ends * 0.9))


def fan_cracks(half, reach, arc):
    rng = np.random.default_rng(29)
    lim = math.radians(arc / 2) * 0.92

    def draw(d, px, c):
        for a in np.linspace(-lim, lim, 11):
            CI._jagged(d, rng, a + rng.normal(0, 0.04), rng.uniform(0.5, 1.0), reach * rng.uniform(0.72, 0.99), rng.uniform(0.05, 0.12), px, c)
    return CR._map(int(round(half * 2 * PX)), half, draw)


def world_textures(K, margin):
    out = {}
    size = {k: (K[k]["reach"] * margin, K[k]["reach"], K[k]["arc"]) for k in ("cleave", "claw", "scream", "sweep", "bite")}
    out.update(_pair("shade_cleave", *tongues(*size["cleave"], 9, 0.34, 0.3, 11)))
    out.update(_pair("shade_claw", *fingers(*size["claw"][:2])))
    out.update(_pair("shade_scream", *tongues(*size["scream"], 26, 0.26, 0.1, 19, r0=0.5, curl=0.05)))
    out.update(_pair("shade_sweep", *tongues(*size["sweep"], 15, 0.27, -0.62, 23, r0=0.4)))
    for k, seed in (("cleave", 3), ("claw", 5), ("scream", 7), ("sweep", 9), ("bite", 11)):
        out[f"fx/shade_{k}_limit"] = limit(*size[k], seed)
    for name, shut in (("open", False), ("shut", True)):
        out.update(_pair(f"shade_bite_{name}", *jaws(*size["bite"][:2], shut)))
    out.update(_pair("shade_gash", *gash()))
    out["fx/shade_lash"], out["fx/shade_lash_edge"] = lash()
    out["fx/shade_wire"], out["fx/shade_wire_dark"] = wire()
    out["fx/shade_shell"] = shell()
    out["fx/shade_howl"], out["fx/shade_howl_edge"] = howl()
    out["fx/shade_gale"], out["fx/shade_gale_edge"] = gale()
    out["fx/shade_strap"], out["fx/shade_strap_edge"] = strap()
    out.update(CR._crack_pair("shade_cracks", fan_cracks(*size["cleave"])))
    return out
