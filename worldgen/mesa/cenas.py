"""Cenas pequenas (docs/MUNDO_METODO.md, seção 6): o que se acha no caminho e conta uma história de uma frase.

A biblioteca fica em worldgen/cenas/, fora das vitrines, porque serve a todas as regiões:

    cenas/<id>/cena.yaml            a história, os motivos, os distritos, o chão que pede
    cenas/<id>/<id>_a.py, _b.py...  de 2 a 4 versões, com o mesmo kit das obras (`construir() -> Obra`)

    id: carroca_tombada
    historia: o eixo partiu na volta do mercado e o dono foi buscar ajuda
    motivos: [beira_de_estrada]     # onde faz sentido; ver MOTIVOS
    distritos: []                   # vazio = qualquer um
    inclina: 2                      # quanto o chão pode variar debaixo dela (blocos)
    mexe: a lona que bate e as galinhas soltas      # o que se move, faz som ou luz

    python -m mesa cenas                       # a biblioteca e onde cada versão já está
    python -m mesa cenas ver carroca_tombada_a # o que o inspetor e as leis acusam, e as fotos (o laço curto de quem escreve)
    python -m mesa cenas sugerir --quantas 6   # propõe lugares na mesa; o usuário aceita ou descarta na página

Uma cena no mapa é uma marca `posicao` com `alvo: cena:<versão>`. Nunca é sorteio uniforme: todo lugar sai de um motivo
(a estrada, o vau, o quintal), e a mesma versão não se repete a menos de 400 blocos.
"""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import yaml

from . import distritos

CENAS = Path(__file__).resolve().parents[1] / "cenas"
MESMA_VERSAO = 400                  # blocos entre duas iguais
MESMA_CENA = 200                    # entre duas versões da mesma cena
QUALQUER = 70                       # entre duas cenas quaisquer: um lugar só tem uma história por vez
MOTIVOS = {
    "beira_de_estrada": "ao lado de estrada ou trilha",
    "encruzilhada": "onde dois caminhos se encontram",
    "vau": "onde se atravessa o rio a pé",
    "beira_dagua": "na margem de rio ou lago",
    "quintal": "atrás ou ao lado de uma construção",
    "mirante": "no alto, com vista",
}


class ErroCena(ValueError):
    pass


def biblioteca(pasta: Path | None = None) -> dict[str, dict]:
    """id da cena -> cena.yaml, com `versoes` = {id da versão: arquivo}."""
    pasta = pasta or CENAS
    out = {}
    for arq in sorted(pasta.glob("*/cena.yaml")):
        d = yaml.safe_load(arq.read_text(encoding="utf-8")) or {}
        cid = arq.parent.name
        erros = [] if d.get("id") == cid else [f"id '{d.get('id')}' diferente da pasta"]
        erros += [f"falta {k}" for k in ("historia", "motivos") if not d.get(k)]
        erros += [f"motivo '{m}' (use {', '.join(MOTIVOS)})" for m in d.get("motivos") or [] if m not in MOTIVOS]
        d["versoes"] = {p.stem: p for p in sorted(arq.parent.glob(f"{cid}_*.py"))}
        if not 2 <= len(d["versoes"]) <= 4:
            erros.append(f"{len(d['versoes'])} versão(ões): de 2 a 4 (uma só vira carimbo)")
        if erros:
            raise ErroCena(f"cenas/{cid}: " + "; ".join(erros))
        out[cid] = d
    return out


def arquivo(versao: str) -> Path | None:
    """O programa de uma versão (`cena:<versao>`), ou None."""
    return next(iter(sorted(CENAS.glob(f"*/{versao}.py"))), None)


def eh_cena(arq: Path) -> bool:
    return CENAS in Path(arq).resolve().parents


def postas(marcas, so_ativas: bool = False) -> list[tuple[str, dict]]:
    """[(versão, marca)] das cenas no mapa, sem as descartadas."""
    out = []
    for m in marcas:
        if m.get("tipo") == "posicao" and str(m.get("alvo", "")).startswith("cena:") and m.get("estado") != "descartada" \
                and (not so_ativas or m.get("estado") in ("aceita", "feita")):
            out.append((m["alvo"].split(":", 1)[1], m))
    return out


def repetidas(marcas) -> list[str]:
    """As mesmas versões perto demais (só as que valem)."""
    ps = postas(marcas, so_ativas=True)
    out = []
    for i, (va, a) in enumerate(ps):
        for vb, b in ps[i + 1:]:
            d = math.dist(a["pontos"][0], b["pontos"][0])
            if va == vb and d < MESMA_VERSAO:
                out.append(f"cena:{va} em {a['id']} e {b['id']}, a {d:.0f} blocos (a mesma versão pede {MESMA_VERSAO})")
    return out


