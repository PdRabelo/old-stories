"""python -m forge.block build [nome ...|all]    (rodar de dentro de art/)
   python -m forge.block install [nome ...|all]  build + copia textura, modelo, blockstate e defs

Gera em art/forge/out/block/: <nome>_<face>.png, <nome>.txt (grade de chaves), <nome>_card.png
(faces, repetição 3x3, cubo e cena), overview.png e qa.txt.

O install escreve, para cada bloco:
  assets/oldstories/textures/block/<textura>.png
  assets/oldstories/models/block/<nome>.json      modelo
  assets/oldstories/blockstates/<nome>.json       estado
  assets/oldstories/models/item/<nome>.json       item na mão/inventário
  data/oldstories/loot_table/blocks/<nome>.json   dropa o próprio bloco (1.21: loot_table, singular)
  lang: block.oldstories.<nome>

Pontos de coleta (kind node, ver node.py) escrevem no lugar de textura/modelo:
  assets/oldstories/textures/block/node/<modelo>.png   uma por estágio x arranjo
  assets/oldstories/models/block/node/<modelo>.json
  data/oldstories/oldstories/harvest_node/<nome>.json  regras de coleta (de META["harvest"])
  data/oldstories/loot_table/harvest/<nome>.json       o que a coleta dá (de META["loot"])
  data/oldstories/tags/block/harvest_nodes.json        todos os pontos (cintilância no cliente)
e regenera src/main/resources/oldstories_blocks.json com TODOS os blocos (é o que o ModBlocks lê,
então ele é escrito sempre completo, nunca só com os nomes do comando).

Peças 3D (shape, pillar, beam, connected; pieces.py) escrevem:
  assets/oldstories/textures/block/piece/<modelo>.png e models/block/piece/<modelo>.json (um por chave)
Textura conectada (ctm.py): textures/block/ctm/<nome>_*.png e o modelo com o carregador oldstories:ctm.
Trepadeira (climber.py): textura, modelo de placa e o blockstate multipart do vine.
Família (META["family"] num bloco cheio; family.py): blockstates e modelos de <nome>_slab, _stairs... e as
tags do jogo (walls, fences, wooden_fences, fence_gates).

   python -m forge.block install --ensaio <nome ...>
                                       o mesmo install, mas em art/forge/out/ensaio/ (assets/, data/ e
                                       oldstories_blocks.json): o mod não é tocado e o lang não muda. O olho da
                                       mesa lê essa pasta por cima da do mod (`python -m mesa olho cena:<nome>
                                       --ensaio`), para julgar o bloco montado antes de instalar de verdade.

   python -m forge.block showcase c2   vitrine: fachada montada com as peças do lote (out/block/showcase_c2.png)
   python -m forge.block ctmtest       teste de orientação da textura conectada (out/block/ctm_orientation.png)
"""
from __future__ import annotations

import importlib
import json
import pkgutil
import re
import shutil
import sys
from pathlib import Path

from PIL import Image

from forge import lang

from . import blocks as blocks_pkg
from forge import recursos

from . import climber, ctm, family, model, node, pad, pieces, preview, qa

OUT = Path(__file__).resolve().parents[1] / "out" / "block"
ROOT = Path(__file__).resolve().parents[3]
ASSETS = ROOT / "src" / "main" / "resources" / "assets" / "oldstories"
DATA = ROOT / "src" / "main" / "resources" / "data" / "oldstories"
DEFS = ROOT / "src" / "main" / "resources" / "oldstories_blocks.json"
MC_TAGS = ROOT / "src" / "main" / "resources" / "data" / "minecraft" / "tags" / "block"
ENSAIO = Path(__file__).resolve().parents[1] / "out" / "ensaio"
EM_ENSAIO = False


def alvo_ensaio(raiz=ENSAIO):
    """Troca o destino do install para uma pasta de ensaio com a mesma estrutura de src/main/resources."""
    global ASSETS, DATA, DEFS, MC_TAGS, EM_ENSAIO
    ASSETS = raiz / "assets" / "oldstories"
    DATA = raiz / "data" / "oldstories"
    DEFS = raiz / "oldstories_blocks.json"
    MC_TAGS = raiz / "data" / "minecraft" / "tags" / "block"
    EM_ENSAIO = True


def all_names():
    return sorted(m.name for m in pkgutil.iter_modules(blocks_pkg.__path__) if not m.name.startswith("_"))


def load(name):
    mod = importlib.import_module(f"forge.block.blocks.{name}")
    importlib.reload(mod)
    return mod


