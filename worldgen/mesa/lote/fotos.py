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


def _na_vitrine(ol, p):
    """Um ponto (x, y, z) da obra, em blocos com fração, na vitrine."""
    x, y, z = p
    for _ in range((ol.rot // 90) % 4):
        x, z = 1 - z, x
    return [ol.pos[0] + x, ol.piso + y, ol.pos[1] + z]


def _reserva(v, arv, pegadas):
    """As árvores sorteadas a 3 blocos do pé de uma obra saem (como no construir); as gigantes e as folhas de nenúfar têm lugar certo."""
    from copy import copy
    fixas = {a["id"] for a in (v.vegetacao.get("arvores") or {}).get("avulsas") or []}
    perto = {(x + i, z + j) for x, z in pegadas for i in range(-3, 4) for j in range(-3, 4)}
    out = copy(arv)
    out.plantadas = [a for a in arv.plantadas if a.grupo in fixas or a.especie.startswith("nenufar_") or (a.x, a.z) not in perto]
    return out


def montado(v, lote_id: str, lugar=None, caixa=None):
    """(blocos, {id: ObraDeLote}, notas): o recorte do mundo com todas as obras do lote em cima. caixa: x0, z0, x1, z1; None = as obras e a margem."""
    from .. import externa
    from ..terreno import arvores, guardado
    from .folha import _obras
    c, arv, pecas, _ = lugar or guardado.carregar_ou_montar(v)
    obras, notas = {}, []
    for oid, ol, erro in _obras(v, lote_id, c, arv):
        if ol is None:
            notas.append(f"{oid}: {erro}")
        else:
            obras[oid] = ol
    pegadas = set().union(*[ol.pegada for ol in obras.values()]) if obras else set()
    if callable(caixa):
        caixa = caixa(obras, notas)
    if caixa is None:
        xs, zs = zip(*pegadas)
        caixa = min(xs) - MARGEM, min(zs) - MARGEM, max(xs) + MARGEM, max(zs) + MARGEM
    arv = arvores.refazer_gigantes(c, arv, v.vegetacao, v.semente, caixa)               # a cortina que a ficha acabou de cortar já sai cortada
    arvores.aparar_folhas(arv, {p for ol in obras.values() for p in ol.blocos})
    b = externa.blocos(v, (c, _reserva(v, arv, pegadas), [(n, p) for n, p in pecas if not n.startswith(f"lote_{lote_id}_") and n not in obras]), caixa)
    for x, z in pegadas:                                  # o capim não atravessa o piso
        y = int(c.y[z, x]) + 1
        for yy in (y, y + 1):
            s = b.get((x, yy, z))
            if s is not None and not s.name.endswith("water") and s.name.split(":")[1] in _PLANTAS:
                del b[x, yy, z]
    for ol in obras.values():
        for p, s in ol.blocos.items():
            if s.name == "minecraft:air":
                b.pop(p, None)
            else:
                b[p] = s
    return b, obras, notas


from ..obra.inspetor import PLANTAS as _PLANTAS          # noqa: E402


def fotos(v, lote_id: str, obra: str, so=(), lugar=None, tamanho=(960, 540), destino: Path | None = None) -> tuple[dict, list[str]]:
    """Um PNG por vista da obra, com o lugar em volta."""
    from ..externa import fotografar
    from ..obra import carregar_modulo
    vistas = {}

    def caixa(obras, notas):
        ol = obras.get(obra)
        if ol is None:
            motivo = next((n for n in notas if n.startswith(f"{obra}: ")), f"{obra}: falta o .py ou a posicao")
            raise ValueError(f"sem obra no lote: {motivo}")
        for nome, d in (getattr(carregar_modulo(ol.arquivo), "VISTAS", None) or {}).items():
            if not so or nome in so:
                vistas[nome] = {**d, "olho": _na_vitrine(ol, d["olho"]), "alvo": _na_vitrine(ol, d["alvo"])}
        if not vistas:
            raise ValueError(f"{obra}: nenhuma vista ({', '.join(so) or 'o arquivo não tem VISTAS'})")
        xs, zs = [p[0] for p in ol.pegada], [p[1] for p in ol.pegada]
        for d in vistas.values():
            for k in ("olho", "alvo"):
                xs.append(d[k][0])
                zs.append(d[k][2])
        x0, z0, x1, z1 = (math.floor(min(xs)) - MARGEM, math.floor(min(zs)) - MARGEM, math.ceil(max(xs)) + MARGEM, math.ceil(max(zs)) + MARGEM)
        cx, cz = (x0 + x1) // 2, (z0 + z1) // 2
        return max(x0, cx - MAIOR // 2), max(z0, cz - MAIOR // 2), min(x1, cx + MAIOR // 2), min(z1, cz + MAIOR // 2)
    b, obras, notas = montado(v, lote_id, lugar, caixa)
    return fotografar(b, vistas, destino or OUT / lote_id / obra, tamanho), notas + [f"{obra}: {t}" for t in obras[obra].inspecao]


__all__ = ["fotos", "montado", "girar"]
