"""O terreno da vitrine no pacote de mundo do osw (formato 4, docs/WORLDGEN.md), sem mudar o Java:

- raster de 16 blocos do mundo inteiro (8192 x 8192 centrado no spawn) com as mesmas pinceladas;
- a vitrine em 16 patches de 512 x 512 alinhados às regiões, com o alfa caindo na borda;
- a água como lagos de depth 0 (um por patamar de rio, um por lago);
- a bancada do E2 como aplainado (pad) com o chão no y dela;
- o chão por área e as árvores (sessão 2) como peças: templates sem ar, `reserve: false`;
- a pedra no ar (rochas.py: arco, beiral, cogumelo) também como peça, uma por item.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import yaml

from osw.biomes import Biome, Biomes
from osw.core import seeds
from osw.core.items import Lake, Pad, Patch, WorldItems
from osw.core.world import NoiseParams, Rasters, WorldConfig
from osw.pipeline import World

from .campo import suave
from .montar import BIOMAS, BORDA_ALFA, MUNDO_MIN, MUNDO_TAM, Terreno

DESIGN = Path(__file__).resolve().parents[2] / "design"
PATCH = 512


def _biomas() -> Biomes:
    specs = {}
    for f in sorted((DESIGN / "biomes").glob("*.yaml")):
        for b in yaml.safe_load(f.read_text(encoding="utf-8")).get("biomes", []):
            specs[b["id"]] = b
    falta = [b for b in BIOMAS if b not in specs]
    if falta:
        raise ValueError(f"biomas fora de design/biomes: {falta} (e do datapack do mod)")
    lst = [Biome(index=i, id=b, spec=specs[b]) for i, b in enumerate(BIOMAS)]
    return Biomes(lst, {"default": BIOMAS[0], "rules": []})


def _alfa(tx: int, tz: int) -> np.ndarray:
    """255 dentro da vitrine, caindo para 0 nos últimos BORDA_ALFA blocos de cada lado."""
    x = np.arange(tx) + 0.5
    z = np.arange(tz) + 0.5
    dx = np.minimum(x, tx - x)
    dz = np.minimum(z, tz - z)
    d = np.minimum(dz[:, None], dx[None, :])
    return np.round(255 * suave(d / BORDA_ALFA)).astype(np.uint8)


def mundo(t: Terreno, veg=None) -> World:
    """O pacote de mundo. `veg` = (Chao, Arvores) da sessão 2: entram como peças (sem ar, reserve false)."""
    v = t.vitrine
    cfg_v = v.config
    semente = seeds.seed("mesa", getattr(v, "semente", None) or v.id)
    cfg = WorldConfig(
        id=f"vitrine_{v.id}", seed=semente & 0x7FFFFFFF, data_version=3955,
        min_x=MUNDO_MIN, min_z=MUNDO_MIN, size_x=MUNDO_TAM, size_z=MUNDO_TAM,
        sea_level=int(cfg_v["nivel_do_mar"]), ocean_floor=38, min_y=int(cfg_v["y_min"]),
        height=int(cfg_v["altura"]),
        detail=NoiseParams(seeds.seed(semente, "detail"), 64.0, 0),
        warp=NoiseParams(seeds.seed(semente, "biome_warp"), 64.0, 3), warp_amp=10.0)
    q = cfg.encode_h(t.grosso)
    rasters = Rasters(height_q=q, biome=t.bioma.astype(np.uint8))

    items = WorldItems()
    ox, oz = t.origem
    tx, tz = t.tamanho
    alfa = _alfa(tx, tz)
    hq = cfg.decode_h(cfg.encode_h(t.h))
    for j in range(0, tz, PATCH):
        for i in range(0, tx, PATCH):
            x0, z0 = ox + i, oz + j
            items.patches.append(Patch(id=f"{v.id}_{x0 // PATCH}_{z0 // PATCH}", x0=x0, z0=z0,
                                       heights=hq[j:j + PATCH, i:i + PATCH].copy(),
                                       alpha=alfa[j:j + PATCH, i:i + PATCH].copy()))
    for lk in t.agua.itens:
        items.lakes.append(Lake(id=lk.id, level=lk.level, depth=lk.depth, bed=lk.bed,
                                polygon=[(round(x + ox, 2), round(z + oz, 2)) for x, z in lk.polygon]))
    from .vaos import camaras
    items.chambers += camaras(v, mundo=True)
    from . import rochas                             # pedra no ar (arco, beiral, cogumelo): uma peça cada
    pr, tr = rochas.pecas(rochas.da_vitrine(t), t.origem, v.id, cfg.data_version)
    items.pieces += pr
    from .caverna import vida                        # a caverna viva: piso, plantas, luz, colunas, pedra emendada
    cv, _ = vida(v, t.h)
    pc_, tc_ = rochas.pecas(cv, t.origem, v.id, cfg.data_version)
    items.pieces += pc_
    tr.update(tc_)
    b = cfg_v.get("mundo", {}).get("bancada")
    if b:
        items.pads.append(Pad(id="bancada", box=(b["x"], b["z"], b["x"] + b["tamanho"] - 1, b["z"] + b["tamanho"] - 1),
                              y=int(b["y"]), blend=24))
    w = World(cfg=cfg, biomes=_biomas(), rasters=rasters, items=items)
    w.templates.update(tr)
    from .vaos import parametros
    cav = parametros(v)                              # o teto áspero das câmaras (sem cavernas naturais)
    if cav is not None:
        w.cave = cav
        w.extra["cave_params"] = cav.to_json()
    if veg is not None:
        from . import arvores, chao
        c, arv = veg
        pc, tc = chao.pecas(c, v.id, cfg.data_version)
        pa, ta = arvores.pecas(arv, t.origem, v.id, cfg.data_version)
        items.pieces += pc + pa
        w.templates.update(tc)
        w.templates.update(ta)
    pl = getattr(t, "plano", None)
    if pl is not None and pl.pecas:
        pp, tp = pecas_das_marcas(pl, t.origem, v.id, cfg.data_version)
        items.pieces += pp
        w.templates.update(tp)
    return w


def pecas_das_marcas(pl, origem, vitrine_id: str, data_version: int):
    """As peças das marcas da mesa (obras no lugar, cercas, pontes, lavouras, arrimos): uma peça cada."""
    from osw.build.template import Template
    from osw.core.items import Piece
    ox, oz = origem
    pieces, templates = [], {}
    for pc in pl.pecas:
        t = Template()
        t.blocks.update(pc.blocos)
        (x0, y0, z0), _ = t.bounds()
        nome = f"mesa/{vitrine_id}/marcas/{pc.nome}"
        templates[nome] = t.to_nbt(data_version)
        pieces.append(Piece(id=nome, template=nome, pos=(ox + x0, y0, oz + z0), size=t.size(), reserve=pc.reserve))
    return pieces, templates


def save_da_vitrine(v) -> Path:
    return (v.pasta / v.config["mundo"]["save"]).resolve()


def exportar(t: Terreno, save: Path, veg=None) -> list[str]:
    """Escreve o pacote em <save>/oldstories/worldgen (servidor desligado). Devolve as regiões que mudaram."""
    from osw.export import package
    w = mundo(t, veg)
    save.mkdir(parents=True, exist_ok=True)
    return package.write(w, save)