BEFORE_V3 = OUT / "_installed_before_v3"


def build(names):
    OUT.mkdir(parents=True, exist_ok=True)
    report, items = [], []
    for name in names:
        mod = load(name)
        meta = mod.META
        kind = meta["kind"]
        if kind in model.NODE_KINDS:
            report += build_node(name, mod)
            continue
        if kind in model.PIECE_KINDS:
            report += build_piece(name, mod)
            continue
        if kind in model.CTM_KINDS:
            report += build_ctm(name, mod)
            continue
        if kind in model.CLIMBER_KINDS:
            report += build_climber(name, mod)
            continue
        nvar = int(meta.get("variants", 1))
        if nvar > 1:
            assert kind in model.VARIANT_KINDS, f"{name}: variants só em {model.VARIANT_KINDS}"
            assert 2 <= nvar <= 4, f"{name}: variants = {nvar} (use 2 a 4)"
        variants = [mod.build(v) for v in range(nvar)] if nvar > 1 else [mod.build()]
        imgs_v, grids = [], []
        for v, faces in enumerate(variants):
            imgs = {}
            for face, surface in faces.items():
                surface.bake()
                img = surface.image()
                imgs[face] = img
                img.save(OUT / f"{model.texture_name(name, face, kind, v)}.png")
                vtag = f" (variante {v})" if nvar > 1 else ""
                grids.append(f"# {face}{vtag}\n{surface.grid_text()}")
            imgs_v.append(imgs)
        for old in OUT.glob(f"{name}_v*.png"):                    # variantes que deixaram de existir
            tail = old.stem[len(name) + 2:].split("_")[0]
            if tail.isdigit() and int(tail) >= nvar:
                old.unlink()
        (OUT / f"{name}.txt").write_text("\n\n".join(grids) + "\n", encoding="utf-8")
        err, warn, stats = [], [], {}
        for v, faces in enumerate(variants):
            e, w, st = qa.check(name, faces, meta)
            pre = f"v{v} " if nvar > 1 else ""
            err += [pre + x for x in e]
            warn += [pre + x for x in w]
            stats.update({pre + k: x for k, x in st.items()} if nvar > 1 else st)
        v3 = nvar > 1 or any(getattr(sf, "free", False) for sf in variants[0].values())
        if v3 and kind not in model.CROSS_KINDS:
            weights = meta.get("variant_weights")
            walls = {f: preview.wall_lum([iv[f] for iv in imgs_v], weights) for f in imgs_v[0]}
            w, rep = qa.wall_check(name, walls)
            warn += w
            stats["repeticao16"] = rep
        if kind == "cluster":
            warn.append("kind 'cluster' sai quando o lote B for aprovado: cristal agora é 'node' (FORJA_ITENS_V3 5.5)")
        status = "ERRO" if err else ("aviso" if warn else "ok")
        report.append(f"[{status}] {name} ({kind}) {stats}")
        report += [f"   erro: {e}" for e in err] + [f"   aviso: {w}" for w in warn]
        if kind in model.CROSS_KINDS and nvar > 1:
            from forge import elements_render as ER
            ER.vstack([preview.card(name, iv, kind, f"{meta.get('name', name)} - variante {i}")
                       for i, iv in enumerate(imgs_v)]).save(OUT / f"{name}_card.png")
        elif v3 and kind not in model.CROSS_KINDS:
            preview.card_v3(name, imgs_v, kind, meta.get("name", name), _installed(name, kind),
                            meta.get("variant_weights")).save(OUT / f"{name}_card.png")
        else:
            preview.card(name, imgs_v[0], kind, meta.get("name", name)).save(OUT / f"{name}_card.png")
        items.append((name, imgs_v[0], kind))
        if meta.get("family"):
            report += build_family(name, meta)
    if items:
        preview.overview(items).save(OUT / "overview.png")
    text = "\n".join(report)
    _merge_qa(report)
    print(text)
    return items


def _merge_qa(report):
    """qa.txt guarda o último resultado de CADA bloco: um build parcial só troca as entradas dos blocos dele."""
    def entries(lines):
        out, cur = {}, None
        for ln in lines:
            if ln.startswith("["):
                cur = ln.split("] ", 1)[1].split(" ", 1)[0]
                out[cur] = [ln]
            elif cur is not None and ln.strip():
                out[cur].append(ln)
        return out
    qa_p = OUT / "qa.txt"
    old = entries(qa_p.read_text(encoding="utf-8").splitlines()) if qa_p.exists() else {}
    old.update(entries(report))
    qa_p.write_text("\n".join(ln for k in sorted(old) for ln in old[k]) + "\n", encoding="utf-8")


