"""As texturas de `shade_blows`: as sombras que se arrastam no chão (uma forma por golpe, com a borda exata do alcance), o talho do
Eco, o pano da varrida e o fio da lâmina. Mapas de chão em blocos, a frente dela para +x. Só este módulo é usado pelo `shade_blows`; não é um
efeito e não se instala sozinho."""
from __future__ import annotations

import math

import numpy as np
from PIL import Image, ImageDraw

from forge.fx.skills import _ink as INK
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


def bite_dark(w=128, h=72):
    """A boca que fecha em volta de quem foi mordido, em dois quadros: quase fechada e já abrindo. Escuro mole que vem de cima e de baixo,
    comido na beira; nada de dente desenhado na tela."""
    y, x = np.mgrid[0:h, 0:w]
    y, x = y / (h - 1) * 2 - 1, x / (w - 1) * 2 - 1
    nz = CS._noise2(h, w, 131, 9) * 0.6 + CS._noise2(h, w, 137, 4) * 0.4
    out = {}
    for i, gap in enumerate((0.30, 0.62)):
        lip = gap * np.clip(1 - np.abs(x) ** 2.4, 0, 1) + 0.16 * (nz - 0.5) + 0.05 * x * (1 - 2 * i)
        a = np.clip((np.abs(y - 0.04) - lip) / (0.16 + 0.2 * i), 0, 1)
        a = a * a * (3 - 2 * a)
        rim = np.clip(1 - np.abs(np.abs(y - 0.04) - lip - 0.05) / 0.07, 0, 1) * (0.5 + 0.5 * nz)
        rgb = np.array([0.035, 0.015, 0.05]) + np.array([0.42, 0.2, 0.62]) * (0.55 * rim)[..., None]
        out[f"fx/bite_dark_{i}"] = CS._rgba(rgb, np.clip(a * (0.97 - 0.12 * i) + 0.25 * rim, 0, 1))
    return out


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


def hum(half, reach, k):
    """A onda parada do fôlego: anéis de poeira tremida, mais juntos perto dela, cada um torto e com falhas; `k` = um dos dois tempos."""
    n, x, z = _grid(half)
    r, a = np.hypot(x, z), np.arctan2(z, x)
    nz = CS._noise2(n, n, 151 + k, 14)
    wob = 0.10 * np.sin(5 * a + 1.3 * k) + 0.07 * np.sin(9 * a - 2 * k) + 0.16 * (nz - 0.5)
    q = np.clip(r / reach, 0, 1.2)
    phase = (q ** 0.75) * 6.5 + wob * 1.6 + 0.5 * k
    wave = 0.5 + 0.5 * np.cos(phase * math.tau)
    band = np.clip((wave - 0.40 - 0.2 * q) / 0.42, 0, 1)
    gaps = np.clip((CS._noise2(n, n, 157 + k, 9) - 0.18) / 0.25, 0, 1)
    v = band * gaps * np.clip((1.0 - q) / 0.05, 0, 1) * np.clip((q - 0.06) / 0.08, 0, 1)
    v = np.maximum(v, 0.55 * np.clip(1 - q / 0.32, 0, 1) ** 1.2)
    lit = np.clip(v - np.roll(np.roll(v, 1, 0), 1, 1), 0, 1) * np.clip(0.25 + q, 0, 1)
    return v, lit, 0.4 * lit


def wire(w=64, h=12):
    """O fio da lâmina acesa (u do punho à ponta, v na largura) e o escuro em volta dele."""
    v = np.abs((np.arange(h) + 0.5)[:, None] / h * 2 - 1)
    u = (np.arange(w) + 0.5)[None, :] / w
    ends = np.clip(np.minimum(u / 0.12, (1 - u) / 0.05), 0, 1)
    return (CI._razor(np.clip(1 - v / 0.28, 0, 1) * ends, (1 - v) ** 1.8 * ends * 0.8),
            CS._rgba(np.ones((h, w, 3)), (1 - v) ** 1.2 * ends * 0.9))


def cast(half, reach):
    """A sombra projetada da espada erguida: a mesma lâmina que vai descer, deitada na frente dela até o alcance. Em dois focos: longe do chão ela é um
    borrão largo; chegando, fica nítida, com o serrilhado do fio. A beirada acesa é a do gume."""
    rng = np.random.default_rng(11)
    r = np.linspace(0.35, reach * 0.98, 34)
    q = (r - r[0]) / (r[-1] - r[0])
    wide = np.interp(q, [0, 0.06, 0.10, 0.14, 0.8, 0.93, 1.0], [0.07, 0.07, 0.42, 0.20, 0.27, 0.17, 0.0])
    nick = np.where((q > 0.18) & (q < 0.92), rng.uniform(-0.05, 0.05, len(r)), 0)
    bend = 0.05 * np.sin(q * 5)
    poly = [(np.concatenate([r, r[::-1]]), np.concatenate([bend - wide + nick, (bend + wide * 0.9)[::-1]]))]
    m = int(round(half * 2 * PX))
    v, lit, dim = _lit(m, half, poly, polar=False)
    out = _pair("shade_cleave", v, lit, dim)
    soft = v
    for _ in range(3):
        soft = np.maximum(CI._spread(soft, 3) * 0.85, soft * 0.9)
    k = np.ones(9) / 9
    soft = np.apply_along_axis(lambda a: np.convolve(a, k, "same"), 0, np.apply_along_axis(lambda a: np.convolve(a, k, "same"), 1, soft))
    out["fx/shade_cleave_blur"] = CS._rgba(np.ones((*v.shape, 3)), np.clip(soft, 0, 1))
    return out


def fan_cracks(half, reach, arc):
    rng = np.random.default_rng(29)
    lim = math.radians(arc / 2) * 0.92

    def draw(d, px, c):
        for a in np.linspace(-lim, lim, 11):
            CI._jagged(d, rng, a + rng.normal(0, 0.04), rng.uniform(0.5, 1.0), reach * rng.uniform(0.72, 0.99), rng.uniform(0.05, 0.12), px, c)
    return CR._map(int(round(half * 2 * PX)), half, draw)


def world_textures(K, margin):
    out = {}
    size = {k: (K[k]["reach"] * margin, K[k]["reach"], K[k]["arc"]) for k in ("cleave", "claw", "scream", "sweep")}
    out.update(cast(*size["cleave"][:2]))
    for k in (0, 1):
        out.update(_pair(f"shade_hum_{k}", *hum(*size["scream"][:2], k)))
    out.update(_pair("shade_sweep", *tongues(*size["sweep"], 15, 0.27, -0.62, 23, r0=0.4)))
    for k, seed in (("cleave", 3), ("scream", 7), ("sweep", 9)):
        out[f"fx/shade_{k}_limit"] = limit(*size[k], seed)
    out.update(bite_dark())
    out.update(INK.textures())
    out.update(_pair("shade_gash", *gash()))
    out["fx/shade_lash"], out["fx/shade_lash_edge"] = lash()
    out["fx/shade_wire"], out["fx/shade_wire_dark"] = wire()
    out.update(CR._crack_pair("shade_cracks", fan_cracks(*size["cleave"])))
    return out
