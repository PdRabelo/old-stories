"""Forja de efeitos V2 (docs/FORJA_EFEITOS_V2.md, seção 6). Rodar de dentro de art/:

    python -m forge.fx.v2 build [id ...]       gera em art/forge/out/fx/<id>/ (JSON, cartão, GIF, texturas, qa.txt)
    python -m forge.fx.v2 build --no-gif
    python -m forge.fx.v2 install [id ...]     build + copia para assets/ (recusa se o QA der erro)
    python -m forge.fx.v2 selftest             confere o gerador e o ruído contra o Java (precisa de javac)

Um <id> é um módulo de art/forge/fx/skills/<id>.py com:
    CONST       tempos compartilhados (ticks), usados pelo fx() e pelo skill()
    fx()        -> lista de Fx (as definições de efeito; ver api.py)
    textures()  -> {nome: Image | [Image, ...]} sprites de partícula (lista = folha com quadros)   [opcional]
    PREVIEW     -> {ident do Fx: {"view": {...}, "radius": r, "seed": s, "sources": [[x,y,z], ...]}}  [opcional]
    sounds()    -> [forge.sound.Sound, ...] sons sintetizados (seção 8), tocados pelas camadas `sound` com
                   o id `oldstories:fx.<nome>`                                                          [opcional]
    skill()     -> dict, o JSON de comportamento da skill V2 (docs/FORJA_EFEITOS_V2.md 5.3), com o id do módulo
                   (ou SKILL_ID). Os ticks saem do CONST, os mesmos do visual.                             [opcional]
    world_textures() -> {"fx/<nome>": Image, "mob_effect/<nome>": Image} texturas fora do atlas de partículas
                   (decalque, ícone de efeito), instaladas em textures/<caminho>.png                     [opcional]
    status_fx() -> {id do status: dict} visual do status no corpo (seção 7): tinta e efeito preso    [opcional]
    reactions() -> {nome: dict} reações de elemento (data/oldstories/oldstories/reaction/<nome>.json)   [opcional]

PREVIEW de um efeito também aceita "motion": {"start": [x, y, z], "velocity": [x, y, z], "ticks": n} (a instância
anda presa a uma entidade de mentira, como o voo de um projétil, e a solta no tick `ticks`) e
"walker": {"path": [[x, z], [x, z]], "speed": 0.12, "from": 20, "width": 0.6},
alguém andando dentro dele (passos: respingos, pegadas e som de passo), "ground": "#rrggbb" (a cor do chão para
`ground_tint` e para os destroços; padrão terra) e "plants": "#rrggbb" (cor dos destroços que são planta; sem ela,
nenhum é).

A prévia de cada efeito sai também como vídeo com som (<ident>.mp4): nossos sons e os do vanilla (lidos do
cache do Gradle só para ouvir), nos ticks em que tocam.

O install escreve:
    data/oldstories/oldstories/skill/<id>.json            (se o módulo tiver skill())
    assets/oldstories/fx/<ident>.json
    assets/oldstories/sounds/fx/<nome>_<n>.ogg, sounds.json e as legendas em lang/
    assets/oldstories/textures/particle/<nome>.png        (+ particles/<nome>.json para folhas)
    assets/oldstories/textures/<caminho>.png              (world_textures)
    assets/oldstories/status_fx/<nome>.json               (status_fx)
    data/oldstories/oldstories/reaction/<nome>.json       (reactions)
e os sprites comuns do motor (textures.py: fx_glow).
"""
from __future__ import annotations

import importlib
import json
import pkgutil
import shutil
import subprocess
import sys
from pathlib import Path

from .. import skills as skills_pkg
from ...sheets import particle_sheet
from ...sound import bank as sound_bank
from ...sound import mix as sound_mix
from . import preview, qa, rng, sim, textures
from .sprites import ASSETS, ROOT, Sprites

DATA = ROOT / "src" / "main" / "resources" / "data"
from ... import lang

OUT = Path(__file__).resolve().parents[2] / "out" / "fx"
NS = "oldstories"


def all_ids():
    return sorted(m.name for m in pkgutil.iter_modules(skills_pkg.__path__) if not m.name.startswith("_"))


def load(ident):
    mod = importlib.import_module(f"forge.fx.skills.{ident}")
    return importlib.reload(mod)


def texture_files(gen: dict):
    """{nome: Image | [Image]} -> ({arquivo png: Image}, {nome da folha: json})."""
    pngs, sheets = {}, {}
    for name, img in gen.items():
        if isinstance(img, list):
            files, sheet = particle_sheet(img, name, NS)
            pngs.update(files)
            sheets[name] = sheet
        else:
            pngs[f"{name}.png"] = img.convert("RGBA")
    return pngs, sheets


