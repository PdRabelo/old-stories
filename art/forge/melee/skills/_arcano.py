"""Comum às prévias do lado arcano do Mago: mobs que batem e são empurrados, e a primeira pessoa com malhas e luzes.

`_jogador.primeira_pessoa` não desenha malha nem luz; na Barreira a casca em volta do olho é justamente o que se quer julgar.
`primeira` põe as duas por cima dos corpos, no mesmo olho, sem mexer naquele módulo."""
from __future__ import annotations

import math

import numpy as np
from PIL import Image

from .. import cena as C
from . import _jogador as J
from ...fx.v2 import sim, textures
from ...fx.v2.sprites import Sprites

NOITE = (0.27, 0.31, 0.46)


def curva(t, pontos):
    return float(np.interp(t, [p[0] for p in pontos], [p[1] for p in pontos]))


def mob(x, z, bate=(), empurra=None, dist=2.0, **kw):
    """Um mob que dá o bote em cada tick de `bate` e, no tick `empurra`, é jogado `dist` blocos para fora."""
    d = np.array([x, 0.0, z]) / math.hypot(x, z)
    olha = float(np.degrees(np.arctan2(-d[2], -d[0])))

    def soma(t, chaves):
        return sum(curva(t - b, chaves) for b in bate)

    def pos(t):
        p = np.array([x, 0.0, z]) - d * soma(t, [(-7, 0), (-3, -0.3), (0, 0.4), (2, 0.3), (8, 0)])
        if empurra is not None and t >= empurra:
            k = t - empurra
            p = np.array([x, 0.0, z]) + d * dist * (1 - math.exp(-(k + 1) / 3.0))
            p[1] = 0.35 * math.sin(math.pi * min(1.0, k / 7))
        return p

    def giro(t):
        a = soma(t, [(-7, 0), (-3, 14), (0, -24), (2, -8), (8, 0)])
        if empurra is not None and t >= empurra:
            a = curva(t - empurra, [(0, 12), (3, 26), (9, 8), (16, 0)])
        return olha, a, 0.0
    return C.Mob(x, z, pos=pos, giro=giro, **kw)


def _textura(sprites, nome, cache):
    if nome not in cache:
        cache[nome] = np.asarray(sprites.texture(nome).convert("RGBA"), np.float32) / 255
    return cache[nome]


def _malha(img, olho, L, t, k, seed, raio, escala, lugar, tex):
    """Uma malha somada, por pontos densos na tela: cada pixel fica com a média dos pontos que caem nele."""
    h, w = img.shape[:2]
    th, tw = tex.shape[:2]
    pos, _, u, v, a = L.surface(t, k, seed, raio, escala, 1500, 1100)
    q = pos.reshape(-1, 3) + lugar - olho.eye
    z = q @ olho.f
    ok = z > 0.05
    q, z = q[ok], z[ok]
    x = np.round(w / 2 + olho.foc * (q @ olho.r) / z).astype(int)
    y = np.round(h / 2 - olho.foc * (q @ olho.u) / z).astype(int)
    dentro = (x >= 0) & (x < w) & (y >= 0) & (y < h)
    i = y[dentro] * w + x[dentro]
    tx = np.floor((u.reshape(-1)[ok][dentro] % 1) * tw).astype(int) % tw
    ty = np.floor((v.reshape(-1)[ok][dentro] % 1) * th).astype(int) % th
    rgb = tex[ty, tx, :3] * np.asarray(L.color.at(t)) * a.reshape(-1)[ok][dentro][:, None]
    n = np.bincount(i, minlength=h * w)
    soma = np.stack([np.bincount(i, weights=rgb[:, c], minlength=h * w) for c in range(3)], -1)
    camada = (soma / np.maximum(n, 1)[:, None]).reshape(h, w, 3)
    falta = (n == 0).reshape(h, w)                          # buracos entre pontos: o vizinho
    for dx, dy in ((1, 0), (0, 1), (-1, 0), (0, -1)) * 2:
        viz, vaz = np.roll(camada, (dy, dx), (0, 1)), np.roll(falta, (dy, dx), (0, 1))
        pega = falta & ~vaz
        camada[pega] = viz[pega]
        falta = falta & vaz
    img += camada


def _luz(img, olho, L, t, a, lugar, escala, tex):
    q = np.asarray(lugar) + np.asarray(L.offset) * escala
    z = float((q - olho.eye) @ olho.f)
    d = int(olho.foc * L.size.at(t) * escala / max(z, 1e-3))
    if z < 0.15 or not 2 <= d <= 1600:
        return
    x, y, _ = olho.project(q)[0]
    s = np.asarray(Image.fromarray((tex[..., :3] * 255).astype(np.uint8)).resize((d, d), Image.BILINEAR), np.float32) / 255
    h, w = img.shape[:2]
    x0, y0 = int(x - d / 2), int(y - d / 2)
    ax, ay, bx, by = max(0, x0), max(0, y0), min(w, x0 + d), min(h, y0 + d)
    if ax < bx and ay < by:
        img[ay:by, ax:bx] += s[ay - y0:by - y0, ax - x0:bx - x0] * np.asarray(L.color.at(t)) * a


def primeira(c, modulo, nome, texturas_de=(), **kw):
    mundo = dict(textures.common_world())
    for m in (*texturas_de, modulo):
        mundo.update(getattr(m, "world_textures", dict)())
    sprites, cache = Sprites(dict(textures.common()), mundo), {}
    camadas = []
    for n, (f, t0, o, segue, op) in enumerate(c.fx):
        op = {q: v for q, v in op.items() if q != "_vira"}
        res = sim.simulate(f, sprites.frames, seed=11 + n, ground=C.GROUND, **op)
        if any(res.meshes) or any(res.lights):
            camadas.append((res, t0, f, np.array(o, float), segue, 11 + n))
    original, quadro = J._corpos, [0]

    def corpos(img, olho, *a, **k_):
        img = original(img, olho, *a, **k_)
        t = quadro[0]
        quadro[0] += 1
        for res, t0, f, og, segue, seed in camadas:
            k = t - t0
            lugar = np.asarray(segue(t), float) if segue else og
            if 0 <= k < len(res.meshes):
                for L, p in res.meshes[k]:
                    if L.alpha.at(p) > 0.004:
                        _malha(img, olho, L, p, k, seed, f.radius, res.scale, lugar, _textura(sprites, L.texture, cache))
            if 0 <= k < len(res.lights):
                for L, p, a_, *_ in res.lights[k]:
                    _luz(img, olho, L, p, a_, lugar, res.scale, _textura(sprites, L.texture, cache))
        return np.clip(img, 0, 1)
    J._corpos = corpos
    try:
        J.primeira_pessoa(c, modulo, nome, texturas_de=texturas_de, **kw)
    finally:
        J._corpos = original