def _installed(name, kind):
    """{face: textura} da versão anterior à V3 (cópia em _installed_before_v3/ se o install já trocou),
    senão a que está no jogo agora; None se não houver."""
    out = {}
    for face in model.FACES[kind]:
        tex = model.texture_name(name, face, kind)
        for src in (BEFORE_V3 / f"{tex}.png", ASSETS / "textures" / "block" / f"{tex}.png"):
            if src.exists():
                out[face] = Image.open(src).convert("RGBA")
                break
    return out or None


NODE_OUT = OUT / "node"


def build_node(name, mod):
    """Ponto de coleta: modelos, texturas, fendas, cartão e o resumo para o install. -> linhas do qa."""
    meta = mod.META
    NODE_OUT.mkdir(parents=True, exist_ok=True)
    built = node.build(name, mod)
    own = re.compile(rf"^{name}_(s\d+_a\d+\.|install\.)")   # veil_druse não apaga veil_druse_small
    for f in NODE_OUT.glob(f"{name}_*"):
        if own.match(f.name):
            f.unlink()
    for mn, info in built["models"].items():
        _write(NODE_OUT / f"{mn}.json", info["model"])
        frames = info.get("frames") or [info["tex"]]
        w, h = info["tex"].size
        strip = Image.new("RGBA", (w, h * len(frames)), (0, 0, 0, 0))
        for i, fr in enumerate(frames):                # tira vertical (1 quadro = textura parada)
            strip.paste(fr.convert("RGBA"), (0, i * h))
        strip.save(NODE_OUT / f"{mn}.png")
        if len(frames) > 1:
            _write(NODE_OUT / f"{mn}.png.mcmeta", node.animation_json(meta, (w, h)))
    summary = dict(models=sorted(built["models"]),
                   blockstate=node.blockstate(name, meta, built["weights"], built["stages"]),
                   item=node.item_model(name, meta), extra=node.definition_extra(meta, built))
    if not built["errors"]:                              # com erro, não instala
        _write(NODE_OUT / f"{name}_install.json", summary)
    faces = meta.get("harvest", {}).get("respawn", {}).get("faces", node.FACES)
    node.card(name, built, meta.get("name"), host=meta.get("preview_host", "stone"), faces=faces,
              span=1 if meta.get("big") else 0).save(
        OUT / f"{name}_card.png")
    status = "ERRO" if built["errors"] else ("aviso" if built["warnings"] else "ok")
    lines = [f"[{status}] {name} ({meta['kind']}) {built['stats']}"]
    lines += [f"   erro: {e}" for e in built["errors"]] + [f"   aviso: {w}" for w in built["warnings"]]
    return lines


def install_node(name, meta):
    summary_p = NODE_OUT / f"{name}_install.json"
    if not summary_p.exists():
        print(f"NÃO instalado: {name} (sem build ou com erro)")
        return False
    summary = json.loads(summary_p.read_text(encoding="utf-8"))
    tex_dir = ASSETS / "textures" / "block" / "node"
    mod_dir = ASSETS / "models" / "block" / "node"
    own = re.compile(rf"^{name}_s\d+_a\d+\.")
    for old in list(tex_dir.glob(f"{name}_*")) + list(mod_dir.glob(f"{name}_*.json")):
        if own.match(old.name):
            old.unlink()                               # estágios/arranjos que deixaram de existir
    tex_dir.mkdir(parents=True, exist_ok=True)
    mod_dir.mkdir(parents=True, exist_ok=True)
    for mn in summary["models"]:
        shutil.copyfile(NODE_OUT / f"{mn}.png", tex_dir / f"{mn}.png")
        shutil.copyfile(NODE_OUT / f"{mn}.json", mod_dir / f"{mn}.json")
        meta_file = NODE_OUT / f"{mn}.png.mcmeta"
        if meta_file.exists():
            shutil.copyfile(meta_file, tex_dir / meta_file.name)
    _write(ASSETS / "blockstates" / f"{name}.json", summary["blockstate"])
    if meta.get("item", True):
        _write(ASSETS / "models" / "item" / f"{name}.json", summary["item"])
    _write(DATA / "oldstories" / "harvest_node" / f"{name}.json", node.harvest_json(name, meta))
    _write(DATA / "loot_table" / "harvest" / f"{name}.json", node.loot_json(name, meta))
    if meta.get("fail_loot"):
        _write(DATA / "loot_table" / "harvest" / f"{name}_fail.json", node.loot_json(name, meta, "fail_loot"))
    _write(DATA / "loot_table" / "blocks" / f"{name}.json", model.loot_table(name))
    print(f"{name}: {len(summary['models'])} modelos + blockstate + harvest_node + loot_table/harvest")
    return True


