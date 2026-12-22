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

    python -m forge.fx.v2.compose shot <skill> <disparo> <voo> <atravessa> <acerto> [--hits 4,7,10] [--from 0.6,1.3,0.2]
        [--behind] [--ppb 44] [--name tiro]

O projétil inteiro contra uma fila de mobs (caixas): o voo na velocidade do PREVIEW dele, o `atravessa` em cada mob de
`--hits` e o `acerto` no último. Desenhado por cima na mesma câmera, com som. `--behind`: a câmera atrás e um pouco
acima do conjurador, perto do que ele vê (ortográfica: sem a perspectiva). Grava out/fx/<skill>/<skill>_<name>.mp4/.gif/.png.

    python -m forge.fx.v2.compose lob <skill> [--dist 11] [--rank 1] [--behind] [--ppb 44] [--name arco]

O projétil em arco inteiro, lido do `skill()` (`arc`, `muzzle`, `target.lock`, fase `land`): conjuração, voo, telegrafia,
queda e a zona do chão, com o raio e os tempos do rank, contra três mobs (caixas) e um muro de 2 blocos no caminho. A
origem é o ponto da queda; o conjurador fica a `--dist` blocos. `--behind`: por trás do conjurador (ortográfica).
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
    #  o cenário vazio: o último quadro do primeiro efeito, já sem nada (o tick 0 pode nascer com partícula e luz)
    bg = runs[0][2][0] if runs[0][4] else runs[0][2][-1]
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


