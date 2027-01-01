"""`mesa blocos`: os blocos do mod que uma obra pode usar, com o papel de cada um, a cor medida e em quantas obras ele já entrou.

Nasceu de uma conta de 2027-01-01: os três telhados da forja tinham cumeeira própria e nenhuma obra a usava, e metade do catálogo nunca tinha saído do
inventário. Quem constrói só usa o bloco que sabe que existe.

A conta de uso lê o código das obras, das cenas e do kit (instantânea), e não o mundo montado: diz quem já pensou em usar o bloco."""

from __future__ import annotations

import re
from collections import defaultdict
from pathlib import Path

from .obra.kit import BLOCKSTATES, PAPEIS

RAIZ = Path(__file__).resolve().parents[1]
# a ordem é a de quem constrói: o corpo da casa, o que a enche, o que a acende, o que cresce nela
GRUPOS = (                                  # a última é a primeira a ser procurada
    ("telhado e pano", ("thatch", "shingle", "moss_roof", "sail_")),
    ("parede, coluna e piso", ("plaster", "half_timber", "imperial_", "log_", "timber", "stained_glass", "plank", "white_sand", "stained_rock", "window", "column", "pillar", "shutter")),
    ("móvel e guarda", ("tavern_", "bar_", "chest", "barrel", "ale_", "basket", "bedroll", "railing", "bottle", "shelf", "flower_box", "bench", "rack")),
    ("ofício", ("forge_", "anvil", "grind", "quench", "mold", "assembly", "iron_", "net", "pole", "post", "canoe", "boat", "wheel", "trestle", "pile", "keepsake", "driftwood", "rope")),
    ("luz", ("lantern", "brazier", "pitcher", "lamp", "chandelier", "fungus")),
    ("planta e água", ("reed", "lily", "lotus", "willow", "hanging", "tussock", "root", "fiddlehead", "waterweed", "herb", "petals", "druse", "vein", "outcrop", "ivy", "moss")),
    ("placa e aviso", ("_sign", "poster", "scarecrow", "notice")),
)
FORMAS = ("_slab", "_stairs", "_ridge", "_wall", "_fence_gate", "_fence", "_vertical_slab")


def _familia(nome: str, todos: set) -> str:
    """`wet_shingle_stairs` é forma de `wet_shingle`: a família aparece numa linha só."""
    for f in FORMAS:
        if nome.endswith(f) and nome.removesuffix(f) in todos:
            return nome.removesuffix(f)
    return nome


def usos() -> dict[str, set[str]]:
    """{bloco: arquivos de obra que o citam, pelo nome ou pelo papel}."""
    de = {v[0]: k for k, v in PAPEIS.items()}
    arqs = [*RAIZ.glob("vitrines/*/**/construcoes/*.py"), *RAIZ.glob("cenas/*/*.py"), *(RAIZ / "mesa" / "obra" / f"{n}.py" for n in ("mobilia", "feicao", "cais", "arremate", "modulos", "granja"))]
    out: dict = defaultdict(set)
    nomes = {p.stem for p in BLOCKSTATES.glob("*.json")}
    for arq in arqs:
        t = arq.read_text(encoding="utf-8")
        palavras = set(re.findall(r"[a-z_0-9]+", t))
        papeis = set(re.findall(r"""["']([a-z_0-9]+)["']""", t))
        for n in nomes:
            if n in palavras or de.get(n) in papeis or n.endswith("_ridge") and arq.stem == "arremate":
                out[n].add(arq.stem)
    return out


def catalogo() -> list[tuple[str, list[dict]]]:
    from .obra.paleta import cor
    todos = {p.stem for p in BLOCKSTATES.glob("*.json")}
    de, usa = defaultdict(list), usos()
    for papel, v in PAPEIS.items():
        de[v[0]].append(papel)
    fam: dict = defaultdict(list)
    for n in sorted(todos):
        fam[_familia(n, todos)].append(n)
    grupos: dict = defaultdict(list)
    for n, formas in fam.items():
        g = next((g for g, partes in (GRUPOS[-1], *GRUPOS) if any(p in n for p in partes)), "outros")          # a placa da taverna é placa, não móvel
        c = cor(f"oldstories:{n}")
        grupos[g].append(dict(bloco=n, papel=de.get(n, []), formas=[f.removeprefix(n + "_") for f in formas if f != n], claridade=round(c[0]) if c else None,
                              obras=sorted(set().union(*(usa.get(f, set()) for f in formas))), sem_uso=[f for f in formas if not usa.get(f) and not (usa.get(n) and f.endswith(("_slab", "_stairs")))]))      # laje e escada saem de quem cita a família
    return [(g, grupos[g]) for g in (*(g for g, _ in GRUPOS), "outros") if grupos.get(g)]


def texto(so_novos=False) -> str:
    linhas = []
    for g, bs in catalogo():
        bs = [b for b in bs if b["sem_uso"] or not so_novos]
        if bs:
            linhas.append(f"[{g}]")
        for b in bs:
            uso = f"{len(b['obras'])} obra(s)" if b["obras"] else "NUNCA USADO"
            if b["obras"] and b["sem_uso"]:
                uso += f"; nunca usado: {', '.join(b['sem_uso'])}"
            linhas.append("  " + b["bloco"] + (f" + {', '.join(b['formas'])}" if b["formas"] else "") + (f"  papel: {', '.join(b['papel'])}" if b["papel"] else "")
                          + (f"  claridade {b['claridade']}" if b["claridade"] is not None else "") + f"  · {uso}")
    faltam = sorted(f"{k} ({v[0]})" for k, v in PAPEIS.items() if not (BLOCKSTATES / f"{v[0]}.json").exists())
    linhas.append("papel sem bloco no mod (peça com o.falta): " + ", ".join(faltam))
    return "\n".join(linhas)


__all__ = ["catalogo", "usos", "texto"]
