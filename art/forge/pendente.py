"""Sons e efeitos que a forja já cita e o jogo ainda não tem (esperam o parecer do usuário, docs/PROMPT_SONS.md): sem isto o `--install`
de um mob seria recusado, ou levaria para o jogo um id que não toca nada.

`enxertar(ident, mob_json)` roda no `Model.build`, só nos mobs de `MOBS`, e só enquanto houver som pendente neles:
- **sons**: ficam os que já estão instalados, inteiros (id, volume e tick: a reforma também mudou os tempos, e tempo novo com som velho
  erra o golpe); golpes casados pelo `anim`;
- **`COBERTOS`**: momentos em que um efeito V2 novo já toca a matéria (pedra, ar, vidro). Ali o som do Minecraft sai e só ficam os do mod;
- **efeitos V2** não instalados (`shade_hit_mute`): fica o que está instalado naquele ponto.
Quando os sons são instalados, o enxerto some sozinho no próximo build. O que ficou de fora vai para `out/<mob>/pendente.json`."""
from __future__ import annotations

import copy
import json
import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
ASSETS = RAIZ / "src/main/resources/assets/oldstories"
MOBS_JSON = RAIZ / "src/main/resources/data/oldstories/oldstories/mob"
EFEITO = re.compile(r"(^|_)fx$")
MOBS = {
    "fallen_champion": (r"model/boss/phases/\d+/(start|burst)_sounds$", r"model/boss/defeat/sounds$"),
    "champion_shade": (r"model/boss/minion/vanish_sound$", r"model/boss/minion/stagger/sound$", r"model/dormant/wake_sound$",
                       # mordida, garra e grito têm voz própria no efeito (receita shade_blows): o sussurro igual em todos sai
                       r"model/attacks/(memory_bite|claw_pull|shade_scream)/(sound|sounds|hits/\d+/sound)$"),
}
#  golpes cujo som já é outro e está instalado (revisão de 2026-12-26, `champion_rift` e `champion_quake`): vale a lista nova inteira; do que ela ainda
#  espera parecer, fica o som velho do mesmo instante. Sem isto o rasgo velho tocava por cima do novo
REFEITOS = {"fallen_champion": (r"model/boss/moves/(delayed_cut|pillar_ricochet|cross_cut)/(sounds|line_hits/\d+/sound)$",
                                r"model/boss/moves/pillar_leap/sounds$")}
FORA = object()


def novos():
    """Módulos de efeito que a prévia deve tratar como instalados (`FORJA_NOVOS=champion_rift,champion_steel`): sem isto a cena mostraria o
    efeito velho no lugar do que ainda está em estudo."""
    import importlib
    import os
    return [importlib.import_module(f"forge.fx.skills.{n}") for n in os.environ.get("FORJA_NOVOS", "").split(",") if n]


def enxertar(ident, novo):
    alvo = MOBS_JSON / f"{ident}.json"
    if ident not in MOBS or not alvo.exists():
        return []
    cobertos = [re.compile(p) for p in MOBS[ident]]
    refeitos = [re.compile(p) for p in REFEITOS.get(ident, ())]
    velho = json.loads(alvo.read_text(encoding="utf-8"))
    sons = set(json.loads((ASSETS / "sounds.json").read_text(encoding="utf-8")))
    efeitos = {p.stem for p in (ASSETS / "fx").glob("*.json")}
    for m in novos():
        sons |= {f"fx.{s.id}" for s in m.sounds()}
        efeitos |= {f.ident for f in m.fx()}
    fora = []

    def falta(nome):
        return nome.startswith("oldstories:") and nome.split(":", 1)[1] not in sons

    def falta_fx(nome):
        nome = nome.split(":")[-1]
        return all(nome.replace("{phase}", str(n)) not in efeitos for n in (1, 2, 3))

    def som(x):
        """Um som ou uma lista deles."""
        return isinstance(x, dict) and isinstance(x.get("sound"), str) or isinstance(x, list) and bool(x) and all(map(som, x))

    def ids(x):
        return [] if x is None or x is FORA else [x["sound"]] if isinstance(x, dict) else [s["sound"] for s in x]

    def anota(onde, quer, fica):
        if quer != fica:
            fora.append({"onde": onde, "espera": quer, "fica": fica})

    def troca(n, v, onde):
        if any(p.match(onde) for p in refeitos):
            if not isinstance(n, list):
                fica = FORA if n is None or falta(n["sound"]) else n
            else:
                fica = []
                for s in n:
                    fica += [s] if not falta(s["sound"]) else [q for q in v or [] if abs(q.get("tick", 0) - s.get("tick", 0)) <= 2]
        elif any(p.match(onde) for p in cobertos):
            lista = isinstance(n if n is not None else v, list)
            fica = [s for s in (n if lista else [n]) if s and not falta(s["sound"])] if n is not None else []
            tem = {s["sound"] for s in fica}
            fica += [s for s in ((v if lista else [v]) if v else []) if not s["sound"].startswith("minecraft:") and s["sound"] not in tem
                     and n is not None]
            fica = fica if lista else (fica[0] if fica else FORA)
        elif v is not None:
            fica = copy.deepcopy(v)
        else:
            fica = FORA if any(map(falta, ids(n))) else n
        anota(onde, ids(n), ids(fica))
        return fica

    def junta(n, v, onde):
        if isinstance(n, dict):
            v = v if isinstance(v, dict) else {}
            for k in list(dict.fromkeys([*n, *v])):
                a, aqui = v.get(k), f"{onde}/{k}" if onde else k
                if som(n.get(k)) or k not in n and som(a) and k != "defeat":
                    r = troca(n.get(k), a, aqui)
                elif k not in n:
                    continue
                elif isinstance(n[k], str) and EFEITO.search(k) and falta_fx(n[k]):
                    r = a if isinstance(a, str) and not falta_fx(a) else FORA
                    anota(aqui, [n[k]], [] if r is FORA else [a])
                else:
                    r = junta(n[k], a, aqui)
                if r is FORA:
                    n.pop(k, None)
                else:
                    n[k] = r
        elif isinstance(n, list):
            v = v if isinstance(v, list) else []
            por = {a.get("anim"): a for a in v} if onde == "model/attacks" else None
            for i, x in enumerate(n):
                a = por.get(x.get("anim")) if por is not None else v[i] if i < len(v) else None
                n[i] = junta(x, a, f"{onde}/{x.get('anim') if por is not None else i}")
        return n

    def pendentes(x):
        if isinstance(x, dict):
            return isinstance(x.get("sound"), str) and falta(x["sound"]) or any(map(pendentes, x.values()))
        return isinstance(x, list) and any(map(pendentes, x))
    if pendentes(novo):
        junta(novo, velho, "")
    return fora
