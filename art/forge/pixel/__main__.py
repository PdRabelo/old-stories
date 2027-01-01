"""python -m forge.pixel build [nome ...|all]   (rodar de dentro de art/)
   python -m forge.pixel silhouettes <nome>     opções de silhueta do item (V3): out/pixel/<nome>_silhouettes.png
   python -m forge.pixel 3d <nome ...>          só o modelo 3D na mão dos held3d (out/pixel/3d/, ver held3d.py)
   python -m forge.pixel install [nome ...|all] build + instala no mod (texturas, modelos, held3d com
                                                separate_transforms, oldstories_items.json completo, lang)
   python -m forge.pixel broken                 o ícone partido de toda peça que se refina (broken.py; o install já faz)

Gera em art/forge/out/pixel/: <nome>.png, <nome>.txt (grid de chaves), <nome>_card.png (zoom + 3D),
overview.png (todos nos slots) e qa.txt. Com META["animate"] = dict(frames, frametime, interpolate, hold|order),
build(t) é chamado com t = i/frames e sai também <nome>_anim.png (+ .mcmeta, que o install copia) e
<nome>_anim.gif; kind="particle" exporta a folha em out/pixel/particles/<nome>/ (sem instalar).
"""
from __future__ import annotations

import importlib
import pkgutil
import sys
from pathlib import Path

from PIL import Image

from . import armor, broken, frames, preview, qa
from .anim import export_animation
from ..elements import HALO_RENDER_TYPE
from . import items as items_pkg

OUT = Path(__file__).resolve().parents[1] / "out" / "pixel"


def all_names():
    return sorted(m.name for m in pkgutil.iter_modules(items_pkg.__path__) if not m.name.startswith("_"))


def load(name):
    mod = importlib.import_module(f"forge.pixel.items.{name}")
    importlib.reload(mod)
    return mod


