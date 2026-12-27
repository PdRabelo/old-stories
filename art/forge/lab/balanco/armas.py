"""O teste de armas (docs/BALANCO_COMBATE.md 10.3): a mesma pessoa, a mesma build e os mesmos atributos, só muda a arma
e a maestria dela. É o que diz se uma arma é fraca, sem a build no meio da conta.

    python -m forge lab balanco armas --lote NOME           luta e mostra a tabela (~5 min)
    python -m forge lab balanco armas --lote NOME --ver     só a tabela de um lote já lutado

Três grupos: as armas do vau no Aprendiz, a arma solta (build do Ímpeto) e a arma com escudo (build do Guardião). O
número é o dano por segundo da arma dividido pela mediana do grupo no mesmo mob: 1,00 é o meio, e de 0,9 a 1,1 está bom.

Arma nova entra em ARMAS (ou em VAU) com a família dela; o resto sai sozinho.
"""
from __future__ import annotations

import statistics as st
from collections import defaultdict

from .. import calc as CA
from .. import quadros as Q
from . import bateria as T
from . import builds as B
from . import medidas as MD

#  o nome no relatório: (item, família da maestria)
ARMAS = {
    "espada": ("short_sword", "sword"), "aco": ("steel_short_sword", "sword"), "machado": ("iron_war_axe", "axe"),
    "lanca": ("iron_spear", "spear"), "maca": ("iron_mace", "mace"), "espadao": ("iron_greatsword", "greatsword"),
}
VAU = {"espada": "ford_sword", "machado": "ford_axe", "lanca": "ford_spear", "maca": "ford_mace", "espadao": "ford_greatsword"}
DUAS_MAOS = {"espadao"}
GRUPOS = ("vau", "solta", "escudo")
METADE = {"strength": "1/2", "vitality": "1/2"}
MOBS = {
    "wolf": {"medio": 6}, "mud_boar": {"medio": 6}, "wheel_hermit": {"medio": 6}, "corrupted_wolf": {"medio": 6},
    "stubble_reaper": {"medio": 6, "bom": 3}, "tower_gargoyle": {"medio": 6, "bom": 3},
    "crypt_watcher": {"medio": 6, "bom": 3}, "wendigo": {"medio": 6, "bom": 3}, "fallen_champion": {"medio": 8, "bom": 3},
}


def pessoas() -> dict[str, B.Persona]:
    out = {}

    def poe(id_, classe, niveis, arma, cerebro, build=None, escudo=False):
        mao = {"desde": 1, "mainhand": f"oldstories:{arma}", **({"offhand": "minecraft:shield"} if escudo else {})}
        ordem = CA.Build.ler(build).ordem if build else []
        out[id_] = B.Persona(id_, id_, classe, niveis, METADE, [mao], cerebro, build, ordem, True)

    for a, (item, familia) in ARMAS.items():
        poe(f"solta_{a}", "warrior", (5, 20), item, {"estilo": "punidor", "combo": True, "reserva": .3}, f"guerreiro_impeto@{familia}")
        if a not in DUAS_MAOS:
            poe(f"escudo_{a}", "warrior", (5, 20), item, {"estilo": "colado", "combo": True, "reserva": .3},
                f"guerreiro_escudo@{familia}", True)
    for a, item in VAU.items():
        poe(f"vau_{a}", "novice", (1, 4), item, {"estilo": "punidor", "reserva": .2})
    return out


def lutas(mobs: list[str] | None = None) -> list:
    out = []
    for m in mobs or MOBS:
        nv = max(1, Q.ficha(m).nivel)
        for p in pessoas().values():
            if p.serve(nv):
                out += [T._luta(m, p, hab, s) for hab, n in MOBS.get(m, {"medio": 6}).items() for s in range(1, n + 1)]
    return [x for x in out if x]


def tabela(ms: list[MD.Medida]) -> dict[str, dict[str, dict]]:
    """{grupo: {arma: {"dps", "vitoria", "mobs": {mob: (dps, vitória, segundos)}}}}, o dps já dividido pela mediana."""
    g = defaultdict(list)
    for m in ms:
        if not m.invalida and m.persona.split("_")[0] in GRUPOS:
            grupo, arma = m.persona.split("_", 1)
            g[grupo, arma, m.mob].append(m)
    out: dict[str, dict[str, dict]] = {}
    for grupo in GRUPOS:
        armas = sorted({a for gr, a, _ in g if gr == grupo})
        mobs = sorted({m for gr, _, m in g if gr == grupo}, key=lambda m: (Q.ficha(m).nivel, m))
        meio = {m: st.median([st.median(x.dps for x in g[grupo, a, m]) for a in armas if g.get((grupo, a, m))]) for m in mobs}
        for a in armas:
            q = {m: g[grupo, a, m] for m in mobs if g.get((grupo, a, m))}
            por = {m: (st.median(x.dps for x in v) / meio[m], st.mean(x.vitoria for x in v), st.median(x.segundos for x in v))
                   for m, v in q.items()}
            out.setdefault(grupo, {})[a] = {"dps": st.mean(x[0] for x in por.values()),
                                            "vitoria": st.mean(x.vitoria for v in q.values() for x in v), "mobs": por}
    return out


def texto(ms: list[MD.Medida]) -> str:
    out = []
    for grupo, armas in tabela(ms).items():
        mobs = list(next(iter(armas.values()))["mobs"])
        out.append(f"\n== {grupo}  (dano por segundo ÷ mediana do grupo, vitória, duração)")
        out.append(f"{'':10s}" + "".join(f"{m[:16]:>19s}" for m in mobs) + f"{'média':>9s}{'vitória':>9s}")
        for a, x in armas.items():
            out.append(f"{a:10s}" + "".join(f"{d:8.2f}{v:5.0%}{s:5.0f}s" for d, v, s in x["mobs"].values())
                       + f"{x['dps']:9.2f}{x['vitoria']:9.0%}")
    return "\n".join(out)


def comparar(antes: list[MD.Medida], depois: list[MD.Medida]) -> str:
    """Duas linhas de base lado a lado, por mob e por persona: o que uma mudança geral mexeu na luta."""
    out = [f"{'':24s}{'lutas':>10s}{'duração':>24s}{'vitória':>16s}{'vida perdida':>18s}"]
    for eixo in ("mob", "persona"):
        a, b = defaultdict(list), defaultdict(list)
        for ms, g in ((antes, a), (depois, b)):
            for m in ms:
                if not m.invalida:
                    g[getattr(m, eixo)].append(m)
        out.append("")
        for k in sorted(set(a) & set(b)):
            s, v, p = [[f(g[k]) for g in (a, b)] for f in (
                lambda q: st.median(x.segundos for x in q), lambda q: st.mean(x.vitoria for x in q),
                lambda q: st.mean(1 - x.vida_min for x in q))]
            out.append(f"{k:24s}{len(a[k]):6d}/{len(b[k]):<4d}{s[0]:8.1f} -> {s[1]:5.1f} ({s[1] / s[0]:.2f})"
                       f"{v[0]:8.0%} -> {v[1]:4.0%}{p[0]:10.0%} -> {p[1]:4.0%}")
    return "\n".join(out)
