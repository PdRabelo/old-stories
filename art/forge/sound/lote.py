"""Refazer sons em massa, com vários agentes ao mesmo tempo. Rodar de dentro de `art/`:

    python -m forge.sound.lote lista                 os lotes: quantos sons nossos e quantos usos de som do jogo original cada um tem
    python -m forge.sound.lote usos <lote>           onde cada som toca (efeito, tick, volume, tom) e onde o vanilla ainda é usado
    python -m forge.sound.lote gerar <lote>          OGGs, medidas e avisos em out/som/<lote>/ (não toca no jogo; pode rodar em paralelo)
    python -m forge.sound.lote conjunto <lote>       a luta em sequência, hoje e novo, a partir da `SEQUENCIA` da receita (depois de `gerar`; pode rodar em paralelo)
    python -m forge.sound.lote pagina [<nome> <lote> ...]                junta o que foi gerado numa página de revisão: antes, depois, aprovar ou comentar
    python -m forge.sound.lote instalar <lote> ...   OGG, sounds.json, legendas e as camadas de som dos efeitos (**um processo só**)

Lote = uma skill (`fx/skills/<id>.py`), um mob (`sound/mobs/<id>.py`), `melee` (as armas) ou `campeao` (vozes e coração do Campeão Caído; a música é de `trilha/`)."""
from __future__ import annotations

import html
import importlib
import json
import re
import sys
from pathlib import Path

import numpy as np

from .. import lang
from . import acervo, bank, dsp, material

FORGE = Path(__file__).resolve().parents[1]
ROOT = FORGE.parents[1]
ASSETS = ROOT / "src/main/resources/assets/oldstories"
DATA = ROOT / "src/main/resources/data/oldstories/oldstories"
OUT = FORGE / "out" / "som"
VANILLA = re.compile(r"minecraft:[a-z_]+\.[a-z_.0-9]+")


def _skill(ident):
    return importlib.import_module(f"forge.fx.skills.{ident}")


def skills():
    return [p.stem for p in sorted((FORGE / "fx/skills").glob("*.py")) if not p.stem.startswith(("_", "v2_test"))
            and re.search(r"^def sounds\(|minecraft:[a-z_]+\.", p.read_text(encoding="utf-8"), re.M)]


def mobs():
    return [p.stem for p in sorted((DATA / "mob").glob("*.json"))]


def sounds(lote):
    if lote == "melee":
        from ..melee import sons
        found = {}
        for group in (v for k, v in vars(sons).items() if k.isupper() and isinstance(v, dict)):
            for row in group.values():
                for s in row if isinstance(row, tuple) else (row,):
                    if isinstance(s, bank.Sound):
                        found[s.name] = s
        return list(found.values())
    if lote == "campeao":
        return importlib.import_module("forge.mobs.fallen_champion_sounds").SOUNDS
    if (Path(__file__).parent / "mobs" / f"{lote}.py").exists():
        return importlib.import_module(f"forge.sound.mobs.{lote}").SOUNDS
    if (FORGE / "fx/skills" / f"{lote}.py").exists():
        return getattr(_skill(lote), "sounds", list)()
    if lote in mobs():
        return []
    raise SystemExit(f"lote desconhecido: {lote}")


def _where(node, path=""):
    """(caminho, dict) de todo nó que toca um som."""
    if isinstance(node, dict):
        if isinstance(node.get("sound"), str):
            yield path, node
        for k, v in node.items():
            yield from _where(v, f"{path}/{k}")
    elif isinstance(node, list):
        for i, v in enumerate(node):
            yield from _where(v, f"{path}[{i}]")


def _files(lote):
    if lote in mobs():
        return [DATA / "mob" / f"{lote}.json"]
    if lote == "melee":
        return sorted((ASSETS / "fx").glob("melee_*.json"))
    if lote == "campeao":
        return []
    return [p for f in _skill(lote).fx() if (p := ASSETS / "fx" / f"{f.ident}.json").exists()]