def build(names):
    OUT.mkdir(parents=True, exist_ok=True)
    report, imgs = [], []
    frame_cache = {}
    for name in names:
        mod = load(name)
        anim = mod.META.get("animate")
        if anim:
            from .free import bake_frames
            sprites = [mod.build(t=i / anim["frames"]) for i in range(anim["frames"])]
            bake_frames(sprites)
            sprite = sprites[0]
        elif mod.META.get("variants"):
            # variantes de desenho (ex.: estágios da peça em obra): a 0 é o ícone; as outras viram
            # <nome>_<variante>.png e, no install, modelos escolhidos pela propriedade do item
            names_v = mod.META["variants"]["names"]
            sprites = [mod.build(variant=i) for i in range(len(names_v))]
            for sp in sprites:
                sp.bake()
            for vn, sp in zip(names_v[1:], sprites[1:]):
                sp.image().save(OUT / f"{name}_{vn}.png")
            preview.hstack([preview.label(preview.zoom(sp.image(), 5), vn)
                            for vn, sp in zip(names_v, sprites)]).save(OUT / f"{name}_variants.png")
            sprite = sprites[0]
        else:
            sprite = mod.build()
            sprite.bake()
        img = sprite.image()
        img.save(OUT / f"{name}.png")
        (OUT / f"{name}.txt").write_text(sprite.grid_text() + "\n", encoding="utf-8")
        err, warn, stats = qa.check(sprite, mod.META)
        status = "ERRO" if err else ("aviso" if warn else "ok")
        head = len(report)
        report.append(f"[{status}] {name} {stats}")
        report += [f"   erro: {e}" for e in err] + [f"   aviso: {w}" for w in warn]
        if getattr(sprite, "color", "ramp") == "free":
            inst = ASSETS / "textures" / mod.META["out"] if mod.META.get("out") else None
            old = Image.open(inst).convert("RGBA") if inst and inst.exists() else None
            fam = mod.META.get("frame") if mod.META.get("kind") == "skill" else None
            if fam:
                # 3.6: the frame is a separate layer; what the game shows is back + content + ring
                frame = frame_cache.setdefault(fam, build_frame(fam))
                fw, fst = frames.check(frame, img)
                report[head] += f" {fst} moldura={fam}"
                if fw and status == "ok":
                    report[head] = report[head].replace("[ok]", "[aviso]", 1)
                report += [f"   aviso: {w}" for w in fw]
                shown = frames.compose(frame, img)
                shown.save(OUT / f"{name}_composed.png")
                preview.skill_card(name, img, shown, frame, mod.META, old, _installed_skills(name))                     .save(OUT / f"{name}_card.png")
                img = shown                                  # overview/sheet show what the game shows
            elif mod.META.get("kind") == "effect":
                preview.effect_card(name, img, mod.META, old).save(OUT / f"{name}_card.png")
            else:
                preview.item_card_v3(name, img, mod.META, old).save(OUT / f"{name}_card.png")
        else:
            preview.item_card(name, img, mod.META.get("name", name)).save(OUT / f"{name}_card.png")
        imgs.append(img)
        if anim:
            ea, wa, sta = export_animation(name, [s.image() for s in sprites], mod.META, OUT)
            report.append(f"[{'ERRO' if ea else ('aviso' if wa else 'ok')}] {name} animação: {sta}")
            report += [f"   erro anim: {e}" for e in ea] + [f"   aviso anim: {w}" for w in wa]
        if mod.META.get("kind") == "particle":
            export_particle(name, [s.image() for s in sprites] if anim else [img])
        if mod.META.get("kind") == "armor":
            ea, wa, sta = armor.build(name, mod, img)
            report.append(f"[{'ERRO' if ea else ('aviso' if wa else 'ok')}] {name} vestido: {sta}")
            report += [f"   erro vestido: {e}" for e in ea] + [f"   aviso vestido: {w}" for w in wa]
        if mod.META.get("kind") == "held3d" and hasattr(mod, "model3d"):
            from .held3d import build3d
            e3, w3, st3 = build3d(name, mod, img)
            report.append(f"[{'ERRO' if e3 else ('aviso' if w3 else 'ok')}] {name} 3D: {st3}")
            report += [f"   erro 3D: {e}" for e in e3] + [f"   aviso 3D: {w}" for w in w3]
            variants = mod.META.get("variants")
            if variants:                     # held3d com variantes: um 3D por variante (<id>_<variante>)
                for i, vn in enumerate(variants["names"][1:], start=1):
                    e3, w3, st3 = build3d(f"{name}_{vn}", mod, sprites[i].image(), variant=i)
                    report.append(f"[{'ERRO' if e3 else ('aviso' if w3 else 'ok')}] {name}_{vn} 3D: {st3}")
                    report += [f"   erro 3D: {e}" for e in e3] + [f"   aviso 3D: {w}" for w in w3]
    if imgs:
        preview.overview(imgs).save(OUT / "overview.png")
        tiles = [preview.label(preview.zoom(im, 9 if im.width <= 16 else 8 if im.width <= 18 else 5), n[:18])
                 for n, im in zip(names, imgs)]
        rows = [preview.hstack(tiles[i:i + 4]) for i in range(0, len(tiles), 4)]
        preview.vstack(rows).save(OUT / "sheet.png")
    text = "\n".join(report)
    (OUT / "qa.txt").write_text(text + "\n", encoding="utf-8")
    print(text)


def build_frame(fam):
    """Bakes a frame family (pixel/frames/<fam>.py) into out/pixel/frames/<fam>_back.png, <fam>_ring.png
    and a card (alone, on light and dark, in slots)."""
    frame = frames.build(fam)
    d = OUT / "frames"
    d.mkdir(parents=True, exist_ok=True)
    for key in ("back", "ring"):
        if frame[key] is not None:
            frame[key].save(d / f"{fam}_{key}.png")
    preview.frame_card(fam, frame).save(d / f"{fam}_card.png")
    return frame


def _installed_skills(skip):
    """Skill icons installed today (other ids), for the 'same family of icons' strip of the card."""
    out = []
    for p in sorted((ASSETS / "textures" / "item").glob("skill_*.png")):
        if p.stem != skip:
            out.append(Image.open(p).convert("RGBA"))
    return out


