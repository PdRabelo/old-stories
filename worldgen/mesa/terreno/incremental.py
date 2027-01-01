"""Relevo incremental da vitrine (MESA_RELEVO.md, R0): guarda o relevo fino do último `montar` e, quando os itens de
terreno mudam, recalcula só a janela que mudou.

Por que dá certo: cada pincel só mexe dentro do seu alcance, e o relevo de um recorte calculado com folga é igual
ao da vitrine inteira (tests/test_relevo_fumaca.py confere pincel por pincel). Os pincéis que olham a vizinhança
(estrada: o perfil inteiro; nivelar sem altura: a média do chão; agulhas: a mediana do pé; suavizar: a média) puxam
o alcance inteiro deles para a janela quando ela os toca. Base, ordem trocada ou código dos pincéis mudado: refaz
tudo. `MESA_SEM_CACHE=1` desliga.

O relevo inteiro custa ~30 s; mexer num item (o caso da iteração) custa a janela dele, em geral poucos segundos.
"""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path

import numpy as np

from .campo import Grade
from .relevo import FOLGA_RECORTE, relevo

PASTA = Path(__file__).resolve().parents[2] / "out" / "cache"
FONTES = [Path(__file__).resolve().parent / n for n in ("relevo.py", "campo.py", "erosao.py", "Erosao.java")] + \
         [Path(__file__).resolve().parents[2] / "osw" / "core" / n for n in ("noise.py", "seeds.py")]
OLHA_EM_VOLTA = ("estrada", "agulhas", "suavizar")


def _codigo() -> str:
    h = hashlib.sha1()
    for f in FONTES:
        h.update(f.read_bytes())
    return h.hexdigest()[:16]


def _chave(it: dict) -> str:
    return json.dumps({k: v for k, v in it.items() if not str(k).startswith("_")}, sort_keys=True, default=str)


def _caixa(pts, folga):
    p = np.asarray(pts, float).reshape(-1, 2)
    return (p[:, 0].min() - folga, p[:, 1].min() - folga, p[:, 0].max() + folga, p[:, 1].max() + folga)


def alcance(it: dict):
    """A caixa (x0, z0, x1, z1) onde o item pode mexer no relevo; None = a vitrine inteira; () = em lugar nenhum."""
    pc = it.get("pincel")
    pts = it.get("pontos")
    if pc in ("base", "erosao") or pc not in _ALCANCE:
        return None
    if pc in ("camara", "salao", "arco", "beiral", "cogumelo", "cipo"):      # vão e pedra no ar: o mapa de alturas não muda
        return ()
    return _ALCANCE[pc](it, pts)


def _colina(it, pts):
    if len(pts) == 1:
        return _caixa(pts, 1.8 * float(it.get("raio", 120)))
    return _caixa(pts, 2.5 * float(it.get("raio", 60)))


def _mascara(it, pts, extra=0.0):
    if len(pts) == 1:
        return _caixa(pts, float(it.get("raio", 64)) + extra)
    return _caixa(pts, float(it.get("borda", 24)) + extra)


def _agulhas(it, pts):
    r = float(it.get("raio", 8)) * 1.35 * 2.6 + 6
    return _caixa(pts, r + (float(it.get("espalhar", 100)) if "quantidade" in it else 0))


def _planalto(it, pts):
    bw = float(it.get("largura_borda", 4 if it.get("borda", "penhasco") == "penhasco" else 40))
    return _caixa(pts, max(bw * 3, 60.0) + 20 * float(it.get("recorte", 1.0)))


_ALCANCE = {
    "colina": _colina,
    "vale": lambda it, p: _caixa(p, float(it.get("largura", 80)) + 8),
    "planalto": _planalto,
    "serra": lambda it, p: _caixa(p, float(it.get("largura", 300)) * 1.3 + 40),
    "mar": lambda it, p: _caixa(p, max(float(it.get("praia", 14)) * 2.5, 120.0) + 8),
    "suavizar": lambda it, p: _mascara(it, p, 4 * float(it.get("media", 8)) + 8),
    "rugosidade": lambda it, p: _mascara(it, p, 8),
    "agulhas": _agulhas,
    "desfiladeiro": lambda it, p: _caixa(p, float(it.get("largura", 60)) / 2 + 24),
    "vulcao": lambda it, p: _caixa(p, float(it.get("raio", 300)) * 1.3 + 8),
    "nivelar": lambda it, p: _caixa(p, float(it.get("largura", 6)) + 8),
    "deslocar": lambda it, p: _caixa(p, float(it.get("largura", 8)) + 8),
    "estrada": lambda it, p: _caixa(p, float(it.get("largura", 5)) / 2 + float(it.get("ombro", 4)) + 8),
    "camara": None, "salao": None, "arco": None, "beiral": None, "cogumelo": None, "cipo": None,
}


def _toca(a, b) -> bool:
    return bool(a) and bool(b) and a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def _une(a, b):
    if not a:
        return b
    if not b:
        return a
    return (min(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), max(a[3], b[3]))


def _olha_em_volta(it) -> bool:
    return it.get("pincel") in OLHA_EM_VOLTA or (it.get("pincel") == "nivelar" and it.get("altura") is None)