def uses(lote):
    out = []
    for p in _files(lote):
        for path, n in _where(json.loads(p.read_text(encoding="utf-8"))):
            extra = " ".join(f"{k}={n[k]}" for k in ("name", "from", "tick", "volume", "pitch", "pitch_jitter", "pitch_var", "loop") if k in n)
            out.append((n["sound"], f"{p.stem}{path}", extra))
    return out


def listing():
    print(f"{'lote':22s} nossos  usos do vanilla")
    for group, names in (("skills", skills()), ("mobs", mobs()), ("outros", ["melee", "campeao"])):
        print(f"-- {group}")
        for n in names:
            print(f"{n:22s} {len(sounds(n)):5d}  {sum(u[0].startswith('minecraft:') for u in uses(n)):5d}")


def _profile(x):
    """Energia por 1/3 de oitava em quatro trechos: serve para comparar variantes."""
    x = np.pad(x, (0, max(0, 4096 - len(x))))
    out = []
    for part in np.array_split(x[:int(0.6 * dsp.SR)], 4):
        X = np.abs(np.fft.rfft(part, 8192)) ** 2
        f = np.fft.rfftfreq(8192, 1 / dsp.SR)
        out += [X[(f >= a) & (f < a * 1.26)].mean() for a in 100 * 1.26 ** np.arange(20)]
    v = 10 * np.log10(np.asarray(out) + 1e-9)
    return np.maximum(v, v.max() - 45)