def build(ident, gif=True):
    mod = load(ident)
    out = OUT / ident
    out.mkdir(parents=True, exist_ok=True)
    gen = dict(textures.common())
    gen.update(getattr(mod, "textures", dict)())
    world = dict(textures.common_world())
    world.update(getattr(mod, "world_textures", dict)())
    sprites = Sprites(gen, world)
    pngs, sheets = texture_files(gen)
    tex_dir = out / "textures"
    shutil.rmtree(tex_dir, ignore_errors=True)
    (tex_dir / "particle").mkdir(parents=True)
    for f, img in pngs.items():
        img.save(tex_dir / "particle" / f)
    for name, sheet in sheets.items():
        (tex_dir / "particles").mkdir(exist_ok=True)
        (tex_dir / "particles" / f"{name}.json").write_text(json.dumps(sheet, indent=2), encoding="utf-8")
    for path, img in world.items():
        dst = tex_dir / f"{path}.png"
        dst.parent.mkdir(parents=True, exist_ok=True)
        img.convert("RGBA").save(dst)

    report, ok, fxs = [], True, mod.fx()
    rendered = [sound_bank.render(s) for s in getattr(mod, "sounds", list)()]
    snd_dir = out / "sounds"
    shutil.rmtree(snd_dir, ignore_errors=True)
    for r in rendered:
        for f, x in sound_bank.files(r)[0].items():
            sound_bank.write_ogg(out / f, x)
        flag = "ERRO" if r.errors else "aviso" if r.warnings else "ok"
        ok = ok and not r.errors
        report.append(f"[{flag}] som {r.sound.id}: " + "; ".join(
            f"#{i} {st['LUFS']} LUFS, {st['segundos']} s" for i, st in enumerate(r.stats)))
        report += [f"   erro: {e}" for e in r.errors] + [f"   aviso: {w}" for w in r.warnings]
    if rendered:
        sound_bank.card(rendered, f"{ident}: sons").save(out / f"{ident}_sons.png")
    ours = {r.sound.id: r.audio for r in rendered}
    pv = getattr(mod, "PREVIEW", {})
    sims = {}
    for fx in fxs:
        opts = pv.get(fx.ident, {})
        fx.write(out / f"{fx.ident}.json")
        json.loads((out / f"{fx.ident}.json").read_text(encoding="utf-8"))      # o texto é JSON válido
        err, warn = qa.static(fx, sprites, sounds_extra=ours)
        if err:
            ok = False
            report.append(f"[ERRO] {fx.id}: sem simulação nem prévia até corrigir")
            report += [f"   erro: {e}" for e in err] + [f"   aviso: {w}" for w in warn]
            continue
        res = sim.simulate(fx, sprites.frames, seed=opts.get("seed", 7), radius=opts.get("radius"),
                           sources=opts.get("sources", ()), walker=opts.get("walker"), motion=opts.get("motion"),
                           ground=opts.get("ground"), plants=opts.get("plants"))
        sims[fx.id] = res
        ims, lum = preview.frames(res, sprites, opts.get("view"), caption="", seed=opts.get("seed", 7),
                                  radius=opts.get("radius") or fx.radius)
        lum_reduced = None
        if any(l["type"] in ("light", "screen", "bolt") or
               (l["type"] == "decal" and any(ps.get("flicker") for ps in l.get("passes", []))) for l in fx.layers):
            #  a mesma prévia com a opção "reduzir clarões" do cliente, só para medir a luz
            res_r = sim.simulate(fx, sprites.frames, seed=opts.get("seed", 7), radius=opts.get("radius"),
                                 sources=opts.get("sources", ()), walker=opts.get("walker"), motion=opts.get("motion"),
                                 ground=opts.get("ground"), plants=opts.get("plants"), reduce_flashes=True)
            lum_reduced = preview.frames(res_r, sprites, opts.get("view"), size=(200, 150), seed=opts.get("seed", 7),
                                         radius=opts.get("radius") or fx.radius)[1]
        more, stats = qa.run(res, lum, lum_reduced)
        warn += more
        report.append(f"[{'aviso' if warn else 'ok'}] {fx.id}: {stats}")
        report += [f"   aviso: {w}" for w in warn]
        sounds = [f"som t{s.tick}{'' if s.until is None else f'..{s.until} (laço)'}: {s.sound}  vol {s.volume:.2f}"
                  f"  tom {s.pitch:.2f}  ({s.layer})" for s in res.sounds[:12]]
        if len(res.sounds) > 12:
            sounds.append(f"... e mais {len(res.sounds) - 12} sons")
        top = preview.top_view(res, opts.get("radius", fx.radius), opts.get("area"))
        preview.card(fx, res, ims, top, sounds).save(out / f"{fx.ident}_card.png")
        if gif:
            preview.gif(ims, out / f"{fx.ident}.gif")
            hits = [(s.tick, s.sound, s.volume, s.pitch, s.until) for s in res.sounds]
            if hits:
                audio, missing = sound_mix.track(hits, len(ims), ours)
                sound_mix.video(ims, audio, out / f"{fx.ident}.mp4")
                report += [f"   prévia sem o som '{m}' (fora do cache do Gradle)" for m in missing]
    status = getattr(mod, "status_fx", dict)()
    for sid, sfx in status.items():
        (out / f"status_fx_{sid}.json").write_text(json.dumps(sfx, indent=2, ensure_ascii=False) + "\n",
                                                  encoding="utf-8")
        err = qa.status_fx(sid, sfx, {f.id for f in fxs})
        ok = ok and not err
        report.append(f"[{'ERRO' if err else 'ok'}] visual de status oldstories:{sid}")
        report += [f"   erro: {e}" for e in err]
    for name, reaction in getattr(mod, "reactions", dict)().items():
        (out / f"reaction_{name}.json").write_text(json.dumps(reaction, indent=2, ensure_ascii=False) + "\n",
                                                   encoding="utf-8")
    skill = None
    if hasattr(mod, "skill"):
        skill = mod.skill()
        sid = getattr(mod, "SKILL_ID", ident)
        from ...lab.balanco import numeros              # os números do balanço vencem os da ficha (BALANCO_COMBATE 6)
        numeros.por_cima(f"skill/{sid}", skill)
        (out / f"skill_{sid}.json").write_text(skill_text(skill), encoding="utf-8")
        err, warn = qa.skill(skill, {f.id: f for f in fxs}, sims)
        ok = ok and not err
        report.append(f"[{'ERRO' if err else 'aviso' if warn else 'ok'}] skill {NS}:{sid}")
        report += [f"   erro: {e}" for e in err] + [f"   aviso: {w}" for w in warn]
    text = "\n".join(report)
    (out / "qa.txt").write_text(text + "\n", encoding="utf-8")
    print(text)
    return ok, fxs, pngs, sheets, rendered, skill