def export_particle(name, sheet_frames):
    """Particle sheet (7.1), export only (nothing in the game uses it yet): out/pixel/particles/<name>/
    textures/particle/<name>_<n>.png + particles/<name>.json, laid out like assets/oldstories/ so a later
    install is a plain copy."""
    from .. import sheets
    base = OUT / "particles" / name
    files, desc = sheets.particle_sheet(sheet_frames, name)
    (base / "textures" / "particle").mkdir(parents=True, exist_ok=True)
    for fn, im in files.items():
        im.save(base / "textures" / "particle" / fn)
    _write_json(base / "particles" / f"{name}.json", desc)
    strip = preview.hstack([preview.zoom(f, 8) for f in sheet_frames], 6)
    strip.save(base / f"{name}_frames.png")


ASSETS = Path(__file__).resolve().parents[3] / "src" / "main" / "resources" / "assets" / "oldstories"


ITEMS_JSON = ASSETS.parents[1] / "oldstories_items.json"
TAB_ICON = "guild_sword"                                 # ícone da aba criativa (id de item)
ITEM_KINDS = ("item", "handheld", "held3d", "armor", "skill")      # "effect" é textura de mob_effect, não item
DEFAULT_STACK = {"item": 64, "handheld": 1, "held3d": 1, "armor": 1, "skill": 1}
# perspectivas (ItemDisplayContext.getSerializedName) que o separate_transforms aceita
PERSPECTIVES = ("none", "thirdperson_lefthand", "thirdperson_righthand", "firstperson_lefthand",
                "firstperson_righthand", "head", "gui", "ground", "fixed")
# quando a textura animada roda: sempre, ou só enquanto quem segura o item se mexe (propriedade de item
# oldstories:moving, registrada no Java; o modelo parado troca para <id>_moving por override)
WHEN = ("always", "moving")
ICON_IN = ("gui", "fixed")                               # padrão da 4.1: ícone 2D no inventário e na moldura


def item_definition(name, meta):
    """Uma linha do oldstories_items.json: id, stack, kind e, se o item tiver comportamento, a classe Java."""
    d = {"id": name, "stack": int(meta.get("stack", DEFAULT_STACK[meta["kind"]])), "kind": meta["kind"]}
    if meta.get("class"):
        d["class"] = meta["class"]
    if meta["kind"] == "armor":
        d["class"], d["slot"] = "armor", meta["slot"]
    return d


def separate_transforms(name, icon_tex, icon_in=ICON_IN, halo_display=None):
    """models/item/<id>.json de um held3d (4.1, conferido em SeparateTransformsModel do NeoForge 21.1):
    base = o modelo 3D; as perspectivas de icon_in usam o ícone 2D (item/generated aninhado funciona:
    UnbakedGeometryHelper.bake trata o GENERATION_MARKER). gui_light "front" no modelo de fora, porque é ele
    que o GuiGraphics consulta (usesBlockLight) para acender o ícone chapado como item vanilla; partícula =
    ícone.
    halo_display: o item tem halo (forge.elements.halo_model). A base vira um neoforge:composite com dois
    filhos, o 3D e os cartões de brilho com render_type oldstories:glow (aditivo, OldStoriesClient), nessa
    ordem; o display tem que estar no composite (é dele que o jogo lê as transformações, não dos filhos)."""
    bad = [p for p in icon_in if p not in PERSPECTIVES]
    if bad:
        raise SystemExit(f"{name}: icon_in com perspectiva desconhecida {bad} (use {', '.join(PERSPECTIVES)})")
    flat = {"parent": "minecraft:item/generated", "textures": {"layer0": icon_tex}}
    return {
        "loader": "neoforge:separate_transforms",
        "gui_light": "front",
        "textures": {"particle": icon_tex},
        "base": {"parent": f"oldstories:item/3d/{name}"} if halo_display is None else {
            "loader": "neoforge:composite",
            "textures": {"particle": icon_tex},
            "display": halo_display,
            "children": {
                "body": {"parent": f"oldstories:item/3d/{name}"},
                "halo": {"parent": f"oldstories:item/3d/{name}_halo", "render_type": HALO_RENDER_TYPE},
            },
            "item_render_order": ["body", "halo"],
        },
        "perspectives": {p: flat for p in icon_in},
    }


