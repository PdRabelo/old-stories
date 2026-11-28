"""As medidas da carta de estilo do relevo (docs/MESA_RELEVO_ESTILO.md): números que a IA confere na prévia antes de
mostrar ao usuário. São avisos, não travas (memória do projeto: guarda-corpo duro só para o que a IA não vê).

Medidas de um recorte h [z, x] (altura do primeiro ar):
- morno: fração das janelas de 64 x 64 blocos com desnível < 10 (planície mansa);
- protagonista: quanto o ponto mais alto passa da mediana do recorte;
- maior_face: o maior desnível em 4 blocos de distância (paredão de verdade);
- faces_altas: fração das colunas com desnível de 12+ em 4 blocos (quanto do recorte é parede);
- desnivel_p90: o desnível típico das janelas de 128 (percentil 90).
"""

from __future__ import annotations

import numpy as np

# limites da carta para um recorte que é "destaque" (o lugar épico); a campina mansa em volta tem outras regras
LIMITES = {"morno_max": 0.35, "protagonista_min": 40.0, "maior_face_min": 30.0, "desnivel_p90_min": 30.0}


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
    face = np.zeros_like(h)
    for dz, dx in ((0, 4), (4, 0)):
        a = np.abs(h[dz:, dx:] - h[:h.shape[0] - dz, :h.shape[1] - dx])
        face[:a.shape[0], :a.shape[1]] = np.maximum(face[:a.shape[0], :a.shape[1]], a)
    return {"morno": round(float((d64 < 10).mean()), 2),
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
    return out
