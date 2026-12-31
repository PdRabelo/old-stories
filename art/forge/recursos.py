"""Confere os recursos instalados do mod sem abrir o jogo: o que o cliente só diria no log, onde ninguém lê.

    python -m forge.recursos          (de dentro de art/; sai 1 se houver erro)

- **textura que some com shader**: `x_n.png` ou `x_s.png` ao lado de `x.png`. Iris e OptiFine tratam o sufixo como mapa de
  relevo ou de brilho de `x` e tiram o arquivo do atlas: no jogo sem shader está certo, com shader fica magenta;
- **referência quebrada**: blockstate que aponta para modelo, modelo que aponta para modelo ou textura que não existem ou
  que ficam fora do atlas;
- **bloco sem desenho**: está em oldstories_blocks.json e não tem blockstate.

O install dos blocos roda isto no fim, só com o que instalou.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2] / "src" / "main" / "resources"
NOSSO = "oldstories:"
ATLAS = ("block/", "item/")


def _refs(no, chaves=("model",)):
    """Todo valor de `model` dentro de um blockstate ou modelo, em qualquer profundidade."""
    if isinstance(no, dict):
        for k, v in no.items():
            if k in chaves and isinstance(v, str):
                yield v
            else:
                yield from _refs(v, chaves)
    elif isinstance(no, list):
        for v in no:
            yield from _refs(v, chaves)


def conferir(raiz=RAIZ, so=None) -> list[str]:
    """so: nomes de bloco ou item; None = tudo."""
    base = Path(raiz) / "assets" / "oldstories"
    if not base.exists():
        return []
    meu = lambda nome: so is None or any(nome == s or nome.startswith(f"{s}_") for s in so)
    out = []
    texturas = {p.relative_to(base / "textures").with_suffix("").as_posix() for p in (base / "textures").rglob("*.png")}
    modelos = {p.relative_to(base / "models").with_suffix("").as_posix(): p for p in (base / "models").rglob("*.json")}
    for t in sorted(texturas):
        if t[-2:] in ("_n", "_s") and t[:-2] in texturas and meu(t.rsplit("/", 1)[-1]):
            out.append(f"textura {t}: com shader ela some, porque existe {t[:-2]} e o sufixo {t[-2:]} é de mapa de luz. Troque o nome")
    for nome, arq in sorted(modelos.items()):
        if not meu(nome.rsplit("/", 1)[-1]):
            continue
        d = json.loads(arq.read_text(encoding="utf-8"))
        pais = [d["parent"]] if isinstance(d.get("parent"), str) else []
        for ref in {*pais, *_refs(d)}:
            if ref.startswith(NOSSO) and ref[len(NOSSO):] not in modelos:
                out.append(f"modelo {nome}: falta o modelo {ref}")
        for ref in {v for v in (d.get("textures") or {}).values() if isinstance(v, str)}:
            if ref.startswith(NOSSO) and ref[len(NOSSO):] not in texturas:
                out.append(f"modelo {nome}: falta a textura {ref}")
            elif ref.startswith(NOSSO) and not ref[len(NOSSO):].startswith(ATLAS):
                out.append(f"modelo {nome}: {ref} está fora de {' e '.join(ATLAS)}, que é o que o jogo põe no atlas dos blocos")
    estados = {p.stem: p for p in (base / "blockstates").glob("*.json")}
    for nome, arq in sorted(estados.items()):
        if meu(nome):
            for ref in sorted(set(_refs(json.loads(arq.read_text(encoding="utf-8"))))):
                if ref.startswith(NOSSO) and ref[len(NOSSO):] not in modelos:
                    out.append(f"blockstate {nome}: falta o modelo {ref}")
    defs = Path(raiz) / "oldstories_blocks.json"
    if defs.exists():
        d = json.loads(defs.read_text(encoding="utf-8"))
        nomes = d if isinstance(d, dict) and "blocks" not in d else d["blocks"]
        nomes = list(nomes) if isinstance(nomes, dict) else [b["id"] if "id" in b else b["name"] for b in nomes]
        out += [f"bloco {n}: registrado sem blockstate" for n in sorted(nomes) if meu(n) and n not in estados]
    return out


if __name__ == "__main__":
    erros = conferir(so=sys.argv[1:] or None)
    print("\n".join(f"ERRO  {e}" for e in erros) or "recursos em ordem")
    sys.exit(bool(erros))
