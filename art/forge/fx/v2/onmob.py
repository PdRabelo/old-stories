"""Prévia de efeitos V2 presos a ossos, em cima da animação de verdade do mob (R5 da reforma do Campeão Caído).

O cartão comum (`python -m forge.fx.v2 build`) desenha a camada `blade` com a varrida de demonstração; aqui o rastro
sai do osso da animação exportada, golpe a golpe, com os ticks do JSON do mob (`boss.moves.<golpe>.fx`), e os sons
dos efeitos (o corte de cada rastro e o acerto de cada impacto, como se todos acertassem) entram num .mp4.

    python -m forge.fx.v2.onmob <mob> <golpe> [--phase N] [--view yaw,pitch] [--skill champion_strikes]

Lê o export em art/forge/out/<mob>/ (geo, animação, textura da fase) e o JSON do mob pela própria forja
(`forge.mobs.<mob>.mob_json`), os efeitos em art/forge/out/fx/<skill>/. Grava em art/forge/out/fx/<skill>/onmob/:
<mob>_<golpe>_f<N>.gif e .mp4.

Mesma conta do Java: o ponto do cue é a ponta (pixels no espaço do osso, a partir do pivô), `inner`/`outer` são
frações dele; o caminho no mundo soma a root motion (o rastro fica onde a lâmina passou, o corpo segue andando).
Não desenha partículas (faíscas, fiapos, brasas): essas estão nos cartões de cada efeito.
"""
from __future__ import annotations

import importlib
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from forge import render as R
from forge.fx.v2.sim import ColorCurve, Curve

ART = Path(__file__).resolve().parents[3]
OUT = ART / "forge/out"
ASSETS = ART.parent / "src/main/resources/assets/oldstories"
SUB = 6                     # amostras por tick (o Java amostra a cada quadro)
BLEND = 2                   # ticks de transição do controlador: no tick N do JSON a animação está em (N - 2) / 20 s
BANDS = 10                  # faixas atravessando a lâmina (amostram a textura em u)


class Blade:
    def __init__(self, d, tex: np.ndarray):
        self.frm, self.to = int(d.get("from", 0)), int(d.get("to", d.get("from", 0)))
        self.age = max(0.25, float(d.get("age", 4)))
        self.inner, self.outer = float(d.get("inner", 0.3)), float(d.get("outer", 1.0))
        self.color = ColorCurve(d.get("color"))
        self.alpha = Curve(d.get("alpha"), 1.0)
        self.additive = d.get("blend", "translucent") == "additive"
        self.tex = tex


class Ribbon:
    """`FxRibbonLayer` preso ao ponto do osso: o caminho da ponta, um ponto por tick (como o Java), da posição de
    agora para trás até `age` ticks e `max_length` blocos; desenhado como faixa de largura `width` (0 cabeça, 1 cauda)."""

    def __init__(self, d, tex):
        self.frm, self.to = int(d.get("from", 0)), int(d.get("to", d.get("from", 0)))
        self.age = max(0.25, float(d.get("age", 2)))
        self.max_length = float(d.get("max_length", 6))
        self.width = Curve(d.get("width"), 0.2)
        self.color = ColorCurve(d.get("color"))
        self.alpha = Curve(d.get("alpha"), 1.0)
        self.additive = d.get("blend", "translucent") == "additive"
        self.tex = tex


def _texture(ident):
    ns, path = ident.split(":") if ":" in ident else ("oldstories", ident)
    for base in (OUT / "fx", ASSETS / "textures/fx"):
        hits = list(base.rglob(f"{path}.png")) if base == OUT / "fx" else [base / f"{path}.png"]
        for h in hits:
            if h.exists():
                return np.asarray(Image.open(h).convert("RGBA"), np.float32) / 255
    raise FileNotFoundError(f"textura {ident}")


def _fx_def(skill, ident):
    p = OUT / "fx" / skill / f"{ident}.json"
    if not p.exists():
        p = ASSETS / "fx" / f"{ident}.json"
    return json.loads(p.read_text(encoding="utf-8"))


def _sounds_of(fxd, at):
    """Os sons do efeito tocado no tick `at`: [(tick, id, volume, pitch)]."""
    out = []
    for l in fxd.get("layers", []):
        if l.get("type") == "sound" and not l.get("loop"):
            out.append((at + int(l.get("from", 0)), l["sound"], float(l.get("volume", 1)), float(l.get("pitch", 1))))
    return out