def shot(skill, cast, flight, pierce, impact, hits=(4.0, 7.0, 10.0), start=(0.6, 1.3, 0.2), behind=False, ppb=None,
         name="tiro", size=(720, 420), ground="#5f8f3a"):
    from forge.fx.preview import FIGURE, MOB, _box
    from forge.sound import bank as sound_bank, mix as sound_mix
    mod = load(skill)
    fxs = {f.ident: f for f in mod.fx()}
    sprites = _sprites(mod)
    speed = mod.PREVIEW[flight]["motion"]["velocity"][0]
    #  o tick em que a ponta chega na frente de cada mob (caixa de 0,6)
    when = [max(1, round((x - 0.3 - start[0]) / speed)) for x in hits]
    #  a sustentação solta em `até + hold`: solta no tick em que o projétil para
    fxs[flight].hold = max(0, when[-1] - fxs[flight].sustain[1])
    still = lambda p: {"start": p, "velocity": (0, 0, 0), "ticks": 0}
    at = lambda i: (hits[i] - 0.3, start[1], start[2])
    plan = [(cast, 0, still((0.0, 0.0, 0.0))),
            (flight, 0, {"start": start, "velocity": (speed, 0, 0), "ticks": when[-1]})]
    plan += [(pierce, when[i], still(at(i))) for i in range(len(hits) - 1)] + [(impact, when[-1], still(at(-1)))]
    mid = (hits[-1] / 2, 0.6, 0.0)
    cam = Cam(-78, 16, ppb or 80, (hits[0], 0.3, 0.0), size) if behind else Cam(24, 22, ppb or 52, mid, size)
    painter = Painter(sprites, cam, size, seed=5)
    #  cenário: chão, conjurador na origem e a fila, do mais longe para o mais perto
    from PIL import ImageDraw as D
    from forge.fx.preview import SKY, _ground
    bg = Image.new("RGB", size, SKY)
    _ground(D.Draw(bg), cam, size)
    over = Image.new("RGBA", size, (0, 0, 0, 0))
    boxes = [((0.0, 0, 0), FIGURE, 60 if behind else 110)] + [((x, 0, 0), MOB, 150) for x in hits]
    for base, color, alpha in sorted(boxes, key=lambda b: cam.project([b[0]])[0][2]):
        _box(D.Draw(over), cam, base, (0.6, 1.8, 0.6), color, alpha=alpha)
    base = np.asarray(Image.alpha_composite(bg.convert("RGBA"), over).convert("RGB"), np.float32) / 255.0
    runs = [(st, fxs[i], sim.simulate(fxs[i], sprites.frames, seed=5 + n, ground=ground, motion=mo))
            for n, (i, st, mo) in enumerate(plan)]
    total = max(st + len(r.frames) for st, _, r in runs) + 4
    frames, hits_snd = [], []
    for t in range(total):
        painter.background = base
        for st, f, r in runs:
            k = t - st
            if 0 <= k < len(r.frames):
                pick = lambda lst: lst[k] if k < len(lst) else ()
                painter.ground_rgb, painter.scale = r.ground, r.scale
                painter.background = painter.draw(r.frames[k], 1.0, pick(r.decals), f.radius, None, k, pick(r.meshes),
                                                  pick(r.bolts), pick(r.lights), (), 0.0, _tick_of(r, k),
                                                  pick(r.ribbons))
        im = Image.fromarray((np.clip(painter.background, 0, 1) * 255 + 0.5).astype(np.uint8), "RGB")
        D.Draw(im).text((8, size[1] - 18), f"{skill}  tick {t}", fill=(235, 230, 245))
        frames.append(im)
    for st, _, r in runs:
        hits_snd += [(s.tick + st, s.sound, s.volume, s.pitch, None if s.until is None else s.until + st)
                     for s in r.sounds]
    ours = {r.sound.id: r.audio for r in (sound_bank.render(s) for s in mod.sounds())}
    audio, missing = sound_mix.track(hits_snd, len(frames), ours)
    out = OUT / skill / f"{skill}_{name}.mp4"
    sound_mix.video(frames, audio, out)
    frames[0].save(out.with_suffix(".gif"), save_all=True, append_images=frames[1:], duration=50, loop=0)
    picks = [1, when[0] - 1, when[0], when[0] + 1, when[-2], when[-1], when[-1] + 2, when[-1] + 5]
    W, H = size
    sheet = Image.new("RGB", (W * 2, H * 4))
    for i, t in enumerate(picks):
        sheet.paste(frames[min(t, total - 1)], ((i % 2) * W, (i // 2) * H))
    sheet.save(out.with_suffix(".png"))
    print("ok", out, "(sem som: " + ", ".join(missing) + ")" if missing else "")
    return out


def lob(skill, dist=11.0, rank=1, behind=False, ppb=None, name="arco", size=(840, 480), ground="#5f8f3a"):
    from PIL import ImageDraw as D
    from forge.fx.preview import FIGURE, MOB, SKY, _box, _ground
    from forge.fx.v2 import ranks as R
    from forge.sound import bank as sound_bank, mix as sound_mix
    mod = load(skill)
    fxs = {f.id: f for f in mod.fx()}
    sprites = _sprites(mod)
    sk = mod.skill()
    sk = R.apply({k: v for k, v in sk.items() if k != "ranks"}, sk["ranks"], rank) if "ranks" in sk else sk
    shot_ = next(e for e in sk["events"] if e["type"] == "projectile")
    radius, reach = sk["target"]["radius"], sk["target"]["range"]
    u = min(1.0, dist / reach)
    lerp = lambda p: p[0] + (p[1] - p[0]) * u
    ticks, top = round(lerp(shot_["arc"]["ticks"])), lerp(shot_["arc"]["height"])
    m = shot_["muzzle"]
    cast_t = int(sk["phases"]["cast"]["ticks"])
    land = cast_t + ticks
    here = {"start": (-dist, 0.0, 0.0), "velocity": (0, 0, 0), "ticks": 0}
    fly = {"start": (m[0] - dist, 1.62 - m[1], m[2]), "to": (0.0, 0.0, 0.0), "arc": top, "ticks": ticks}
    plan = []                                      # (efeito, começo, solta em, raio, movimento)
    if sk["phases"]["cast"].get("fx"):
        plan.append((sk["phases"]["cast"]["fx"], 0, cast_t, None, here))
    if sk.get("telegraph"):
        plan.append((sk["telegraph"]["fx"], cast_t, ticks, radius, None))
    plan.append((shot_["fx"], cast_t, ticks, None, fly))
    for e in sk["events"]:
        if e.get("phase") == "land" and e["type"] in ("fx", "spawn_zone"):
            live = int(sk["phases"]["land"]["ticks"]) - 1 if e["type"] == "spawn_zone" else None
            plan.append((e["fx"], land + int(e.get("tick", 0)), live, radius, None))
    cam = Cam(-72, 20, ppb or 74, (-dist * 0.45, 0.6, 0.0), size) if behind else Cam(22, 20, ppb or 56, (-dist / 2 + 0.4, 1.3, 0.0), size)
    painter = Painter(sprites, cam, size, seed=5)
    bg = Image.new("RGB", size, SKY)
    _ground(D.Draw(bg), cam, size)
    over = Image.new("RGBA", size, (0, 0, 0, 0))
    boxes = [((-dist, 0, 0), (0.6, 1.8, 0.6), FIGURE, 70 if behind else 120)]
    boxes += [((x, 0, z), (0.6, 1.8, 0.6), MOB, 150) for x, z in ((0.5, -0.6), (-0.9, 0.7), (1.2, 1.0))]
    boxes += [((-dist * 0.55, 0, z), (0.9, 2.0, 1.0), (120, 118, 112), 190) for z in (-1, 0, 1)]
    for at, dims, color, alpha in sorted(boxes, key=lambda b: cam.project([b[0]])[0][2]):
        _box(D.Draw(over), cam, at, dims, color, alpha=alpha)
    base = np.asarray(Image.alpha_composite(bg.convert("RGBA"), over).convert("RGB"), np.float32) / 255.0
    runs = []
    for n, (ident, st, held, rad, mo) in enumerate(plan):
        f = fxs[ident]
        if held is not None and f.sustain:
            f.hold = max(0, held - f.sustain[1])
        runs.append((st, f, rad or f.radius, sim.simulate(f, sprites.frames, seed=5 + n, radius=rad, ground=ground, motion=mo)))
    total = max(st + len(r.frames) for st, _, _, r in runs) + 2
    frames = []
    for t in range(total):
        painter.background = base
        for st, f, rad, r in sorted(runs, key=lambda q: "ground" not in q[1].ident and "mark" not in q[1].ident):
            k = t - st
            if 0 <= k < len(r.frames):
                pick = lambda lst: lst[k] if k < len(lst) else ()
                painter.ground_rgb, painter.scale = r.ground, r.scale
                painter.background = painter.draw(r.frames[k], 1.0, pick(r.decals), rad, None, k, pick(r.meshes), pick(r.bolts),
                                                  pick(r.lights), (), 0.0, _tick_of(r, k), pick(r.ribbons))
        im = Image.fromarray((np.clip(painter.background, 0, 1) * 255 + 0.5).astype(np.uint8), "RGB")
        D.Draw(im).text((8, size[1] - 18), f"{skill} rank {rank}  tick {t}", fill=(235, 230, 245))
        frames.append(im)
    hits = [(s.tick + st, s.sound, s.volume, s.pitch, None if s.until is None else s.until + st)
            for st, _, _, r in runs for s in r.sounds]
    ours = {r.sound.id: r.audio for r in (sound_bank.render(s) for s in mod.sounds())}
    audio, missing = sound_mix.track(hits, len(frames), ours)
    out = OUT / skill / f"{skill}_{name}.mp4"
    sound_mix.video(frames, audio, out)
    frames[0].save(out.with_suffix(".gif"), save_all=True, append_images=frames[1:], duration=50, loop=0)
    picks = [cast_t - 3, cast_t + 3, cast_t + ticks // 2, land - 2, land + 1, land + 5, land + 20, land + 45]
    W, H = size
    sheet = Image.new("RGB", (W * 2, H * 4))
    for i, t in enumerate(picks):
        sheet.paste(frames[min(t, total - 1)], ((i % 2) * W, (i // 2) * H))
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
    if len(argv) >= 6 and argv[0] == "shot":
        nums = lambda s: tuple(float(x) for x in s.split(","))
        opt = lambda k, d, f=float: f(argv[argv.index(k) + 1]) if k in argv else d
        shot(*argv[1:6], hits=opt("--hits", (4.0, 7.0, 10.0), nums), start=opt("--from", (0.6, 1.3, 0.2), nums),
             behind="--behind" in argv, ppb=opt("--ppb", None), name=opt("--name", "tiro", str))
        return 0
    if len(argv) >= 2 and argv[0] == "lob":
        opt = lambda k, d, f=float: f(argv[argv.index(k) + 1]) if k in argv else d
        lob(argv[1], dist=opt("--dist", 11.0), rank=opt("--rank", 1, int), behind="--behind" in argv, ppb=opt("--ppb", None),
            name=opt("--name", "arco", str))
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