def folha(destino: Path, so: str | None = None) -> Path:
    """Todas as versões lado a lado, desenhadas pelo olho, com o chão de grama embaixo."""
    from .obra import construir
    from .obra.kit import S
    from .olho import folha as F
    from .olho.geometria import Montador
    from .olho.recursos import Recursos
    rec = Recursos()
    linhas = []
    for cid, c in biblioteca().items():
        if so and cid != so:
            continue
        ims = []
        for vs, arq in c["versoes"].items():
            _, b = construir(arq)
            xs, zs = [p[0] for p in b], [p[2] for p in b]
            cena = {(x, -1, z): S("grass_block", snowy=False) for x in range(min(xs) - 2, max(xs) + 3)
                    for z in range(min(zs) - 2, max(zs) + 3)}
            cena.update(b)
            ims.append(F.rotulo(F.iso(Montador(rec).montar(cena), yaw=30, pitch=35, tamanho=(520, 400)), vs, c["historia"]))
        linhas.append(F.lado_a_lado(ims))
    if not linhas:
        raise ErroCena("nenhuma cena para desenhar")
    destino.parent.mkdir(parents=True, exist_ok=True)
    F.empilha(linhas).save(destino)
    return destino


def ver(versao: str, destino: Path, tamanho=(960, 540), arq: Path | None = None) -> tuple[list[str], str, dict]:
    """A versão na bancada, com o chão de teste dela: o que o inspetor e as leis do lugar acusam, e as fotos na altura de quem
    chega. As vistas saem do `VISTAS` do arquivo ({nome: {olho, alvo, fov, noite}}, em coordenada da obra) ou de três de praxe."""
    from . import leis
    from .externa import fotografar
    from .obra import carregar_modulo, construir
    from .obra.detalhe import linha
    from .obra.encaixe import molhar
    from .obra.inspetor import inspecionar
    from .obra.kit import S
    from .obra.perto import modo
    from .olho.recursos import Recursos
    arq = arquivo(versao) or arq
    if arq is None or not arq.exists():
        raise ErroCena(f"não há cena nem construção {versao}")
    o, b = construir(arq)
    xs, ys, zs = zip(*b)
    chao = dict(o.terreno) or {(x, -1, z): S("grass_block", snowy=False) for x in range(min(xs) - 6, max(xs) + 7)
                               for z in range(min(zs) - 6, max(zs) + 7)}
    molhar(o.b, lambda p: (s := chao.get(p)) is not None and s.name == "minecraft:water")      # como a montagem faz
    b = {p: o.b[p] for p in b}
    lg = leis.Lugar.montar(chao, [(versao, dict(o.b))], solo=o.g)
    achados = [f"inspetor: {a.texto}  ({a.chave})" for a in inspecionar(o, Recursos(), modo(arq)).avisos] + [i.linha() for i in leis.Juiz(lg).julgar()]
    cx, cz, r = (min(xs) + max(xs)) / 2, (min(zs) + max(zs)) / 2, max(max(xs) - min(xs), max(zs) - min(zs), max(ys)) / 2 + 5
    vistas = getattr(carregar_modulo(arq), "VISTAS", None) or {
        "frente": dict(olho=[cx + r * .7, 2.6, cz + r * 1.3], alvo=[cx, max(ys) * .4, cz]),
        "costas": dict(olho=[cx - r * .8, 2.6, cz - r * 1.2], alvo=[cx, max(ys) * .4, cz]),
        "alto": dict(olho=[cx + r, max(ys) + r, cz + r], alvo=[cx, 0, cz])}
    return achados, linha(o), fotografar({**{p: s for p, s in chao.items() if p not in o.b}, **b}, vistas, destino, tamanho)


# ---------------------------------------------------------------- onde

def _lados(pts, afasta: float, passo: float = 8.0):
    """Pontos ao longo de uma linha, dos dois lados, e para onde olhar (de volta para a linha)."""
    from .terreno.campo import suavizar_linha
    p = suavizar_linha(np.asarray(pts, float), passo)
    if len(p) < 3:
        return []
    t = np.gradient(p, axis=0)
    n = np.column_stack([-t[:, 1], t[:, 0]]) / np.maximum(np.hypot(t[:, 0], t[:, 1]), 1e-6)[:, None]
    return [((x + s * nx * afasta, z + s * nz * afasta), (-s * nx, -s * nz))
            for (x, z), (nx, nz) in zip(p[1:-1], n[1:-1]) for s in (1, -1)]


