"""A matéria da sombra do Campeão, com volume: tinta viva em tubos curvos, cordas presas a quem ela mira, cascas de ar e fumaça grossa.

Nasceu da crítica do usuário em 2026-12-25: "os efeitos de sombra preta e roxas que saem do chão parecendo espinhos ou dentes são
claramente muito 2d". Um cone preto de cor lisa lê como recorte de papel de qualquer ângulo. Três regras valem para tudo daqui:

1. **corpo redondo**: a silhueta acende pelo ângulo da câmera (`rim`), então o tubo tem lado, frente e lado;
2. **nada reto e nada parado**: o tubo se curva (`lean`), ondula (`sway`) e a tinta corre pela pele dele (`scroll`);
3. **nasce e morre como tinta**: engrossa a partir de um broto, afina e se desfaz em fumaça. Não aparece inteiro nem some no ar.

Só peças; não é um efeito e não se instala sozinho. Usam: `shade_blows.py` e `champion_rites.py`."""
from __future__ import annotations

import math

import numpy as np

from forge.fx.skills import champion_iai as CI
from forge.fx.skills import champion_strikes as CS
from forge.fx.v2 import smooth, sphere

SKIN, MEMORY, SIDE, WAVE = "oldstories:ink_skin", "oldstories:ink_memory", "oldstories:ink_side", "oldstories:ink_wave"
BODY, RIM = "#150b1e", "#a55cf0"             # quase preto; o contorno
_steps = CI._steps


