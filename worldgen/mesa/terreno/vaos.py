"""O vão da vitrine: câmaras escavadas no relevo (pincel `camara` em terreno/*.yaml).

O relevo é um mapa de alturas (um chão por coluna); a câmara tira pedra de dentro dele, e é o que abre a gaveta
na base de um paredão, o salão debaixo da montanha, a boca de caverna. A conta é a do osw
(osw/core/cavemodel.py, repetida no Java em CaveModel.java): elipsoide com piso plano.

    - id: gaveta
      pincel: camara
      centro: [x, z]          # local da vitrine
      piso: 118               # y do bloco do chão (o ar começa em piso + 1)
      raio: [rx, ry, rz]      # meia largura em x, meia altura, meia profundidade em z
      elevar: 10              # o centro da elipse fica em piso + elevar (padrão: 1/3 de ry)
      aspero: 16              # teto áspero (R2): o teto sobe e desce até ~0.4 x aspero blocos (padrão 0 = liso)

O salão (`pincel: salao`, `pontos` = a planta, `piso`, `altura: [na beira, no meio]`, `bolhas`, `aspero`, `boca` =
a linha da boca na face com `boca_altura`: as bolhas perto dela ficam altas e a boca abre inteira) enche a
planta de câmaras de tamanhos diferentes que se fundem: o vão orgânico que a gaveta pediu (três câmaras grandes
pareciam três bolas esculpidas).

O teto áspero é o `rough` do osw: o ruído vai no world.json ("caves", só o chamber_rough; o raster de caverna fica
zerado, então nenhuma caverna natural nasce) e o Java faz a mesma conta (CaveModel.java).
"""

from __future__ import annotations

import numpy as np

from osw.core.items import Chamber
from osw.core.world import NoiseParams

TETO_ONDA = 12.0         # comprimento de onda do ruído do teto (blocos)
TETO_OITAVAS = 3


def _dist_seg(x, z, a, b) -> float:
    ab = b - a
    t = float(np.clip(((x - a[0]) * ab[0] + (z - a[1]) * ab[1]) / max(float(ab @ ab), 1e-9), 0, 1))
    return float(np.hypot(x - a[0] - t * ab[0], z - a[1] - t * ab[1]))


def _salao(it) -> list[tuple]:
    """O salão (gaveta refeita, 2026-11-29): a planta (`pontos`) cheia de bolhas de tamanhos diferentes que se
    fundem; de longe nenhuma aparece sozinha. Devolve (id, centro, raio, piso, rough) locais. Cada bolha é uma
    câmara do osw (o Java já escava): o salão não pede Java novo."""
    from osw.core.seeds import Rng
    from .campo import Grade, dist_poligono
    pts = np.asarray(it["pontos"], float)
    piso = int(it["piso"])
    a0, a1 = (float(q) for q in (it.get("altura") or [24, 56]))
    rng = Rng("salao", it["id"])
    x0, z0 = np.floor(pts.min(0)).astype(int) - 4
    x1, z1 = np.ceil(pts.max(0)).astype(int) + 4
    passo = 2
    g = Grade.blocos(int(x0), int(z0), int(x1 - x0), int(z1 - z0))
    e = dist_poligono(g, pts, 400.0)[::passo, ::passo]
    X, Z = g.malha()
    X, Z = X[::passo, ::passo], Z[::passo, ::passo]
    dentro = e > 2
    cand = np.stack([X[dentro], Z[dentro], e[dentro]], -1)
    if not len(cand):
        raise ValueError(f"{it['id']}: o salão é pequeno demais")
    emax = float(cand[:, 2].max())
    area = float(dentro.sum()) * passo * passo
    n = int(it.get("bolhas", max(6, min(40, area / 700))))
    esp = np.sqrt(area / n)
    # sorteio espalhado: a cada passo, o candidato mais longe dos já escolhidos (com um pouco de sorte)
    sorte = 0.75 + 0.5 * np.array([rng.random() for _ in range(len(cand))])
    esc = [cand[int(np.argmax(cand[:, 2]))]]              # a primeira bolha no meio do salão
    dmin = np.full(len(cand), np.inf)
    for _ in range(n - 1):
        dmin = np.minimum(dmin, np.hypot(cand[:, 0] - esc[-1][0], cand[:, 1] - esc[-1][1]))
        esc.append(cand[int(np.argmax(dmin * sorte))])
    asp = float(it.get("aspero", 10))
    boca = np.asarray(it["boca"], float) if it.get("boca") else None
    boca_alt = float(it.get("boca_altura", a1 * 0.75))
    out = []
    for k, (cx, cz, ed) in enumerate(esc):
        f = min(ed / emax, 1.0)
        if boca is not None:                    # perto da boca: alto, para abrir uma boca só (não buracos)
            dl = min(_dist_seg(cx, cz, boca[q], boca[q + 1]) for q in range(len(boca) - 1))
            f = max(f, float(np.clip(1.2 - dl / (esp * 1.2), 0, 1)) * (boca_alt - a0) / max(a1 - a0, 1e-6))
        r = max(esp * (0.75 + 0.35 * rng.random()), min(ed * 1.05, esp * 1.6))
        along = 0.7 + 0.6 * rng.random()
        rx, rz = r * along, r / along
        alt = (a0 + (a1 - a0) * f ** 0.7) * (0.8 + 0.4 * rng.random())
        ry = alt / (1 + 0.15 + 0.2 * rng.random())                  # o centro sobe um pouco acima do piso
        cy = piso + alt - ry
        out.append((f"{it['id']}_{k}", (float(cx), float(cy), float(cz)), (float(rx), float(ry), float(rz)), piso,
                    asp * (0.6 + 0.8 * rng.random())))
    return out