def candidatos(motivo: str, pl, h, ag, folga: float) -> list[tuple[tuple, tuple]]:
    """[(ponto, direção para onde a cena olha)] de um motivo. folga = o raio da cena."""
    est = pl.estradas
    if motivo == "beira_de_estrada":
        return [c for e in est for c in _lados(e["pontos"], e["largura"] / 2 + folga + 1.5)]
    if motivo == "encruzilhada":
        out = []
        for i, a in enumerate(est):
            for b in est[i + 1:]:
                pa, pb = np.asarray(a["pontos"], float), np.asarray(b["pontos"], float)
                from .terreno.campo import suavizar_linha
                A, B = suavizar_linha(pa, 4.0), suavizar_linha(pb, 4.0)
                d = np.hypot(A[:, None, 0] - B[None, :, 0], A[:, None, 1] - B[None, :, 1])
                i0, _ = np.unravel_index(d.argmin(), d.shape)
                if d.min() <= 8:
                    r = max(a["largura"], b["largura"]) / 2 + folga + 3
                    for k in range(8):
                        u = (math.cos(k * math.pi / 4 + 0.4), math.sin(k * math.pi / 4 + 0.4))
                        out.append(((A[i0, 0] + r * u[0], A[i0, 1] + r * u[1]), (-u[0], -u[1])))
        return out
    if motivo in ("vau", "beira_dagua"):
        out = []
        for r in ag.rios:
            t = np.gradient(r.centro, axis=0)
            n = np.column_stack([-t[:, 1], t[:, 0]]) / np.maximum(np.hypot(t[:, 0], t[:, 1]), 1e-6)[:, None]
            for i in range(6, len(r.centro) - 6, 6 if motivo == "vau" else 24):
                if motivo == "vau" and r.tipo[i] != "vau":
                    continue
                for s, meia in ((1, r.meia_e), (-1, r.meia_d)):
                    a = (meia[i] if meia is not None else r.largura[i] / 2) + folga + 3
                    out.append(((r.centro[i, 0] + s * n[i, 0] * a, r.centro[i, 1] + s * n[i, 1] * a),
                                (-s * n[i, 0], -s * n[i, 1])))
        return out
    if motivo == "quintal":
        out = []
        obras = [(o.pegada_vitrine() if hasattr(o, "pegada_vitrine") else o.pegada) for o in [*pl.obras, *pl.obras_lote]]
        for peg in obras:
            if not peg:
                continue
            q = np.array(sorted(peg), float)
            c, r = q.mean(0), (q.max(0) - q.min(0)) / 2 + folga + 3
            for k in range(8):
                u = (math.cos(k * math.pi / 4), math.sin(k * math.pi / 4))
                m = max(abs(u[0]), abs(u[1]))
                out.append(((c[0] + r[0] * u[0] / m, c[1] + r[1] * u[1] / m), (-u[0], -u[1])))
        return out
    if motivo == "mirante":
        from .terreno.campo import blur
        g = blur(np.asarray(h[::8, ::8], float), 1)
        alto = g - blur(g, 12)
        out = []
        for i in range(4, g.shape[0] - 4):
            for j in range(4, g.shape[1] - 4):
                if alto[i, j] > 8 and g[i, j] >= g[i - 3:i + 4, j - 3:j + 4].max():
                    gz, gx = g[max(i - 8, 0), j] - g[min(i + 8, len(g) - 1), j], g[i, max(j - 8, 0)] - g[i, min(j + 8, g.shape[1] - 1)]
                    m = math.hypot(gx, gz) or 1.0
                    out.append(((j * 8 + 4.0, i * 8 + 4.0), (gx / m, gz / m)))
        return out
    raise ErroCena(f"motivo '{motivo}'")


def _rot(dir_) -> int:
    """A rotação que vira a frente da obra (sul, +z) para a direção. 90 leva o sul ao oeste (obra/lugar.girar)."""
    x, z = dir_
    return (0 if z > 0 else 180) if abs(z) >= abs(x) else (90 if x < 0 else 270)


def _acaso(*k) -> float:
    import hashlib
    return int.from_bytes(hashlib.blake2b(repr(k).encode(), digest_size=6).digest(), "big") / 2 ** 48