def tendril(f, name, at, offset, height, lean, *, radius=0.12, wave=0.16, freq=0.7, speed=0.35, flow=0.05, tip=0.03, rim=RIM, strength=0.95,
            power=1.6, essential=False, alpha=None, rings=12, segments=8, grow=None, root=1.9, **kw):
    """Um braço de tinta que sobe do chão: `height` é a curva dele em ticks [(tick, blocos)], `lean` (frente, direita) para onde a ponta cai.
    Grosso e redondo na raiz (sai de uma poça, não de um corte; `root` = quanto ela alarga), afina torto até a ponta."""
    a, b = at
    n = b - a
    f.mesh(name, at=at, form="cylinder", essential=essential, segments=segments, rings=rings, offset=offset, lean=lean,
           height=_steps(n, height), radius=_steps(n, grow or [(0, radius * 0.3), (max(1, n // 4), radius), (n, radius * 0.55)]),
           profile=[[0, root], [0.08, 1 + 0.28 * (root - 1)], [0.3, 0.95], [0.55, 0.78], [0.8, 0.42], [0.95, 0.16], [1, tip]],
           sway={"amp": wave, "freq": freq, "speed": speed}, texture=SKIN, repeat=(1, 3), scroll=(0.0, -flow), blend="translucent",
           color=BODY, rim={"color": rim, "strength": strength, "power": power},
           alpha=_steps(n, alpha or [(0, 0.6), (1, 1), (n - 1, 1), (n, 0)]), **kw)


def torn(seed, peak=0.5, floor=0.16, rough=0.3, n=22):
    """O contorno de um rasgo: comprido, pontudo, mais aberto perto de `peak`, com a beirada roída (não é um olho nem uma bola de rúgbi)."""
    rng = np.random.default_rng(seed)
    out = []
    for i in range(n + 1):
        x = i / n
        d = (peak - x) / peak if x < peak else (x - peak) / (1 - peak)
        v = (floor + (1 - floor) * (1 - d) ** 1.5) * min(1.0, 7 * x, 7 * (1 - x))
        out.append([round(x, 4), round(max(0.0, v * (1 + rough * rng.uniform(-1, 0.9) * (0 < i < n))), 4)])
    return out


def split(f, name, at, L, axis, height, along, thick, seed, offset=(0, 0, 0), peak=0.5, spin=0.0, essential=True, core=0.12, rough=0.2, flat=0.36, **kw):
    """Um talho com corpo no ar, no lugar da figura chapada (`rite_slit`, 2026-12-26: de lado e de perto lia como dente recortado): lasca de vidro
    negro achatada, beira acesa pelo ângulo e um fio branco correndo por dentro (`core` = quanto do corpo ele ocupa; passou de 0,2, vira diamante).
    `height`, `along` (onde ela começa) e `thick` são curvas [(tick, valor)]."""
    kw = dict(form="cylinder", rings=20, axis=axis, offset=offset, height=_steps(L, height), along=_steps(L, along), profile=torn(seed, peak, 0.08, rough, 18),
              squash=(1.0, flat), spin=spin, **kw)
    f.mesh(name, at=(at, at + L), essential=essential, segments=14, radius=_steps(L, thick), texture=SKIN, repeat=(1, 3), scroll=(0.0, -0.06), blend="translucent",
           bright=True, color="#0a0410", rim={"color": "#c77bff", "strength": 1.0, "power": 1.5}, alpha=_steps(L, [(0, 1), (0.7 * L, 1), (L, 0)]), **kw)
    f.mesh(name + "_fio", at=(at, at + L), essential=essential, segments=8, radius=_steps(L, [(t, core * v) for t, v in thick]), texture="oldstories:iai_white",
           blend="additive", color="#efdcff", alpha=_steps(L, [(0, 1), (2, 0.9), (0.6 * L, 0.45), (L, 0)]), **kw)


def crown(f, name, at, n, r, height, *, seed=1, lean=0.6, curl=0.35, radius=0.11, essential=2, late=2, wiggle=1.7, **kw):
    """Uma volta irregular de braços de tinta em torno do ponto: cada um com a sua hora, altura, curva e lado. `height`: curva do braço
    cheio; `lean` > 0 abre para fora, < 0 fecha para dentro; `wiggle` = quanto serpenteiam (reto demais vira chifre)."""
    rng = np.random.default_rng(seed)
    a, b = at
    for i in range(n):
        ang = math.tau * (i + rng.uniform(-0.3, 0.3)) / n
        c, z = math.cos(ang), math.sin(ang)
        k, rr = rng.uniform(0.65, 1.2), r * rng.uniform(0.85, 1.18)
        side = curl * rng.choice((-1, 1)) * rng.uniform(0.5, 1.2)
        out = lean * rng.uniform(0.7, 1.3) * k
        t0 = a + int(rng.integers(0, late + 1))
        tendril(f, f"{name}{i + 1}", (t0, b), (round(rr * c, 3), -0.08, round(rr * z, 3)), [(t, round(h * k, 3)) for t, h in height],
                (round(out * c - side * z, 3), round(out * z + side * c, 3)), radius=round(radius * rng.uniform(0.75, 1.25), 3),
                wave=round(wiggle * rng.uniform(0.1, 0.24), 3), freq=round(rng.uniform(0.7, 1.25), 2), speed=round(rng.uniform(0.25, 0.5), 2),
                essential=i < essential, **kw)


def wave(f, name, at, reach, radius, *, y=0.0, down=0.1, alpha=0.9, spin=0.05, ripple=0.09, lobes=5, essential=False, offset=(0, 0, 0)):
    """Uma onda de voz: anel de fumaça torta que sai da boca para a frente, abrindo (`reach` e `radius`: curvas em ticks). Várias, uma atrás
    da outra, desenham o cone do grito no ar."""
    a, b = at
    n = b - a
    f.mesh(name, at=at, form="ring", essential=essential, segments=40, rings=4, inner=0.62, offset=(offset[0], y, offset[2]), axis=(1.0, -down, 0.0),
           along=_steps(n, reach), radius=_steps(n, radius), spin=spin, ripple={"amp": ripple, "lobes": lobes, "speed": 1.3}, texture=WAVE, repeat=(3, 1),
           blend="translucent", bright=True, color="#ffffff", alpha=_steps(n, [(0, alpha), (max(1, n - 3), alpha * 0.7), (n, 0)]))


def thread(f, name, at, *, reach, sag, radius=0.03, splay=0.3, snap=0.0, to=0.62, color=BODY, rim=RIM, strength=0.95, power=1.3, sway=(0.06, 1.5, 0.5),
           alpha=None, texture=SKIN, blend="translucent", flow=0.0, essential=False, profile=None, repeat=(1, 6), **kw):
    """Uma corda do osso até quem ela mira (o cue pede `"tether": true`). `reach`: [(tick, fração do caminho)]; `sag`: [(tick, barriga)]."""
    a, b = at
    n = b - a
    f.mesh(name, at=at, form="cylinder", tether=True, tether_at=to, essential=essential, segments=6, rings=18, height=_steps(n, reach), sag=_steps(n, sag),
           radius=radius if not isinstance(radius, list) else _steps(n, radius), splay=splay, snap=snap,
           profile=profile or [[0, 1.5], [0.1, 1.0], [0.85, 0.8], [1, 0.25]], sway={"amp": sway[0], "freq": sway[1], "speed": sway[2]},
           texture=texture, repeat=repeat, scroll=(0.0, flow), blend=blend, color=color,
           alpha=_steps(n, alpha or [(0, 0), (1, 1), (n - 1, 1), (n, 0)]),
           **({} if blend == "additive" else {"rim": {"color": rim, "strength": strength, "power": power}}), **kw)


def fume(f, name, at, n, shape, *, dir="up", speed=(0.03, 0.1), offset=(0, 0.1, 0), size=(0.3, 0.95), life=(14, 24), alpha=0.8,
         color=("#4a2363", "#0d0713"), **kw):
    """Fumaça de tinta: é o que os braços deixam quando se desfazem."""
    amount = {"rate": n} if isinstance(at, tuple) else {"burst": n}
    f.particle(name, at=at, sprite=CS.WISP, frames="random", shape=shape, offset=offset, life=life, dir=dir, speed=speed, drag=kw.pop("drag", 0.9),
               size=[[0, size[0]], [1, size[1]]], size_var=0.35, color=[[0, color[0]], [0.5, color[1]], [1, color[1]]],
               alpha=smooth([[0, 0], [0.15, alpha], [1, 0]]), **amount, **kw)


def drops(f, name, at, n, shape, *, dir="away", speed=(0.08, 0.22), offset=(0, 0, 0), size=0.1, life=(10, 18), gravity=0.03, **kw):
    """Gotas de tinta grossa."""
    amount = {"rate": n} if isinstance(at, tuple) else {"burst": n}
    f.particle(name, at=at, sprite=CS.DROP, frames="random", shape=shape, offset=offset, life=life, dir=dir, speed=speed, gravity=gravity,
               drag=0.97, collide=True, size=[[0, size], [1, size * 0.6]], size_var=0.5, color="#1a0e24", alpha=[[0, 1], [0.8, 1], [1, 0]],
               **amount, **kw)


def warning(ident, name, length):
    """O aviso de fora da vista: tinta que entra pela beirada da tela do lado em que o golpe vem. Só aparece para quem está perto e NÃO está
    olhando para ela; quem a vê lê o corpo dela. Substitui a marca no chão nos golpes em que ela não faz sentido (mordida, garra)."""
    from forge.fx.v2 import Fx
    f = Fx(ident, name=name, radius=1.0, length=length + 3)
    f.screen("lado", at=(0, length + 2), range=(6, 10), vignette=1.0, texture=SIDE, color="#ffffff", from_side=True, band=0.55,
             alpha=_steps(length + 2, [(0, 0), (3, 0.6), (length - 5, 0.7), (length - 2, 1.0), (length + 2, 0)]))
    return f


# ================================================================================================== texturas


def _wrap_noise(h, w, seed, cell):
    """Ruído que emenda nas quatro bordas (as peças rolam e se repetem)."""
    rng = np.random.default_rng(seed)
    gy, gx = h // cell, w // cell
    g = rng.random((gy, gx))
    y, x = np.mgrid[0:h, 0:w] / cell
    y0, x0 = np.floor(y).astype(int), np.floor(x).astype(int)
    fy, fx_ = (q * q * (3 - 2 * q) for q in (y - y0, x - x0))
    p = lambda a, b: g[a % gy, b % gx]                                            # noqa: E731
    return (p(y0, x0) * (1 - fx_) + p(y0, x0 + 1) * fx_) * (1 - fy) + (p(y0 + 1, x0) * (1 - fx_) + p(y0 + 1, x0 + 1) * fx_) * fy


def skin(w=32, h=64):
    """A pele da tinta: veios compridos que correm no sentido do braço, claros e escuros; multiplica a cor da peça, contorno incluído, então
    a borda acesa se quebra em vez de virar tubo de neon."""
    rng = np.random.default_rng(7)
    v = 0.5 * np.kron(_wrap_noise(h // 4, w, 31, 4), np.ones((4, 1))) + 0.5 * _wrap_noise(h, w, 33, 8)
    v = np.clip(0.42 + 0.75 * v, 0, 1)
    for _ in range(11):                                                           # veios finos que serpenteiam
        x, y, ln, a = rng.uniform(0, w), rng.uniform(0, h), int(rng.uniform(14, 38)), rng.uniform(0.6, 2.0)
        dark = rng.random() < 0.55
        for i in range(ln):
            q = int(x + a * math.sin(i * 0.33 + x)) % w
            v[int(y + i) % h, q] = 0.34 if dark else 1.0
    return CS._rgba(np.repeat(v[..., None], 3, 2), np.ones((h, w)))


def memory(w=8, h=64):
    """A lembrança que escorre: um fio fraco inteiro e pulsos claros, macios dos dois lados, que correm nele."""
    y = np.arange(h) + 0.5
    v = np.zeros(h)
    for y0, ln, k in ((14, 13, 1.0), (36, 7, 0.65), (52, 9, 0.85)):
        d = np.abs((y - y0 + h / 2) % h - h / 2)
        v = np.maximum(v, k * np.clip(1 - d / ln, 0, 1) ** 1.6)
    v = v[:, None] * np.ones((1, w))
    return CI._razor(np.clip(v * 0.9, 0, 1), np.clip(0.16 + 0.8 * v, 0, 1))


def side(n=64):
    """A tinta na beirada ESQUERDA da tela: dedos de fumaça que entram, borda violeta, macios por dentro."""
    y, x = np.mgrid[0:n, 0:n] / n
    nz = 0.55 * _wrap_noise(n, n, 51, 16) + 0.45 * _wrap_noise(n, n, 53, 8)
    mid = 1 - np.abs(y * 2 - 1) ** 2.2                                            # some nos cantos de cima e de baixo
    front = mid * (0.30 + 0.5 * nz) * (0.7 + 0.3 * np.sin(y * 23 + 4 * nz))
    a = np.clip((front - x) / 0.16, 0, 1)
    a = a * a * (3 - 2 * a)
    lip = np.clip(1 - np.abs(front - x - 0.03) / 0.07, 0, 1) * mid
    dark, lit = np.array([0.045, 0.02, 0.07]), np.array([0.70, 0.38, 1.0])
    rgb = dark + (lit - dark) * (0.85 * lip)[..., None]
    return CS._rgba(rgb, np.clip(0.92 * a + 0.35 * lip, 0, 1) * np.clip(mid * 3, 0, 1))


def wave_band(w=128, h=32):
    """A onda de voz (u em volta, v = 0 fora): fumaça escura desfiada, com fios violeta tremidos correndo em volta; macia dos dois lados."""
    v, u = ((np.mgrid[0:h, 0:w] + 0.5).astype(float) / np.array([h, w])[:, None, None])
    nz = 0.5 * _wrap_noise(h, w, 61, 16) + 0.5 * _wrap_noise(h, w, 63, 4)
    bell = np.clip(1 - np.abs(v - 0.42) / 0.42, 0, 1)
    smoke = np.clip(bell * 1.5, 0, 1) ** 1.2 * np.clip((nz - 0.10) / 0.3, 0, 1)
    lit = np.zeros((h, w))
    for y0, amp, f1, th, k in ((0.24, 0.07, 3, 0.022, 1.0), (0.42, 0.06, 5, 0.018, 0.7), (0.60, 0.05, 4, 0.016, 0.45)):
        c = y0 + amp * np.sin(u * math.tau * f1 + 4 * y0) + 0.05 * (_wrap_noise(h, w, int(97 * y0), 8) - 0.5)
        lit = np.maximum(lit, k * np.clip(1.5 - np.abs(v - c) / th, 0, 1) * np.clip(nz * 2.2 - 0.5, 0, 1))
    rgb = np.array([0.055, 0.025, 0.085]) + np.array([0.80, 0.50, 1.0]) * (0.9 * lit)[..., None]
    return CS._rgba(rgb, np.clip(0.95 * smoke + 0.8 * lit * np.clip(bell * 4, 0, 1), 0, 1))


def textures():
    return {"fx/ink_skin": skin(), "fx/ink_memory": memory(), "fx/ink_side": side(), "fx/ink_wave": wave_band()}