PIECE_OUT = OUT / "piece"
CTM_OUT = OUT / "ctm"
FAMILY_OUT = OUT / "family"


def _status(name, kind, stats, errors, warnings):
    status = "ERRO" if errors else ("aviso" if warnings else "ok")
    return ([f"[{status}] {name} ({kind}) {stats}"] + [f"   erro: {e}" for e in errors]
            + [f"   aviso: {w}" for w in warnings])


def _own_piece_files(name):
    """Quem é deste bloco entre os arquivos <nome>_*: `willow_rope` não pode levar junto `willow_rope_line_*`."""
    longer = [n for n in all_names() if n.startswith(f"{name}_")]
    return lambda f: not any(f.name.startswith(f"{n}_") for n in longer)


def build_piece(name, mod):
    """Peça 3D: um modelo de elementos por chave (face x variante, ou parte da conexão), cartão e resumo."""
    meta = mod.META
    PIECE_OUT.mkdir(parents=True, exist_ok=True)
    eng = pad if meta["kind"] == "pad" else pieces
    built = eng.build(name, mod)
    own = _own_piece_files(name)
    for f in PIECE_OUT.glob(f"{name}_*"):
        if own(f):
            f.unlink()
    for key, info in built["models"].items():
        mn = eng.model_name(name, key)
        _write(PIECE_OUT / f"{mn}.json", info["model"])
        (info["strip"] or info["tex"]).save(PIECE_OUT / f"{mn}.png")
        if info["mcmeta"]:
            _write(PIECE_OUT / f"{mn}.png.mcmeta", info["mcmeta"])
    summary = dict(models=[eng.model_name(name, k) for k in built["models"]],
                   blockstate=eng.blockstate(name, meta, built), item=eng.item_model(name, meta, built),
                   extra=eng.definition_extra(meta, built))
    if not built["errors"]:
        _write(PIECE_OUT / f"{name}_install.json", summary)
    eng.card(name, built, meta).save(OUT / f"{name}_card.png")
    return _status(name, meta["kind"], built["stats"], built["errors"], built["warnings"])


def install_piece(name, meta):
    summary_p = PIECE_OUT / f"{name}_install.json"
    if not summary_p.exists():
        print(f"NÃO instalado: {name} (sem build ou com erro)")
        return False
    summary = json.loads(summary_p.read_text(encoding="utf-8"))
    tex_dir = ASSETS / "textures" / "block" / "piece"
    mod_dir = ASSETS / "models" / "block" / "piece"
    own = _own_piece_files(name)
    for old in (list(tex_dir.glob(f"{name}_*.png")) + list(tex_dir.glob(f"{name}_*.png.mcmeta"))
                + list(mod_dir.glob(f"{name}_*.json"))):
        if own(old):
            old.unlink()
    tex_dir.mkdir(parents=True, exist_ok=True)
    mod_dir.mkdir(parents=True, exist_ok=True)
    for mn in summary["models"]:
        shutil.copyfile(PIECE_OUT / f"{mn}.png", tex_dir / f"{mn}.png")
        shutil.copyfile(PIECE_OUT / f"{mn}.json", mod_dir / f"{mn}.json")
        if (PIECE_OUT / f"{mn}.png.mcmeta").exists():
            shutil.copyfile(PIECE_OUT / f"{mn}.png.mcmeta", tex_dir / f"{mn}.png.mcmeta")
    _write(ASSETS / "blockstates" / f"{name}.json", summary["blockstate"])
    if meta.get("item", True):
        _write(ASSETS / "models" / "item" / f"{name}.json", summary["item"])
    _write(DATA / "loot_table" / "blocks" / f"{name}.json", model.loot_table(name))
    print(f"{name}: {len(summary['models'])} modelos de peça + blockstate")
    return True