def _copy_texture(folder, name, dst, animated):
    """Copies <name>.png, or <name>_anim.png + its .mcmeta when animated; removes a stale .mcmeta."""
    import shutil
    dst.parent.mkdir(parents=True, exist_ok=True)
    mc = dst.with_name(dst.name + ".mcmeta")
    src = folder / (f"{name}_anim.png" if animated else f"{name}.png")
    if animated and not src.exists():
        raise SystemExit(f"{name}: animado mas sem {src.name} em {folder} (rode build)")
    shutil.copyfile(src, dst)
    if animated:
        shutil.copyfile(folder / f"{name}_anim.png.mcmeta", mc)
    elif mc.exists():
        mc.unlink()


def _write_json(path, data):
    import json
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


DATA = ASSETS.parents[1] / "data" / "oldstories"
FRAME_DIR = "skill_frame"                                 # textures/item/skill_frame/<família>_back|ring.png


def install_frame(fam, icon_tex):
    """Copies the frame family's layers to textures/item/skill_frame/ and returns the item/generated
    layers of a skill (3.6): back under the content, ring over it. The frame is built from its file every
    time (it is cheap), so an edited frame reaches every skill that uses it on the next install."""
    frame = build_frame(fam)
    layers = []
    for key in ("back", "ring"):
        if key == "ring":
            layers.append(icon_tex)
        if frame[key] is None:
            continue
        dst = ASSETS / "textures" / "item" / FRAME_DIR / f"{fam}_{key}.png"
        dst.parent.mkdir(parents=True, exist_ok=True)
        frame[key].save(dst)
        layers.append(f"oldstories:item/{FRAME_DIR}/{fam}_{key}")
    return {f"layer{i}": t for i, t in enumerate(layers)}
TIERS = range(1, 10)


def write_harvest_tags():
    """Tags de ferramenta de coleta (FORJA_ITENS_V3 6.5 e 6.7), de META["harvest"] = dict(tool, tier) de cada
    item: tags/item/harvest_tools/<tool>.json (o "tool" do harvest_node aponta para elas),
    tags/item/harvest_tools.json (todas; o cliente mostra a cintilância dos pontos com uma delas na mão) e
    tags/item/harvest_tier/<n>.json (o nível da ferramenta é o maior n em que ela está). Sempre completas."""
    import json
    tools, tiers = {}, {n: [] for n in TIERS}
    for n in all_names():
        h = load(n).META.get("harvest")
        if not h:
            continue
        tools.setdefault(h["tool"], []).append(f"oldstories:{n}")
        tier = int(h.get("tier", 1))
        if tier not in tiers:
            raise SystemExit(f"{n}: harvest.tier={tier} (use 1..9)")
        tiers[tier].append(f"oldstories:{n}")
    base = DATA / "tags" / "item"
    for old in list((base / "harvest_tools").glob("*.json")) + list((base / "harvest_tier").glob("*.json")):
        old.unlink()
    for tool, ids in tools.items():
        _write_json(base / "harvest_tools" / f"{tool}.json", {"replace": False, "values": ids})
    _write_json(base / "harvest_tools.json",
                {"replace": False, "values": [f"#oldstories:harvest_tools/{t}" for t in sorted(tools)]})
    for tier, ids in tiers.items():
        if ids:
            _write_json(base / "harvest_tier" / f"{tier}.json", {"replace": False, "values": ids})
    print(f"tags de coleta: {len(tools)} tipo(s) de ferramenta")


