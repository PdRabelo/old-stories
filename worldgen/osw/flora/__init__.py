"""Flora desenhada (W6): árvores gigantes como gerador próprio, espalhadas por bosques.

design/flora/*.yaml:
  trees:   <id>: espécie (blocos, altura, tronco, raízes, galhos, copa, trepadeira)
  groves:  [{id, trees: [[espécie, peso], ...], polygon?, biome?, spacing, density, clear, max_drop}]

Cada espécie gera `variants` templates (seed da espécie + índice) e cada um sai nas 4 rotações. O bosque
é uma grade de `spacing` blocos com no máximo uma árvore por célula, num ponto sorteado pela célula (a
seed é a do bosque e da célula: mudar uma estrada só tira as árvores que ela toca, as outras ficam onde
estavam). As árvores são peças comuns com `reserve: false` (a vegetação do bioma nasce em volta) e o
mod só cola o template: nada aqui precisa do Java.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import yaml

from ..build.template import State, Template, rotate_state
from ..core.geom import point_in_polygon
from ..core.items import Piece
from ..core.seeds import Rng
from ..terrain.shapes import _segments, dist_to_segments

ROOT_DEPTH = 4          # o tronco e as raízes descem até 4 blocos abaixo do chão (encosta não deixa vão)


@dataclass
class TreeTemplate:
    template: Template
    anchor: tuple[int, int, int]     # base do tronco (centro, camada do chão) no template normalizado
    params: dict = field(default_factory=dict)


def _leaf(name):
    return State.of(name, distance=1, persistent=True, waterlogged=False)


def _log(name, axis="y"):
    return State.of(name, axis=axis)


def _rng_range(rng, r, integer=True):
    if isinstance(r, (int, float)):
        return r
    if integer:
        return rng.int_between(int(r[0]), int(r[1]))
    return r[0] + (r[1] - r[0]) * rng.random()


def build_tree(spec: dict, rng: Rng) -> TreeTemplate:
    """Árvore gigante: tronco T x T (com leve inclinação), raízes em aleta, galhos subindo para fora com
    um tufo na ponta, copa achatada no alto e trepadeira no tronco (opcional). y = 0 é o chão."""
    t = Template()
    log, leaves = spec["log"], spec["leaves"]
    T = int(_rng_range(rng, spec.get("trunk", [2, 3])))
    H = int(_rng_range(rng, spec.get("height", [24, 32])))
    lean = float(spec.get("lean", 0.0))
    ang = rng.random() * 2 * math.pi
    lx, lz = math.cos(ang) * lean * rng.random(), math.sin(ang) * lean * rng.random()

    def is_log(x, y, z):
        s = t.get(x, y, z)
        return s is not None and s.name.endswith(("_log", "_wood"))

    def put_log(x, y, z, axis="y"):
        t.set(x, y, z, _log(log, axis))

    def put_leaf(x, y, z):
        if not is_log(x, y, z):
            t.set(x, y, z, _leaf(leaves))

    def trunk_at(y):
        return int(round(lx * max(y, 0))), int(round(lz * max(y, 0)))

    # tronco (a base alarga em cruz nos 2 primeiros blocos)
    for y in range(-ROOT_DEPTH, H):
        ox, oz = trunk_at(y)
        for x in range(ox, ox + T):
            for z in range(oz, oz + T):
                put_log(x, y, z)
        if y < 2 and spec.get("flare", True):
            for i in range(T):
                for (x, z) in ((ox - 1, oz + i), (ox + T, oz + i), (ox + i, oz - 1), (ox + i, oz + T)):
                    put_log(x, y, z)
    cx, cz = T / 2, T / 2           # centro do tronco na base (canto em 0, 0)

    # raízes em aleta: descem enquanto se afastam; embaixo de cada uma, tronco até o fundo
    n_roots = int(_rng_range(rng, spec.get("roots", [4, 6])))
    a0 = rng.random() * 2 * math.pi
    for i in range(n_roots):
        a = a0 + 2 * math.pi * i / n_roots + (rng.random() - 0.5) * 0.6
        L = rng.int_between(4, int(spec.get("root_length", 8)))
        ca, sa = math.cos(a), math.sin(a)
        axis = "x" if abs(ca) > abs(sa) else "z"
        for s in range(1, L + 1):
            px = int(math.floor(cx + ca * (T / 2 + s)))
            pz = int(math.floor(cz + sa * (T / 2 + s)))
            top = int(round(2.0 - s * 0.6))
            for y in range(-ROOT_DEPTH, top + 1):
                if not is_log(px, y, pz):
                    put_log(px, y, pz, axis if y == top else "y")

    # galhos: saem do tronco subindo para fora; tufo de folha na ponta
    tufts = []
    n_br = int(_rng_range(rng, spec.get("branches", [3, 5])))
    lo, hi = spec.get("branch_height", [0.5, 0.85])
    b0 = rng.random() * 2 * math.pi
    for i in range(n_br):
        a = b0 + 2 * math.pi * i / n_br + (rng.random() - 0.5) * 0.8
        y0 = int(H * (lo + (hi - lo) * rng.random()))
        L = rng.int_between(*spec.get("branch_length", [5, 9]))
        rise = float(spec.get("branch_rise", 0.5))
        ox, oz = trunk_at(y0)
        ca, sa = math.cos(a), math.sin(a)
        axis = "x" if abs(ca) > abs(sa) else "z"
        end = None
        for s in range(1, L + 1):
            px = int(math.floor(ox + cx + ca * (T / 2 + s)))
            pz = int(math.floor(oz + cz + sa * (T / 2 + s)))
            py = int(round(y0 + s * rise))
            put_log(px, py, pz, axis)
            end = (px, py, pz)
        if end:
            tufts.append((end, rng.int_between(*spec.get("tuft", [3, 4]))))

    # copa no alto do tronco
    ox, oz = trunk_at(H)
    crown = int(_rng_range(rng, spec.get("crown", [7, 10])))
    tufts.append(((int(math.floor(ox + cx)), H, int(math.floor(oz + cz))), crown))
    squash = float(spec.get("squash", 0.55))
    for (bx, by, bz), r in tufts:
        ry = max(2.0, r * squash)
        for dx in range(-r, r + 1):
            for dz in range(-r, r + 1):
                for dy in range(-int(ry), int(ry) + 1):
                    d = math.sqrt((dx / r) ** 2 + (dy / ry) ** 2 + (dz / r) ** 2)
                    if d > 1.0:
                        continue
                    if d > 0.72 and rng.chance(0.35):
                        continue
                    put_leaf(bx + dx, by + dy, bz + dz)

    # trepadeira no tronco
    vine = float(spec.get("vines", 0.0))
    if vine > 0:
        for y in range(1, H - 2):
            ox, oz = trunk_at(y)
            faces = [(ox - 1, oz + i, "east") for i in range(T)] + [(ox + T, oz + i, "west") for i in range(T)] + \
                    [(ox + i, oz - 1, "south") for i in range(T)] + [(ox + i, oz + T, "north") for i in range(T)]
            for (x, z, side) in faces:
                if t.get(x, y, z) is None and rng.chance(vine):
                    props = {s: (s == side) for s in ("north", "south", "east", "west")}
                    t.set(x, y, z, State.of("minecraft:vine", up=False, **props))

    (x0, y0, z0), _ = t.bounds()
    norm = t.normalized()
    anchor = (int(math.floor(cx)) - x0, -y0, int(math.floor(cz)) - z0)
    return TreeTemplate(norm, anchor, {"trunk": T, "height": H, "crown": crown, "branches": n_br})


def rotate_tree(tt: TreeTemplate, steps: int) -> TreeTemplate:
    """Gira template e âncora juntos (mesma conta de Template.rotated)."""
    t, (ax, ay, az) = tt.template, tt.anchor
    for _ in range(steps % 4):
        r = Template()
        for (x, y, z), s in t.blocks.items():
            r.blocks[(-z, y, x)] = rotate_state(s)
        ax, az = -az, ax
        (x0, _, z0), _ = r.bounds()
        t = r.normalized()
        ax, az = ax - x0, az - z0
    return TreeTemplate(t, (ax, ay, az), tt.params)


@dataclass
class FloraOutput:
    pieces: list = field(default_factory=list)
    templates: dict = field(default_factory=dict)
    notes: list = field(default_factory=list)
    errors: list = field(default_factory=list)
    trees: list = field(default_factory=list)      # (x, z, espécie) para a prévia


def load(design: Path) -> dict:
    spec = {"trees": {}, "groves": []}
    d = design / "flora"
    if not d.exists():
        return spec
    for f in sorted(d.glob("*.yaml")):
        y = yaml.safe_load(f.read_text(encoding="utf-8")) or {}
        spec["trees"].update(y.get("trees", {}) or {})
        spec["groves"] += y.get("groves", []) or []
    return spec


def used_blocks(spec: dict) -> set[str]:
    out = set()
    for t in spec.get("trees", {}).values():
        out |= {t["log"], t["leaves"]}
        if t.get("vines"):
            out.add("minecraft:vine")
    return out


def _obstacles(world, clear):
    """Segmentos (com folga própria) e caixas onde árvore não nasce: estradas, rios, lagos, lugares,
    lotes, peças."""
    lines = []
    for r in world.items.roads:
        lines.append((_segments([(p[0], p[2]) for p in r.points]), r.width / 2 + clear))
    for r in world.items.rivers:
        lines.append((_segments(r.xz()), r.width / 2 + clear))
    for lk in world.items.lakes:
        lines.append((_segments(lk.polygon, closed=True), clear))
    boxes = [tuple(b) for b in world.items.reserved]
    boxes += [p.box for p in world.items.pads]
    boxes += [p.bbox() for p in world.items.pieces if p.reserve]     # dungeon e outra árvore não contam
    for info in world.places.values():
        if info.get("bbox"):
            boxes.append(tuple(info["bbox"]))
    return lines, [(b[0] - clear, b[1] - clear, b[2] + clear, b[3] + clear) for b in boxes]


def build(world, spec: dict) -> FloraOutput:
    out = FloraOutput()
    cfg = world.cfg
    species = spec.get("trees", {})
    for g in spec.get("groves", []):
        gid = g["id"]
        bad = [s for s, _ in g.get("trees", []) if s not in species]
        if bad:
            out.errors.append(f"bosque {gid}: espécie {', '.join(bad)} não existe em design/flora")
            continue
        variants = {}
        for sid, _ in g["trees"]:
            n = int(species[sid].get("variants", 12))
            vs = []
            for i in range(n):
                tt = build_tree(species[sid], Rng(cfg.seed, "flora", sid, i))
                for k in range(4):
                    vs.append(rotate_tree(tt, k))
            variants[sid] = vs

        spacing = float(g.get("spacing", 32))
        clear = float(g.get("clear", 12))
        jitter = float(g.get("jitter", 0.3))
        density = float(g.get("density", 0.7))
        max_drop = float(g.get("max_drop", 6))
        if g.get("polygon"):
            poly = [tuple(p) for p in g["polygon"]]
            x0, x1 = min(p[0] for p in poly), max(p[0] for p in poly)
            z0, z1 = min(p[1] for p in poly), max(p[1] for p in poly)
        else:
            poly = None
            x0, z0 = cfg.min_x, cfg.min_z
            x1, z1 = cfg.min_x + cfg.size_x, cfg.min_z + cfg.size_z
        i0, i1 = int(math.floor(x0 / spacing)), int(math.ceil(x1 / spacing))
        j0, j1 = int(math.floor(z0 / spacing)), int(math.ceil(z1 / spacing))
        I, J = np.meshgrid(np.arange(i0, i1), np.arange(j0, j1))
        I, J = I.ravel(), J.ravel()
        # ponto e decisões por célula (seed do bosque + célula)
        px, pz, keep, pick, var = [], [], [], [], []
        weights = [(s, w) for s, w in g["trees"]]
        for i, j in zip(I, J):
            r = Rng(cfg.seed, "flora", gid, int(i), int(j))
            px.append((i + 0.5 + (r.random() * 2 - 1) * jitter) * spacing)
            pz.append((j + 0.5 + (r.random() * 2 - 1) * jitter) * spacing)
            keep.append(r.chance(density))
            sid = r.weighted(weights)
            pick.append(sid)
            var.append(r.int_between(0, len(variants[sid]) - 1))
        px = np.floor(np.array(px)).astype(np.int64)
        pz = np.floor(np.array(pz)).astype(np.int64)
        ok = np.array(keep, dtype=bool)
        ok &= (px > cfg.min_x + 48) & (px < cfg.min_x + cfg.size_x - 48)
        ok &= (pz > cfg.min_z + 48) & (pz < cfg.min_z + cfg.size_z - 48)
        if poly is not None:
            ok &= point_in_polygon(px + 0.5, pz + 0.5, poly)
        if g.get("biome"):
            want = {world.biomes.index(b) for b in ([g["biome"]] if isinstance(g["biome"], str) else g["biome"])}
            bi = world.biome(px[ok] + 0.5, pz[ok] + 0.5)
            sub = np.isin(bi.astype(np.int64), list(want))
            ok[np.flatnonzero(ok)[~sub]] = False
        lines, boxes = _obstacles(world, clear)
        idx = np.flatnonzero(ok)
        if len(idx):
            fx, fz = px[idx].astype(np.float64), pz[idx].astype(np.float64)
            hit = np.zeros(len(idx), dtype=bool)
            for (bx0, bz0, bx1, bz1) in boxes:
                hit |= (fx >= bx0) & (fx <= bx1) & (fz >= bz0) & (fz <= bz1)
            for segs, off in lines:
                if segs:
                    hit |= dist_to_segments(fx, fz, segs, off + 1) < off
            ok[idx[hit]] = False
        # chão: o tronco fica no menor chão de um anel de 6 blocos; encosta forte ou água recusam
        idx = np.flatnonzero(ok)
        ring = [(0, 0)] + [(int(round(6 * math.cos(a))), int(round(6 * math.sin(a))))
                           for a in np.linspace(0, 2 * math.pi, 8, endpoint=False)]
        gs = np.stack([world.ground(px[idx] + dx, pz[idx] + dz) for dx, dz in ring])
        gmin, gmax = gs.min(axis=0), gs.max(axis=0)
        good = (gmax - gmin <= max_drop) & (gmin >= cfg.sea_level + 1)
        count = {}
        known = {}      # (espécie, variante) -> (caminho, tamanho): o hash do template é caro (W7)
        for k, n in enumerate(idx):
            if not good[k]:
                continue
            sid = pick[n]
            tt = variants[sid][var[n]]
            key = (sid, int(var[n]))
            if key not in known:
                known[key] = (f"flora/{sid}/{tt.template.content_hash()}", tt.template.size())
            path, (sx, sy, sz) = known[key]
            if path not in out.templates:
                out.templates[path] = tt.template.to_nbt(cfg.data_version)
            base = int(math.floor(gmin[k]))
            ax, ay, az = tt.anchor
            pos = (int(px[n]) - ax, base - ay, int(pz[n]) - az)
            if pos[1] + sy > cfg.min_y + cfg.height:
                continue
            out.pieces.append(Piece(id=f"flora/{gid}/{I[n]}_{J[n]}", template=path, pos=pos, size=(sx, sy, sz),
                                    reserve=False))
            out.trees.append((int(px[n]), int(pz[n]), sid))
            count[sid] = count.get(sid, 0) + 1
        out.notes.append(f"bosque {gid}: " + ", ".join(f"{n} {s}" for s, n in sorted(count.items()))
                         + f" ({len({p.template for p in out.pieces if p.id.startswith('flora/' + gid + '/')})} templates)")
    return out