def build_ctm(name, mod):
    meta = mod.META
    CTM_OUT.mkdir(parents=True, exist_ok=True)
    built = mod.build()
    errors, warnings = ctm.check(name, built, meta)
    for f in CTM_OUT.glob(f"{name}_*"):
        f.unlink()
    for tn, img in ctm.textures(name, built).items():
        img.save(CTM_OUT / f"{tn}.png")
    if not errors:
        _write(CTM_OUT / f"{name}_install.json", dict(textures=sorted(ctm.textures(name, built)),
                                                       model=ctm.model_json(name, built, meta)))
    ctm.card(name, built, meta, meta.get("name")).save(OUT / f"{name}_card.png")
    layers = "+".join(k for k in ("pattern", "connect") if built.get(k))
    return _status(name, "ctm", layers, errors, warnings)


def install_ctm(name, meta):
    summary_p = CTM_OUT / f"{name}_install.json"
    if not summary_p.exists():
        print(f"NÃO instalado: {name} (sem build ou com erro)")
        return False
    summary = json.loads(summary_p.read_text(encoding="utf-8"))
    tex_dir = ASSETS / "textures" / "block" / "ctm"
    for old in tex_dir.glob(f"{name}_*.png"):
        old.unlink()
    tex_dir.mkdir(parents=True, exist_ok=True)
    for tn in summary["textures"]:
        shutil.copyfile(CTM_OUT / f"{tn}.png", tex_dir / f"{tn}.png")
    _write(ASSETS / "models" / "block" / f"{name}.json", summary["model"])
    _write(ASSETS / "blockstates" / f"{name}.json", ctm.blockstate(name))
    if meta.get("item", True):
        _write(ASSETS / "models" / "item" / f"{name}.json", ctm.item_model(name))
    _write(DATA / "loot_table" / "blocks" / f"{name}.json", model.loot_table(name))
    print(f"{name}: ctm ({len(summary['textures'])} texturas) + modelo oldstories:ctm")
    return True


def build_climber(name, mod):
    from forge import elements_render as ER
    from . import scene as S
    meta = mod.META
    spr = mod.build()["plant"]
    spr.bake()
    img = spr.image() if hasattr(spr, "image") else Image.fromarray(spr.bake(), "RGBA")
    a = __import__("numpy").asarray(img)
    errors, warnings = [], []
    if img.size != (16, 16):
        errors.append(f"textura {img.size} (precisa 16x16)")
    alpha = a[..., 3] > 0
    if alpha.all():
        errors.append("trepadeira sem transparência (cobriria a parede inteira)")
    cover = alpha.mean()
    edges = [alpha[0].any(), alpha[-1].any(), alpha[:, 0].any(), alpha[:, -1].any()]
    if not all(edges):
        warnings.append("o desenho não toca as 4 bordas: não emenda entre blocos")
    if not 0.25 <= cover <= 0.8:
        warnings.append(f"cobertura {cover:.0%} (fora de 25%..80%)")
    img.save(OUT / f"{name}.png")
    sc = S.Scene()
    from .pieces import backdrop
    for x in range(-1, 2):
        for y in range(0, 3):
            sc.cube((x, y, 1), backdrop("stone"))
            if not (x == 1 and y == 2):
                sc.model(climber.side_model(name), img, (x, y, 0), y=180)
    card = ER.hstack([ER.label(S.nearest(img, 8), "textura"),
                      ER.label(sc.render_fit(yaw=20, pitch=15, size=(260, 260)), "na parede"),
                      ER.label(sc.render_fit(yaw=20, pitch=15, size=(260, 260), bg=S.NIGHT, dim=0.3), "luz baixa")])
    card.save(OUT / f"{name}_card.png")
    return _status(name, "climber", f"cobertura {cover:.0%}", errors, warnings)


def install_climber(name, meta):
    src = OUT / f"{name}.png"
    if not src.exists():
        print(f"pulado: {name} (sem build)")
        return False
    shutil.copyfile(src, ASSETS / "textures" / "block" / f"{name}.png")
    _write(ASSETS / "models" / "block" / f"{name}.json", climber.side_model(name))
    _write(ASSETS / "blockstates" / f"{name}.json", climber.blockstate(name))
    if meta.get("item", True):
        _write(ASSETS / "models" / "item" / f"{name}.json", climber.item_model(name))
    _write(DATA / "loot_table" / "blocks" / f"{name}.json", model.loot_table(name))
    print(f"{name}: trepadeira (multipart do vine)")
    return True