def install(names):
    """Copia o PNG para textures/<out> e, para itens, escreve models/item/<nome>.json. held3d instala também
    o modelo 3D (models/item/3d/<nome>.json + textures/item/3d/<nome>.png) e o models/item/<nome>.json vira
    neoforge:separate_transforms. Depois regenera src/main/resources/oldstories_items.json com TODOS os itens
    (é o que o ModItems registra) e junta os nomes no lang (item.oldstories.<nome>).
    O id do item é o nome do arquivo em items/."""
    import json
    import shutil
    from forge import lang
    from .. import elements as E
    pt, en, bad = {}, {}, 0
    for name in names:
        meta = load(name).META
        kind = meta.get("kind")
        out = meta.get("out")
        src = OUT / f"{name}.png"
        if not out or not src.exists():
            print(f"pulado: {name} (sem 'out' ou sem build)")
            continue
        if kind in ITEM_KINDS and not out.startswith("item/"):
            raise SystemExit(f"{name}: textura de item precisa ficar em item/ (atlas do jogo)")
        icon_tex = f"oldstories:{out[:-4]}"
        if kind == "held3d":
            # o 3D só entra se passar nos limites do formato (4.5); senão nada deste item é copiado
            mj, mt = OUT / "3d" / f"{name}.json", OUT / "3d" / f"{name}.png"
            if not mj.exists() or not mt.exists():
                print(f"pulado: {name} (held3d sem modelo 3D em out/pixel/3d; rode build)")
                bad += 1
                continue
            model3d = json.loads(mj.read_text(encoding="utf-8"))
            errors, _ = E.check(model3d)
            if model3d.get("textures", {}).get("0") != f"oldstories:item/3d/{name}":
                errors.append(f"textura 0 {model3d.get('textures', {}).get('0')} != oldstories:item/3d/{name}")
            if errors:
                print(f"NÃO instalado: {name} (3D com erro)")
                for e in errors:
                    print(f"   erro: {e}")
                bad += 1
                continue
            _write_json(ASSETS / "models" / "item" / "3d" / f"{name}.json", model3d)
            held_variants = []               # held3d com variantes: modelo 3D, ícone e separate_transforms de cada
            for vn in (meta.get("variants") or {}).get("names", [])[1:]:
                vj, vt = OUT / "3d" / f"{name}_{vn}.json", OUT / "3d" / f"{name}_{vn}.png"
                if not vj.exists() or not vt.exists():
                    raise SystemExit(f"{name}: variante {vn} sem modelo 3D em out/pixel/3d (rode build)")
                vmodel = json.loads(vj.read_text(encoding="utf-8"))
                verr, _ = E.check(vmodel)
                if verr:
                    raise SystemExit(f"{name}_{vn}: 3D com erro: {verr}")
                _write_json(ASSETS / "models" / "item" / "3d" / f"{name}_{vn}.json", vmodel)
                _copy_texture(OUT / "3d", f"{name}_{vn}", ASSETS / "textures" / "item" / "3d" / f"{name}_{vn}.png",
                              False)
                held_variants.append(vn)
            _copy_texture(OUT / "3d", name, ASSETS / "textures" / "item" / "3d" / f"{name}.png",
                          bool(meta.get("animate")))
            halo_src = OUT / "3d" / f"{name}_halo.json"
            halo_model = ASSETS / "models" / "item" / "3d" / f"{name}_halo.json"
            halo_tex = ASSETS / "textures" / "item" / "3d" / f"{name}_halo.png"
            halo_display = None
            if halo_src.exists():
                _write_json(halo_model, json.loads(halo_src.read_text(encoding="utf-8")))
                _copy_texture(OUT / "3d", f"{name}_halo", halo_tex, True)
                halo_display = model3d["display"]
            else:
                for f in (halo_model, halo_tex, halo_tex.with_name(halo_tex.name + ".mcmeta")):
                    if f.exists():
                        f.unlink()
        if kind == "armor":
            worn = [(armor.OUT / f"{name}.geo.json", ASSETS / "geo" / "armor" / f"{name}.geo.json"),
                    (armor.OUT / f"{name}.png", ASSETS / "textures" / "armor" / f"{name}.png")]
            if not all(s.exists() for s, _ in worn):
                raise SystemExit(f"{name}: armadura sem modelo em {armor.OUT} (rode build)")
            for s, d in worn:
                d.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(s, d)
        when = (meta.get("animate") or {}).get("when", "always")
        if when not in WHEN:
            raise SystemExit(f"{name}: animate.when={when!r}: use um de {', '.join(WHEN)}")
        if when != "always" and kind not in ("item", "handheld"):
            raise SystemExit(f"{name}: animate.when={when!r} só em item/handheld por enquanto")
        dst = ASSETS / "textures" / out
        moving_dst = dst.with_name(f"{dst.stem}_{when}.png") if when != "always" else None
        if moving_dst is None:
            _copy_texture(OUT, name, dst, bool(meta.get("animate")))
        else:
            # parado = quadro 0; a folha animada vira uma segunda textura, escolhida pela propriedade do item
            _copy_texture(OUT, name, dst, False)
            _copy_texture(OUT, name, moving_dst, True)
        line = f"{name}: textures/{out}" + (f" + textures/{out[:-4]}_{when}.png (animada)" if moving_dst else "")
        if kind in ITEM_KINDS:
            mp = ASSETS / "models" / "item" / f"{name}.json"
            if kind == "held3d":
                base_model = separate_transforms(name, icon_tex, tuple(meta.get("icon_in", ICON_IN)), halo_display)
                if held_variants:
                    # as overrides ficam no modelo de fora (o vanilla lê "overrides" de qualquer JSON de modelo e o
                    # NeoForge passa para o bake do separate_transforms); cada variante é um separate_transforms
                    prop = meta["variants"]["property"]
                    base_model["overrides"] = []
                    for i, vn in enumerate(held_variants, start=1):
                        dst_v = ASSETS / "textures" / f"{out[:-4]}_{vn}.png"
                        _copy_texture(OUT, f"{name}_{vn}", dst_v, False)
                        _write_json(ASSETS / "models" / "item" / f"{name}_{vn}.json",
                                    separate_transforms(f"{name}_{vn}", f"{icon_tex}_{vn}",
                                                        tuple(meta.get("icon_in", ICON_IN))))
                        base_model["overrides"].append({"predicate": {prop: i},
                                                        "model": f"oldstories:item/{name}_{vn}"})
                    line += f" + {len(held_variants)} variantes 3D ({prop})"
                _write_json(mp, base_model)
                if halo_display is not None:
                    line += f" + halo (models/item/3d/{name}_halo.json, textures/item/3d/{name}_halo.png animada)"
                line += f" + textures/item/3d/{name}.png + models/item/3d/{name}.json" \
                        f" + models/item/{name}.json (separate_transforms)"
            else:
                parent = "minecraft:item/handheld" if kind == "handheld" else "minecraft:item/generated"
                model = {"parent": parent, "textures": {"layer0": icon_tex}}
                fam = meta.get("frame") if kind == "skill" else None
                if fam:
                    model["textures"] = install_frame(fam, icon_tex)
                    line += f" + moldura {fam} (textures/item/{FRAME_DIR}/{fam}_*.png)"
                alt = ASSETS / "models" / "item" / f"{name}_{when}.json"
                variants = meta.get("variants")
                if variants and moving_dst is not None:
                    raise SystemExit(f"{name}: variants e animate.when juntos ainda não")
                if variants:
                    # a propriedade (registrada no Java) vale o índice da variante; o override de maior índice
                    # que ela alcança ganha (o jogo testa >=, do último para o primeiro)
                    prop = variants["property"]
                    model["overrides"] = []
                    for i, vn in enumerate(variants["names"][1:], start=1):
                        _copy_texture(OUT, f"{name}_{vn}", dst.with_name(f"{dst.stem}_{vn}.png"), False)
                        _write_json(ASSETS / "models" / "item" / f"{name}_{vn}.json",
                                    {"parent": parent, "textures": {"layer0": f"{icon_tex}_{vn}"}})
                        model["overrides"].append({"predicate": {prop: i}, "model": f"oldstories:item/{name}_{vn}"})
                    line += f" + {len(variants['names']) - 1} variantes ({prop})"
                if moving_dst is not None:
                    # a propriedade oldstories:<when> (OldStoriesClient.registerItemProperties) vale 1 enquanto
                    # quem segura o item se mexe; o override troca para o modelo com a textura animada
                    model["overrides"] = [{"predicate": {f"oldstories:{when}": 1},
                                           "model": f"oldstories:item/{name}_{when}"}]
                    _write_json(alt, {"parent": parent, "textures": {"layer0": f"{icon_tex}_{when}"}})
                    line += f" + models/item/{name}_{when}.json"
                elif alt.exists():
                    alt.unlink()
                _write_json(mp, model)
                line += f" + models/item/{name}.json"
            label_pt, label_en = meta["name"], meta.get("name_en", meta["name"])
            if kind == "skill":                  # ícone de skill registrado como item (provisório)
                label_pt, label_en = f"Ícone: {label_pt}", f"Icon: {label_en}"
            pt[f"item.oldstories.{name}"] = label_pt
            en[f"item.oldstories.{name}"] = label_en
            if kind == "armor" and meta.get("desc_en"):
                pt[f"item.oldstories.{name}.desc"], en[f"item.oldstories.{name}.desc"] = meta["desc"], meta["desc_en"]
        print(line)
    # definições sempre completas: o Java registra exatamente o que estiver neste arquivo
    defs = []
    for n in all_names():
        meta = load(n).META
        if meta.get("kind") in ITEM_KINDS:
            defs.append(item_definition(n, meta))
    _write_json(ITEMS_JSON, {"tab_icon": TAB_ICON, "items": defs})
    print(f"oldstories_items.json: {len(defs)} itens")
    write_harvest_tags()
    broken.install(names)                                # o ícone partido de quem se refina
    added = lang.merge({"pt_br": pt, "en_us": en})
    if added:
        print(f"lang: {len(added)} chaves novas")
    return bad


