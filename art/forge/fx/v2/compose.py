"""Prévia composta de efeitos em trechos ao longo de uma linha (o risco e o rasgo do corte atrasado, R5 do Campeão
Caído): o Java toca um efeito por trecho; o cartão comum mostra um trecho só. Aqui cada trecho é simulado com a
própria semente e desenhado na mesma câmera, deslocado na tela (câmera ortográfica: deslocar no mundo = deslocar na
tela), e as diferenças de cada um somadas sobre o fundo. Aproximado (sobreposição de translúcidos vira soma), mas a
linha inteira e o tempo se leem.

    python -m forge.fx.v2.compose line <skill> <risco> <rasgo> [--wait 18] [--n 9] [--delay 1] [--risk-len 36]

<risco> nasce em todos os trechos já "adiantado" (risk_len - wait ticks, como o Java faz com `fx_ticks`); <rasgo>
começa no tick `wait`, um trecho a cada `delay` ticks. Grava art/forge/out/fx/<skill>/compose/<rasgo>_linha.gif.
"""
from __future__ import annotations

import sys

import numpy as np
from PIL import Image, ImageDraw

from forge.fx.v2 import preview, sim, textures
from forge.fx.v2.__main__ import OUT, load
from forge.fx.v2.preview import Cam, Painter, _tick_of
from forge.fx.v2.sprites import Sprites


def _sprites(mod):
    gen = dict(textures.common())
    gen.update(getattr(mod, "textures", dict)())
    world = dict(textures.common_world())
    world.update(getattr(mod, "world_textures", dict)())
    return Sprites(gen, world)


def _frames(res, painter):
    out = []
    for t, parts in enumerate(res.frames):
        pick = lambda lst: lst[t] if t < len(lst) else ()
        out.append(painter.draw(parts, 1.0, pick(res.decals), 0.6, None, t, pick(res.meshes), pick(res.bolts),
                                pick(res.lights), pick(res.screens), 0.0, _tick_of(res, t), pick(res.ribbons),
                                pick(getattr(res, "blades", []))))
    return out


def line(skill, risk, cut, wait=18, n=9, delay=1.0, risk_len=36, ground="#5f8f3a", size=(640, 380), extra=40):
    mod = load(skill)
    fxs = {f.id.split(":")[-1]: f for f in mod.fx()}
    sprites = _sprites(mod)
    cam = Cam(28, 42, 44, (n / 2, 0.0, 0.0), size)
    painter = Painter(sprites, cam, size, seed=5, ground=sim.ColorCurve(ground).at(0))
    bg = painter.background
    o = cam.project([(0.0, 0.0, 0.0)])[0]

    def shift(i):
        p = cam.project([(i + 0.5, 0.0, 0.0)])[0]
        return int(round(p[0] - o[0])), int(round(p[1] - o[1]))

    age = max(0, risk_len - wait)
    risks, cuts = [], []
    for i in range(n):
        r = sim.simulate(fxs[risk], sprites.frames, seed=100 + i, ground=ground)
        painter.scale, painter.ground_rgb = r.scale, r.ground
        risks.append(_frames(r, painter))
        c = sim.simulate(fxs[cut], sprites.frames, seed=200 + i, ground=ground)
        cuts.append(_frames(c, painter))
    total = wait + int(n * delay) + extra
    h, w = bg.shape[:2]
    frames = []
    for t in range(total):
        acc = bg.copy()
        for i in range(n):
            dx, dy = shift(i)
            layers = []
            kr = age + t
            if kr < len(risks[i]):
                layers.append(risks[i][kr])
            kc = t - wait - int(round(i * delay))
            if 0 <= kc < len(cuts[i]):
                layers.append(cuts[i][kc])
            for img in layers:
                d = img - bg
                ys = slice(max(0, dy), min(h, h + dy))
                yd = slice(max(0, -dy), min(h, h - dy))
                xs = slice(max(0, dx), min(w, w + dx))
                xd = slice(max(0, -dx), min(w, w - dx))
                acc[ys, xs] += d[yd, xd]
        im = Image.fromarray((np.clip(acc, 0, 1) * 255 + 0.5).astype(np.uint8), "RGB")
        lab = "risco" if t < wait else "corte"
        ImageDraw.Draw(im).text((6, 4), f"{cut}: tick {t} ({lab}; o corte em {wait})", fill=(230, 226, 240))
        frames.append(im)
    out = OUT / skill / "compose"
    out.mkdir(parents=True, exist_ok=True)
    path = out / f"{cut}_linha.gif"
    frames[0].save(path, save_all=True, append_images=frames[1:], duration=50, loop=0)
    print("ok", path)
    return path


def main(argv):
    if len(argv) < 4 or argv[0] != "line":
        print(__doc__)
        return 1
    opt = lambda k, d, f=float: f(argv[argv.index(k) + 1]) if k in argv else d
    line(argv[1], argv[2], argv[3], wait=opt("--wait", 18, int), n=opt("--n", 9, int), delay=opt("--delay", 1.0),
         risk_len=opt("--risk-len", 36, int))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