def skill_text(skill: dict) -> str:
    """JSON da skill legível: um evento por linha."""
    head = {k: v for k, v in skill.items() if k != "events"}
    lines = ["{"]
    items = [f"  {json.dumps(k)}: {json.dumps(v, ensure_ascii=False)}" for k, v in head.items()]
    if "events" in skill:
        evs = ",\n".join(f"    {json.dumps(e, ensure_ascii=False)}" for e in skill["events"])
        items.append('  "events": [\n' + evs + "\n  ]")
    lines.append(",\n".join(items))
    lines.append("}")
    return "\n".join(lines) + "\n"


def install(ident, gif=True):
    ok, fxs, pngs, sheets, rendered, skill = build(ident, gif)
    if not ok:
        print(f"{ident}: QA com erro, nada instalado")
        return False
    base = ASSETS / NS
    mod = load(ident)
    world = dict(textures.common_world())
    world.update(getattr(mod, "world_textures", dict)())
    for path, img in world.items():
        dst = base / "textures" / f"{path}.png"
        dst.parent.mkdir(parents=True, exist_ok=True)
        img.convert("RGBA").save(dst)
        print(f"  {dst.relative_to(ROOT)}")
    for sid, sfx in getattr(mod, "status_fx", dict)().items():
        dst = base / "status_fx" / f"{sid}.json"
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_text(json.dumps(sfx, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"  {dst.relative_to(ROOT)}")
    for name, reaction in getattr(mod, "reactions", dict)().items():
        dst = DATA / NS / NS / "reaction" / f"{name}.json"
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_text(json.dumps(reaction, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"  {dst.relative_to(ROOT)}")
    if skill is not None:
        sid = getattr(load(ident), "SKILL_ID", ident)
        dst = DATA / NS / NS / "skill" / f"{sid}.json"
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_text(skill_text(skill), encoding="utf-8")
        print(f"  {dst.relative_to(ROOT)}")
    for fx in fxs:
        dst = base / "fx" / f"{fx.ident}.json"
        dst.parent.mkdir(parents=True, exist_ok=True)
        fx.write(dst)
        print(f"  {dst.relative_to(ROOT)}")
    for f, img in pngs.items():
        dst = base / "textures" / "particle" / f
        img.save(dst)
        print(f"  {dst.relative_to(ROOT)}")
    for name, sheet in sheets.items():
        dst = base / "particles" / f"{name}.json"
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_text(json.dumps(sheet, indent=2) + "\n", encoding="utf-8")
        print(f"  {dst.relative_to(ROOT)}")
    entries, langs = {}, {}
    for r in rendered:
        fs, entry = sound_bank.files(r)
        for old in (base / "sounds" / "fx").glob(f"{r.sound.name}_*.ogg"):
            old.unlink()                         # menos variantes que antes: não deixar arquivo órfão
        for f, x in fs.items():
            sound_bank.write_ogg(base / f, x)
            print(f"  {(base / f).relative_to(ROOT)}")
        entries[r.sound.event] = entry
        for lg, kv in sound_bank.lang_entries(r).items():
            langs.setdefault(lg, {}).update(kv)
    if entries:
        sound_bank.merge_sounds_json(base / "sounds.json", entries)
        print(f"  {(base / 'sounds.json').relative_to(ROOT)} ({len(entries)} eventos)")
        added = lang.merge(langs)
        if added:
            print(f"  legendas novas: {', '.join(added)}")
    return True


# ---------------------------------------------------------------------------------------------- selftest

JAVA_MAIN = r"""
package com.oldstories.fx.client;

import com.oldstories.fx.FxRandom;

public class SelfTest {
    public static void main(String[] args) {
        System.out.println(Long.toUnsignedString(new FxRandom(42).nextLong()));
        System.out.println(Long.toUnsignedString(FxRandom.hash("anel")));
        System.out.println(Long.toUnsignedString(FxRandom.hash("espiral ç")));
        FxRandom r = FxRandom.of(123456789L, FxRandom.hash("anel"), 7, 3);
        for (int i = 0; i < 4; i++) System.out.println(Double.toString(r.nextDouble()));
        System.out.println(Double.toString(r.nextGaussian()));
        System.out.println(Double.toString(FxNoise.sample(-5L, 1.3, -2.7, 0.4)));
        System.out.println(Double.toString(FxNoise.sample(99L, -10.01, 3.5, 7.25)));
    }
}
"""


def selftest():
    src = ROOT / "src" / "main" / "java" / "com" / "oldstories" / "fx"
    work = OUT / "_selftest"
    shutil.rmtree(work, ignore_errors=True)
    (work / "src").mkdir(parents=True)
    main = work / "src" / "SelfTest.java"
    main.write_text(JAVA_MAIN, encoding="utf-8")
    files = [str(src / "FxRandom.java"), str(src / "client" / "FxNoise.java"), str(main)]
    subprocess.run(["javac", "-encoding", "UTF-8", "-d", str(work / "bin"), *files], check=True)
    java = subprocess.run(["java", "-cp", str(work / "bin"), "com.oldstories.fx.client.SelfTest"],
                          check=True, capture_output=True, text=True).stdout.split()
    r = rng.FxRandom.of(123456789, rng.fnv("anel"), 7, 3)
    py = [str(rng.FxRandom(42).next_long()), str(rng.fnv("anel")), str(rng.fnv("espiral ç"))]
    py += [repr(r.next_double()) for _ in range(4)] + [repr(r.next_gaussian())]
    py += [repr(rng.noise(rng.u64(-5), 1.3, -2.7, 0.4)), repr(rng.noise(99, -10.01, 3.5, 7.25))]
    bad = 0
    for j, p in zip(java, py):
        same = j == p or abs(float(j) - float(p)) <= 1e-15 * max(1.0, abs(float(j)))
        bad += not same
        print(f"{'ok ' if same else 'DIF'}  java {j:>24}  python {p}")
    print("selftest:", "ok" if bad == 0 and len(java) == len(py) else f"{bad} diferenças")
    return bad == 0


def main(argv):
    if not argv:
        print(__doc__)
        return 1
    cmd, rest = argv[0], argv[1:]
    gif = "--no-gif" not in rest
    ids = [a for a in rest if not a.startswith("--")] or all_ids()
    if cmd == "selftest":
        return 0 if selftest() else 1
    if cmd == "build":
        return 0 if all([build(i, gif)[0] for i in ids]) else 1
    if cmd == "install":
        return 0 if all([install(i, gif) for i in ids]) else 1
    print(__doc__)
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
