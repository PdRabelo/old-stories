"""O ícone da peça quebrada no refino (docs/REFINO.md): o próprio ícone partido em dois, com a quebra clara e o resto sem viço.

    python -m forge.pixel broken            todas as peças que se refinam (e a folha out/pixel/broken.png)

Quem precisa é todo equipamento coberto por uma regra de `oldstories/refine/`. O modelo do item ganha um `override` por último
(`oldstories:broken`, registrada no OldStoriesClient), que troca só o desenho do inventário: quebrada, a peça não vai para a mão, e o 3D dela
não precisa existir. O `install` chama isto para as peças que instalou."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
ASSETS = ROOT / "src/main/resources/assets/oldstories"
RULES = ROOT / "src/main/resources/data/oldstories/oldstories"
OUT = Path(__file__).resolve().parents[1] / "out" / "pixel"
PROPERTY = "oldstories:broken"


def refinable():
    """Os ids que uma regra de refino alcança: o mesmo teste do RefineRules.of no jogo."""
    rules = [json.loads(p.read_text(encoding="utf-8")) for p in sorted((RULES / "refine").glob("*.json"))]
    out = []
    for p in sorted((RULES / "equipment").glob("*.json")):
        d = json.loads(p.read_text(encoding="utf-8"))
        if any(r.get("min_tier", 0) <= d.get("tier", 0) <= r["max_tier"] and set(r["stats"]) & set(d.get("stats", {})) for r in rules):
            out.append(p.stem)
    return out


def snap(im: Image.Image, at=0.6, tilt=20) -> Image.Image:
    """Parte o desenho atravessado no eixo mais comprido, em dente de serra; a ponta cai ao lado: gira, recua e se afasta do eixo."""
    a = np.asarray(im.convert("RGBA")).astype(float)
    h, w = a.shape[:2]
    solid = a[..., 3] > 40
    ys, xs = np.nonzero(solid)
    c = np.array([xs.mean(), ys.mean()])
    val, vec = np.linalg.eigh(np.cov((np.stack([xs, ys], 1) - c).T))
    axis = vec[:, 1]
    axis = axis if axis[1] < 0 or (axis[1] == 0 and axis[0] > 0) else -axis          # aponta para a ponta, no alto do ícone
    side = np.array([-axis[1], axis[0]])                                             # para baixo e à direita

    def cut_at(x, y):
        """> 0 = do lado da ponta."""
        along = (x - c[0]) * axis[0] + (y - c[1]) * axis[1]
        across = (x - c[0]) * side[0] + (y - c[1]) * side[1]
        return along - place - (np.abs((across + 41) % 6 - 3) - 1.5) * 1.1

    y, x = np.mgrid[0:h, 0:w].astype(float)
    along = ((x - c[0]) * axis[0] + (y - c[1]) * axis[1])[solid]
    place = along.min() + (along.max() - along.min()) * at

    grey = a[..., :3].mean(-1, keepdims=True)
    dull = (a[..., :3] * 0.66 + grey * 0.34) * 0.86                                  # sem viço, sem virar sombra
    pivot = c + axis * place
    out = np.zeros_like(a)
    # a ponta: cada pixel de chegada busca o de origem (sem furos)
    for tilt_now in (tilt, tilt * 0.6, 0):
        g = np.radians(tilt_now)
        away = side * 4.6 - axis * 2.6
        rx, ry = x - pivot[0] - away[0], y - pivot[1] - away[1]
        sx = np.cos(g) * rx + np.sin(g) * ry + pivot[0]
        sy = -np.sin(g) * rx + np.cos(g) * ry + pivot[1]
        ix, iy = np.rint(sx).astype(int), np.rint(sy).astype(int)
        inside = (ix >= 0) & (ix < w) & (iy >= 0) & (iy < h)
        tip = np.zeros((h, w), bool)
        tip[inside] = solid[iy[inside], ix[inside]] & (cut_at(ix[inside], iy[inside]) > 0)
        whole = (solid & (cut_at(x, y) > 0)).sum()
        if tip.sum() > whole * 0.94:                                                 # não saiu do quadro
            break
    out[tip, :3], out[tip, 3] = dull[iy[tip], ix[tip]], 255
    _edge(out, tip, np.where(inside, cut_at(ix, iy), 9))
    body = solid & (cut_at(x, y) <= 0)
    halo = body.copy()                                                               # o corpo na frente, com um vão em volta da quebra
    for ox, oy in ((1, 0), (0, 1), (-1, 0), (0, -1)):
        halo |= np.roll(np.roll(body, ox, 1), oy, 0)
    out[halo & (np.abs(cut_at(x, y)) < 3)] = 0
    out[body, :3], out[body, 3] = dull[body], 255
    _edge(out, body, -cut_at(x, y))
    return Image.fromarray(out.clip(0, 255).astype(np.uint8), "RGBA")


def _edge(out, part, depth):
    """A quebra: a linha de dentro clara (o miolo vivo), sem contorno escuro: é por onde o olho vê que partiu."""
    line = part & (depth < 0.95)
    out[line, :3] = out[line, :3] * 0.3 + np.array([232, 226, 214.0]) * 0.7
    out[part & (depth >= 0.95) & (depth < 1.9), :3] *= 0.7


def install(names=None):
    """Desenha e liga o ícone quebrado das peças de `names` que se refinam (None = todas)."""
    done = []
    for name in refinable():
        if names is not None and name not in names:
            continue
        model = ASSETS / "models/item" / f"{name}.json"
        icon = ASSETS / "textures/item" / f"{name}.png"
        if not model.exists() or not icon.exists():
            print(f"quebrada: {name} sem ícone instalado, pulada")
            continue
        im = Image.open(icon).convert("RGBA")
        im = im.crop((0, 0, im.width, im.width))                                     # folha animada: o primeiro quadro
        dst = ASSETS / "textures/item/broken" / f"{name}.png"
        dst.parent.mkdir(parents=True, exist_ok=True)
        snap(im).save(dst)
        flat = ASSETS / "models/item/broken" / f"{name}.json"
        _write(flat, {"parent": "minecraft:item/generated", "textures": {"layer0": f"oldstories:item/broken/{name}"}})
        d = json.loads(model.read_text(encoding="utf-8"))
        rest = [o for o in d.get("overrides", []) if PROPERTY not in o["predicate"]]
        d["overrides"] = rest + [{"predicate": {PROPERTY: 1}, "model": f"oldstories:item/broken/{name}"}]   # o último que serve ganha
        _write(model, d)
        done.append(name)
    if done:
        print(f"quebradas: {len(done)} ícone(s) em textures/item/broken/")
    return done


def sheet(names):
    """Inteira e quebrada, lado a lado, no tamanho do inventário e ampliada."""
    k, cell = 4, 32 * 4 + 6
    im = Image.new("RGBA", (cell * 2 * 5 + 20, (cell + 6) * -(-len(names) // 5)), (139, 139, 139, 255))
    for i, n in enumerate(names):
        for j, p in enumerate((ASSETS / f"textures/item/{n}.png", ASSETS / f"textures/item/broken/{n}.png")):
            s = Image.open(p).convert("RGBA")
            s = s.crop((0, 0, s.width, s.width)).resize((32 * k, 32 * k), Image.NEAREST)
            im.alpha_composite(s, (i % 5 * cell * 2 + j * cell + 3, i // 5 * (cell + 6) + 3))
    im.save(OUT / "broken.png")


def _write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
