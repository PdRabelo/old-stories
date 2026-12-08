"""Monta o terreno da vitrine: altura fina (1 bloco) da vitrine, raster grosso (16 blocos) do mundo, água e
biomas. Não escreve nada no save (isso é pacote.py)."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .agua import Agua, aplicar, checar as checar_agua, dique
from .campo import Grade, dist_poligono, fbm
from .relevo import Contexto, checar as checar_relevo, relevo

# Mundo do pacote: um supertile de 512 px x 16 blocos = 8192 blocos, centrado no spawn. A vitrine fica no meio
# e a moldura continua as mesmas pinceladas (a serra ao norte, o mar ao sul).
MUNDO_MIN = -4096
MUNDO_TAM = 8192
RASTER = 16
BORDA_ALFA = 48         # blocos em que o patch se mistura com o raster na borda da vitrine
SERRA_Y = 118           # chão acima disto: bioma da serra

BIOMAS = ["oldstories:campina", "oldstories:campina_serra", "oldstories:campina_costa", "oldstories:mar"]
CAMPINA, SERRA, COSTA, MAR = range(4)


@dataclass
class Terreno:
    vitrine: object             # mesa.dados.Vitrine
    ctx: Contexto
    origem: tuple[int, int]     # canto noroeste da vitrine no mundo
    tamanho: tuple[int, int]    # (x, z)
    h: np.ndarray               # [z, x] altura fina (primeiro ar), local
    agua: Agua
    grosso: np.ndarray          # [512, 512] altura no canto dos pixels do raster do mundo
    bioma: np.ndarray           # [512, 512] índice em BIOMAS
    mar_local: np.ndarray       # [z, x] bool: coluna no mar (para o mapa)
    plano: object = None        # terreno.marcas.Plano: o que as marcas da mesa viraram (E4)

    @property
    def chao(self):
        return self.h - 1.0

    def mundo(self, x, z):
        return x + self.origem[0], z + self.origem[1]


def _itens(v, plano=None):
    terreno = list(v.terreno)
    agua = {"rios": list(v.agua.get("rios", [])), "lagos": v.agua.get("lagos", []),
            "cachoeiras": v.agua.get("cachoeiras", [])}
    if plano is not None:                       # as marcas da mesa: no fim do relevo, e os rios depois dos outros
        terreno += plano.relevo
        agua["rios"] += plano.rios
    return terreno, agua


def checar(v, plano=None) -> list[str]:
    from . import arvores, chao
    terreno, agua = _itens(v, plano)
    veg = getattr(v, "vegetacao", {}) or {}
    return checar_relevo(terreno) + checar_agua(agua) + chao.checar(veg) + arvores.checar(veg)


def vestir(t: "Terreno"):
    """Chão por área e árvores (E3, sessão 2) sobre o terreno montado; com as marcas da mesa (E4), as áreas e
    os bosques delas, as reservas (obra, estrada, praça, plantação) e, no fim, as obras no chão do jogo e as
    peças (cerca, muro, ponte, plantação, arrimo). Devolve (Chao, Arvores)."""
    from . import arvores, chao
    from .pacote import mundo
    v = t.vitrine
    veg = v.vegetacao
    pl = t.plano
    reserva = None
    if pl is not None:
        veg = _veg_com_marcas(veg, pl)
        from .marcas import reservas
        if pl.obras_lote:                  # a pegada das obras de lote, no chão de antes do chão por área
            from types import SimpleNamespace
            from mesa.obra.lugar import rodar_de_lote
            y0 = (np.ceil(t.h - 0.5) - 1).astype(np.int64)
            nivel = np.where(np.isfinite(t.agua.nivel), t.agua.nivel, -1e9)
            agua = np.maximum(nivel, t.ctx.nivel_do_mar - 1)
            agua = np.where(agua > y0, np.round(agua), -10_000).astype(np.int64)
            for ol in pl.obras_lote:
                rodar_de_lote(ol, SimpleNamespace(y=y0, agua=agua))
        reserva = reservas(pl, t.h.shape)
    c = chao.calcular(t, mundo(t), veg, reserva)
    arv = arvores.plantar(c, veg, v.semente)
    if pl is not None:
        from mesa.obra.lugar import construir_no_lugar, rodar_de_lote
        from .marcas import montar_pecas
        for nl in pl.obras:
            construir_no_lugar(nl, c.y, np.where(c.molhado, c.agua, c.y))
        for ol in pl.obras_lote:           # e de novo no chão do jogo: são estes os blocos que vão
            rodar_de_lote(ol, c, arv, inspecionar=True)
        montar_pecas(pl, c)
    return c, arv


def _veg_com_marcas(veg, pl):
    import copy
    veg = copy.deepcopy(veg or {})
    ch = veg.setdefault("chao", {})
    tipos = ch.get("tipos") or {}
    areas = list(ch.get("areas") or [])
    for a in pl.chao:
        if a["tipo"] in tipos:
            areas.append(a)
        else:
            pl.notas.append(f"{a['id']}: o chão '{a['tipo']}' não existe em vegetacao/chao.yaml")
    ch["areas"] = areas
    arv = veg.setdefault("arvores", {})
    arv["bosques"] = list(arv.get("bosques") or []) + list(pl.bosques)
    return veg


def fino_e_agua(v, plano=None, relatorio: list | None = None):
    """Só o relevo fino da vitrine e a água (sem grade grossa nem biomas): o que a checagem de água precisa.
    Devolve (plano, terreno, ctx, fina, h, ag)."""
    if plano is None:
        from .marcas import plano as fazer_plano
        plano = fazer_plano(v)
    elif plano is False:
        plano = None
    erros = checar(v, plano)
    if erros:
        raise ValueError("terreno com erro:\n  " + "\n  ".join(erros))
    terreno, agua = _itens(v, plano)
    cfg = v.config
    tx, tz = cfg["tamanho"]["x"], cfg["tamanho"]["z"]
    ctx = Contexto(vitrine=v.semente, nivel_do_mar=int(cfg["nivel_do_mar"]))
    fina = Grade.blocos(0, 0, tx, tz)
    from .incremental import relevo_fino
    como = []
    h = relevo_fino(fina, terreno, ctx, v.id, relatorio=como)     # só a janela que mudou desde o último
    print(f"  relevo fino: {como[0]}")
    if relatorio is not None:
        relatorio += como
    ag, h = aplicar(h, fina, agua, ctx)
    if plano is not None and plano.obras:
        from mesa.obra.lugar import assentar
        for nl in plano.obras:
            assentar(nl, h, ag.nivel, ctx.nivel_do_mar)
        h = dique(h, ag.nivel, ctx.nivel_do_mar)
    return plano, terreno, ctx, fina, h, ag


def montar(v, plano=None) -> Terreno:
    """O terreno da vitrine. plano: o que as marcas da mesa viraram (terreno.marcas.plano). None = ler o
    marcas.json e fazer o plano; False = sem as marcas."""
    plano, terreno, ctx, fina, h, ag = fino_e_agua(v, plano)
    cfg = v.config
    ox, oz = cfg["origem_mundo"]["x"], cfg["origem_mundo"]["z"]
    tx, tz = cfg["tamanho"]["x"], cfg["tamanho"]["z"]

    # raster grosso: pixel j no canto (MUNDO_MIN + 16 j), em coordenada local
    n = MUNDO_TAM // RASTER
    grossa = Grade.pixels(MUNDO_MIN - ox, MUNDO_MIN - oz, RASTER, n, n)
    hg = relevo(grossa, terreno, ctx)

    mar_local, bioma = _biomas(v, terreno, ctx, fina, h, grossa, hg, ag)
    return Terreno(vitrine=v, ctx=ctx, origem=(ox, oz), tamanho=(tx, tz), h=h, agua=ag, grosso=hg, bioma=bioma,
                   mar_local=mar_local, plano=plano)


def _mascara_mar(g: Grade, terreno, ctx):
    """Distância com sinal à linha d'água de cada pincel 'mar' (positiva no mar), com o mesmo recorte do pincel."""
    e = np.full(g.forma, -1e9)
    for it in terreno:
        if it["pincel"] != "mar":
            continue
        X, Z = g.malha()
        s = ctx.semente(it)
        d = dist_poligono(g, it["pontos"], 200.0)
        d = d + 22.0 * fbm(X, Z, s, 180, 3) + 5.0 * fbm(X, Z, s + 1, 36, 2)
        e = np.maximum(e, d)
    return e