def build_family(name, meta):
    """Formas do material: blockstates e modelos copiados dos moldes vanilla + uma cena de conferência.
    Com variantes, um modelo por variante; com `roof`, as texturas giradas do telhado e a cumeeira."""
    import numpy as np
    FAMILY_OUT.mkdir(parents=True, exist_ok=True)
    tex = f"oldstories:block/{name}"
    roof = bool(meta.get("roof"))
    vts = family.variant_textures(name, meta)
    out = {}
    for shape in family.shapes_of(meta):
        out[shape] = family.generate(name, shape, tex, roof=roof, variants=vts)
    _write(FAMILY_OUT / f"{name}.json", out)
    for old in FAMILY_OUT.glob(f"{name}*_r*.png"):
        old.unlink()
    if roof:
        for t, _ in vts:
            tn = t.split("/", 1)[1]
            arr = np.asarray(Image.open(OUT / f"{tn}.png").convert("RGBA"))
            for suf in family.GIROS:
                Image.fromarray(family.rotated(arr, suf), "RGBA").save(FAMILY_OUT / f"{tn}_{suf}.png")
    extra = f" (telhado: julgue na cena do olho, python -m mesa olho cena:telhado --ensaio)" if roof else ""
    try:
        family_card(name, meta, out).save(OUT / f"{name}_family_card.png")
    except Exception as e:                                       # a prévia nunca impede o build
        return [f"   aviso: {name}: cartão da família falhou ({e})"]
    return [f"   família de {name}: {', '.join(out)}" + (f", {len(vts)} variantes" if len(vts) > 1 else "") + extra]


def family_card(name, meta, out):
    """Cada forma renderizada com os modelos gerados (resolvendo os pais vanilla do jar)."""
    from forge import elements_render as ER
    from . import scene as S
    img = OUT / f"{name}.png"
    tex = Image.open(img).convert("RGBA")
    row = []
    for shape, gen in out.items():
        if meta.get("roof") and shape in ("stairs", "ridge"):
            continue                       # a cena da forja não gira textura por blockstate: o olho julga
        sc = S.Scene()
        for mj, pos, y in _family_examples(shape, gen):
            sc.model(_resolve(mj, gen["models"]), tex, pos, y=y)
        row.append(ER.label(sc.render_fit(yaw=35, pitch=25, size=(170, 170)), shape))
    return ER.hstack(row)


def _family_examples(shape, gen):
    m = gen["models"]
    b = lambda suf="": m[f"{next(iter(m)).split('_' + shape)[0]}_{shape}{suf}"]
    if shape == "slab":
        return [(b(), (0, 0, 0), 0), (b("_top"), (1, 0, 0), 0)]
    if shape == "stairs":
        return [(b(), (0, 0, 0), 0), (b(), (1, 0, 0), 0), (b("_outer"), (2, 0, 0), 0)]
    if shape == "vertical_slab":
        return [(b(), (0, 0, 0), 0), (b(), (1, 0, 0), 90)]
    if shape == "wall":
        return [(b("_post"), (0, 0, 0), 0), (b("_side"), (0, 0, 0), 90), (b("_side"), (1, 0, 0), 270),
                (b("_side_tall"), (1, 0, 0), 90), (b("_post"), (2, 0, 0), 0), (b("_side"), (2, 0, 0), 270)]
    if shape == "fence":
        return [(b("_post"), (0, 0, 0), 0), (b("_side"), (0, 0, 0), 90), (b("_side"), (1, 0, 0), 270),
                (b("_post"), (1, 0, 0), 0), (b("_side"), (1, 0, 0), 90), (b("_post"), (2, 0, 0), 0),
                (b("_side"), (2, 0, 0), 270)]
    return [(b(), (0, 0, 0), 0), (b("_open"), (1, 0, 0), 0)]


def _resolve(mj, ours):
    """Junta o modelo com os pais (vanilla do jar ou os nossos) e escreve a UV padrão que faltar."""
    mj = json.loads(json.dumps(mj))
    textures = dict(mj.get("textures", {}))
    elements = mj.get("elements")
    parent = mj.get("parent")
    while parent and elements is None:
        name = parent.split("/", 1)[1]
        pj = ours.get(name) or family._vanilla(f"models/block/{name}.json")
        for k, v in pj.get("textures", {}).items():
            textures.setdefault(k, v)
        elements = pj.get("elements")
        parent = pj.get("parent")
    els = []
    for el in elements or []:
        el = json.loads(json.dumps(el))
        for f, fd in el.get("faces", {}).items():
            fd.setdefault("uv", family.default_uv(f, el["from"], el["to"]))
        els.append(el)
    return {"elements": els}