def camaras(v, mundo: bool = False) -> list[Chamber]:
    ox, oz = (v.config["origem_mundo"]["x"], v.config["origem_mundo"]["z"]) if mundo else (0, 0)
    out = []
    for it in v.terreno:
        if it.get("pincel") == "salao":
            for cid, (cx, cy, cz), raio, piso, rough in _salao(it):
                out.append(Chamber(id=f"mesa_{v.id}_{cid}", center=(cx + ox, cy, cz + oz), radius=raio, floor=piso,
                                   rough=rough))
            continue
        if it.get("pincel") != "camara":
            continue
        cx, cz = it["centro"]
        rx, ry, rz = (float(r) for r in it["raio"])
        piso = int(it["piso"])
        cy = piso + float(it.get("elevar", ry / 3.0))
        out.append(Chamber(id=f"mesa_{v.id}_{it['id']}", center=(float(cx) + ox, cy, float(cz) + oz),
                           radius=(rx, ry, rz), floor=piso, rough=float(it.get("aspero", 0.0))))
    return out


def teto(v) -> NoiseParams | None:
    """O ruído do teto áspero da vitrine (None se nenhuma câmara tem `aspero`)."""
    if not any(it.get("pincel") == "salao" or it.get("pincel") == "camara" and float(it.get("aspero", 0))
               for it in v.terreno):
        return None
    from osw.core import seeds
    return NoiseParams(seeds.seed("mesa", getattr(v, "semente_teto", None) or getattr(v, "semente", None) or v.id, "teto") & 0x7FFFFFFF, TETO_ONDA, TETO_OITAVAS)


def parametros(v):
    """CaveParams só com o teto (sem cavernas naturais: o raster de caverna é zero), ou None."""
    r = teto(v)
    if r is None:
        return None
    from osw.core.cavemodel import CaveParams
    zero = NoiseParams(0, 64.0, 0)
    return CaveParams(cheese=zero, spag_a=zero, spag_b=zero, rough=r)


# ------------------------------------------------------------------ o vão coluna a coluna (gaveta refeita, 2026-11-29)