def generate(lote):
    base = OUT / lote
    base.mkdir(parents=True, exist_ok=True)
    for f in base.glob("*"):
        f.unlink()
    rows, report, rendered = [], [], []
    for s in sounds(lote):
        material.USED.clear()
        r = bank.render(s)
        clips = sorted(material.USED)
        warn = [w for w in r.warnings if "LUFS" not in w]
        ms = []
        for i, x in enumerate(r.audio):
            bank.write_ogg(base / f"{s.name}_{i}.ogg", x)
            m = acervo.measure(x)
            m["lufs"], m["pico"] = round(dsp.loudness(x, r.category == "impact"), 1), round(dsp.db(np.abs(x).max()), 1)
            ms.append(m)
        if len(clips) < 2:
            warn.append(f"feito de {len(clips)} gravação(ões): ruído ou oscilador na frente soa sintético")
        if ms and np.mean([m["faixas"][2] for m in ms]) > 42:
            warn.append(f"{np.mean([m['faixas'][2] for m in ms]):.0f}% da energia em 2 a 6 kHz: tende a soar áspero ou estourado")
        if ms and np.mean([m["faixas"][0] for m in ms]) > 75:
            warn.append("quase só grave (abaixo de 300 Hz): some em caixa pequena e soa abafado")
        if len(r.audio) > 1 and not r.loop:
            p = [_profile(x) for x in r.audio]
            near = min(np.abs(a - b).mean() for i, a in enumerate(p) for b in p[:i])
            if near < 1.8:
                warn.append(f"há duas variantes quase iguais (diferença {near:.1f} dB)")
        rows.append({"nome": s.name, "legenda": s.subtitle[0] if isinstance(s.subtitle, tuple) else s.subtitle or "", "laco": r.loop, "n": len(r.audio),
                     "gravacoes": clips, "avisos": warn, "erros": r.errors, "medidas": ms})
        rendered.append(r)
        m = ms[0] if ms else None
        report.append(f"[{'ERRO' if r.errors else 'aviso' if warn else 'ok'}] {s.name} x{len(r.audio)}" + (
            f"  {m['s']} s  {m['lufs']} LUFS  pico {m['pico']}  centro {m['centro']} Hz  grave/medio/aspero/brilho {m['faixas']}  ataque {m['ataque']} ms"
            f"  queda {m['queda']} ms" if m else "") + f"\n   de: {', '.join(clips) or 'nenhuma gravação'}")
        report += [f"   erro: {e}" for e in r.errors] + [f"   aviso: {w}" for w in warn]
    if rendered:
        bank.card(rendered, lote).save(base / "cartao.png")
    (base / "som.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    (base / "qa.txt").write_text("\n".join(report) + "\n", encoding="utf-8")
    print("\n".join(report) + f"\n{base}")
    return not any(r["erros"] for r in rows)


def _clips(folder, names):
    import soundfile as sf
    return {n: v for n in names if (v := [sf.read(str(f))[0] for f in sorted(folder.glob(f"{n}_[0-9]*.ogg")) if re.fullmatch(rf"{re.escape(n)}_\d+", f.stem)])}


def _planned(mob):
    """{som: volume} do gerador do mob: o conjunto toca no volume que vai para o jogo, não no que a `SEQUENCIA` anotou um dia."""
    if not (FORGE / "mobs" / f"{mob}.py").exists():
        return {}
    import contextlib
    import io
    from ..__main__ import load_mob
    with contextlib.redirect_stdout(io.StringIO()):
        doc = json.loads(json.dumps(load_mob(mob).mob_json))
    return {n["sound"].split(":fx.")[-1]: n.get("volume", 1.0) for _, n in _where(doc) if n["sound"].startswith("oldstories:")}


def sequence(lote):
    """`SEQUENCIA` em `receitas/<lote>.py`: [(tick, som novo, volume, tom, som de hoje ou None, volume, tom), ...]. O tick é o do jogo; num laço, (começo, fim).
    Nome sem `:` é nosso. Grava `conjunto_novo.ogg` e `conjunto_hoje.ogg` no mesmo volume, para o mais alto não parecer melhor, e o `ganho.json`."""
    from . import mix
    base, rows = OUT / lote, importlib.import_module(f"forge.sound.receitas.{lote}").SEQUENCIA
    plan = _planned(lote)
    rows = [(r[0], r[1], plan.get(r[1], r[2]), *r[3:]) for r in rows]
    made = {}
    for label, k, folder in (("novo", 1, base), ("hoje", 4, ASSETS / "sounds/fx")):
        ev = []
        for r in rows:
            if r[k]:
                a, *b = r[0] if isinstance(r[0], tuple) else (r[0],)
                ev.append((a, r[k], r[k + 1], r[k + 2], *b))
        if not ev:
            continue
        ours = _clips(folder, {e[1] for e in ev if ":" not in e[1]})
        if label == "novo":                                # som de outro lote (música, coração): o que ele gerou, senão o instalado
            for other in (*sorted(d for d in OUT.iterdir() if d.is_dir() and d != base), ASSETS / "sounds/fx"):
                ours = {**_clips(other, {e[1] for e in ev if ":" not in e[1]} - ours.keys()), **ours}
        x, missing = mix.track(ev, max(e[-1] if len(e) > 4 else e[0] for e in ev), ours, 3.0)
        if missing:
            print(f"{lote}/{label}: sem arquivo: {missing}")
        if np.abs(x).max() > 1e-4:
            made[label] = (x, dsp.loudness(x, False))
    level = min([-23.0] + [v - dsp.db(np.abs(x).max()) - 1 for x, v in made.values()])
    for label, (x, v) in made.items():
        bank.write_ogg(base / f"conjunto_{label}.ogg", x * 10 ** ((level - v) / 20))
    gain = {}
    for r in rows:
        if r[1] and ":" not in r[1]:
            gain[r[1]] = max(gain.get(r[1], 0), min(1.0, r[2]))
    (base / "ganho.json").write_text(json.dumps(gain), encoding="utf-8")
    if lost := [s.name for s in sounds(lote) if s.name not in gain]:
        print(f"{lote}: fora da sequência: {lost}")
    print(lote, {k: f"{v:.1f} LUFS antes de igualar" for k, (_, v) in made.items()})
    return True


def page(only=(), name="index"):
    """Página única: por som, o de hoje e o novo, com aprovar / refazer / comentário guardados no navegador e um botão que copia o parecer.
    Os sons vão dentro do HTML e tocam por WebAudio: no visualizador do T3 a página fica isolada, sem arquivos vizinhos nem localStorage."""
    import base64
    body, total, clips = [], 0, {}

    def clip(f):
        return clips.setdefault(f, len(clips))
    for d in ([OUT / n for n in only] or sorted(p for p in OUT.iterdir() if (p / "som.json").exists())):
        rows = [r for r in json.loads((d / "som.json").read_text(encoding="utf-8")) if not (d.name == "campeao" and r["gravacoes"] == [])]      # a música não se julga
        cells = []
        #  `conjunto_*.ogg`: a sequência do jogo, nos ticks e volumes; `ganho.json` {som: 0 a 1}: o volume em que cada som é ouvido aqui
        whole = "".join(f'<button class="p" data-s="{clip(f)}">{html.escape(f.stem[9:].replace("_", " "))}</button>' for f in sorted(d.glob("conjunto_*.ogg")))
        gain = json.loads((d / "ganho.json").read_text(encoding="utf-8")) if (d / "ganho.json").exists() else {}
        for r in rows:
            total += 1
            new = "".join(f'<button class="p" data-g="{gain.get(r["nome"], 1)}" data-s="{clip(d / f"{r['nome']}_{i}.ogg")}">{i + 1}</button>' for i in range(r["n"]))
            olds = sorted((ASSETS / "sounds/fx").glob(f"{r['nome']}_[0-9]*.ogg"))
            old = "".join(f'<button class="p o" data-s="{clip(o)}">{i + 1}</button>' for i, o in enumerate(olds)) or "<i>novo</i>"
            cells.append(f'<tr data-k="{d.name}/{r["nome"]}"><td><b>{r["nome"]}</b><br><small>{html.escape(r["legenda"])}{" (laço)" if r["laco"] else ""}</small>'
                         f'</td><td>{old}</td><td>{new}</td><td><button class="v" data-v="ok">ok</button><button class="v" data-v="refazer">refazer</button></td>'
                         f'<td><input placeholder="o que incomoda"></td></tr>')
        body.append(f'<h2 id="{d.name}">{d.name}</h2>{"<p>Em sequência: " + whole + "</p>" if whole else ""}<table><tr><th>som</th><th>hoje</th><th>novo</th><th></th><th></th></tr>{"".join(cells)}</table>')
    doc = f"""<!doctype html><html lang="pt-br"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Revisão dos sons</title>
<style>body{{background:#17141f;color:#e6e1f0;font:16px/1.4 system-ui;max-width:1050px;margin:0 auto;padding:20px 20px 90px}}table{{width:100%;border-collapse:collapse}}
td,th{{border-bottom:1px solid #332c47;padding:7px;text-align:left}}button{{font:inherit;color:#fff;background:#463a6b;border:0;border-radius:5px;padding:5px 11px;margin:2px;cursor:pointer}}
.o{{background:#3a3740}}.on{{outline:3px solid #cbb8f0}}input{{width:100%;background:#241f33;color:#fff;border:1px solid #463a6b;padding:6px;border-radius:5px}}
tr.ok{{background:#1c2b20}}tr.refazer{{background:#33201f}}footer{{position:fixed;bottom:0;left:0;right:0;background:#241f33;padding:12px;text-align:center}}</style>
<h1>Revisão dos sons ({total})</h1><p>Cada número é uma variante. Marque ok ou refazer; no fim, copie o parecer e cole na conversa.</p>{"".join(body)}
<footer><span id="c"></span> <button id="copy">Copiar parecer</button></footer><script>
let S={{}},keep=true;try{{S=JSON.parse(localStorage.som||'{{}}')}}catch(e){{keep=false}}
const B={json.dumps([base64.b64encode(f.read_bytes()).decode() for f in clips])};let ctx,src,turn=0;const rows=[...document.querySelectorAll('tr[data-k]')];
function draw(){{let n=0;rows.forEach(r=>{{const e=S[r.dataset.k]||{{}};r.className=e.v||'';if(e.v)n++;r.querySelectorAll('.v').forEach(b=>b.classList.toggle('on',b.dataset.v===e.v))}});c.textContent=n+' de '+rows.length+' julgados'+(keep?'':' (aqui as marcas somem ao fechar: copie o parecer antes)');try{{localStorage.som=JSON.stringify(S)}}catch(e){{}}}}
rows.forEach(r=>{{const k=r.dataset.k,i=r.querySelector('input');i.value=(S[k]||{{}}).t||'';i.oninput=()=>{{(S[k]=S[k]||{{}}).t=i.value;draw()}};
r.querySelectorAll('.v').forEach(b=>b.onclick=()=>{{const e=S[k]=S[k]||{{}};e.v=e.v===b.dataset.v?'':b.dataset.v;draw()}});
}});
document.querySelectorAll('.p').forEach(b=>b.onclick=async()=>{{const t=++turn;if(src)src.stop();src=null;try{{ctx=ctx||new AudioContext();ctx.resume();
const x=await ctx.decodeAudioData(Uint8Array.from(atob(B[b.dataset.s]),q=>q.charCodeAt(0)).buffer);if(t!==turn)return;
const g=ctx.createGain();g.gain.value=Math.min(1,+(b.dataset.g||1));src=ctx.createBufferSource();src.buffer=x;src.connect(g).connect(ctx.destination);src.start()}}catch(e){{c.textContent='Não tocou: '+e.message}}}});
copy.onclick=()=>{{const t=rows.map(r=>[r.dataset.k,S[r.dataset.k]||{{}}]).filter(x=>x[1].v||x[1].t).map(x=>x[0]+': '+(x[1].v||'?')+(x[1].t?' - '+x[1].t:'')).join('\\n');
const x=document.createElement('textarea');x.value=t;document.body.append(x);x.select();if(document.execCommand('copy')){{x.remove();copy.textContent='Copiado'}}else copy.textContent='Copie o texto no fim da página'}};draw()</script></html>"""
    p = OUT / f"{name}.html"
    p.write_text(doc, encoding="utf-8")
    print(p, total, "sons")


def _flat(node, path=""):
    if isinstance(node, dict):
        for k, v in node.items():
            yield from _flat(v, f"{path}/{k}")
    elif isinstance(node, list):
        for i, v in enumerate(node):
            yield from _flat(v, f"{path}[{i}]")
    else:
        yield path, node


def _graft(new, old):
    """`old` com o som de `new`: os golpes moram dentro de `model`, que não pode ser trocado inteiro (as marchas só saem do `build`)."""
    if isinstance(new, dict) and isinstance(old, dict):
        out = {}
        for k in [*old, *(k for k in new if k not in old)]:
            if re.search(r"(^|_)sounds?$", k) or (isinstance(new.get("sound"), str) and k in ("volume", "pitch", "pitch_jitter")):
                if k in new:
                    out[k] = new[k]
            elif k in old:
                out[k] = _graft(new[k], old[k]) if k in new else old[k]
        return out
    if isinstance(new, list) and isinstance(old, list) and len(new) == len(old):
        return [_graft(a, b) for a, b in zip(new, old)]
    return old


def _install_mob(mob, new):
    """Leva os ids de som do gerador (`mobs/<mob>.py`) para o JSON instalado. Só som: vida, dano e tempos do instalado ficam como estão."""
    p = DATA / "mob" / f"{mob}.json"
    old = json.loads(p.read_text(encoding="utf-8"))
    if (FORGE / "mobs" / f"{mob}.py").exists():
        import contextlib
        import io
        from ..__main__ import load_mob
        with contextlib.redirect_stdout(io.StringIO()):
            made = json.loads(json.dumps(load_mob(mob).mob_json))
        doc = _graft(made, old)
        gone = {(k, n["sound"]) for k, n in _where(made)} ^ {(k, n["sound"]) for k, n in _where(doc)}
        if gone:
            print(f"{mob}: som do gerador que não coube no JSON instalado, nada trocado:", sorted(gone)[:6])
            return False
        a, b = dict(_flat({k: v for k, v in made.items() if k != "model"})), dict(_flat({k: v for k, v in doc.items() if k != "model"}))
        if other := [k for k in a.keys() | b.keys() if a.get(k) != b.get(k)]:
            print(f"{mob}: o gerador difere do instalado também fora de som (ficou o instalado):", sorted(other)[:6])
        if doc != old:
            p.write_text(json.dumps(doc, indent=2, ensure_ascii=False), encoding="utf-8")
    known = set(json.loads((ASSETS / "sounds.json").read_text(encoding="utf-8")))
    used = [u[0] for u in uses(mob)]
    lost = sorted({u for u in used if u.startswith("oldstories:") and u.split(":")[1] not in known})
    print(f"{mob}: {len(new)} sons instalados; {sum(u.startswith('minecraft:') for u in used)} usos do vanilla restantes" + (
        f"; ERRO, sem evento: {lost}" if lost else ""))
    return not lost


def install(lote):
    """Só som: não regrava textura, comportamento nem as outras camadas."""
    done, entries, langs = [bank.render(s) for s in sounds(lote)], {}, {}
    if any(r.errors for r in done):
        print(lote, "com erro, nada instalado:", [r.errors for r in done if r.errors])
        return False
    for r in done:
        files, entry = bank.files(r)
        for old in (ASSETS / "sounds/fx").glob(f"{r.sound.name}_*.ogg"):
            if re.fullmatch(rf"{re.escape(r.sound.name)}_\d+", old.stem):
                old.unlink()
        for f, x in files.items():
            bank.write_ogg(ASSETS / f, x)
        entries[r.sound.event] = entry
        for lg, kv in bank.lang_entries(r).items():
            langs.setdefault(lg, {}).update(kv)
    if entries:
        bank.merge_sounds_json(ASSETS / "sounds.json", entries)
        lang.merge(langs)
    layers = 0
    if (FORGE / "fx/skills" / f"{lote}.py").exists():
        for f in _skill(lote).fx():
            p = ASSETS / "fx" / f"{f.ident}.json"
            if not p.exists():
                continue
            doc = json.loads(p.read_text(encoding="utf-8"))
            mine = [l for l in json.loads(json.dumps(f.to_json() if hasattr(f, "to_json") else {"layers": f.layers}))["layers"] if l.get("type") == "sound"]
            theirs = [l for l in doc["layers"] if l.get("type") == "sound"]
            if mine != theirs:
                doc["layers"] = [l for l in doc["layers"] if l.get("type") != "sound"] + mine
                p.write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
                layers += 1
    if lote in mobs():
        return _install_mob(lote, set(entries)) and done is not None
    print(f"{lote}: {len(entries)} sons instalados, {layers} efeitos com a camada de som trocada")
    return True


def main(argv):
    if not argv or (argv[0] in ("usos", "gerar", "conjunto", "instalar") and len(argv) < 2):
        print(__doc__)
        return 1
    cmd, rest = argv[0], argv[1:]
    if cmd == "lista":
        listing()
    elif cmd == "usos":
        for l in rest:
            for a, b, c in sorted(uses(l)):
                print(f"{'VANILLA' if a.startswith('minecraft:') else 'nosso  '} {a:52s} {b}  {c}")
    elif cmd == "gerar":
        return 0 if all([generate(l) for l in rest]) else 1
    elif cmd == "conjunto":
        return 0 if all([sequence(l) for l in rest]) else 1
    elif cmd == "pagina":
        page(rest[1:], rest[0]) if rest else page()
    elif cmd == "instalar":
        return 0 if all([install(l) for l in rest]) else 1
    else:
        print(__doc__)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
