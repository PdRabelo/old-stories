"""O terreno da vitrine no pacote de mundo do osw (formato 4, docs/WORLDGEN.md), sem mudar o Java:

- raster de 16 blocos do mundo inteiro (a moldura de mesa/mundo.py);
- a vitrine em patches de 512 x 512 alinhados às regiões, com o alfa caindo na borda;
- a água como lagos de depth 0 (um por patamar de rio, um por lago);
- a bancada do E2 como aplainado (pad) com o chão no y dela;
- o chão por área e as árvores (sessão 2) como peças: templates sem ar, `reserve: false`;
- a pedra no ar (rochas.py: arco, beiral, cogumelo) também como peça, uma por item;
- por último, a camada manual (mesa/manual.py): o que foi feito à mão no jogo e recolhido.

No mundo oficial, cada região vira uma parcela (mesa/mundo.py) e o pacote junta todas.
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
from .. import manual, mundo as mundo_
from .montar import BORDA_ALFA, Terreno

DESIGN = Path(__file__).resolve().parents[2] / "design"
PATCH = 512


def _biomas(nomes: list[str]) -> Biomes:
    specs = {}
    for f in sorted((DESIGN / "biomes").glob("*.yaml")):
        for b in yaml.safe_load(f.read_text(encoding="utf-8")).get("biomes", []):
            specs[b["id"]] = b
    falta = [b for b in nomes if b not in specs]
    if falta:
        raise ValueError(f"biomas fora de design/biomes: {falta} (e do datapack do mod)")
    lst = [Biome(index=i, id=b, spec=specs[b]) for i, b in enumerate(nomes)]
    return Biomes(lst, {"default": nomes[0], "rules": []})


def _alfa(tx: int, tz: int) -> np.ndarray:
    """255 dentro da vitrine, caindo para 0 nos últimos BORDA_ALFA blocos de cada lado."""
    x = np.arange(tx) + 0.5
    z = np.arange(tz) + 0.5
    dx = np.minimum(x, tx - x)
    dz = np.minimum(z, tz - z)
    d = np.minimum(dz[:, None], dx[None, :])
    return np.round(255 * suave(d / BORDA_ALFA)).astype(np.uint8)


def _config(mo: mundo_.Moldura) -> WorldConfig:
    return WorldConfig(
        id=mo.id, seed=mo.semente & 0x7FFFFFFF, data_version=3955,
        min_x=mo.x, min_z=mo.z, size_x=mo.tam_x, size_z=mo.tam_z,
        sea_level=mo.mar, ocean_floor=mo.fundo, min_y=mo.y_min, height=mo.altura,
        detail=NoiseParams(seeds.seed(mo.semente, "detail"), 64.0, 0),
        warp=NoiseParams(seeds.seed(mo.semente, "biome_warp"), 64.0, 3), warp_amp=10.0)


def _pacote(cfg, biomas, altura, bioma, items, templates, cave) -> World:
    w = World(cfg=cfg, biomes=_biomas(biomas), rasters=Rasters(height_q=cfg.encode_h(altura),
                                                               biome=bioma.astype(np.uint8)), items=items)
    w.templates.update(templates)
    if cave is not None:                             # o teto áspero das câmaras (sem cavernas naturais)
        w.cave = cave
        w.extra["cave_params"] = cave.to_json()
    return w


def mundo(t: Terreno, veg=None) -> World:
    """O pacote de mundo só com esta região. `veg` = (Chao, Arvores) da sessão 2: entram como peças (sem ar,
    reserve false)."""
    cfg = _config(t.moldura)
    items, templates, cave = _itens(t, veg, cfg)
    return _pacote(cfg, t.biomas, t.grosso, t.bioma, items, templates, cave)


def parcela(t: Terreno, veg=None) -> mundo_.Parcela:
    """O que esta região dá ao mundo oficial."""
    items, templates, cave = _itens(t, veg, _config(t.moldura))
    i0, j0 = t.moldura.pixel(*t.origem)
    sl = (slice(i0, i0 + t.tamanho[1] // 16), slice(j0, j0 + t.tamanho[0] // 16))
    return mundo_.Parcela(regiao=t.vitrine.id, x=t.origem[0], z=t.origem[1], altura=t.grosso[sl].copy(),
                          bioma=t.bioma[sl].copy(), biomas=list(t.biomas), itens=items, templates=templates,
                          cave=cave, fontes=mundo_.digest(t.vitrine.pasta))


def juntar(mo: mundo_.Moldura, parcelas: list) -> World:
    """O mundo oficial inteiro: o mapa-mãe com as regiões por cima."""
    from .montar import BIOMAS
    biomas = list(dict.fromkeys([*BIOMAS, *mo.biomas, *(b for p in parcelas for b in p.biomas)]))
    altura, bioma = mundo_.continente(mo, biomas)
    items, templates, cave = WorldItems(), {}, None
    for p in parcelas:
        i0, j0 = mo.pixel(p.x, p.z)
        mundo_.colar(altura, p.altura, i0, j0)
        mundo_.colar(bioma, np.array([biomas.index(b) for b in p.biomas], dtype=np.uint8)[p.bioma], i0, j0)
        for k, lista in vars(p.itens).items():
            if isinstance(lista, list):
                getattr(items, k).extend(lista)
        templates.update(p.templates)
        cave = cave or p.cave
    mundo_.arredores(altura, bioma, [(*mo.pixel(p.x, p.z), *p.altura.shape) for p in parcelas], mo, biomas)
    # a camada manual de todas as regiões por último: ganha também da ferramenta da região vizinha
    items.pieces.sort(key=lambda pc: pc.manual)
    return _pacote(_config(mo), biomas, altura, bioma, items, templates, cave)


def _itens(t: Terreno, veg, cfg: WorldConfig):
    """(WorldItems, templates, CaveParams ou None) da vitrine."""
    v = t.vitrine
    cfg_v = v.config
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
    from .vaos import parametros
    cav = parametros(v)
    if veg is not None:
        from . import arvores, chao
        c, arv = veg
        pc, tc = chao.pecas(c, v.id, cfg.data_version)
        pa, ta = arvores.pecas(arv, t.origem, v.id, cfg.data_version)
        items.pieces += pc + pa
        tr.update(tc)
        tr.update(ta)
    pl = getattr(t, "plano", None)
    if pl is not None and pl.pecas:
        pp, tp = pecas_das_marcas(pl, t.origem, v.id, cfg.data_version)
        items.pieces += pp
        tr.update(tp)
    pm, tm = manual.pecas(t, cfg.data_version)       # o que foi feito à mão: por último, ganha de tudo
    items.pieces += pm
    tr.update(tm)
    return items, tr, cav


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
    return mundo_.save(v)


def mundo_inteiro(t: Terreno, veg=None) -> World:
    """O pacote que vai para o save: a vitrine solta, ou o mundo oficial com todas as regiões. As outras regiões vêm
    da última montagem delas nesta máquina; a que falta, ou mudou depois, é montada agora."""
    v = t.vitrine
    if not t.moldura.oficial:
        return mundo(t, veg)
    parcelas = []
    for pasta in mundo_.pastas(v):
        if pasta.name == v.id:
            p = parcela(t, veg)
        else:
            p = mundo_.guardada(pasta.name)
            if p is None or p.fontes != mundo_.digest(pasta):
                from ..dados import carregar
                from .montar import montar, vestir
                print(f"  região {pasta.name}: montando de novo (sem cópia em dia nesta máquina)", flush=True)
                t2 = montar(carregar(pasta))
                p = parcela(t2, vestir(t2))
        mundo_.guardar(p)
        parcelas.append(p)
    w = juntar(t.moldura, parcelas)
    for r, lado, degrau in mundo_.emendas(w.rasters.height_f(w.cfg), parcelas, t.moldura):
        if degrau > 24:
            print(f"  AVISO: {r}, borda {lado}: degrau de {degrau:.0f} blocos com o que está fora da região")
    return w


def exportar(t: Terreno, save: Path, veg=None, conferir=None) -> list[str]:
    """Escreve o pacote em <save>/oldstories/worldgen (servidor desligado). Devolve as regiões que mudaram.
    `conferir(regiões)` roda antes de escrever e pode recusar (a trava das edições à mão)."""
    from osw.export import package
    w = mundo_inteiro(t, veg)
    save.mkdir(parents=True, exist_ok=True)
    return package.write(w, save, check=conferir)