def _biomas(v, terreno, ctx, fina, h, grossa, hg, ag):
    """Bioma por pixel de 16 blocos: mar e costa pela linha d'água do pincel 'mar', serra pela altura, o resto
    campina. Dentro da vitrine vale a altura fina (máximo do chão no pixel); fora, a grossa."""
    praia = max([float(it.get("praia", 14)) for it in terreno if it["pincel"] == "mar"] or [14.0])
    eg = _mascara_mar(grossa, terreno, ctx)
    bioma = np.full(hg.shape, CAMPINA, dtype=np.uint8)
    bioma[hg - 1 > SERRA_Y] = SERRA
    bioma[eg > -(praia + 6)] = COSTA
    bioma[eg > 6] = MAR
    alto = hg - 1 > ctx.nivel_do_mar + 10          # cabo de falésia: alto demais para ser praia
    bioma[alto & ((bioma == COSTA) | (bioma == MAR))] = CAMPINA

    ef = _mascara_mar(fina, terreno, ctx)
    mar_local = ef > 0
    ox, oz = v.config["origem_mundo"]["x"], v.config["origem_mundo"]["z"]
    tx, tz = h.shape[1], h.shape[0]
    j0 = (ox - MUNDO_MIN) // RASTER
    i0 = (oz - MUNDO_MIN) // RASTER
    cz, cx = tz // RASTER, tx // RASTER
    chao = (h - 1.0).reshape(cz, RASTER, cx, RASTER).max(axis=(1, 3))
    e = ef.reshape(cz, RASTER, cx, RASTER)
    emax = e.max(axis=(1, 3))
    emed = e.mean(axis=(1, 3))
    b = np.full((cz, cx), CAMPINA, dtype=np.uint8)
    b[chao > SERRA_Y] = SERRA
    b[emax > -(praia + 4)] = COSTA
    b[emed > 8] = MAR
    b[(chao > ctx.nivel_do_mar + 10) & ((b == COSTA) | (b == MAR))] = CAMPINA
    bioma[i0:i0 + cz, j0:j0 + cx] = b
    return mar_local, bioma
