"""Primeira pessoa com as malhas, as fitas e as luzes: o `_jogador.primeira_pessoa` só desenha partícula, decalque e tela, e nas
skills de água e ar é a malha que se lê.

    from ._mago_olho import primeira
    primeira(cena, modulo, picks=[...], arfagem=-8)

Desenha a mesma cena e, logo depois dos corpos e antes das partículas, as camadas que faltam, com a câmera em perspectiva. Não há
z-buffer: a malha cobre o mob inteiro (no jogo a metade de trás fica atrás dele), então aqui ele aparece MENOS que no jogo."""
from __future__ import annotations

import numpy as np

from ...fx.v2 import sim, textures
from ...fx.v2.preview import Painter
from ...fx.v2.sprites import Sprites
from ..cena import GROUND
from . import _jogador as J


class _Cam:
    """A câmera do olho com a cara da `Cam` ortográfica que o `Painter` espera, para um efeito no lugar `o`."""

    def __init__(self, olho, o):
        self.olho, self.o = olho, np.asarray(o, float)
        d = olho.eye - (self.o + (0, 0.9, 0))
        n = max(0.6, float(np.linalg.norm(d)))
        self.center = (0.0, 0.0, 0.0)
        self.ppb = min(420.0, olho.foc / n * 1.5)
        side = np.cross((0.0, 1.0, 0.0), d / n)
        self.R = np.array([side, (0, 1, 0), d / n])

    def project(self, pts):
        p = np.asarray(pts, float).reshape(-1, 3) + self.o
        out = self.olho.project(p)
        out[(p - self.olho.eye) @ self.olho.f < 0.15, :2] = -9999
        return out


def primeira(c, modulo, nome="primeira", texturas_de=(), **kw):
    mundo, sprites = dict(textures.common_world()), dict(textures.common())
    for m in (*texturas_de, modulo):
        mundo.update(getattr(m, "world_textures", dict)())
        sprites.update(getattr(m, "textures", dict)())
    sprites = Sprites(sprites, mundo)
    vivos = []
    for n, (f, t0, o, segue, op) in enumerate(c.fx):
        op = {k: v for k, v in op.items() if k not in ("_vira", "_corta")}
        corta = c.fx[n][4].get("_corta")
        res = sim.simulate(f, sprites.frames, seed=11 + n, ground=GROUND, **op)
        if corta is not None:
            res.meshes[corta:] = [[] for _ in res.meshes[corta:]]
        vivos.append((res, t0, f.radius, o, segue, 11 + n))
    tick, corpos = [0], J._corpos

    def com_malhas(img, olho, *a, **k):
        img = corpos(img, olho, *a, **k)
        t = tick[0]
        tick[0] += 1
        for res, t0, raio, o, segue, seed in vivos:
            q = t - t0
            if q < 0:
                continue
            pega = lambda l, q=q: l[q] if q < len(l) else ()           # noqa: E731
            if not (pega(res.meshes) or pega(res.ribbons) or pega(res.lights)):
                continue
            pos = segue(t) if segue else o
            pt = Painter(sprites, _Cam(olho, pos), (img.shape[1], img.shape[0]), seed=seed, scale=res.scale, ground=res.ground)
            if pega(res.meshes):
                img = pt.meshes(img, pega(res.meshes), q, raio)
            if pega(res.ribbons):
                img = pt.ribbons(img, pega(res.ribbons))
            for item in pega(res.lights):                             # o tamanho da luz pela distância dela
                L = item[0]
                onde = np.asarray(pos, float) + np.asarray(L.offset) * res.scale + (item[4] if len(item) > 4 else 0)
                d = float((onde - olho.eye) @ olho.f)
                if d > 0.3:
                    pt.cam.ppb = olho.foc / d
                    img = pt.lights(img, [item])
        return img
    J._corpos = com_malhas
    try:
        J.primeira_pessoa(c, modulo, nome, texturas_de=texturas_de, **kw)
    finally:
        J._corpos = corpos