def run(mob, attack, phase=1, view=(30, 32), skill="champion_strikes", size=(520, 420), tail_ticks=12):
    d = OUT / mob
    geo = R.Geo(str(d / f"{mob}.geo.json"))
    anims = R.Animations(str(d / f"{mob}.animation.json"))
    tex_p = d / (f"{mob}_p{phase}.png" if phase > 1 and (d / f"{mob}_p{phase}.png").exists() else f"{mob}.png")
    tex = Image.open(tex_p)
    data = importlib.import_module(f"forge.mobs.{mob}").mob_json(mob)
    model = data["model"]
    atk = next(a for a in model["attacks"] if a.get("anim") == attack)
    L = int(atk["length_ticks"])
    cues = model.get("boss", {}).get("moves", {}).get(attack, {}).get("fx", [])
    overlay = None
    try:
        anims.find(f"phase{phase}")
        overlay = f"phase{phase}"
    except KeyError:
        pass
    rows = model.get("root_motion", {}).get(attack)
    K = 2

    def root(tk):
        if not rows:
            return np.zeros(3)
        ts = np.array([r[0] for r in rows], float)
        return np.array([np.interp(tk, ts, [r[2] for r in rows]) * 16 * K, 0.0,
                         -np.interp(tk, ts, [r[1] for r in rows]) * 16 * K])

    def pose(tk):
        t = max(0.0, min(tk, L - 1) - BLEND) / 20.0
        p = anims.pose(attack, t)
        if overlay:
            L2 = anims.length(overlay)
            p.update(anims.pose(overlay, t % L2 if L2 > 0 else 0))
        return p

    mats_cache = {}

    def mats(tk):
        key = round(tk * SUB)
        if key not in mats_cache:
            mats_cache[key] = R.bone_matrices(geo, pose(key / SUB))
        return mats_cache[key]

    def point(tk, bone, off, f):
        b = geo.bones[bone]
        local = b["pivot"] + np.array([-off[0], off[1], off[2]], float) * f
        return (mats(tk)[bone] @ np.r_[local, 1.0])[:3] + root(tk)

    # efeitos dos cues (só as camadas blade) e os sons
    trails, ribbons, hits_audio = [], [], []
    for c in cues:
        ident = c["id"].replace("{phase}", str(phase)).split(":")[-1]
        fxd = _fx_def(skill, ident)
        for l in fxd["layers"]:
            if l.get("type") == "blade":
                trails.append((c, Blade(l, _texture(l["texture"]))))
            if l.get("type") == "ribbon":
                ribbons.append((c, Ribbon(l, _texture(l["texture"]))))
        hits_audio += _sounds_of(fxd, c["tick"])
    for h in atk.get("hits", []):
        if h.get("hit_fx"):
            ident = h["hit_fx"].replace("{phase}", str(phase)).split(":")[-1]
            hits_audio += _sounds_of(_fx_def(skill, ident), h["tick"])

    # câmera: enquadra a animação inteira e os rastros
    yaw, pitch = view
    pts = []
    for k in range(0, L, 2):
        P = R.build_triangles(geo, pose(k))
        pts.append(np.concatenate([q for q, *_ in P]).reshape(-1, 3) + root(k) - root(k))
        for c, _b in trails:
            pts.append(point(k, c["bone"], c["offset"], 1.05)[None, :] - root(k))
    allp = np.concatenate(pts)
    cam0 = R.Camera(yaw, pitch, 1.0, (0, 0, 0), size)
    q = cam0.project(allp)
    span = max((q[:, 0].max() - q[:, 0].min()) / size[0], (q[:, 1].max() - q[:, 1].min()) / size[1])
    scale = 0.86 / max(span, 1e-6)
    center = allp.min(0) * 0.5 + allp.max(0) * 0.5
    cam = R.Camera(yaw, pitch, scale, center, size)

    frames = []
    for k in range(L + tail_ticks):
        kk = min(k, L - 1)
        img = R.render(geo, tex, pose(kk), cam, ssaa=1, ground_shift=tuple(root(kk)[[0, 2]]) if rows else None)
        img = img.convert("RGB")
        base = np.asarray(img, np.float32) / 255
        add = np.zeros_like(base)
        over = Image.new("RGBA", size, (0, 0, 0, 0))
        dr = ImageDraw.Draw(over, "RGBA")
        add_img = Image.new("RGB", size, (0, 0, 0))
        da = ImageDraw.Draw(add_img)
        here = root(kk)
        for c, b in trails:
            t0 = c["tick"]
            head = min(float(k), t0 + b.to + 1.0)
            tail = max(float(t0 + b.frm), float(k) - b.age)
            if head <= tail:
                continue
            n = max(2, int(math.ceil((head - tail) * SUB)) + 1)
            us = np.linspace(b.inner, b.outer, BANDS + 1)
            rows_pts, ages = [], []
            for i in range(n):
                s = head - (head - tail) * i / (n - 1)
                rows_pts.append([point(s, c["bone"], c["offset"], u) - here for u in us])
                ages.append(min(1.0, max(0.0, (k - s) / b.age)))
            S = [cam.project(np.array(r)) for r in rows_pts]
            th, tw = b.tex.shape[:2]
            for i in range(n - 1):
                a = (ages[i] + ages[i + 1]) / 2
                col = np.asarray(b.color.at(a), np.float32)
                al = max(0.0, min(1.0, b.alpha.at(a)))
                for j in range(BANDS):
                    uc = (j + 0.5) / BANDS
                    tx = b.tex[min(th - 1, int(a * th)), min(tw - 1, int(uc * tw))]
                    rgb = tx[:3] * col
                    aa = tx[3] * al
                    if aa <= 0.01:
                        continue
                    poly = [tuple(S[i][j, :2]), tuple(S[i][j + 1, :2]), tuple(S[i + 1][j + 1, :2]),
                            tuple(S[i + 1][j, :2])]
                    if b.additive:
                        v = tuple(int(min(255, x * aa * 255)) for x in rgb)
                        da.polygon(poly, fill=v)
                    else:
                        dr.polygon(poly, fill=tuple(int(x * 255) for x in rgb) + (int(aa * 255),))
        for c, b in ribbons:
            t0 = c["tick"]
            head = min(float(k), t0 + b.to + 1.0)
            tail = max(float(t0 + b.frm), float(k) - b.age)
            if head <= tail:
                continue
            ts = [head] + [float(x) for x in range(int(math.floor(head)), int(math.ceil(tail)) - 1, -1) if x < head]
            ts = [x if x >= tail else tail for x in ts]
            P = [point(x, c["bone"], c["offset"], 1.0) - here for x in ts]
            # o comprimento no mundo (32 unidades por bloco) e o corte em max_length
            seg = [0.0]
            for i in range(1, len(P)):
                seg.append(seg[-1] + float(np.linalg.norm(P[i] - P[i - 1])) / 32)
            total = min(seg[-1], b.max_length)
            if total < 0.02:
                continue
            S = cam.project(np.array(P))
            for i in range(len(P) - 1):
                if seg[i] > total:
                    break
                u0, u1 = seg[i] / total, min(1.0, seg[i + 1] / total)
                um = (u0 + u1) / 2
                col = np.asarray(b.color.at(um), np.float32)
                al = max(0.0, min(1.0, b.alpha.at(um)))
                wpx = max(1, int(b.width.at(um) * 32 * cam.scale))
                rgb = b.tex[b.tex.shape[0] // 2, b.tex.shape[1] // 2][:3] * col
                line = [tuple(S[i, :2]), tuple(S[i + 1, :2])]
                if b.additive:
                    da.line(line, fill=tuple(int(min(255, x * al * 255)) for x in rgb), width=wpx)
                else:
                    dr.line(line, fill=tuple(int(x * 255) for x in rgb) + (int(al * 220),), width=wpx)
        img = Image.alpha_composite(img.convert("RGBA"), over).convert("RGB")
        arr = np.asarray(img, np.float32) / 255 + np.asarray(add_img, np.float32) / 255
        im = Image.fromarray((np.clip(arr, 0, 1) * 255 + 0.5).astype(np.uint8))
        ImageDraw.Draw(im).text((6, 4), f"{mob} {attack} fase {phase}  tick {kk}", fill=(30, 30, 40))
        frames.append(im)

    out = OUT / "fx" / skill / "onmob"
    out.mkdir(parents=True, exist_ok=True)
    stem = out / f"{mob}_{attack}_f{phase}"
    frames[0].save(stem.with_suffix(".gif"), save_all=True, append_images=frames[1:], duration=50, loop=0)
    try:
        from forge.sound import mix
        ours = _our_sounds(skill)
        audio, missing = mix.track(hits_audio, len(frames), ours)
        mix.video(frames, audio, stem.with_suffix(".mp4"))
        if missing:
            print("sons que faltam:", missing)
    except Exception as e:                      # o GIF já vale; o vídeo é extra
        print("sem vídeo:", e)
    print("ok", stem.with_suffix(".gif"))
    return stem


def _our_sounds(skill):
    """{id: [variantes]} dos sons gerados pelo build da skill (OGG em out/fx/<skill>/sounds)."""
    import soundfile as sf
    from forge.sound.mix import resample, SR
    ours = {}
    for base in (OUT / "fx" / skill, ASSETS / "sounds/fx"):
        for p in sorted(base.rglob("*.ogg")):
            stem = p.stem
            name = stem.rsplit("_", 1)[0] if stem.rsplit("_", 1)[-1].isdigit() else stem
            x, sr = sf.read(str(p))
            if x.ndim > 1:
                x = x.mean(axis=1)
            if sr != SR:
                x = resample(x, sr / SR)
            ours.setdefault(f"oldstories:fx.{name}", []).append(x)
    return ours


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 1
    mob, attack = argv[0], argv[1]
    phase = int(argv[argv.index("--phase") + 1]) if "--phase" in argv else 1
    view = tuple(float(x) for x in argv[argv.index("--view") + 1].split(",")) if "--view" in argv else (30, 32)
    skill = argv[argv.index("--skill") + 1] if "--skill" in argv else "champion_strikes"
    run(mob, attack, phase, view, skill)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
