"""A sombra do ramo do Sacrifício (Golpe de Sangue, Lâmina Faminta, Último Suspiro): paleta, risco, fiapo e lasca.
V3: a primeira classe só dá uma palinha. Tudo aqui é fino ou miúdo: a arma, o corpo e o mob ficam à vista. A v2 (manto, garras,
lâmina de sombra) está guardada para o Cavaleiro das Trevas em `out/melee/_guardado_cavaleiro_trevas/`.

Preto **opaco** (mistura normal: a aditiva não faz preto) no corpo da forma, roxo-escuro na borda e no miolo, roxo vivo só no
instante do contato. Nada de vermelho, lilás claro ou halo: isto é sombra com peso, não magia. Tudo leva `bright`: de noite o preto
some no escuro e quem segura a leitura é a borda, que não pode apagar junto com a luz do lugar."""
from __future__ import annotations

import math

import numpy as np
from PIL import Image

PRETO, NOITE = np.array([9, 6, 13.0]), np.array([24, 14, 38.0])
ROXO, BORDA, VIVO = np.array([52, 22, 88.0]), np.array([92, 36, 150.0]), np.array([136, 40, 226.0])

TATTER, CUT = "oldstories:shadow_tatter", "oldstories:shadow_cut"
#  farrapo opaco: grande ou nada (miúdo e escuro lê como mofo)
RAGS = dict(sprite=TATTER, frames="random", blend="translucent", bright=True, color="#ffffff", size_var=0.4, alpha=[[0, 1], [0.88, 1], [1, 0]])
#  o fio de roxo vivo do contato: 3 ticks
CUTS = dict(sprite=CUT, frames="random", blend="translucent", bright=True, color="#ffffff", size_var=0.3, alpha=[[0, 1], [0.6, 1], [1, 0]])
LINHA = dict(blend="translucent", bright=True, essential=True, color="#ffffff", lift=0.1)       # por fora da arma


def rgba(rgb, a):
    return Image.fromarray(np.dstack([np.clip(rgb, 0, 255), np.clip(a, 0, 1) * 255]).round().astype(np.uint8), "RGBA")


def ruido(rng, h, w, ch, cw):
    """Ruído de valor suave, com a célula esticada (`ch` × `cw` pixels)."""
    g = rng.random((int(h / ch) + 3, int(w / cw) + 3))
    y, x = (np.arange(h) + 0.5) / ch, (np.arange(w) + 0.5) / cw
    iy, ix = y.astype(int), x.astype(int)
    fy, fx_ = [(t * t * (3 - 2 * t)) for t in (y - iy, x - ix)]
    a, b, c, d = g[iy][:, ix], g[iy][:, ix + 1], g[iy + 1][:, ix], g[iy + 1][:, ix + 1]
    return (a * (1 - fx_) + b * fx_) * (1 - fy[:, None]) + (c * (1 - fx_) + d * fx_) * fy[:, None]


def dentro_de(a, n=1):
    """A máscara sem os `n` pixels da beira (fora da imagem conta como cheio)."""
    for _ in range(n):
        p = np.pad(a, 1, constant_values=True)
        a = a & p[:-2, 1:-1] & p[2:, 1:-1] & p[1:-1, :-2] & p[1:-1, 2:]
    return a


def pinta(a, rng, borda=BORDA, veio=0.7, fino=False):
    """Máscara → sombra: preto chapado, manchas de noite por dentro, a beira de roxo quebrada (nunca um contorno contínuo).
    `fino`: só metade da beira, e um pixel dela (peças pequenas: com a beira toda, viram bolas roxas)."""
    h, w = a.shape
    n = ruido(rng, h, w, 6, 5)
    rgb = np.empty((h, w, 3))
    rgb[:] = PRETO
    rgb[n > veio] = NOITE
    rgb[n > veio + 0.16] = ROXO
    m1, m2 = dentro_de(a, 1), dentro_de(a, 2)
    q = ruido(rng, h, w, 3, 3)
    if fino:
        rgb[a & ~m1 & (q > 0.5)] = ROXO
        rgb[a & ~m1 & (q > 0.68)] = borda
        return rgba(rgb, a * 1.0)
    rgb[a & ~m2 & (q > 0.55)] = ROXO
    rgb[a & ~m1] = np.where((q > 0.36)[..., None], borda, ROXO)[a & ~m1]
    return rgba(rgb, a * 1.0)


