"""Quanto a armadura mexe em cada mob (docs/REFINO.md 6.2). De `art/`: python -m forge.lab.balanco.roupa [mob ...] [--lote NOME] [--ver]

Só lutas que acontecem: o mob contra jogadores do nível dele, com a arma do nível, nos três níveis de habilidade. Fica de fora quem está parado e quem
passou do nível (arma forte derrubar bicho fraco de um golpe é o esperado, não é desequilíbrio). A mesma luta, com a mesma semente, três vezes: sem
armadura, com o conjunto do nível e com o melhor que os pontos da persona já pagam. Mob sai da faixa quando a vitória passa do teto do contrato
(metas.json) só por causa da roupa.
"""
from __future__ import annotations

import random
import statistics as st
import sys
from collections import defaultdict

from .. import quadros as Q
from . import bateria as T
from . import builds as B
from . import medidas as MD

ROUPAS = {"nua": "", "nivel": "nivel", "melhor": "melhor"}


def lutas(mobs: list[str], sementes: dict[str, int]) -> list:
    out = []
    for tag, qual in ROUPAS.items():
        B.ARMADURA = qual
        for l in T.base(mobs, habs=sementes, inerte=False):
            mob, arena, persona, hab, s = l.id.split(".")
            l.id = f"{mob}.{arena}.{persona}~{tag}.{hab}.{s}"
            out.append(l)
    B.ARMADURA = ""
    return out


def _margem(ds: list[float]) -> tuple[float, float]:
    """A faixa de 95% da média, por reamostra."""
    r = random.Random(1)
    ms = sorted(st.mean(r.choices(ds, k=len(ds))) for _ in range(1000))
    return ms[25], ms[974]


def texto(ms: list) -> str:
    por = defaultdict(dict)
    for m in ms:
        if not m.invalida:
            por[(m.mob, m.persona, m.hab, m.semente)][m.restr] = m
    trios = {k: v for k, v in por.items() if len(v) == len(ROUPAS)}
    mobs = sorted({k[0] for k in trios}, key=lambda m: Q.ficha(m).nivel)
    out = [f"{len(trios)} lutas em trio; {len(por) - len(trios)} incompletas",
           f"{'mob':16s}{'nv':>3s}{'n':>4s} | vida perdida: nua, nível, melhor | nível - nua (95%)      | vitória nua/nível/melhor: novato, médio, bom"]
    for mob in mobs:
        q = {k: v for k, v in trios.items() if k[0] == mob}
        perde = [st.mean(1 - v[t].vida_min for v in q.values()) for t in ROUPAS]
        ds = [v["nua"].vida_min - v["nivel"].vida_min for v in q.values()]
        lo, hi = _margem(ds)
        faixa = T._metas()["papeis"][T.papel(mob)]["vitoria"]
        vit = []
        for hab in ("novato", "medio", "bom"):
            vs = [v for k, v in q.items() if k[2] == hab]
            if vs:
                w = [st.mean(v[t].vitoria for v in vs) for t in ROUPAS]
                fora = "!" if w[1] > faixa[hab][1] >= w[0] else " "
                vit.append("/".join(f"{x:.0%}" for x in w) + fora)
        out.append(f"{mob:16s}{Q.ficha(mob).nivel:3d}{len(q):4d} | {perde[0]:5.0%} {perde[1]:5.0%} {perde[2]:5.0%}            | {st.mean(ds):+6.1%} ({lo:+.1%} a {hi:+.1%}) | "
                   + "  ".join(vit))
    return "\n".join(out)


def main(args: list[str]) -> int:
    nome = args[args.index("--lote") + 1] if "--lote" in args else "roupa"
    mobs = [a for a in args if not a.startswith("--") and a != nome] or [m for m in T.mobs_do_jogo() if T.papel(m) != "boss"]
    if "--ver" not in args:
        T.rodar(nome, lutas(mobs, {"novato": 2, "medio": 3, "bom": 2}))
    print(texto(MD.lote(nome)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
