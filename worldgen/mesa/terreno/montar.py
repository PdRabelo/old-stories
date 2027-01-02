"""Monta o terreno da vitrine: altura fina (1 bloco) da vitrine, raster grosso (16 blocos) do mundo, água e
biomas. Não escreve nada no save (isso é pacote.py)."""

from __future__ import annotations

from dataclasses import dataclass, replace
from pathlib import Path

import numpy as np

from .agua import Agua, aplicar, checar as checar_agua, dique
from .campo import Grade, dist_poligono, fbm
from .relevo import Contexto, checar as checar_relevo, relevo
from .. import mundo

# O tamanho e o canto do mundo vêm de mesa/mundo.py (Moldura). Numa vitrine solta, a moldura continua as mesmas
# pinceladas (a serra ao norte, o mar ao sul); no mundo oficial, em volta da região vale o mapa-mãe.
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
    grosso: np.ndarray          # altura no canto dos pixels do raster do mundo inteiro (a moldura)
    bioma: np.ndarray           # idem, índice em `biomas`
    mar_local: np.ndarray       # [z, x] bool: coluna no mar (para o mapa)
    plano: object = None        # terreno.marcas.Plano: o que as marcas da mesa viraram (E4)
    moldura: object = None      # mesa.mundo.Moldura
    biomas: list = None         # nomes: BIOMAS e os dos distritos e do mundo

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
    from . import arvores, chao, fundo, luzes
    terreno, agua = _itens(v, plano)
    veg = getattr(v, "vegetacao", {}) or {}
    return checar_relevo(terreno) + checar_agua(agua) + chao.checar(veg) + arvores.checar(veg) + fundo.checar(veg) + luzes.checar(veg)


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
            from mesa.obra import guardada
            y0 = (np.ceil(t.h - 0.5) - 1).astype(np.int64)
            nivel = np.where(np.isfinite(t.agua.nivel), t.agua.nivel, -1e9)
            agua = np.maximum(nivel, t.ctx.nivel_do_mar - 1)
            agua = np.where(agua > y0, np.round(agua), -10_000).astype(np.int64)
            guardada.rodar(pl.obras_lote, SimpleNamespace(y=y0, agua=agua), inspecionar=False)
        reserva = reservas(pl, t.h.shape)
    c = chao.calcular(t, mundo(t), veg, reserva)
    arv = arvores.plantar(c, veg, v.semente)
    if pl is not None:
        from mesa.obra import guardada
        from mesa.obra.lugar import construir_no_lugar
        from .marcas import montar_pecas
        for nl in pl.obras:
            construir_no_lugar(nl, c.y, np.where(c.molhado, c.agua, c.y))
        n = guardada.rodar(pl.obras_lote, c, arv)        # e de novo no chão do jogo: são estes os blocos que vão
        print(f"  obras de lote: {n} de {len(pl.obras_lote)} rodaram; as outras não mudaram")
        arvores.aparar_folhas(arv, {p: s for ol in pl.obras_lote for p, s in ol.blocos.items()})
        montar_pecas(pl, c)
        from . import fundo, luzes, queda, rochas
        from .marcas import Peca
        pedras = {(int(x), int(z)) for r in (rochas.da_vitrine(t) if (v.vegetacao or {}).get("fundo") else ()) for x, z in zip(r.x.tolist(), r.z.tolist())}
        molhado = c.molhado
        pedras |= {(x, z) for (x, y, z), _ in arvores.blocos_no_mundo(arv)
                   if 0 <= x < molhado.shape[1] and 0 <= z < molhado.shape[0] and molhado[z, x] and y <= c.agua[z, x]}
        pl.pecas += [Peca(n, b) for n, b in queda.pecas(c, t.agua, [p.blocos for p in pl.pecas]) if b]
        pl.pecas += [Peca(n, b) for n, b in fundo.pecas(v, c, [p.blocos for p in pl.pecas], pedras) if b]
        pl.pecas += [Peca(n, b) for n, b in luzes.pecas(v, c, [p.blocos for p in pl.pecas], arvores.blocos_no_mundo(arv)) if b]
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
    ctx = Contexto(vitrine=v.semente, nivel_do_mar=int(cfg["nivel_do_mar"]), tamanho=(tx, tz))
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
    h = _estrada_na_margem(h, fina, terreno, ctx, ag)
    return plano, terreno, ctx, fina, h, ag


def _estrada_na_margem(h, g: Grade, terreno, ctx: Contexto, ag: Agua):
    """A margem do rio é cavada depois da estrada e comia o leito: sobrava um fosso atravessado no caminho. Aqui a estrada passa de novo, só no seco."""
    from .relevo import estrada
    seco = ~np.isfinite(ag.nivel) & (h > ctx.nivel_do_mar)
    for it in terreno:
        if it.get("pincel") == "estrada" and it.get("na_margem", True):
            h = np.where(seco, np.maximum(estrada(h.copy(), g, it, ctx), np.minimum(h, ctx.nivel_do_mar + 1.0)), h)
    return dique(h, ag.nivel, ctx.nivel_do_mar)


def montar(v, plano=None) -> Terreno:
    """O terreno da vitrine. plano: o que as marcas da mesa viraram (terreno.marcas.plano). None = ler o
    marcas.json e fazer o plano; False = sem as marcas. O terreno inteiro com as marcas fica guardado (guarda.py)."""
    if plano is not None:
        return _montar(v, plano)
    from . import guarda
    chave = _chave_do_terreno(v)
    t = guarda.buscar(f"terreno_{v.id}", chave, _mesmas_obras)
    if t is not None:
        print("  terreno: nada mudou desde a última montagem")
        t.vitrine = v
        return t
    t = _montar(v)
    guarda.guardar(f"terreno_{v.id}", chave, replace(t, vitrine=None), _obras_provadas(t.plano))
    return t


