"""O relatório do lote das armas (docs/COMBATE_CORPO_A_CORPO.md 15.7): por arma e estilo, a vitória, o tempo para
matar, a vida perdida e a distância média até a borda do mob. Mostra se alguma arma kita (mata sem levar dano, de
longe) e quanto cada uma custa em tempo. Escreve out/lab/armas/<lote>.txt e devolve o texto."""

from __future__ import annotations

import json
import math
from collections import defaultdict
from pathlib import Path

from . import lote as L
from .metricas import analisar, ler

SAIDA = Path(__file__).resolve().parent.parent / "out" / "lab" / "armas"


def _distancia(d: dict) -> float | None:
    """A distância média (blocos) do jogador à borda do mob principal, enquanto os dois estão vivos."""
    bot = d["bot"]
    pm = next((m for m in d["mobs"] if m["principal"]), None)
    if not bot or pm is None:
        return None
    meia = pm.get("largura", 0.6) * 0.5
    soma, n = 0.0, 0
    for i, ln in enumerate(pm["linhas"]):
        k = pm["k0"] + i
        if k >= len(bot) or ln[4] <= 0:
            continue
        b = bot[k]
        soma += max(0.0, math.hypot(b[0] - ln[0], b[2] - ln[2]) - meia)
        n += 1
    return soma / n if n else None


def _fichas(nome: str) -> dict:
    """Os números de cada arma no dia do lote (lote.montar_armas). Lote de antes de 2026-12-22 não tem."""
    arq = SAIDA / f"{nome}.json"
    return json.loads(arq.read_text(encoding="utf-8")) if arq.exists() else {}


def gerar(nome: str) -> str:
    fichas = _fichas(nome)
    grupos: dict[tuple[str, str], list[dict]] = defaultdict(list)
    por_mob: dict[tuple[str, str, str], list[dict]] = defaultdict(list)
    for f in L.fins(nome):
        arq = L.LUTAS / nome / f["arquivo"]
        if not arq.exists():
            continue
        d = ler(arq)
        r = analisar(d)
        arma = f["id"].split(".")[0]
        estilo = d["cabecalho"].get("cerebro", {}).get("estilo", "?")
        j = {"vitoria": f["motivo"] == "vitoria", "s": f["ticks"] / 20.0, "vida": r.vida_perdida,
             "dist": _distancia(d), "mob": r.mob}
        grupos[(arma, estilo)].append(j)
        por_mob[(arma, estilo, r.mob)].append(j)

    def med(xs):
        xs = [x for x in xs if x is not None]
        return sum(xs) / len(xs) if xs else float("nan")

    w = max([9] + [len(a) + 1 for a, _ in grupos])
    # por família, e dentro dela do tier mais baixo ao mais alto: a mesma arma em materiais diferentes fica junta
    ordem = sorted(grupos, key=lambda g: (fichas.get(g[0], {}).get("familia", ""),
                                          fichas.get(g[0], {}).get("tier", 0), g))
    rot = {a: a + ("*" if fichas.get(a, {}).get("pontos_movidos") else "") for a, _ in grupos}
    linhas = [f"lote {nome}: golpe básico por arma (média sobre mobs e sementes)", "",
              f"{'arma':{w}} {'família':12} {'tier':>4} {'atq':>4} {'estilo':8} {'n':>3} {'vitória':>8} {'tempo(s)':>9} {'vida perdida':>13} {'dist borda':>11}"]
    for arma, estilo in ordem:
        js, fi = grupos[(arma, estilo)], fichas.get(arma, {})
        vit = [j for j in js if j["vitoria"]]
        linhas.append(f"{rot[arma]:{w}} {fi.get('familia', '-'):12} {fi.get('tier', '-'):>4} "
                      f"{fi.get('numeros', {}).get('physical_attack', '-'):>4} {estilo:8} {len(js):>3} {len(vit) / len(js):>8.0%} {med([j['s'] for j in vit]):>9.1f}"
                      f" {med([j['vida'] for j in js]):>13.0%} {med([j['dist'] for j in js]):>11.2f}")
    linhas += ["", "por mob (tempo de vitória s / vida perdida)", ""]
    mobs = sorted({k[2] for k in por_mob})
    linhas.append(f"{'arma':{w}} {'estilo':8} " + " ".join(f"{m[:14]:>15}" for m in mobs))
    for (arma, estilo) in ordem:
        cel = []
        for m in mobs:
            js = por_mob.get((arma, estilo, m), [])
            vit = [j for j in js if j["vitoria"]]
            cel.append(f"{med([j['s'] for j in vit]):5.1f}/{med([j['vida'] for j in js]):4.0%}" if js else "-")
        linhas.append(f"{rot[arma]:{w}} {estilo:8} " + " ".join(f"{c:>15}" for c in cel))
    notas = [f"  {a}, {m}: " + ", ".join(f"{k} {v}" for k, v in p.items())
             for a, fi in fichas.items() for m, p in fi.get("pontos_movidos", {}).items()]
    if notas:
        linhas += ["", "* pontos mudados para pagar o requisito da arma (o total é o mesmo das outras):", *notas]
    fora = [f"  {a} sem {m}: {t}" for a, fi in fichas.items() for m, t in fi.get("fora", {}).items()]
    if fora:
        linhas += ["", "lutas que ficaram de fora:", *fora]
    texto = "\n".join(linhas)
    SAIDA.mkdir(parents=True, exist_ok=True)
    (SAIDA / f"{nome}.txt").write_text(texto + "\n", encoding="utf-8")
    return texto