def install_family(name, meta):
    src = FAMILY_OUT / f"{name}.json"
    if not src.exists():
        return {}, {}
    out = json.loads(src.read_text(encoding="utf-8"))
    pt, en = {}, {}
    for shape, gen in out.items():
        bid = family.block_id(name, shape)
        _write(ASSETS / "blockstates" / f"{bid}.json", gen["blockstate"])
        for mn, mj in gen["models"].items():
            _write(ASSETS / "models" / "block" / f"{mn}.json", mj)
        _write(ASSETS / "models" / "item" / f"{bid}.json", gen["item"])
        _write(DATA / "loot_table" / "blocks" / f"{bid}.json", model.loot_table(bid))
        a, b = family.names(meta, shape)
        pt[f"block.oldstories.{bid}"], en[f"block.oldstories.{bid}"] = a, b
    tex_dir = ASSETS / "textures" / "block"
    for old in tex_dir.glob(f"{name}*_r*.png"):
        if old.stem.rsplit("_", 1)[-1] in family.GIROS:
            old.unlink()
    for src in FAMILY_OUT.glob(f"{name}*_r*.png"):
        if src.stem.rsplit("_", 1)[-1] in family.GIROS:
            tex_dir.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, tex_dir / src.name)
    models_dir = ASSETS / "models" / "block"
    for shape in out:                                       # modelos de variante que deixaram de existir
        bid = family.block_id(name, shape)
        for old in models_dir.glob(f"{bid}*_v*.json"):
            if old.stem not in {mn for g in out.values() for mn in g["models"]}:
                old.unlink()
    print(f"{name}: família ({', '.join(out)})")
    return pt, en


def install(names):
    pt, en = {}, {}
    # 1.21 lê data/<ns>/loot_table (singular); a pasta antiga era ignorada pelo jogo (FORJA_ITENS_V3 5.6)
    old = DATA / "loot_tables"
    if old.exists():
        shutil.rmtree(old)
        print("loot_tables/ (plural, ignorada pelo jogo) apagada; as tabelas vão para loot_table/")
    for name in names:
        meta = load(name).META
        kind = meta["kind"]
        if kind in model.NODE_KINDS:
            if install_node(name, meta):
                pt[f"block.oldstories.{name}"] = meta["name"]
                en[f"block.oldstories.{name}"] = meta.get("name_en", meta["name"])
            continue
        special = {**{k: install_piece for k in model.PIECE_KINDS}, **{k: install_ctm for k in model.CTM_KINDS},
                   **{k: install_climber for k in model.CLIMBER_KINDS}}
        if kind in special:
            if special[kind](name, meta):
                pt[f"block.oldstories.{name}"] = meta["name"]
                en[f"block.oldstories.{name}"] = meta.get("name_en", meta["name"])
            continue
        if meta.get("family"):
            a, b = install_family(name, meta)
            pt.update(a)
            en.update(b)
        nvar = int(meta.get("variants", 1))
        tex_dir = ASSETS / "textures" / "block"
        srcs = [(OUT / f"{model.texture_name(name, f, kind, v)}.png", f, v)
                for v in range(nvar) for f in model.FACES[kind]]
        if not all(src.exists() for src, _, _ in srcs):
            print(f"pulado: {name} (sem build)")
            continue
        free = _is_free(name)
        if (free or nvar > 1) and not EM_ENSAIO:                                      # guarda a versão de antes da V3, uma vez
            for face in model.FACES[kind]:
                tex = model.texture_name(name, face, kind)
                cur, bak = tex_dir / f"{tex}.png", BEFORE_V3 / f"{tex}.png"
                if cur.exists() and not bak.exists():
                    bak.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(cur, bak)
        tex_dir.mkdir(parents=True, exist_ok=True)
        for src, face, v in srcs:
            shutil.copyfile(src, tex_dir / src.name)
        for v in range(nvar):
            vn = model.variant_name(name, v)
            _write(ASSETS / "models" / "block" / f"{vn}.json", model.block_model(name, kind, v))
        for d, ext in ((tex_dir, ".png"), (ASSETS / "models" / "block", ".json")):
            for old in d.glob(f"{name}_v*{ext}"):                 # variantes que deixaram de existir
                tail = old.stem[len(name) + 2:].split("_")[0]
                if tail.isdigit() and int(tail) >= nvar:
                    old.unlink()
                    print(f"apagado: {old.name} (variante que saiu)")
        if kind == "vein":
            _write(ASSETS / "models" / "block" / f"{name}_lit.json", model.lit_model(name))
        _write(ASSETS / "blockstates" / f"{name}.json",
               model.blockstate(name, kind, nvar, meta.get("variant_weights")))
        if meta.get("item", True):
            _write(ASSETS / "models" / "item" / f"{name}.json", model.item_model(name, kind))
        _write(DATA / "loot_table" / "blocks" / f"{name}.json", model.loot_table(name))
        pt[f"block.oldstories.{name}"] = meta["name"]
        en[f"block.oldstories.{name}"] = meta.get("name_en", meta["name"])
        print(f"{name}: textures/block + models + blockstates + loot_table"
              + (f" ({nvar} variantes)" if nvar > 1 else ""))
    # defs sempre completas: o Java registra exatamente o que estiver neste arquivo
    defs, nodes = [], []
    # bloco sem build NESTA máquina (out/ não vai para o git) continua com a linha que já está instalada
    known = {}
    for p in {DEFS, ROOT / "src" / "main" / "resources" / "oldstories_blocks.json"}:
        if p.exists():
            known = {**{b["id"]: b for b in json.loads(p.read_text(encoding="utf-8"))["blocks"]}, **known}
    tags = {t: [] for t in ("walls", "fences", "wooden_fences", "fence_gates")}
    for n in all_names():
        meta = load(n).META
        d = model.definition(n, meta)
        if meta["kind"] in model.NODE_KINDS:
            sp = NODE_OUT / f"{n}_install.json"
            if not sp.exists():
                if n in known:
                    defs.append(known[n])
                    nodes.append(f"oldstories:{n}")
                else:
                    print(f"aviso: {n} sem build de ponto de coleta; fica fora de oldstories_blocks.json")
                continue
            d.update(json.loads(sp.read_text(encoding="utf-8"))["extra"])
            nodes.append(f"oldstories:{n}")
        if meta["kind"] in model.PIECE_KINDS:
            sp = PIECE_OUT / f"{n}_install.json"
            if not sp.exists():
                if n in known:
                    defs.append(known[n])
                else:
                    print(f"aviso: {n} sem build de peça; fica fora de oldstories_blocks.json")
                continue
            d.update(json.loads(sp.read_text(encoding="utf-8"))["extra"])
        defs.append(d)
        for fd in family.definitions(n, meta) if meta.get("family") else []:
            defs.append(fd)
            for t in family.TAGS.get(fd["kind"], []):
                tags[t].append(f"oldstories:{fd['id']}")
    _write(DEFS, {"blocks": defs})
    _write(DATA / "tags" / "block" / "harvest_nodes.json", {"replace": False, "values": nodes})
    for t, vals in tags.items():
        _write(MC_TAGS / f"{t}.json", {"replace": False, "values": vals})
    print(f"oldstories_blocks.json: {len(defs)} blocos" + (f" (ensaio em {DEFS.parent})" if EM_ENSAIO else ""))
    if EM_ENSAIO:
        return
    added = lang.merge({"pt_br": pt, "en_us": en})
    if added:
        print(f"lang: {len(added)} chaves novas")


