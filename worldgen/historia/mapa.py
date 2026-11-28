"""A história vista na mesa (Q3, HISTORIA_MODELO.md seção 9): o que a camada História da página desenha.

`mapa(h, cat, problemas, vitrine)` devolve, para as regiões da história que usam a vitrine:

- `npcs`: cada NPC com o ocupante, a construção e o posto (coordenada local da vitrine, para o pino), e as quests
  que ele oferece, entrega ou em que é falado;
- `quests`: título, tipo, arco, quem oferece e entrega, o que exige, e os objetivos com o lugar de cada um (um
  círculo na vitrine para `chegar`/`onde`, o NPC para `falar`/`entregar`);
- `arcos`: título, premissa e as ligações (de um NPC a outro NPC ou a um lugar) que a página desenha como linhas;
- `problemas`: os do verificador, cada um com o ponto do mapa onde ele aparece (o NPC ou o primeiro lugar da
  quest), ou sem ponto quando não há onde pôr.

Coordenadas: local da vitrine (x, z), como as marcas. O posto do NPC é o centro de bloco do postos.json.
"""
from __future__ import annotations

import re

from . import condicoes as C
from .carregar import Historia
from .catalogo import Catalogo


def _texto_objetivo(o) -> str:
    if o.tipo == "matar":
        return f"matar {o.alvo} x{o.x}"
    if o.tipo == "coletar":
        return f"coletar {o.alvo} x{o.x}"
    if o.tipo == "falar":
        return f"falar com {o.alvo}"
    if o.tipo == "chegar":
        return f"chegar a {o.alvo}"
    if o.tipo == "entregar":
        return f"entregar {o.alvo} x{o.x} a {o.para}"
    return o.tipo


def _lugar_local(cat: Catalogo, vit: str, ref: str | None) -> dict | None:
    if not ref:
        return None
    w = cat.lugar_no_mundo(vit, ref)
    if w is None:
        return None
    ox, oz = cat.origens.get(vit, (0, 0))
    return {"ref": ref, "x": round(w["x"] - ox, 1), "z": round(w["z"] - oz, 1), "raio": w["radius"],
            "nome": w["label"]}


def mapa(h: Historia, cat: Catalogo, problemas: list, vitrine: str) -> dict:
    regioes = sorted(r for r, d in h.regioes.items() if (d or {}).get("vitrine") == vitrine)
    npcs, quests, arcos = {}, {}, {}
    for n in sorted(h.npcs.values(), key=lambda n: n.id):
        if n.regiao not in regioes:
            continue
        pos, motivo = (cat.lugar_do_ocupante(n.ocupante) if n.ocupante else (None, "sem ocupante na mesa"))
        oc = cat.ocupantes.get(n.ocupante or "", {})
        npcs[n.id] = {"id": n.id, "nome": n.nome, "titulo": n.titulo, "regiao": n.regiao,
                      "ocupante": n.ocupante, "oficio": oc.get("oficio"),
                      "construcao": pos["construcao"] if pos else None, "posto": pos["posto"] if pos else None,
                      "ponto": pos["local"] if pos else None, "y": pos["y"] if pos else None,
                      "olhar": pos["olhar"] if pos else None, "sem_lugar": None if pos else motivo,
                      "visivel_quando": [str(c) for c in n.visivel_quando], "aposentado": n.aposentado,
                      "canone": f"npc:{n.id}" in (h.canone or {}).get("pecas", {}), "quests": []}
    for q in sorted(h.quests.values(), key=lambda q: q.id):
        if q.regiao not in regioes:
            continue
        objs = []
        for o in q.objetivos:
            lugar = _lugar_local(cat, vitrine, o.onde)
            npc = o.alvo if o.tipo == "falar" else o.para if o.tipo == "entregar" else None
            texto = f"chegar a {lugar['nome']}" if o.tipo == "chegar" and lugar else _texto_objetivo(o)
            if npc and npc in npcs:
                texto = texto.replace(npc, npcs[npc]["nome"])
            objs.append({"tipo": o.tipo, "texto": texto, "lugar": lugar, "npc": npc})
        reqs = [str(c) for c in q.requer]
        antes = sorted({a.alvo for c in q.requer for a in C.atomos([c]) if a.tipo == "quest"})
        quests[q.id] = {"id": q.id, "titulo": q.titulo, "tipo": q.tipo, "arco": q.arco, "oferece": q.oferece,
                        "entrega": q.entrega, "requer": reqs, "antes": antes, "objetivos": objs,
                        "produz": list(q.produz), "aposentada": q.aposentada,
                        "canone": f"quest:{q.id}" in (h.canone or {}).get("pecas", {})}
        for papel, nid in (("oferece", q.oferece), ("entrega", q.entrega)):
            if nid in npcs:
                npcs[nid]["quests"].append({"id": q.id, "papel": papel})
        for o in objs:
            if o["npc"] in npcs and o["npc"] not in (q.oferece, q.entrega):
                npcs[o["npc"]]["quests"].append({"id": q.id, "papel": o["tipo"]})
        a = arcos.setdefault(q.arco, {"id": q.arco, "titulo": (h.arcos.get(q.arco) or {}).get("titulo") or q.arco,
                                      "premissa": (h.arcos.get(q.arco) or {}).get("premissa") or "",
                                      "quests": [], "ligacoes": []})
        a["quests"].append(q.id)
        de = q.oferece
        for o in objs:
            if o["lugar"]:
                a["ligacoes"].append({"quest": q.id, "de": de, "para_lugar": o["lugar"]})
            if o["npc"] and o["npc"] != de:
                a["ligacoes"].append({"quest": q.id, "de": de, "para_npc": o["npc"]})
        if q.entrega and q.entrega != de:
            a["ligacoes"].append({"quest": q.id, "de": de, "para_npc": q.entrega})

    def ponto(onde: str):
        tipo, _, resto = onde.partition(":")
        ident = re.split(r"[ .(]", resto, maxsplit=1)[0]
        if tipo == "npc" and ident in npcs:
            return npcs[ident]["ponto"]
        if tipo == "arco":       # H19: o selo vai no NPC da primeira quest do arco
            ident = next((qid for qid, q in quests.items() if q["arco"] == resto), "")
            tipo = "quest"
        if tipo == "quest" and ident in quests:
            q = quests[ident]
            for nid in (q["oferece"], q["entrega"]):
                if nid in npcs and npcs[nid]["ponto"]:
                    return npcs[nid]["ponto"]
            for o in q["objetivos"]:
                if o["lugar"]:
                    return [o["lugar"]["x"], o["lugar"]["z"]]
        return None

    def daqui(onde: str) -> bool:
        tipo, _, resto = onde.partition(":")
        ident = re.split(r"[ .(]", resto, maxsplit=1)[0]
        return (tipo == "npc" and ident in npcs) or (tipo == "quest" and ident in quests) \
            or (tipo == "arco" and resto.split("/", 1)[0] in regioes) \
            or any(f"/{r}/" in onde or onde.startswith(f"historia/{r}") for r in regioes)

    probs = [{"codigo": p.codigo, "nivel": p.severidade, "onde": p.onde, "mensagem": p.mensagem,
              "ponto": ponto(p.onde)} for p in problemas if daqui(p.onde)]
    return {"vitrine": vitrine, "regioes": regioes, "npcs": list(npcs.values()), "quests": list(quests.values()),
            "arcos": list(arcos.values()), "problemas": probs}
