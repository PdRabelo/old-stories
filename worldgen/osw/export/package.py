"""Pacote de mundo: o que o mod lê em <mundo>/oldstories/worldgen/.

Layout (format_version 4, ver docs/WORLDGEN.md):
  world.json                         configuração, parâmetros de ruído (e "caves": ruído do vão, ou null)
  biomes.json                        lista de ids; índice = posição
  surface.json                       regra de superfície por inclinação, uma entrada por bioma (ou null)
  ores.json                          regras de minério por província (índice = posição)
  raster/height/<sx>_<sz>.u16        512x512, uint16 little-endian, (h - min_y) * 16
  raster/biome/<sx>_<sz>.u8          512x512, índice de bioma
  raster/detail/<sx>_<sz>.u8         512x512, amplitude do ruído fino * 8
  raster/cave/<sx>_<sz>.u8           512x512, intensidade de caverna 0..255 (só se houver "caves")
  raster/ore/<sx>_<sz>.u8            512x512, província de minério (255 = nenhuma)
  patch/<id>.json|.u16|.a8           altura em resolução de bloco + alfa
  vector/r.<rx>.<rz>.json            itens que tocam a região (com margem), polilinhas recortadas
  templates/<caminho>.nbt            estruturas
  golden.json                        alturas e biomas esperados em pontos de teste
  golden_caves.json                  blocos de teste do vão: [{x, y, z, a}] (a = 1 se o vão abriu)
  golden_sky.json                    blocos de teste das ilhas voadoras: [{x, y, z, s}] (s = 1 se sólido)
  manifest.json                      hash por região
Arquivos do mod escritos fora do pacote: <mundo>/oldstories/regions/wg_*.json e spawn_zones/wg_*.json
"""

from __future__ import annotations

import json
import shutil
from collections import defaultdict
from pathlib import Path

import numpy as np

from .. import FORMAT_VERSION
from ..core.heightmodel import RIVER_BANK, ROAD_SHOULDER
from ..core.seeds import Rng, stable_hash
from ..core.world import RASTER_SCALE, REGION, SUPERTILE_PX
from ..pipeline import World

MARGIN = 2.0
HASH_VERSION = 2