def _is_free(name):
    mod = load(name)
    try:
        faces = mod.build(0) if int(mod.META.get("variants", 1)) > 1 else mod.build()
    except Exception:
        return False
    return any(getattr(sf, "free", False) for sf in faces.values())


def _write(path: Path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def main(argv):
    if argv and argv[0] == "showcase":
        from . import showcase
        OUT.mkdir(parents=True, exist_ok=True)
        lot = argv[1] if len(argv) > 1 else "c2"
        path = showcase.render(lot, OUT)
        print(f"vitrine: {path}")
        return 0
    if argv and argv[0] == "ctmtest":
        OUT.mkdir(parents=True, exist_ok=True)
        ctm.orientation_card().save(OUT / "ctm_orientation.png")
        print(f"teste de orientação: {OUT / 'ctm_orientation.png'}")
        return 0
    if not argv or argv[0] not in ("build", "install"):
        print(__doc__)
        return 1
    if "--ensaio" in argv:
        if argv[0] != "install":
            print("--ensaio só vale com install")
            return 1
        argv = [a for a in argv if a != "--ensaio"]
        ensaio = True
    else:
        ensaio = False
    names = argv[1:] or ["all"]
    if names == ["all"]:
        names = all_names()
    build(names)                       # o build compara com o que está no mod, então vem antes de trocar o alvo
    if argv[0] == "install":
        if ensaio:
            alvo_ensaio()
        install(names)
        erros = recursos.conferir(DEFS.parent, names)
        print("\n".join(f"ERRO  {e}" for e in erros) or "recursos em ordem")
        return int(bool(erros))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
