"""Forja de som (seção 8 da FORJA_EFEITOS_V2). Rodar de dentro de art/:

    python -m forge.sound list                      receitas, gestos e parâmetros
    python -m forge.sound audition [receita ...]    prova de ouvido: art/forge/out/sound/<receita>/
    python -m forge.sound audition mud --seed 3     outras sementes

A prova de ouvido gera, por receita, um OGG por variante de cada gesto, um vídeo `<receita>_ouvir.mp4` (todas
as variantes em sequência; laços tocam duas voltas para ouvir a emenda) com o cartão de espectrogramas, e
`qa.txt`. Os sons de uma skill saem pela forja de efeitos (`sounds()` no módulo da skill,
`python -m forge.fx.v2 build|install <id>`), com o mesmo acabamento e o mesmo QA.
"""
from __future__ import annotations

import sys
from pathlib import Path

from . import bank, recipes
from .bank import Sound

OUT = Path(__file__).resolve().parents[1] / "out" / "sound"


def audition_set(name, seed=1, variants=3, style=None):
    r = recipes.RECIPES[name]
    params = r.styles.get(style, {}) if style else {}
    tag = f"{name}_{style}" if style else name
    return [Sound(f"{tag}_{kind}", name, kind=kind, variants=variants, seed=seed,
                  subtitle=f"{tag} {kind}", **params) for kind in r.kinds]


def audition(name, seed=1):
    """Um vídeo por estilo da receita (`<receita>_<estilo>_ouvir.mp4`), ou um só se ela não tem estilos."""
    out = OUT / name
    out.mkdir(parents=True, exist_ok=True)
    for old in list(out.glob("*.ogg")) + list(out.glob("*.mp4")) + list(out.glob("*_card.png")):
        old.unlink()
    r = recipes.RECIPES[name]
    styles = list(r.styles) or [None]
    report, ok = [], True
    for style in styles:
        tag = f"{name}_{style}" if style else name
        rendered = [bank.render(s) for s in audition_set(name, seed, 2 if style else 3, style)]
        for rd in rendered:
            for i, x in enumerate(rd.audio):
                bank.write_ogg(out / f"{rd.sound.name}_{i}.ogg", x)
            flag = "ERRO" if rd.errors else "aviso" if rd.warnings else "ok"
            report.append(f"[{flag}] {rd.sound.name}: " + "; ".join(
                f"#{i} {st['LUFS']} LUFS, pico {st['pico_dB']} dB, {st['segundos']} s" for i, st in enumerate(rd.stats)))
            report += [f"   erro: {e}" for e in rd.errors] + [f"   aviso: {w}" for w in rd.warnings]
            ok = ok and not rd.errors
        im = bank.card(rendered, f"{tag}: {r.doc.splitlines()[0]}")
        im.save(out / f"{tag}_card.png")
        bank.write_m4a_video(out / f"{tag}_ouvir.mp4", im, bank.audition_track(rendered))
    text = "\n".join(report)
    (out / "qa.txt").write_text(text + "\n", encoding="utf-8")
    print(text)
    return ok


def main(argv):
    if not argv or argv[0] not in ("list", "audition"):
        print(__doc__)
        return 1
    if argv[0] == "list":
        for r in recipes.RECIPES.values():
            kinds = ", ".join(f"{k} ({c}{', laço' if lp else ''}, {s} s)" for k, (c, s, lp) in r.kinds.items())
            print(f"{r.name}: {r.doc.splitlines()[0]}\n   gestos: {kinds}\n   parâmetros: {r.params}")
        return 0
    seed = 1
    rest = list(argv[1:])
    if "--seed" in rest:
        i = rest.index("--seed")
        seed = int(rest[i + 1])
        del rest[i:i + 2]
    names = rest or list(recipes.RECIPES)
    ok = all([audition(n, seed) for n in names])
    print(f"saída em {OUT}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
