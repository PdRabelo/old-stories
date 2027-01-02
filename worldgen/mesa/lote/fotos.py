"""As fotos de uma obra de lote no lugar dela: o chão de verdade, as árvores, as cenas e as outras casas em volta, pelas `VISTAS` do arquivo
(as mesmas câmeras, em coordenada da obra, que servem na bancada). É o laço curto de quem escreve a casa: uns segundos, sem abrir o jogo.

A folha (folha.py) mostra o lote inteiro de cima; aqui se vê o que o jogador vê, da altura dos olhos.
"""

from __future__ import annotations

import math
from pathlib import Path

from ..obra.lugar import girar
from . import OUT

MARGEM = 26
MAIOR = 150                                        # o recorte não passa disto de lado: câmera longe demais pede a foto do jogo


def _na_vitrine(ol, p, c=None):
    """Um ponto (x, y, z) da obra, em blocos com fração, na vitrine. y como "+1.6" é essa altura em cima do chão (ou da água) daquele ponto."""
    x, y, z = p
    for _ in range((ol.rot // 90) % 4):
        x, z = 1 - z, x
    X, Z = ol.pos[0] + x, ol.pos[1] + z
    if isinstance(y, str):
        i, j = math.floor(X), math.floor(Z)
        return [X, max(int(c.y[j, i]), int(c.agua[j, i])) + 1 + float(y), Z]
    return [X, ol.piso + y, Z]


def _reserva(v, arv, pegadas):
    """As árvores sorteadas a 3 blocos do pé de uma obra saem (como no construir); as gigantes e as folhas de nenúfar têm lugar certo."""
    from copy import copy
    fixas = {a["id"] for a in (v.vegetacao.get("arvores") or {}).get("avulsas") or []}
    perto = {(x + i, z + j) for x, z in pegadas for i in range(-3, 4) for j in range(-3, 4)}
    out = copy(arv)
    out.plantadas = [a for a in arv.plantadas if a.grupo in fixas or a.especie.startswith("nenufar_") or (a.x, a.z) not in perto]
    return out


def montado(v, lote_id: str, lugar=None, caixa=None, so=None, inspecionar: bool = True):
    """(blocos, {id: ObraDeLote}, notas): o recorte do mundo com todas as obras do lote em cima. caixa: x0, z0, x1, z1; None = as obras e a margem.
    so: roda só estas, e as vizinhas ficam como saíram da última montagem (quem nunca foi montada roda também)."""
    from .. import externa
    from ..terreno import arvores, guardado
    from . import construcoes_do_lote
    from .folha import _obras
    c, arv, pecas, _ = lugar or guardado.carregar_ou_montar(v)
    obras, notas = {}, []
    prontas = {n.removeprefix(f"lote_{lote_id}_"): p for n, p in pecas if n.startswith(f"lote_{lote_id}_")} if so else {}
    if so and inspecionar:
        inspecionar = set(so)                                 # a vizinha que ainda não foi montada roda, mas não é ela que se está vendo
    so = None if so is None else set(so) | {e.id for e in construcoes_do_lote(v, lote_id)} - set(prontas)
    prontas = {n: p for n, p in prontas.items() if n not in (so or ())}
    for oid, ol, erro in _obras(v, lote_id, c, arv, so, inspecionar):
        if ol is None:
            notas.append(f"{oid}: {erro}")
        else:
            obras[oid] = ol
    pegadas = set().union(*[ol.pegada for ol in obras.values()], *[{(x, z) for (x, _, z), s in p.items() if s.name != "minecraft:air"} for p in prontas.values()])
    if callable(caixa):
        caixa = caixa(obras, notas)
    if caixa is None:
        xs, zs = zip(*pegadas)
        caixa = min(xs) - MARGEM, min(zs) - MARGEM, max(xs) + MARGEM, max(zs) + MARGEM
    arv = arvores.refazer_gigantes(c, arv, v.vegetacao, v.semente, caixa)               # a cortina que a ficha acabou de cortar já sai cortada
    arvores.aparar_folhas(arv, {p: s for q in (*prontas.values(), *(ol.blocos for ol in obras.values())) for p, s in q.items()})
    b = externa.blocos(v, (c, _reserva(v, arv, pegadas), [(n, p) for n, p in pecas if not n.startswith(f"lote_{lote_id}_") and n not in obras]), caixa)
    for x, z in pegadas:                                  # o capim não atravessa o piso
        y = int(c.y[z, x]) + 1
        for yy in (y, y + 1):
            s = b.get((x, yy, z))
            if s is not None and not s.name.endswith("water") and s.name.split(":")[1] in _PLANTAS:
                del b[x, yy, z]
    for parte in [*prontas.values(), *[ol.blocos for ol in obras.values()]]:
        for p, s in parte.items():
            if not (caixa[0] <= p[0] < caixa[2] and caixa[1] <= p[2] < caixa[3]):
                continue                                          # a casa do outro lado do lago não entra no recorte
            if s.name == "minecraft:air":
                b.pop(p, None)
            else:
                b[p] = s
    return b, obras, notas


from ..obra.inspetor import PLANTAS as _PLANTAS          # noqa: E402


def fotos(v, lote_id: str, obra: str, so=(), lugar=None, tamanho=(960, 540), destino: Path | None = None, rascunho: bool = False) -> tuple[dict, list[str]]:
    """Um PNG por vista da obra, com o lugar em volta. rascunho: sem o inspetor, que numa cena de terreno anda pelo barranco inteiro (a conta fica
    para quando o desenho estiver decidido: o `construir` passa por ela de qualquer jeito)."""
    from ..externa import fotografar
    from ..terreno import guardado
    from ..obra import carregar_modulo
    vistas = {}
    lugar = lugar or guardado.carregar_ou_montar(v)

    def caixa(obras, notas):
        ol = obras.get(obra)
        if ol is None:
            motivo = next((n for n in notas if n.startswith(f"{obra}: ")), f"{obra}: falta o .py ou a posicao")
            raise ValueError(f"sem obra no lote: {motivo}")
        for nome, d in (getattr(carregar_modulo(ol.arquivo), "VISTAS", None) or {}).items():
            if not so or nome in so:
                vistas[nome] = {**d, "olho": _na_vitrine(ol, d["olho"], lugar[0]), "alvo": _na_vitrine(ol, d["alvo"], lugar[0])}
        if not vistas:
            raise ValueError(f"{obra}: nenhuma vista ({', '.join(so) or 'o arquivo não tem VISTAS'})")
        xs, zs = [p[0] for p in ol.pegada], [p[1] for p in ol.pegada]
        for d in vistas.values():
            for k in ("olho", "alvo"):
                xs.append(d[k][0])
                zs.append(d[k][2])
        m = MARGEM // 2 if rascunho else MARGEM
        x0, z0, x1, z1 = math.floor(min(xs)) - m, math.floor(min(zs)) - m, math.ceil(max(xs)) + m, math.ceil(max(zs)) + m
        cx, cz = (x0 + x1) // 2, (z0 + z1) // 2
        return max(x0, cx - MAIOR // 2), max(z0, cz - MAIOR // 2), min(x1, cx + MAIOR // 2), min(z1, cz + MAIOR // 2)
    b, obras, notas = montado(v, lote_id, lugar, caixa, so=(obra,), inspecionar=not rascunho)
    return fotografar(b, vistas, destino or OUT / lote_id / obra, tamanho), notas + [f"{obra}: {t}" for t in obras[obra].inspecao]


__all__ = ["fotos", "montado", "girar"]