def silhouettes(name):
    """The item file defines silhouettes() -> {name: Mask}, 2 to 4 shape options (no colour)."""
    OUT.mkdir(parents=True, exist_ok=True)
    mod = load(name)
    if not hasattr(mod, "silhouettes"):
        print(f"{name}: o arquivo não define silhouettes()")
        return 1
    masks = mod.silhouettes()
    preview.silhouettes_card(name, masks).save(OUT / f"{name}_silhouettes.png")
    chosen = mod.META.get("silhouette")
    print(f"{name}: {len(masks)} silhuetas ({', '.join(masks)}); escolhida: {chosen or '-'}"
          f" -> {OUT / (name + '_silhouettes.png')}")
    return 0


def outfit(name):
    """As peças de armadura com META set=<name>, juntas no corpo do jogador de referência."""
    mods = [(n, load(n)) for n in all_names()]
    pieces = [(n, mod) for n, mod in mods if mod.META.get("set") == name]
    if not pieces:
        return 1
    pieces.sort(key=lambda p: list(armor.SLOTS).index(p[1].META["slot"]))
    icons = []
    for n, mod in pieces:
        sprite = mod.build()
        sprite.bake()
        icons.append((n, mod, sprite.image()))
    path, cubes = armor.outfit(name, icons)
    print(f"{name}: {', '.join(n for n, _ in pieces)}; {cubes} caixas -> {path}")


def main(argv):
    if argv and argv[0] == "silhouettes" and len(argv) == 2:
        return silhouettes(argv[1])
    if argv and argv[0] == "conjunto" and len(argv) == 2:
        return outfit(argv[1])
    if argv and argv[0] == "3d" and len(argv) >= 2:
        from .held3d import build3d
        bad = 0
        for name in argv[1:]:
            mod = load(name)
            icon = OUT / f"{name}.png"
            if not icon.exists():
                build([name])
            e3, w3, st3 = build3d(name, mod, Image.open(icon).convert("RGBA"))
            print(f"[{'ERRO' if e3 else ('aviso' if w3 else 'ok')}] {name} 3D: {st3}")
            for e in e3:
                print(f"   erro: {e}")
            for w in w3:
                print(f"   aviso: {w}")
            bad += bool(e3)
        return 1 if bad else 0
    if argv == ["broken"]:
        broken.sheet(broken.install())
        return 0
    if not argv or argv[0] not in ("build", "install"):
        print(__doc__)
        return 1
    names = argv[1:] or ["all"]
    if names == ["all"]:
        names = all_names()
    build(names)
    if argv[0] == "install":
        return 1 if install(names) else 0
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
