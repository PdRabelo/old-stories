"""O contexto da história para o /quest (Q4): tudo em que um arco novo pode se pendurar, num markdown só.

`python -m historia contexto [--regiao R] [--gancho marca:<id>]` escreve `worldgen/out/historia/contexto.md`:
o cânone (o que não se mexe), os arcos e os fatos que já existem (quem produz, quem lê), os NPCs e onde estão, os
ocupantes da mesa que ainda não têm NPC, os lugares e as marcas com coordenada, os ganchos, os mobs, as lojas e de
onde vem cada item. Com `--gancho`, começa pelo gancho: o texto, o lugar e o que há perto.
"""
from __future__ import annotations

import math

from . import condicoes as C
from .arco import interface
from .carregar import Historia
from .catalogo import Catalogo
from .verificar import produtores, verificar


def _lista(xs) -> str:
    xs = [str(x) for x in xs]
    return ", ".join(xs) if xs else "—"


def _lidos(h: Historia) -> dict:
    """fato -> [quem lê] (quests e NPCs)."""
    out: dict = {}

    def ler(quem, conds):
        for a in C.atomos(conds):
            if k := C.chave_de_atomo(a):
                out.setdefault(k, set()).add(quem)

    from .arco import le_da_quest
    for q in h.quests.values():
        for k in le_da_quest(q):
            out.setdefault(k, set()).add(f"quest:{q.id}")
    for n in h.npcs.values():
        ler(f"npc:{n.id}", n.visivel_quando)
        for quando, _ in n.entradas:
            ler(f"npc:{n.id}", quando)
        for no in n.nos.values():
            for o in no.opcoes:
                ler(f"npc:{n.id}", o.quando)
    return {k: sorted(v) for k, v in out.items()}


def _centro(m: dict):
    pts = m.get("pontos") or []
    if pts:
        return sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)
    pos = m.get("posicao") or {}
    if "x" in pos and "z" in pos:
        return float(pos["x"]), float(pos["z"])
    return None


def _coisas_da_vitrine(h: Historia, cat: Catalogo, vit: str) -> list[dict]:
    """Tudo o que tem lugar na vitrine, em coordenada local: lugares, marcas, construções no jogo, NPCs."""
    out = []
    for ref, d in cat.lugares.get(vit, {}).items():
        c = _centro(d)
        if c is None:
            continue
        if ref.startswith("lugar:"):
            if str(d.get("tipo")) == "bancada":
                continue
            out.append({"tipo": "lugar", "ref": ref, "xz": c, "nome": d.get("nome") or ref, "nivel": d.get("nivel")})
        else:
            if d.get("tipo") == "posicao" or d.get("estado") in ("proposta", "descartada"):
                continue      # construção (vem do postos.json) ou proposta da IA ainda não aceita
            classe = d.get("classe") or d.get("tipo")
            nome = d.get("nome") or (d.get("texto") or "")[:70] or d.get("alvo") or ""
            out.append({"tipo": d.get("tipo"), "ref": ref, "xz": c, "nome": f"{classe}: {nome}".strip(": "),
                        "nivel": d.get("nivel")})
    for cid, c in (cat.postos.get(vit) or {}).items():
        p = c.get("pos")
        if p:
            out.append({"tipo": "construcao", "ref": f"construcao:{cid}", "xz": (float(p[0]), float(p[1])),
                        "nome": cid, "nivel": None})
    for n in h.npcs.values():
        if n.ocupante and n.ocupante.startswith(vit + "/"):
            pos, _ = cat.lugar_do_ocupante(n.ocupante)
            if pos:
                out.append({"tipo": "npc", "ref": f"npc:{n.id}", "xz": tuple(pos["local"]),
                            "nome": f"{n.nome} ({n.titulo})" if n.titulo else n.nome, "nivel": None})
    return out


def _mundo(cat: Catalogo, vit: str, xz) -> str:
    ox, oz = cat.origens.get(vit, (0, 0))
    return f"local ({xz[0]:.0f}, {xz[1]:.0f}) · mundo ({ox + xz[0]:.0f}, {oz + xz[1]:.0f})"