def _dumps(obj) -> bytes:
    return (json.dumps(obj, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8")


def _regions_of(b, world_regions):
    x0, z0, x1, z1 = b
    for rz in range(int(np.floor(z0)) // REGION, int(np.floor(z1)) // REGION + 1):
        for rx in range(int(np.floor(x0)) // REGION, int(np.floor(x1)) // REGION + 1):
            if (rx, rz) in world_regions:
                yield rx, rz


def _clip_range(xz, reach, rx, rz):
    """Faixa contígua de segmentos [a, b] que chega a menos de `reach` da região. None se nenhum.

    Contígua de propósito: o segmento mais próximo de qualquer ponto da região (dentro do alcance) está
    nela, e a regra de empate (o primeiro vence) não muda."""
    bx0, bz0 = rx * REGION - reach, rz * REGION - reach
    bx1, bz1 = (rx + 1) * REGION + reach, (rz + 1) * REGION + reach
    first = last = None
    for i in range(len(xz) - 1):
        (ax, az), (cx, cz) = xz[i], xz[i + 1]
        if max(ax, cx) >= bx0 and min(ax, cx) <= bx1 and max(az, cz) >= bz0 and min(az, cz) <= bz1:
            if first is None:
                first = i
            last = i
    if first is None:
        return None
    return first, last


def region_vectors(world: World) -> dict[tuple[int, int], dict]:
    it = world.items
    regs = set(world.cfg.regions())
    out: dict[tuple[int, int], dict] = defaultdict(lambda: defaultdict(list))

    def put(key, rr, value):
        out[rr][key].append(value)

    for p in it.patches:
        for rr in _regions_of(p.bbox(MARGIN), regs):
            put("patches", rr, p.id)
    for l in it.lakes:
        j = l.to_json()
        for rr in _regions_of(l.bbox(MARGIN), regs):
            put("lakes", rr, j)
    for r in it.rivers:
        reach = r.width / 2 + RIVER_BANK + MARGIN
        xz = r.xz()
        for rr in _regions_of(r.bbox(RIVER_BANK + MARGIN), regs):
            rng = _clip_range(xz, reach, *rr)
            if rng is None:
                continue
            a, b = rng
            j = r.to_json()
            j["points"] = j["points"][a:b + 2]
            put("rivers", rr, j)
    for p in it.pads:
        j = p.to_json()
        for rr in _regions_of(p.bbox(MARGIN), regs):
            put("pads", rr, j)
    for r in it.roads:
        reach = r.width / 2 + ROAD_SHOULDER + MARGIN
        xz = [(p[0], p[2]) for p in r.points]
        for rr in _regions_of(r.bbox(ROAD_SHOULDER + MARGIN), regs):
            rng = _clip_range(xz, reach, *rr)
            if rng is None:
                continue
            a, b = rng
            j = r.to_json()
            j["points"] = j["points"][a:b + 2]
            j["kinds"] = j["kinds"][a:b + 1]
            put("roads", rr, j)
    for p in it.pieces:
        j = p.to_json()
        for rr in _regions_of(p.bbox(0), regs):
            put("pieces", rr, j)
    for b in it.reserved:
        for rr in _regions_of(b, regs):
            put("reserved", rr, list(b))
    for kind in ("chambers", "tunnels", "npcs", "abysses", "islands"):
        for item in getattr(it, kind, []):
            j = item.to_json()
            for rr in _regions_of(item.bbox(MARGIN), regs):
                put(kind, rr, j)
    return {k: dict(v) for k, v in sorted(out.items())}


def golden_points(world: World, n_random: int = 64):
    cfg = world.cfg
    rng = Rng(cfg.seed, "golden")
    pts = []
    for _ in range(n_random):
        pts.append((rng.int_between(cfg.min_x, cfg.min_x + cfg.size_x - 1),
                    rng.int_between(cfg.min_z, cfg.min_z + cfg.size_z - 1)))
    it = world.items
    for l in it.lakes[:40]:
        x0, z0, x1, z1 = l.bbox()
        pts.append((int((x0 + x1) / 2), int((z0 + z1) / 2)))
    for r in it.rivers[:40]:
        for x, _, z in r.points[::7]:
            pts.append((int(x), int(z)))
            pts.append((int(x + r.width / 2 + 2), int(z)))
    for r in it.roads[:40]:
        for x, _, z in r.points[::9]:
            pts.append((int(np.floor(x)), int(np.floor(z))))
    for p in it.pads[:60]:
        pts.append(((p.box[0] + p.box[2]) // 2, (p.box[1] + p.box[3]) // 2))
        pts.append((p.box[0] - 3, p.box[1] - 3))
    for p in it.patches[:20]:
        pts.append((p.x0 + p.w // 2, p.z0 + p.d // 2))
        pts.append((p.x0 + 5, p.z0 + 5))
    for a in getattr(it, "abysses", [])[:10]:
        # borda do abismo: em cima da linha e alguns blocos para dentro (rampa de `edge` blocos)
        for (x, z) in a.polygon[::23]:
            for dx, dz in ((0, 0), (1, 1), (-2, 0), (0, 3), (3, -1)):
                pts.append((int(np.floor(x)) + dx, int(np.floor(z)) + dz))
    xs = np.array([p[0] for p in pts])
    zs = np.array([p[1] for p in pts])
    hs = world.height(xs, zs)
    bs = world.biome(xs, zs)
    return [{"x": int(x), "z": int(z), "h": round(float(h), 4), "b": int(b)} for x, z, h, b in zip(xs, zs, hs, bs)]


def golden_caves(world: World, n_random: int = 300):
    """Blocos de teste do vão: dentro e em volta das câmaras e túneis, e sorteados nas áreas de caverna."""
    cfg = world.cfg
    it = world.items
    rng = Rng(cfg.seed, "golden_caves")
    pts = []
    for c in it.chambers:
        x0, z0, x1, z1 = c.bbox(4)
        for _ in range(60):
            x, z = rng.int_between(int(x0), int(x1)), rng.int_between(int(z0), int(z1))
            y = rng.int_between(int(c.floor - 3), int(c.center[1] + c.radius[1] + 6))
            pts.append((x, y, z))
    for t in it.tunnels[:40]:
        for (x, y, z) in t.points[::3]:
            for off in (0.0, t.width / 2 - 0.6, t.width / 2 + 0.4):
                for dy in (0, 1, t.side, t.height, t.height + 1):
                    pts.append((int(np.floor(x + off)), int(np.floor(y + 0.5)) + dy, int(np.floor(z))))
    if world.cave is not None and world.rasters.cave.any():
        rows, cols = np.nonzero(world.rasters.cave)
        tries = 0
        while len(pts) < 6000 and tries < n_random:
            tries += 1
            k = rng.int_between(0, len(rows) - 1)
            x = cfg.min_x + int(cols[k]) * RASTER_SCALE + rng.int_between(0, RASTER_SCALE - 1)
            z = cfg.min_z + int(rows[k]) * RASTER_SCALE + rng.int_between(0, RASTER_SCALE - 1)
            top = int(world.height(np.array([x]), np.array([z]))[0]) - world.cave.roof
            if top <= world.cave.min_y:
                continue
            for _ in range(4):
                pts.append((x, rng.int_between(world.cave.min_y, top), z))
    if not pts:
        return []
    xs = np.array([p[0] for p in pts], dtype=np.int64)
    ys = np.array([p[1] for p in pts], dtype=np.int64)
    zs = np.array([p[2] for p in pts], dtype=np.int64)
    air = world.carved(xs, ys, zs)
    return [{"x": int(x), "y": int(y), "z": int(z), "a": int(a)} for x, y, z, a in zip(xs, ys, zs, air)]


def golden_sky(world: World, per_island: int = 24, max_islands: int = 120):
    """Blocos de teste das ilhas voadoras: colunas sorteadas em volta de cada ilha, y perto do topo e do fundo."""
    from ..core.skymodel import island_span
    it = world.items
    if world.sky is None or not it.islands:
        return []
    rng = Rng(world.cfg.seed, "golden_sky")
    pts = []
    step = max(len(it.islands) // max_islands, 1)
    for isl in it.islands[::step]:
        x0, z0, x1, z1 = isl.bbox(2)
        for _ in range(per_island):
            x, z = rng.int_between(int(x0), int(x1)), rng.int_between(int(z0), int(z1))
            b, t, ins = island_span(isl, world.sky, np.array([x]), np.array([z]))
            if ins[0]:
                ys = [int(np.floor(t[0])) + d for d in (-1, 0, 1)] + [int(np.floor(b[0])) + d for d in (-1, 0, 1)]
            else:
                ys = [int(isl.top) + rng.int_between(-3, 3)]
            ys.append(rng.int_between(int(isl.top - isl.depth) - 2, int(isl.top + isl.dome) + 4))
            for y in ys:
                pts.append((x, y, z))
    xs = np.array([p[0] for p in pts], dtype=np.int64)
    ys = np.array([p[1] for p in pts], dtype=np.int64)
    zs = np.array([p[2] for p in pts], dtype=np.int64)
    solid = world.in_sky(xs, ys, zs)
    return [{"x": int(x), "y": int(y), "z": int(z), "s": int(v)} for x, y, z, v in zip(xs, ys, zs, solid)]


def files(world: World) -> dict[str, bytes]:
    """Todos os arquivos do pacote, caminho relativo -> bytes."""
    cfg = world.cfg
    out: dict[str, bytes] = {}
    wj = cfg.to_json()
    wj["format_version"] = FORMAT_VERSION
    has_cave = world.cave is not None
    wj["caves"] = world.extra.get("cave_params") if has_cave else None
    wj["sky"] = world.sky.to_json() if world.sky is not None else None
    out["world.json"] = _dumps(wj)
    out["biomes.json"] = _dumps([b.id for b in world.biomes.list])
    out["surface.json"] = _dumps(world.biomes.surface_json())
    ores = world.ores.to_json() if world.ores is not None else {"provinces": []}
    out["ores.json"] = _dumps(ores)
    has_ore = bool(ores["provinces"])
    sea = int(cfg.encode_h(cfg.ocean_floor + 1))

    for sz in range(cfg.tiles_z):
        for sx in range(cfg.tiles_x):
            sl = (slice(sz * SUPERTILE_PX, (sz + 1) * SUPERTILE_PX), slice(sx * SUPERTILE_PX, (sx + 1) * SUPERTILE_PX))
            # quadro que é só mar não vai para o disco: o mod lê a falta como "fora do mapa", que dá o mesmo mar
            if (world.outside_biome >= 0 and (world.rasters.height_q[sl] == sea).all()
                    and (world.rasters.biome[sl] == world.outside_biome).all() and not world.rasters.detail[sl].any()
                    and not world.rasters.cave[sl].any() and (world.rasters.ore[sl] == 255).all() and not has_ore):
                continue
            out[f"raster/height/{sx}_{sz}.u16"] = world.rasters.height_q[sl].astype("<u2").tobytes()
            out[f"raster/biome/{sx}_{sz}.u8"] = world.rasters.biome[sl].astype(np.uint8).tobytes()
            out[f"raster/detail/{sx}_{sz}.u8"] = world.rasters.detail[sl].astype(np.uint8).tobytes()
            if has_cave:
                out[f"raster/cave/{sx}_{sz}.u8"] = world.rasters.cave[sl].astype(np.uint8).tobytes()
            if has_ore:
                out[f"raster/ore/{sx}_{sz}.u8"] = world.rasters.ore[sl].astype(np.uint8).tobytes()

    for p in world.items.patches:
        out[f"patch/{p.id}.json"] = _dumps({"x0": p.x0, "z0": p.z0, "w": p.w, "d": p.d})
        out[f"patch/{p.id}.u16"] = cfg.encode_h(p.heights).astype("<u2").tobytes()
        out[f"patch/{p.id}.a8"] = p.alpha.astype(np.uint8).tobytes()

    vec = region_vectors(world)
    for (rx, rz), v in vec.items():
        out[f"vector/r.{rx}.{rz}.json"] = _dumps(v)

    for path, data in world.templates.items():
        out[f"templates/{path}.nbt"] = data

    out["golden.json"] = _dumps(golden_points(world))
    out["golden_caves.json"] = _dumps(golden_caves(world))
    out["golden_sky.json"] = _dumps(golden_sky(world))
    out["manifest.json"] = _dumps({"format_version": FORMAT_VERSION, "hash_version": HASH_VERSION,
                                   "regions": region_hashes(world, out, vec)})
    return out


def _window(raster, j0, i0, n, outside):
    """Recorte n x n do raster; o que cai fora da grade vale `outside`, como no jogo. Assim a borda da moldura não
    muda o hash de quem está perto dela: só muda se o vizinho mudar de verdade."""
    rows, cols = raster.shape
    out = np.full((n, n), outside, dtype=raster.dtype)
    a0, a1, b0, b1 = max(i0, 0), min(i0 + n, rows), max(j0, 0), min(j0 + n, cols)
    if a1 > a0 and b1 > b0:
        out[a0 - i0:a1 - i0, b0 - j0:b1 - j0] = raster[a0:a1, b0:b1]
    return out


def _by_name(index, names) -> bytes:
    """Raster de índices como nomes: mudar a ordem da lista, ou acrescentar um bioma, não muda o resultado."""
    used, inverse = np.unique(index, return_inverse=True)
    labels = [names.get(int(u), "") for u in used]
    order = np.argsort(np.array(labels), kind="stable")
    rank = np.empty(len(used), dtype=np.uint8)
    rank[order] = np.arange(len(used), dtype=np.uint8)
    return "\n".join(labels[k] for k in order).encode("utf-8") + b"\x00" + rank[inverse].tobytes()


def region_hashes(world: World, out: dict[str, bytes], vec=None) -> dict[str, str]:
    """Hash de tudo o que influencia cada região. Mudou o hash, a região precisa ser regenerada.

    Só entra o que a região usa (docs/MUNDO_METODO.md, seção 3): o tamanho e o canto da moldura ficam de fora, porque
    toda conta é em coordenada de mundo; bioma, superfície e minério entram pelo nome, e só os que aparecem ali."""
    cfg = world.cfg
    vec = vec if vec is not None else region_vectors(world)
    wj = json.loads(out["world.json"])
    for k in ("id", "min_x", "min_z", "size_x", "size_z"):
        wj.pop(k, None)
    caves, sky = _dumps(wj.pop("caves", None)), _dumps(wj.pop("sky", None))
    common = [b"v2", _dumps(wj)]
    surface = json.loads(out["surface.json"])
    ids = json.loads(out["biomes.json"])
    biome_names = {i: b + " " + json.dumps(surface[i] if i < len(surface) else None, sort_keys=True)
                   for i, b in enumerate(ids)}
    provinces = json.loads(out.get("ores.json", b'{"provinces": []}')).get("provinces", [])
    ore_names = {i: json.dumps(p, sort_keys=True) for i, p in enumerate(provinces)}
    sea = int(cfg.encode_h(cfg.ocean_floor + 1))
    outside_biome = max(world.outside_biome, 0)
    result = {}
    warp = int(np.ceil(cfg.warp_amp / RASTER_SCALE)) + 1
    for rx, rz in cfg.regions():
        # pixels do raster que cobrem a região, com margem (Catmull-Rom, deslocamento de bioma, inclinação)
        m = 3 + warp
        j0 = (rx * REGION - cfg.min_x) // RASTER_SCALE - m
        i0 = (rz * REGION - cfg.min_z) // RASTER_SCALE - m
        n = REGION // RASTER_SCALE + 2 * m + 1
        r = world.rasters
        cave = _window(r.cave, j0, i0, n, 0)
        parts = common + [_window(r.height_q, j0, i0, n, sea).tobytes(),
                          _by_name(_window(r.biome, j0, i0, n, outside_biome), biome_names),
                          _window(r.detail, j0, i0, n, 0).tobytes(), cave.tobytes(),
                          _by_name(_window(r.ore, j0, i0, n, 255), ore_names) if provinces else b""]
        v = vec.get((rx, rz)) or {}
        if cave.any() or v.get("chambers") or v.get("tunnels"):
            parts.append(caves)
        if v.get("islands"):
            parts.append(sky)
        if v:
            parts.append(_dumps(v))
            for pid in v.get("patches", []):
                parts += [out[f"patch/{pid}.u16"], out[f"patch/{pid}.a8"], out[f"patch/{pid}.json"]]
            for piece in v.get("pieces", []):
                parts.append(out[f"templates/{piece['template']}.nbt"])
        result[f"r.{rx}.{rz}"] = stable_hash(b"\x00".join(parts))
    return result


def region_hashes_v1(world: World, out: dict[str, bytes], vec=None) -> dict[str, str]:
    """O hash de antes de 2026-12-27, que incluía a moldura e as listas inteiras. Só para comparar com um save que
    ainda tem o manifesto antigo, sem mandar regenerar tudo na primeira vez."""
    cfg = world.cfg
    vec = vec if vec is not None else region_vectors(world)
    common = [out["world.json"], out["biomes.json"], out["surface.json"], out.get("ores.json", b"")]
    result = {}
    rows, cols = world.rasters.height_q.shape
    warp = int(np.ceil(cfg.warp_amp / RASTER_SCALE)) + 1
    for rx, rz in cfg.regions():
        parts = list(common)
        m = 3 + warp
        j0 = (rx * REGION - cfg.min_x) // RASTER_SCALE - m
        i0 = (rz * REGION - cfg.min_z) // RASTER_SCALE - m
        n = REGION // RASTER_SCALE + 2 * m + 1
        sl = (slice(max(i0, 0), min(i0 + n, rows)), slice(max(j0, 0), min(j0 + n, cols)))
        for r in (world.rasters.height_q, world.rasters.biome, world.rasters.detail, world.rasters.cave,
                  world.rasters.ore):
            parts.append(r[sl].tobytes())
        v = vec.get((rx, rz))
        if v:
            parts.append(_dumps(v))
            for pid in v.get("patches", []):
                parts += [out[f"patch/{pid}.u16"], out[f"patch/{pid}.a8"], out[f"patch/{pid}.json"]]
            for piece in v.get("pieces", []):
                parts.append(out[f"templates/{piece['template']}.nbt"])
        result[f"r.{rx}.{rz}"] = stable_hash(b"\x00".join(parts))
    return result


def changed_regions(world: World, data: dict[str, bytes], pkg: Path) -> list[str]:
    """Regiões que o pacote novo (`data`) muda em relação ao que está em `pkg`."""
    old = {}
    if (pkg / "manifest.json").exists():
        old = json.loads((pkg / "manifest.json").read_text(encoding="utf-8"))
    new = json.loads(data["manifest.json"])["regions"]
    if old and old.get("hash_version", 1) < HASH_VERSION:
        new = region_hashes_v1(world, data)
    old = old.get("regions", {})
    return sorted(k for k in set(old) | set(new) if old.get(k) != new.get(k))


def write(world: World, save_dir: Path, check=None) -> list[str]:
    """Escreve o pacote no save e devolve as regiões que mudaram desde o último export. `check(regiões)` roda antes de
    qualquer escrita e pode levantar uma exceção: é onde entra a trava das edições à mão (osw.regen.conferir)."""
    pkg = save_dir / "oldstories" / "worldgen"
    pending = []
    if (pkg / "dirty.json").exists():
        pending = json.loads((pkg / "dirty.json").read_text(encoding="utf-8"))

    data = files(world)
    changed = sorted(set(changed_regions(world, data, pkg)) | set(pending))
    if check is not None:
        check(changed)

    if pkg.exists():
        shutil.rmtree(pkg)
    for rel, blob in data.items():
        f = pkg / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(blob)
    (pkg / "dirty.json").write_bytes(_dumps(changed))

    _write_mod_files(save_dir / "oldstories" / "regions", world.mod_regions)
    _write_mod_files(save_dir / "oldstories" / "spawn_zones", world.mod_zones)
    return changed


def _write_mod_files(folder: Path, files_: dict[str, dict]):
    """Arquivos wg_*.json são da ferramenta; os outros (feitos à mão) nunca são tocados."""
    folder.mkdir(parents=True, exist_ok=True)
    for stale in folder.glob("wg_*.json"):
        if stale.stem not in files_:
            stale.unlink()
    for rid, rj in files_.items():
        (folder / f"{rid}.json").write_bytes(_dumps(rj))