def janela_que_muda(antigos: list[dict], novos: list[dict]):
    """A caixa a recalcular (None = tudo, () = nada) entre a lista guardada e a nova."""
    ids_a = [it.get("id") for it in antigos]
    ids_n = [it.get("id") for it in novos]
    comuns = [i for i in ids_n if i in set(ids_a)]
    if comuns != [i for i in ids_a if i in set(ids_n)]:
        return None                                       # a ordem mudou: os pincéis empilham, refaz tudo
    # a erosão olha a vitrine inteira: mudou algo antes dela, refaz tudo; depois dela, só a janela
    for lista, outra in ((antigos, novos), (novos, antigos)):
        ult = max((k for k, it in enumerate(lista) if it.get("pincel") == "erosao"), default=-1)
        if ult >= 0 and [_chave(i) for i in lista[:ult + 1]] != [_chave(i) for i in outra[:ult + 1]]:
            return None
    por_id_a = {it.get("id"): it for it in antigos}
    por_id_n = {it.get("id"): it for it in novos}
    jan = ()
    for i in set(ids_a) | set(ids_n):
        a, n = por_id_a.get(i), por_id_n.get(i)
        if a is not None and n is not None and _chave(a) == _chave(n):
            continue
        for it in (a, n):
            if it is None:
                continue
            c = alcance(it)
            if c is None:
                return None
            jan = _une(jan, c)
    if not jan:
        return ()
    # quem olha em volta e foi tocado entra inteiro (a estrada refaz o perfil todo, o nivelar a média)
    mudou = True
    while mudou:
        mudou = False
        for it in novos:
            if _olha_em_volta(it):
                c = alcance(it)
                if c and _toca(c, jan) and _une(jan, c) != jan:
                    jan = _une(jan, c)
                    mudou = True
    return jan


def relevo_fino(g: Grade, itens: list[dict], ctx, nome: str, relatorio: list | None = None,
                pasta: Path | None = None) -> np.ndarray:
    """O relevo fino da vitrine (g = a grade inteira, de 1 bloco), reaproveitando o último. Devolve h; anota em
    `relatorio` o que fez ("inteiro", "nada mudou" ou a janela)."""
    pasta = Path(pasta or PASTA)
    pasta.mkdir(parents=True, exist_ok=True)
    arq = pasta / f"relevo_{nome}.npz"
    meta_arq = pasta / f"relevo_{nome}.json"
    codigo = _codigo()
    forma = [len(g.zs), len(g.xs), float(g.xs[0]), float(g.zs[0]), str(getattr(ctx, "vitrine", ""))]   # + a semente
    meta = None
    if os.environ.get("MESA_SEM_CACHE") != "1" and arq.exists() and meta_arq.exists():
        try:
            meta = json.loads(meta_arq.read_text(encoding="utf-8"))
        except ValueError:
            meta = None
        if meta and (meta.get("codigo") != codigo or meta.get("forma") != forma):
            meta = None
    jan = None if meta is None else janela_que_muda(meta["itens"], itens)
    if jan is None:
        h = relevo(g, itens, ctx)
        como = "inteiro"
    else:
        with np.load(arq) as z:
            h = z["h"]
        privados = meta.get("privados", {})
        if not jan:
            como = "nada mudou"
        else:
            x0 = max(int(np.floor(jan[0])), int(g.xs[0]))
            z0 = max(int(np.floor(jan[1])), int(g.zs[0]))
            x1 = min(int(np.ceil(jan[2])), int(g.xs[0]) + len(g.xs))
            z1 = min(int(np.ceil(jan[3])), int(g.zs[0]) + len(g.zs))
            if x1 > x0 and z1 > z0:
                f = FOLGA_RECORTE
                copias = [dict(i) for i in itens]
                hh = relevo(Grade.blocos(x0 - f, z0 - f, x1 - x0 + 2 * f, z1 - z0 + 2 * f), copias, ctx)
                h[z0 - int(g.zs[0]):z1 - int(g.zs[0]), x0 - int(g.xs[0]):x1 - int(g.xs[0])] = hh[f:-f, f:-f]
                # o que os pincéis tocados calcularam (o alvo do nivelar, a cratera) vale para a grade grossa
                janela = (x0, z0, x1, z1)
                for it, c in zip(itens, copias):
                    if _toca(alcance(it) or (), janela):
                        privados[str(it.get("id"))] = {k: v for k, v in c.items() if str(k).startswith("_")}
            como = f"janela x {x0}..{x1}, z {z0}..{z1}"
        # os valores calculados no relevo de antes (alvo do nivelar, cratera) voltam aos itens que não mudaram
        for it in itens:
            for k, v in (privados.get(str(it.get("id"))) or {}).items():
                it.setdefault(k, v)
    privados = {str(it.get("id")): {k: v for k, v in it.items() if str(k).startswith("_")} for it in itens}
    if relatorio is not None:
        relatorio.append(como)
    tmp = arq.with_name(f"{arq.name}.{os.getpid()}.tmp")       # um por processo: a suíte e uma instalação rodam juntas
    with open(tmp, "wb") as fh:
        np.savez(fh, h=h)
    try:
        os.replace(tmp, arq)
    except PermissionError:                                    # outro processo está lendo: fica o cache de antes, inteiro
        tmp.unlink(missing_ok=True)
        return h
    meta_arq.write_text(json.dumps({"codigo": codigo, "forma": forma, "itens": [
        {k: v for k, v in it.items() if not str(k).startswith("_")} for it in itens], "privados": privados},
        ensure_ascii=False, default=str), encoding="utf-8")
    return h
