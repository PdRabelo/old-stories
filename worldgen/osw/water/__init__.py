"""Lagos e rios: desenhados à mão em design/water/*.yaml e derivados da drenagem (terrain: drainage)."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import yaml

from ..core.items import Lake, River

SPACING = 32.0      # distância entre pontos dos rios automáticos (blocos)


def load(design: Path) -> tuple[list[Lake], list[River]]:
    lakes, rivers = [], []
    for f in sorted((design / "water").glob("*.yaml")):
        raw = yaml.safe_load(f.read_text(encoding="utf-8")) or {}
        for l in raw.get("lakes", []):
            level = -10000 if str(l["level"]) == "auto" else int(l["level"])
            lakes.append(Lake(id=l["id"], level=level, depth=int(l["depth"]),
                              polygon=[(float(x), float(z)) for x, z in l["polygon"]],
                              bed=l.get("bed", "minecraft:gravel"), fluid=l.get("fluid", "minecraft:water")))
        for r in raw.get("rivers", []):
            rivers.append(River(id=r["id"], width=float(r["width"]), depth=float(r["depth"]),
                                points=[(float(x), int(lv), float(z)) for x, lv, z in r["points"]],
                                bed=r.get("bed", "minecraft:gravel")))
    return lakes, rivers


AUTO = -10000


def shore_ring(lake: Lake, out: float = 3.0):
    """Pontos 3 blocos para fora do polígono (direção oposta ao centro), a cada ~2 blocos da borda."""
    poly = lake.polygon
    ring = []
    for (ax, az), (bx, bz) in zip(poly, poly[1:] + poly[:1]):
        n = max(int(np.hypot(bx - ax, bz - az) // 2), 1)
        for k in range(n):
            ring.append((ax + (bx - ax) * k / n, az + (bz - az) * k / n))
    ring = np.array(ring)
    cx, cz = ring[:, 0].mean(), ring[:, 1].mean()
    vx, vz = ring[:, 0] - cx, ring[:, 1] - cz
    n = np.hypot(vx, vz)
    ox = np.floor(ring[:, 0] + vx / n * out).astype(np.int64)
    oz = np.floor(ring[:, 1] + vz / n * out).astype(np.int64)
    return ox, oz


def resolve_auto_levels(lakes: list[Lake], ground) -> None:
    """level: auto -> 1 abaixo do ponto mais baixo da margem (a água nunca transborda)."""
    for l in lakes:
        if l.level != AUTO:
            continue
        ox, oz = shore_ring(l)
        l.level = int(np.floor(float(np.min(ground(ox, oz))))) - 1


def _chaikin(pts, n=2):
    pts = np.asarray(pts, dtype=np.float64)
    for _ in range(n):
        if len(pts) < 3:
            break
        q = 0.75 * pts[:-1] + 0.25 * pts[1:]
        r = 0.25 * pts[:-1] + 0.75 * pts[1:]
        mid = np.empty((2 * len(q), 2))
        mid[0::2] = q
        mid[1::2] = r
        pts = np.vstack([pts[:1], mid, pts[-1:]])
    return pts


def _resample(pts, step):
    seg = np.hypot(*np.diff(pts, axis=0).T)
    cum = np.concatenate([[0.0], np.cumsum(seg)])
    total = cum[-1]
    n = max(int(np.ceil(total / step)), 1)
    s = np.linspace(0.0, total, n + 1)
    return np.stack([np.interp(s, cum, pts[:, 0]), np.interp(s, cum, pts[:, 1])], axis=1), s


def drainage_rivers(cfg, drainage, paths, spec, ground, existing: list[River], stop=None) -> list[River]:
    """Transforma caminhos da drenagem em rios do pacote.

    ground(x, z) -> chão sem rios (arrays). Nível: começa 1 abaixo do chão da nascente e nunca sobe;
    onde o chão desce, o nível desce junto (patamares; quedas de mais de 2 blocos viram cachoeira).
    O rio é partido em trechos quando a largura muda (a largura cresce com a raiz da área drenada).
    As cachoeiras da montanha vêm depois (add_falls).
    stop(xs, zs) -> bool (W7): o rio termina antes do primeiro ponto marcado (beira de abismo); a ponta fica
    presa no chão e a água não cai."""
    wmin, wmax = (float(v) for v in spec.get("width", [5, 15]))
    dmin, dmax = (float(v) for v in spec.get("depth", [2, 4]))
    ref = float(spec.get("width_area_km2", 400)) * 1e6
    sea = cfg.sea_level
    out = []
    used = {r.id for r in existing}
    main_levels = []   # (xs, zs, levels) dos rios já feitos, para os afluentes encontrarem o nível
    for n, path in enumerate(paths):
        xs, zs = drainage.world(np.array(path))
        area = drainage.area[np.array(path)]
        pts = _chaikin(np.stack([xs, zs], axis=1), 5)
        pts, s = _resample(pts, SPACING)
        # área ao longo do caminho reamostrado
        seg = np.hypot(np.diff(xs), np.diff(zs))
        cum_raw = np.concatenate([[0.0], np.cumsum(seg)])
        cum_raw = cum_raw * (s[-1] / max(cum_raw[-1], 1e-9))
        a = np.interp(s, cum_raw, area)
        g = ground(np.floor(pts[:, 0]).astype(np.int64), np.floor(pts[:, 1]).astype(np.int64))
        cut = stop(pts[:, 0], pts[:, 1]) if stop is not None else np.zeros(len(pts), dtype=bool)
        levels = []
        cur = None
        end = len(pts)
        for i in range(len(pts)):
            if cut[i]:
                end = i
                break
            lv = int(np.floor(g[i])) - 1
            cur = lv if cur is None else min(cur, lv)
            if g[i] < sea + 0.5:
                cur = sea
                end = i + 1
                break
            levels.append(cur)
        if len(levels) < end:
            levels.append(sea)
        pts = pts[:end]
        a = a[:end]
        levels = [max(lv, sea) for lv in levels[:end]]
        # afluente: o último ponto encosta num rio já traçado; não desce abaixo do nível dele
        for mx, mz, ml in main_levels:
            d = np.hypot(mx - pts[-1, 0], mz - pts[-1, 1])
            k = int(np.argmin(d))
            if d[k] < 48:
                levels[-1] = min(levels[-2] if len(levels) > 1 else levels[-1], max(ml[k], levels[-1]))
                break
        if len(pts) < 3:
            continue
        frac = np.sqrt(np.clip(a / ref, 0.0, 1.0))
        widths = np.round((wmin + (wmax - wmin) * frac) / 2.0) * 2.0 + 1.0
        depths = dmin + (dmax - dmin) * frac
        base = f"rio_auto_{n:03d}"
        while base in used:
            base += "_"
        used.add(base)
        start = 0
        part = 0
        for i in range(1, len(pts)):
            if widths[i] != widths[start] and i - start >= 4 or i == len(pts) - 1:
                piece = [(round(float(pts[k, 0]), 2), int(levels[k]), round(float(pts[k, 1]), 2))
                         for k in range(start, i + 1)]
                out.append(River(id=f"{base}_{part}", width=float(widths[start]),
                                 depth=round(float(depths[start]), 2), points=piece,
                                 bed=spec.get("bed", "minecraft:gravel")))
                part += 1
                start = i
        main_levels.append((pts[:, 0], pts[:, 1], np.array(levels)))
    return out


# ------------------------------------------------------------------------------------------ cachoeiras

FALL_DEFAULTS = {"max": 3, "min_y": 100, "drop": 12, "search": 96, "pool": 12, "reach": 2400, "step": 4.0}


def _main_donor(dr):
    """Para cada célula, a vizinha de montante com mais área (o "rio acima" na drenagem)."""
    donor = getattr(dr, "_donor", None)
    if donor is None:
        donor = np.full(len(dr.recv), -1, dtype=np.int64)
        best = np.full(len(dr.recv), -1.0)
        for k in np.flatnonzero(dr.recv >= 0):
            t = int(dr.recv[k])
            if dr.area[k] > best[t]:
                best[t] = dr.area[k]
                donor[t] = k
        dr._donor = donor
    return donor


def _upstream(dr, x, z, reach):
    """Polilinha (x, z) do caminho da drenagem acima do ponto, seguindo a vizinha de mais área."""
    rows, cols = dr.filled.shape
    j = int(round((x - dr.origin[0]) / dr.cell))
    i = int(round((z - dr.origin[1]) / dr.cell))
    if not (0 <= i < rows and 0 <= j < cols):
        return None
    donor = _main_donor(dr)
    k = i * cols + j
    cells = []
    for _ in range(int(reach // dr.cell)):
        k = int(donor[k])
        if k < 0:
            break
        cells.append(k)
    if len(cells) < 2:
        return None
    xs, zs = dr.world(np.array(cells))
    pts = np.vstack([[x, z], np.stack([xs, zs], axis=1)])
    return _chaikin(pts, 3)


def add_falls(cfg, drainage, rivers: list[River], spec: dict, ground) -> list[dict]:
    """Cachoeira saindo da montanha, ligada à drenagem (W5).

    Os rios da drenagem nascem onde a área drenada passa do limite, quase sempre já na planície. Aqui
    a nascente sobe pelo caminho da drenagem (a vizinha de montante com mais área) até o primeiro
    trecho íngreme: onde o chão sobe `drop` blocos em no máximo `search` blocos, acima de `min_y`.
    O rio ganha, de montante para jusante:
      P -> Q  poço de `pool` blocos cavado na encosta, água em chão(Q) - 2
      Q -> B  garganta no nível do pé da subida (o desnível em Q é a queda)
      B -> nascente antiga  rio normal da drenagem (o nível acompanha o chão e nunca sobe)
    Só entra se a margem do poço segura a água. Mexe no primeiro trecho (_0) de cada rio automático e
    devolve [{river, x, z, top, bottom}] (x, z = a borda da queda)."""
    f = dict(FALL_DEFAULTS)
    f.update(spec or {})
    out = []
    step = float(f["step"])
    for r in rivers:
        if len(out) >= int(f["max"]):
            break
        if not (r.id.startswith("rio_auto_") and r.id.endswith("_0")):
            continue
        hx, lv0, hz = r.points[0]
        up = _upstream(drainage, hx, hz, float(f["reach"]))
        if up is None:
            continue
        dense, _ = _resample(up, step)
        g = ground(np.floor(dense[:, 0]).astype(np.int64), np.floor(dense[:, 1]).astype(np.int64)).astype(np.float64)
        win = max(int(f["search"] // step), 2)
        q = b = None
        for k in range(1, len(g)):
            lo = max(0, k - win)
            kb = lo + int(np.argmin(g[lo:k + 1]))
            if g[k] >= f["min_y"] and g[k] - g[kb] >= f["drop"]:
                q, b = k, kb
                break
        if q is None:
            continue
        # P: `pool` blocos acima de Q no mesmo caminho
        kp = min(q + max(int(f["pool"] // step), 1), len(dense) - 1)
        if kp == q:
            continue
        top = int(np.floor(g[q])) - 2
        # trecho normal B -> nascente: nível acompanha o chão, nunca abaixo do nível da nascente
        normal = []
        cur = None
        for k in range(b, -1, -1):
            lv = int(np.floor(g[k])) - 1
            cur = lv if cur is None else min(cur, lv)
            normal.append(max(cur, int(lv0)))
        bottom = normal[0]
        if top - bottom < f["drop"] - 2:
            continue
        # margem do poço: anel em volta de P..Q, a w/2 + 2 blocos do eixo, acima da água
        ux, uz = dense[kp] - dense[q]
        n = float(np.hypot(ux, uz)) or 1.0
        ux, uz = ux / n, uz / n
        off = r.width / 2 + 2
        ring = []
        for t in np.linspace(0.0, 1.0, 7):
            cx, cz = dense[q] + (dense[kp] - dense[q]) * t
            ring += [(cx - uz * off, cz + ux * off), (cx + uz * off, cz - ux * off)]
        ring.append((dense[kp][0] + ux * off, dense[kp][1] + uz * off))
        rx = np.floor([pt[0] for pt in ring]).astype(np.int64)
        rz = np.floor([pt[1] for pt in ring]).astype(np.int64)
        if float(np.min(ground(rx, rz))) < top + 1:
            continue
        # pontos: P e Q; Q -> B é garganta (o nível de Q vale até B); depois B..nascente a cada SPACING
        new = [(round(float(dense[kp][0]), 2), top, round(float(dense[kp][1]), 2)),
               (round(float(dense[q][0]), 2), bottom, round(float(dense[q][1]), 2))]
        every = max(int(SPACING // step), 1)
        for k in range(b, 0, -every):
            new.append((round(float(dense[k][0]), 2), normal[b - k], round(float(dense[k][1]), 2)))
        r.points = new + list(r.points)
        out.append({"river": r.id, "x": round(float(dense[q][0]), 1), "z": round(float(dense[q][1]), 1),
                    "top": top, "bottom": bottom})
    return out