SO_VESTEM = ("chao.py", "arvores.py", "gigantes.py", "forja.py", "parede.py", "pacote.py", "guardado.py", "guarda.py", "regiao.py", "mapa.py",
             "fundo.py", "luzes.py", "tortas.py",             "previa.py")                           # mexem no que vem depois do relevo


def _chave_do_terreno(v) -> str:
    """Os dados da vitrine, o mapa-mãe e o código do relevo. O programa de uma obra entra só se o plano a provou (`_obras_provadas`)."""
    from . import guarda
    partes = [guarda.codigo("mesa/terreno/*.py", fora=SO_VESTEM), guarda.codigo("mesa/mundo.py", "mesa/dados.py", "mesa/distritos.py", "osw/core/*.py"),
              getattr(v, "semente", None)]
    for a in sorted(p for p in v.pasta.rglob("*") if p.is_file() and p.suffix in (".yaml", ".json", ".npz", ".png")):
        if a.name != "postos.json":
            partes += [a.relative_to(v.pasta).as_posix(), a.read_bytes()]
    for a in (mundo.PASTA / "mundo.yaml", mundo.PASTA / "continente.npz"):
        partes.append(a.read_bytes() if a.exists() else b"")
    return guarda.resumo(*partes)


def _obras_provadas(pl) -> dict:
    from . import guarda
    from mesa.obra import guardada
    d = {str(nl.arquivo): guarda.resumo(Path(nl.arquivo).read_bytes()) for nl in pl.obras} if pl is not None else {}
    return {"motor": guardada._codigo(), **d} if d else {}


def _mesmas_obras(antes: dict) -> bool:
    from . import guarda
    from mesa.obra import guardada
    return all(guardada._codigo() == r if a == "motor" else (Path(a).exists() and guarda.resumo(Path(a).read_bytes()) == r)
               for a, r in antes.items())


def _montar(v, plano=None) -> Terreno:
    plano, terreno, ctx, fina, h, ag = fino_e_agua(v, plano)
    cfg = v.config
    ox, oz = cfg["origem_mundo"]["x"], cfg["origem_mundo"]["z"]
    tx, tz = cfg["tamanho"]["x"], cfg["tamanho"]["z"]

    mo = mundo.moldura(v)
    distritos = getattr(v, "distritos", {}) or {}
    biomas = list(dict.fromkeys([*BIOMAS, *mo.biomas, *(d["bioma"] for d in distritos.values() if d.get("bioma"))]))
    i0, j0 = mo.pixel(ox, oz)
    # raster grosso: pixel j no canto (moldura.x + 16 j), em coordenada local
    if mo.oficial:
        hr = cantos(h)
        grossa = Grade.pixels(0, 0, RASTER, tx // RASTER, tz // RASTER)
        mar_local, br = _biomas(v, terreno, ctx, fina, h, grossa, hr, ag, 0, 0)
        _biomas_dos_distritos(br, distritos, biomas)
        hg, bioma = mundo.continente(mo, biomas)
        mundo.colar(hg, hr, i0, j0)
        mundo.colar(bioma, br, i0, j0)
        mundo.arredores(hg, bioma, [(i0, j0, *hr.shape)], mo, biomas)
    else:
        grossa = Grade.pixels(mo.x - ox, mo.z - oz, RASTER, mo.forma[1], mo.forma[0])
        hg = relevo(grossa, terreno, ctx)
        mar_local, bioma = _biomas(v, terreno, ctx, fina, h, grossa, hg, ag, j0, i0)
        if distritos:
            sl = (slice(i0, i0 + tz // RASTER), slice(j0, j0 + tx // RASTER))
            _biomas_dos_distritos(bioma[sl], distritos, biomas)
    return Terreno(vitrine=v, ctx=ctx, origem=(ox, oz), tamanho=(tx, tz), h=h, agua=ag, grosso=hg, bioma=bioma,
                   mar_local=mar_local, plano=plano, moldura=mo, biomas=biomas)


def cantos(h) -> np.ndarray:
    """A altura fina no canto de cada pixel de 16 blocos: a média das 4 colunas que o tocam."""
    p = np.pad(h, ((1, 0), (1, 0)), mode="edge")
    m = (p[:-1, :-1] + p[1:, :-1] + p[:-1, 1:] + p[1:, 1:]) / 4.0
    return m[::RASTER, ::RASTER].astype(np.float64)


def _biomas_dos_distritos(bioma, distritos: dict, biomas: list[str]) -> None:
    """Dentro do contorno do distrito, o bioma dele troca o da campina (mar, praia e serra ficam). Muda no lugar."""
    r, c = bioma.shape
    g = Grade.pixels(RASTER / 2, RASTER / 2, RASTER, c, r)
    for d in distritos.values():
        if d.get("bioma") and d.get("contorno"):
            X, Z = g.malha()                     # a fronteira ondula: um limite de céu e névoa não é uma reta
            dentro = dist_poligono(g, d["contorno"], 80.0) + 45 * fbm(X, Z, 7919, 300, 3) > 0
            bioma[dentro & (bioma == CAMPINA)] = biomas.index(d["bioma"])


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


def _biomas(v, terreno, ctx, fina, h, grossa, hg, ag, j0, i0):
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
    tx, tz = h.shape[1], h.shape[0]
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
