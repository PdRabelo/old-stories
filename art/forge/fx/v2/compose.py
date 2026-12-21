"""Prévia composta de efeitos em trechos ao longo de uma linha (o risco e o rasgo do corte atrasado, R5 do Campeão
Caído): o Java toca um efeito por trecho; o cartão comum mostra um trecho só. Aqui cada trecho é simulado com a
própria semente e desenhado na mesma câmera, deslocado na tela (câmera ortográfica: deslocar no mundo = deslocar na
tela), e as diferenças de cada um somadas sobre o fundo. Aproximado (sobreposição de translúcidos vira soma), mas a
linha inteira e o tempo se leem.

    python -m forge.fx.v2.compose line <skill> <risco> <rasgo> [--wait 18] [--n 9] [--delay 1] [--risk-len 36]

<risco> nasce em todos os trechos já "adiantado" (risk_len - wait ticks, como o Java faz com `fx_ticks`); <rasgo>
começa no tick `wait`, um trecho a cada `delay` ticks. Grava art/forge/out/fx/<skill>/compose/<rasgo>_linha.gif.

    python -m forge.fx.v2.compose seq <skill> <efeito>@<tick>[:<corte>] ... [--ppb 52] [--name sequencia]

A skill inteira como o jogo toca (Explosão Arcana: conjuração, pulso e o eco por cima): cada efeito começa no tick
dado, todos no mesmo lugar e na mesma câmera (a `view` do PREVIEW do primeiro), e `:corte` para o efeito naquele
tick dele (o da conjuração, que o servidor solta no fim da fase). Laços de som cortados junto. Grava
art/forge/out/fx/<skill>/<skill>_<name>.mp4 (com som), .gif e .png (8 quadros-chave).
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


def seq(skill, parts, ppb=None, name="sequencia", size=(720, 520), extra=6):
    from forge.sound import bank as sound_bank, mix as sound_mix
    mod = load(skill)
    fxs = {f.ident: f for f in mod.fx()}
    sprites = _sprites(mod)
    pv = getattr(mod, "PREVIEW", {})
    view = dict(pv.get(parts[0][0], {}).get("view") or {})
    if ppb:
        view["ppb"] = ppb
    runs = []
    for ident, start, cut in parts:
        opts = pv.get(ident, {})
        res = sim.simulate(fxs[ident], sprites.frames, seed=opts.get("seed", 7), ground=opts.get("ground"))
        ims, _ = preview.frames(res, sprites, view or None, size=size, seed=opts.get("seed", 7),
                                radius=fxs[ident].radius)
        ims = [np.asarray(i.convert("RGB"), np.float32) / 255 for i in ims]
        runs.append((ident, start, ims[:cut] if cut else ims, res, cut))
    bg = runs[0][2][0]
    total = max(st + len(ims) for _, st, ims, _, _ in runs) + extra
    frames = []
    for t in range(total):
        acc = bg.copy()
        for _, st, ims, _, _ in runs:
            if 0 <= t - st < len(ims):
                acc += ims[t - st] - bg
        im = Image.fromarray((np.clip(acc, 0, 1) * 255 + 0.5).astype(np.uint8), "RGB")
        now = [i for i, st, ims, _, _ in runs if st <= t < st + len(ims)]
        ImageDraw.Draw(im).text((8, size[1] - 18), f"{skill}  tick {t}  {' + '.join(now)}", fill=(235, 230, 245))
        frames.append(im)
    ours = {r.sound.id: r.audio for r in (sound_bank.render(s) for s in getattr(mod, "sounds", list)())}
    hits = []
    for _, st, _, res, cut in runs:
        for s in res.sounds:
            if cut and s.tick >= cut:
                continue
            until = s.until if s.until is None or not cut else min(s.until, cut - 1)
            hits.append((s.tick + st, s.sound, s.volume, s.pitch, None if until is None else until + st))
    audio, missing = sound_mix.track(hits, len(frames), ours)
    out = OUT / skill / f"{skill}_{name}.mp4"
    out.parent.mkdir(parents=True, exist_ok=True)
    sound_mix.video(frames, audio, out)
    frames[0].save(out.with_suffix(".gif"), save_all=True, append_images=frames[1:], duration=50, loop=0)
    picks = np.linspace(2, len(frames) - extra - 1, 8).round().astype(int)
    W, H = size[0] // 2, size[1] // 2
    sheet = Image.new("RGB", (W * 4, H * 2), (20, 20, 28))
    for i, t in enumerate(picks):
        sheet.paste(frames[t].resize((W, H)), ((i % 4) * W, (i // 4) * H))
    sheet.save(out.with_suffix(".png"))
    print("ok", out, "(sem som: " + ", ".join(missing) + ")" if missing else "")
    return out


def _part(arg):
    ident, _, rest = arg.partition("@")
    start, _, cut = rest.partition(":")
    return ident, int(start or 0), int(cut) if cut else None


def main(argv):
    if len(argv) >= 3 and argv[0] == "seq":
        opt = lambda k, d, f=float: f(argv[argv.index(k) + 1]) if k in argv else d
        flags = {"--ppb", "--name"}
        parts = [_part(a) for i, a in enumerate(argv[2:], 2) if not a.startswith("--") and argv[i - 1] not in flags]
        seq(argv[1], parts, ppb=opt("--ppb", None), name=opt("--name", "sequencia", str))
        return 0
    if len(argv) < 4 or argv[0] != "line":
        print(__doc__)
        return 1
    opt = lambda k, d, f=float: f(argv[argv.index(k) + 1]) if k in argv else d
    line(argv[1], argv[2], argv[3], wait=opt("--wait", 18, int), n=opt("--n", 9, int), delay=opt("--delay", 1.0),
         risk_len=opt("--risk-len", 36, int))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
