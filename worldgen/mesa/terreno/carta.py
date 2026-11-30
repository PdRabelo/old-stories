"""As medidas da carta de estilo do relevo (docs/MESA_RELEVO_ESTILO.md): números que a IA confere na prévia antes de
mostrar ao usuário. São avisos, não travas (memória do projeto: guarda-corpo duro só para o que a IA não vê).

Medidas de um recorte h [z, x] (altura do primeiro ar):
- morno: fração das janelas de 64 x 64 blocos com desnível < 10 (planície mansa);
- protagonista: quanto o ponto mais alto passa da mediana do recorte;
- maior_face: o maior desnível em 4 blocos de distância (paredão de verdade);
- faces_altas: fração das colunas com desnível de 12+ em 4 blocos (quanto do recorte é parede);
- desnivel_p90: o desnível típico das janelas de 128 (percentil 90);
- escada (2026-11-30): o paredão em degraus repetidos. Os patamares ao lado de paredão caem em níveis de mesmo
  espaçamento (3 ou mais níveis, variação do espaçamento < 25%) = "parece uma escada";
- reto (2026-11-30): fração dos trechos de beira de paredão de 24+ (janelas de 64) que correm em linha reta (o contorno de
  pontos quase numa reta): "formas muito retas, muito geométricas".

As duas últimas são a regra do usuário em código: **irregularidade é melhor do que padrão** (MESA_RELEVO_ESTILO.md,
regra 0). Referência boa e ruim do mesmo lugar: a porta da gaveta (arco irregular) e o paredão da gaveta (escada,
faces chapadas).
"""

from __future__ import annotations

import numpy as np

# limites da carta para um recorte que é "destaque" (o lugar épico); a campina mansa em volta tem outras regras
LIMITES = {"morno_max": 0.35, "protagonista_min": 40.0, "maior_face_min": 30.0, "desnivel_p90_min": 30.0,
           "escada_cv_max": 0.25, "reto_max": 0.45}   # calibrado 2026-11-30: gaveta 0.57 (ruim), vale 0.41


def _face4(h):
    face = np.zeros_like(h)
    for dz, dx in ((0, 4), (4, 0)):
        a = np.abs(h[dz:, dx:] - h[:h.shape[0] - dz, :h.shape[1] - dx])
        face[:a.shape[0], :a.shape[1]] = np.maximum(face[:a.shape[0], :a.shape[1]], a)
    return face


def _dilatar(m, r):
    out = m.copy()
    for _ in range(r):
        p = np.pad(out, 1)
        out = out | p[2:, 1:-1] | p[:-2, 1:-1] | p[1:-1, 2:] | p[1:-1, :-2]
    return out


def escada(h: np.ndarray, face=None) -> dict:
    """Os níveis dos patamares ao lado de paredão: {niveis: [...], cv: variação do espaçamento} (cv None se < 3)."""
    face = _face4(h) if face is None else face
    perto = _dilatar(face >= 12, 6)
    plano = (face <= 1) & perto
    if plano.sum() < 50:
        return {"niveis": [], "cv": None}
    y = np.floor(h[plano] - 0.5).astype(int)
    hist = np.bincount(y - y.min())
    limiar = max(25, int(0.03 * plano.sum()))
    niveis = []
    for k in np.argsort(hist)[::-1]:                      # picos de pelo menos `limiar` colunas, 4+ blocos apart
        if hist[k] < limiar:
            break
        if all(abs(k - n) >= 4 for n in niveis):
            niveis.append(int(k))
    niveis = sorted(n + int(y.min()) for n in niveis)
    if len(niveis) < 3:
        return {"niveis": niveis, "cv": None}
    esp = np.diff(niveis)
    return {"niveis": niveis, "cv": round(float(esp.std() / max(esp.mean(), 1e-9)), 2)}


def reto(h: np.ndarray, face=None, lado: int = 64) -> float:
    """Fração das janelas de paredão de verdade (desnível de 24+ em 4 blocos) em que a beira é quase uma reta (menor
    / maior eixo < 0.06). Degraus baixos (terraços, curvas do vulcão) não contam."""
    face = _face4(h) if face is None else face
    beira = face >= 24
    nz, nx = h.shape
    tot = retas = 0
    for j in range(0, nz - lado + 1, lado):
        for i in range(0, nx - lado + 1, lado):
            js, is_ = np.nonzero(beira[j:j + lado, i:i + lado])
            if len(js) < 2 * lado:
                continue
            c = np.cov(np.stack([is_, js]).astype(float))
            ev = np.sort(np.linalg.eigvalsh(c))
            tot += 1
            retas += ev[0] / max(ev[1], 1e-9) < 0.06
    return round(retas / tot, 2) if tot else 0.0


def _janelas(h, lado):
    nz, nx = h.shape
    out = []
    for j in range(0, nz - lado + 1, lado // 2):
        for i in range(0, nx - lado + 1, lado // 2):
            w = h[j:j + lado, i:i + lado]
            out.append(float(w.max() - w.min()))
    return np.asarray(out) if out else np.asarray([float(h.max() - h.min())])


def medidas(h: np.ndarray) -> dict:
    d64 = _janelas(h, 64)
    d128 = _janelas(h, 128)
    face = _face4(h)
    esc = escada(h, face)
    return {"escada_niveis": esc["niveis"], "escada_cv": esc["cv"], "reto": reto(h, face),
            "morno": round(float((d64 < 10).mean()), 2),
            "protagonista": round(float(h.max() - np.median(h)), 1),
            "maior_face": round(float(face.max()), 1),
            "faces_altas": round(float((face >= 12).mean()), 3),
            "desnivel_p90": round(float(np.percentile(d128, 90)), 1)}


def avisos(m: dict, limites: dict = LIMITES) -> list[str]:
    out = []
    if m["morno"] > limites["morno_max"]:
        out.append(f"{m['morno']:.0%} do recorte é morno (desnível < 10 em 64 blocos); a carta pede até "
                   f"{limites['morno_max']:.0%} num lugar de destaque")
    if m["protagonista"] < limites["protagonista_min"]:
        out.append(f"sem protagonista vertical: o ponto mais alto passa a mediana em só {m['protagonista']:.0f} blocos "
                   f"(a carta pede {limites['protagonista_min']:.0f}+)")
    if m["maior_face"] < limites["maior_face_min"]:
        out.append(f"nenhum paredão: o maior desnível em 4 blocos é {m['maior_face']:.0f} "
                   f"(a carta pede {limites['maior_face_min']:.0f}+)")
    if m["desnivel_p90"] < limites["desnivel_p90_min"]:
        out.append(f"relevo raso: o desnível típico em 128 blocos (p90) é {m['desnivel_p90']:.0f}")
    if m.get("escada_cv") is not None and m["escada_cv"] < limites["escada_cv_max"]:
        out.append(f"paredão em ESCADA: patamares em {len(m['escada_niveis'])} níveis de espaçamento quase igual "
                   f"({m['escada_niveis']}); irregularidade é melhor que padrão: varie alturas, some degraus, quebre "
                   f"com pedra no ar")
    if m.get("reto", 0) > limites["reto_max"]:
        out.append(f"contorno RETO: {m['reto']:.0%} dos trechos de beira de paredão correm em linha reta; curve, "
                   f"recorte, avance pontas e reentrâncias")
    return out