def contexto(h: Historia, cat: Catalogo, regiao: str | None = None, gancho: str | None = None) -> str:
    regioes = [regiao] if regiao else sorted(h.regioes)
    canon = (h.canone or {}).get("pecas", {})
    prod = produtores(h)
    lidos = _lidos(h)
    L = ["# Contexto da história", "",
         "Gerado por `python -m historia contexto`. Tudo aqui já existe: um arco novo **lê** estes fatos e "
         "**fala** com estes NPCs, mas nunca produz um fato canônico de outro dono (H12).", ""]

    # ----- gancho
    if gancho:
        g = None
        for r in regioes:
            vit = (h.regioes.get(r) or {}).get("vitrine")
            if vit and gancho in cat.lugares.get(vit, {}):
                g, gv, greg = cat.lugares[vit][gancho], vit, r
                break
        if g is None:
            L += [f"## Gancho {gancho}", "", "**Não achei esta marca** em nenhuma vitrine das regiões pedidas.", ""]
        else:
            c = _centro(g)
            L += [f"## Gancho {gancho} (região {greg})", "", f"> {g.get('texto') or '(sem texto)'}", "",
                  f"- tipo: {g.get('tipo')}" + ("" if g.get("tipo") == "gancho" else " (**não é um gancho**)")
                  + "; " + (_mundo(cat, gv, c) if c else "sem ponto"),
                  "- Para usar o lugar do próprio gancho como objetivo: `onde: " + gancho + "` (ou `chegar: " + gancho + "`).",
                  "", "Perto (até 300 blocos):", ""]
            if c:
                perto = []
                for x in _coisas_da_vitrine(h, cat, gv):
                    if x["ref"] == gancho:
                        continue
                    dist = math.dist(c, x["xz"])
                    if dist <= 300:
                        perto.append((dist, x))
                for dist, x in sorted(perto, key=lambda t: t[0])[:25]:
                    L.append(f"- {dist:.0f} m: `{x['ref']}` {x['nome']}" + (f" (nível {x['nivel']})" if x["nivel"] else ""))
            L.append("")

    # ----- mundo
    L += ["## Mundo", "", f"- nível máximo {h.nivel_max}; classes iniciais {_lista(h.classes_iniciais)}; "
          f"evoluções {_lista(f'{k} → {_lista(v)}' for k, v in h.evolucoes.items())}"]
    for fid, f in h.faccoes.items():
        L.append(f"- facção `{fid}` {f.get('nome', '')}: faixas {_lista(f'{k}: {v}' for k, v in (f.get('faixas') or {}).items())}")
    for r, d in h.regioes.items():
        L.append(f"- região `{r}` (vitrine {d.get('vitrine') or '—'})")
    L.append("")

    # ----- cânone
    L += ["## Cânone (não mexer na estrutura)", ""]
    if canon:
        for chave in sorted(canon):
            L.append(f"- `{chave}`: produz {_lista(canon[chave].get('fatos') or [])}")
    else:
        L.append("- nada canonizado ainda (o usuário promove com `canonizar`; o agente nunca roda).")
    L.append("")

    for r in regioes:
        vit = (h.regioes.get(r) or {}).get("vitrine")
        L += [f"## Região {r}", ""]

        # arcos
        arcos = sorted(a for a in h.arcos if a.split("/", 1)[0] == r)
        L += ["### Arcos", ""]
        for a in arcos:
            d = h.arcos[a] or {}
            it = interface(h, a)
            L += [f"- **{d.get('titulo') or a}** `{a}`: {' '.join(str(d.get('premissa') or '').split())}",
                  f"  - quests {_lista(it.quests)}; consome {_lista(d.get('consome'))}; produz {_lista(d.get('produz'))}"]
        if not arcos:
            L.append("- nenhum")
        L.append("")

        # fatos
        L += ["### Fatos que já existem (para `requer`)", "", "| fato | quem produz | quem lê | cânone |", "|---|---|---|---|"]
        fatos = {}
        for q in h.quests.values():
            if q.regiao == r:
                fatos[f"quest:{q.id}"] = [f"quest:{q.id}"]
        for f, quem in prod.items():
            if any((h.quests.get(x.split(":", 1)[1]) if x.startswith("quest:") else h.npcs.get(x.split(":", 1)[1])).regiao == r
                   for x in quem):
                fatos[f] = quem
        for f in sorted(fatos):
            ehcanon = any(f in (canon[c].get("fatos") or []) or c == f for c in canon)
            L.append(f"| `{f}` | {_lista(fatos[f])} | {_lista(lidos.get(f, []))} | {'sim' if ehcanon else ''} |")
        escolhas = [q for q in h.quests.values() if q.regiao == r and q.escolha]
        for q in escolhas:
            L.append(f"\nEscolha `{q.escolha.id}` (em {q.id}): opções {_lista(q.escolha.opcoes)}")
        L.append("")
        evs = [e for e in h.eventos.values() if e.regiao == r]
        if evs:
            L += ["Eventos globais: " + _lista(f"`{e.id}` {e.nome}" for e in evs), ""]

        # NPCs
        L += ["### NPCs", "", "| id | nome | ocupante | onde no jogo | oferece | entrega | nós |", "|---|---|---|---|---|---|---|"]
        for n in sorted((n for n in h.npcs.values() if n.regiao == r), key=lambda n: n.id):
            if n.ocupante:
                pos, motivo = cat.lugar_do_ocupante(n.ocupante)
                onde = f"{pos['construcao']}/{pos['posto']} ({pos['x']}, {pos['y']}, {pos['z']})" if pos else f"fora: {motivo}"
            elif n.posicao:
                onde = f"({n.posicao.get('x')}, {n.posicao.get('y')}, {n.posicao.get('z')})"
            else:
                onde = "sem lugar (só /npc spawn)"
            of = [q.id for q in h.quests.values() if q.oferece == n.id]
            en = [q.id for q in h.quests.values() if q.entrega == n.id]
            mk = " (canônico)" if f"npc:{n.id}" in canon else ""
            L.append(f"| `{n.id}`{mk} | {n.nome}" + (f", {n.titulo}" if n.titulo else "") +
                     f" | {n.ocupante or '—'} | {onde} | {_lista(of)} | {_lista(en)} | {_lista(sorted(n.nos))} |")
        L.append("")

        if not vit:
            continue
        # ocupantes sem NPC
        com_npc = {n.ocupante for n in h.npcs.values() if n.ocupante}
        livres = [o for o in sorted(cat.ocupantes) if o.startswith(vit + "/") and o not in com_npc]
        L += ["### Ocupantes da mesa sem NPC (candidatos a NPC novo: id do NPC = id do ocupante)", ""]
        for o in livres:
            d = cat.ocupantes[o]
            pos, motivo = cat.lugar_do_ocupante(o)
            L.append(f"- `{o}`: ofício {d.get('oficio') or '—'}; mora {d.get('mora_em') or '—'}, trabalha "
                     f"{d.get('trabalha_em') or '—'}; " + ("no jogo" if pos else f"ainda não aparece ({motivo})"))
        if not livres:
            L.append("- nenhum")
        L.append("")

        # lugares e marcas
        L += ["### Lugares e marcas (para `onde:` e `chegar:`)", ""]
        for x in sorted(_coisas_da_vitrine(h, cat, vit), key=lambda x: (x["tipo"] != "gancho", str(x["tipo"]), x["ref"])):
            if x["tipo"] in ("npc", "construcao"):
                continue
            L.append(f"- `{x['ref']}` {x['nome']}: {_mundo(cat, vit, x['xz'])}" + (f"; nível {x['nivel']}" if x["nivel"] else ""))
        L += ["", "Construções no jogo (postos.json; o NPC de um ocupante fica no posto da construção dele):", ""]
        for cid, c in sorted((cat.postos.get(vit) or {}).items()):
            postos = _lista(f"{p['nome']} ({p['x']}, {p['y']}, {p['z']})" for p in c.get("postos") or [])
            L.append(f"- `construcao:{cid}`: postos {postos}")
        L.append("")

    # ----- catálogo
    L += ["## Mobs, lojas e itens", "", "Mobs: " + _lista(f"`{m}` (nível {d.get('level', 1)})" for m, d in sorted(cat.mobs.items())), "",
          "Lojas: " + _lista(f"`{s}` ({len(v)} itens)" for s, v in sorted(cat.lojas.items())), "",
          "Itens com fonte (H10: coletar/entregar só o que se obtém; `minecraft:` de vanilla vale sempre):", ""]
    for item, fontes in sorted(cat.fontes_de_item.items()):
        L.append(f"- `{item}`: {_lista(sorted(set(fontes)))}")
    L.append("")

    # ----- estado do verificador
    probs = verificar(h, cat, roteiros=False)
    L += ["## Verificador agora", ""]
    if probs:
        L += [f"- {p}" for p in probs]
    else:
        L.append("- limpo (0 erros, 0 avisos)")
    L.append("")
    return "\n".join(L)