def textures():
    return {"shadow_tatter": tatter_frames(), "shadow_cut": cut_frames()}


def tatter_frames(n=8, s=16):
    """Farrapos: trapos compridos e tortos com a ponta em tiras. Nenhum é redondo."""
    out = []
    for k in range(n):
        rng = np.random.default_rng(210 + k)
        y, x = np.mgrid[0:s, 0:s] + 0.5 - s / 2
        g = rng.uniform(0, math.pi)
        u, v = x * math.cos(g) + y * math.sin(g), -x * math.sin(g) + y * math.cos(g)
        t = np.clip((u + 7.2) / 14.4, 0, 1)
        meio = rng.uniform(1.0, 2.2) * np.sin(t * rng.uniform(3, 5) + k)
        larg = 4.6 * np.sin(np.pi * np.clip(t, 0.02, 0.98)) ** 0.7 * (1 - 0.35 * t) + 0.5
        a = (np.abs(u) < 7.2) & (np.abs(v - meio) < larg * (0.62 + 0.76 * ruido(rng, s, s, 3, 3)))
        a &= ~((t > 0.5) & (np.sin(v * rng.uniform(1.5, 2.1) + k) > 1.25 - 0.95 * t))          # as tiras do rabo
        out.append(pinta(a, rng, borda=BORDA * 0.85, veio=0.8, fino=True))
    return out


def cut_frames(n=4, s=16):
    """O talho do contato: uma lasca torta e fina, roxo vivo com beira de noite."""
    out = []
    for k in range(n):
        rng = np.random.default_rng(80 + k)
        y, x = np.mgrid[0:s, 0:s] + 0.5 - s / 2
        g = rng.uniform(-0.4, 0.4) + k * math.pi / n
        u, v = x * math.cos(g) + y * math.sin(g), -x * math.sin(g) + y * math.cos(g)
        v = v - 0.9 * np.sign(np.sin(u * 0.9 + k)) * 0.5
        la = 2.1 * np.clip(1 - np.abs(u) / 7.6, 0, 1) ** 0.7
        a = (np.abs(v) < la) & (np.abs(u) < 7.6)
        out.append(rgba(np.where((np.abs(v) < la * 0.5)[..., None], VIVO, ROXO), a * 1.0))
    return out


def line_texture(seed, viva=False, w=44, h=5):
    """O risco no fio da arma: um veio roxo de um pixel, encostado em preto, que falha e engrossa. O resto da lâmina é aço."""
    rng = np.random.default_rng(seed)
    x = np.arange(w)
    c = np.clip(np.round(2 + 0.8 * np.sin(x * 0.31 + seed) + rng.uniform(-0.3, 0.3, w)), 1, 3).astype(int)
    rgb, a = np.zeros((h, w, 3)), np.zeros((h, w))
    n = ruido(rng, 1, w, 1, 4)[0]
    for i in x:
        if n[i] < 0.2 and not viva:
            continue
        rgb[c[i], i], a[c[i], i] = VIVO if viva or n[i] > 0.72 else BORDA * 1.12, 1
        rgb[c[i] + 1, i], a[c[i] + 1, i] = PRETO, 1
        if n[i] > 0.6:
            rgb[c[i] - 1, i], a[c[i] - 1, i] = PRETO, 1
    return rgba(rgb, a)


def world_textures():
    return {"fx/shadow_line_0": line_texture(3), "fx/shadow_line_1": line_texture(8), "fx/shadow_line_live": line_texture(3, True)}