def vao_colunas(cams, rough, x0: int, z0: int, w: int, d: int):
    """O vão de cada coluna do recorte (locais): (baixo, alto) [z, x] int = o primeiro e o último bloco de ar das
    câmaras; -1 onde não há vão. Câmaras que se sobrepõem numa coluna viram um vão só (do menor baixo ao maior alto)."""
    from osw.core.cavemodel import chamber_ceiling, top_air
    baixo = np.full((d, w), 10 ** 6, np.int64)
    alto = np.full((d, w), -1, np.int64)
    for c in cams:
        cx, cy, cz = c.center
        rx, ry, rz = c.radius
        i0, i1 = max(int(np.floor(cx - rx)) - x0, 0), min(int(np.ceil(cx + rx)) + 1 - x0, w)
        j0, j1 = max(int(np.floor(cz - rz)) - z0, 0), min(int(np.ceil(cz + rz)) + 1 - z0, d)
        if i0 >= i1 or j0 >= j1:
            continue
        X, Z = np.meshgrid(np.arange(x0 + i0, x0 + i1), np.arange(z0 + j0, z0 + j1))
        teto_ = chamber_ceiling(c, rough, X, Z)
        dentro = np.isfinite(teto_)
        ex = (X + 0.5 - cx) / rx
        ez = (Z + 0.5 - cz) / rz
        s = np.sqrt(np.clip(1 - ex * ex - ez * ez, 0, None))
        fundo = cy - ry * s                                     # ar se fundo < y + .5 e y > floor
        bb = np.maximum(c.floor + 1, np.floor(fundo - 0.5).astype(np.int64) + 1)
        aa = top_air(np.where(dentro, teto_, -1e9))
        ok = dentro & (aa >= bb)
        bv, av = baixo[j0:j1, i0:i1], alto[j0:j1, i0:i1]
        bv[ok] = np.minimum(bv[ok], bb[ok])
        av[ok] = np.maximum(av[ok], aa[ok])
    baixo[alto < 0] = -1
    return baixo, alto


def pendurados(hi: np.ndarray, baixo: np.ndarray, alto: np.ndarray, minimo: int = 1):
    """Pedra pendurada: a rocha acima do vão (de alto+1 até hi-1) que não encosta, nem pelos lados nem por cima,
    em nada que chegue ao chão. hi = primeiro ar da coluna. Devolve (rótulo [z, x] dos pedaços soltos, 0 = nada;
    lista de (tamanho em colunas, y mais baixo, y mais alto))."""
    nz, nx = hi.shape
    vao = alto >= 0
    tem = vao & (hi - 1 > alto)                     # coluna com rocha em cima do vão
    lo = np.where(tem, alto + 1, 0)
    hi1 = hi - 1
    # coluna sem vão e com chão: apoiada do chão até hi-1
    apoio = ~vao
    rot = np.zeros((nz, nx), np.int64)
    visto = np.zeros((nz, nx), bool)
    pedacos = []
    n = 0
    for j0, i0 in zip(*np.nonzero(tem)):
        if visto[j0, i0]:
            continue
        n += 1
        pilha = [(j0, i0)]
        visto[j0, i0] = True
        cols = []
        preso = False
        while pilha:
            j, i = pilha.pop()
            cols.append((j, i))
            for dj, di in ((0, 1), (0, -1), (1, 0), (-1, 0)):
                jj, ii = j + dj, i + di
                if not (0 <= jj < nz and 0 <= ii < nx):
                    preso = True
                    continue
                if apoio[jj, ii]:
                    if hi1[jj, ii] >= lo[j, i]:          # o vizinho sem vão sobe até a rocha: encosta
                        preso = True
                elif tem[jj, ii] and not visto[jj, ii] and lo[jj, ii] <= hi1[j, i] and lo[j, i] <= hi1[jj, ii]:
                    visto[jj, ii] = True
                    pilha.append((jj, ii))
        if preso or len(cols) < minimo:
            continue
        js, is_ = np.array(cols).T
        rot[js, is_] = n
        pedacos.append((len(cols), int(lo[js, is_].min()), int(hi1[js, is_].max())))
    # renumera
    ids = np.unique(rot[rot > 0])
    novo = np.zeros_like(rot)
    for k, q in enumerate(ids, 1):
        novo[rot == q] = k
    return novo, pedacos