def sugerir(v, quantas: int = 6, so: str | None = None, montado=None) -> list[dict]:
    """Marcas de proposta (autor ia) para as cenas que cabem na vitrine. montado = (plano, h, água), para os testes."""
    from .dados import dentro_poligono
    from .obra import construir
    if montado is None:
        from .terreno.montar import fino_e_agua
        pl, _, _, _, h, ag = fino_e_agua(v)
    else:
        pl, h, ag = montado
    bib = biblioteca()
    if so:
        if so not in bib:
            raise ErroCena(f"não há cena '{so}' (há: {', '.join(bib) or 'nenhuma'})")
        bib = {so: bib[so]}
    mar = int(v.config["nivel_do_mar"])
    tz, tx = h.shape
    molhado = np.isfinite(ag.nivel) | (h < mar)
    ocupado = np.zeros(h.shape, bool)
    from .terreno.marcas import mascara_linha, mascara_poligono
    for e in pl.estradas:
        ocupado |= mascara_linha(h.shape, e["pontos"], e["largura"] + 1)
    for o in [*pl.obras, *pl.obras_lote]:
        for x, z in (o.pegada_vitrine() if hasattr(o, "pegada_vitrine") else o.pegada):
            if 0 <= x < tx and 0 <= z < tz:
                ocupado[z, x] = True
    for m in v.marcas:
        if m.get("tipo") == "area" and m.get("estado") != "descartada" and m.get("classe") in ("nao_construir", "plantacao", "praca"):
            ocupado |= mascara_poligono(h.shape, m["pontos"])
    ja = [(vs, m["pontos"][0]) for vs, m in postas(v.marcas)]
    cena_de = {vs: cid for cid, c in biblioteca().items() for vs in c["versoes"]}

    lista = []
    for cid, c in bib.items():
        pegs = {}
        for vs, arq in c["versoes"].items():
            _, bl = construir(arq)
            pegs[vs] = np.array(sorted({(x, z) for x, _, z in bl}))
        raio = max(float(np.abs(p).max()) for p in pegs.values()) + 0.5
        for mot in c["motivos"]:
            for (x, z), olha in candidatos(mot, pl, h, ag, raio):
                x, z, r = int(round(x)), int(round(z)), int(math.ceil(raio))
                if not (r + 4 <= x < tx - r - 4 and r + 4 <= z < tz - r - 4):
                    continue
                jan = (slice(z - r, z + r + 1), slice(x - r, x + r + 1))
                if molhado[jan].any() or ocupado[jan].any():
                    continue
                var = float(h[jan].max() - h[jan].min())
                if var > float(c.get("inclina", 2)) + 0.5:
                    continue
                if c.get("distritos") and not any(dentro_poligono(x, z, d["contorno"]) for k, d in v.distritos.items()
                                                  if k in c["distritos"] and d.get("contorno")):
                    continue
                lista.append((var * 0.3 + 2 * _acaso(v.semente, cid, x, z), cid, mot, (x, z), _rot(olha)))
    out, usadas = [], {vs: 0 for c in bib.values() for vs in c["versoes"]}
    vezes = {cid: 0 for cid in bib}
    motivos: dict[tuple, int] = {}
    while lista and len(out) < quantas:
        # a cena menos usada primeiro, e dela o motivo menos usado: a região não enche de fogueira no alto do morro
        lista.sort(key=lambda k: (vezes[k[1]], motivos.get(k[1:3], 0), k[0]))
        _, cid, mot, p, rot = lista.pop(0)
        dist = [(math.dist(p, q), vs) for vs, q in ja]
        if any(d < QUALQUER or (d < MESMA_CENA and cena_de.get(vs) == cid) for d, vs in dist):
            continue
        livres = [vs for vs in bib[cid]["versoes"] if all(d >= MESMA_VERSAO for d, o in dist if o == vs)]
        if not livres:
            continue
        vs = min(livres, key=lambda k: (usadas[k], k))
        usadas[vs] += 1
        vezes[cid] += 1
        motivos[cid, mot] = motivos.get((cid, mot), 0) + 1
        ja.append((vs, p))
        out.append({"tipo": "posicao", "alvo": f"cena:{vs}", "autor": "ia", "estado": "proposta", "pontos": [list(p)],
                    "rotacao": rot, "texto": f"{bib[cid]['historia']} ({MOTIVOS[mot]})"})
    return out


def propor(v, novas: list[dict]) -> int:
    """Grava as sugestões como propostas da IA; as cenas propostas antes e ainda não aceitas saem."""
    from .dados import erros_marcas
    marcas = [m for m in distritos.ler_marcas(v.pasta)
              if not (m.get("autor") == "ia" and m.get("estado") == "proposta" and str(m.get("alvo", "")).startswith("cena:"))]
    usados = {m["id"] for m in marcas}
    k = 1
    for n in novas:
        while f"ia{k:04d}" in usados:
            k += 1
        usados.add(f"ia{k:04d}")
        marcas.append({"id": f"ia{k:04d}", **n})
    erros = erros_marcas(v, marcas)
    if erros:
        raise ErroCena("as sugestões não passam na checagem das marcas:\n  " + "\n  ".join(erros[:10]))
    distritos.gravar_marcas(v.pasta, marcas)
    return len(novas)
