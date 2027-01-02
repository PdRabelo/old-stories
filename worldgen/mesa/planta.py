"""A planta do lugar: a montagem guardada vista de cima, com régua, em segundos.

    mesa planta vau                 # o lugar da ficha de pontos, com o percurso por cima
    mesa planta 944 1944 1112 2084  # um recorte x z X Z

Antes de mexer na posição de alguma coisa, olhe a planta: distância, água entre uma coisa e outra, folha encostada em
cais e caminho que não chega aparecem aqui e não aparecem numa foto. Azul mais escuro = mais fundo; os números azuis são a
fundura. Verde claro = folha que boia; marrom = madeira e cinza = rocha na altura de quem anda (claro: passa
por cima da cabeça); o contorno colorido é cada obra ou cena.
"""

from __future__ import annotations

import numpy as np
from PIL import Image, ImageDraw

from . import arte, pontos
from .terreno import guardado, plantas

ESCALA = 6
CORES = ((235, 92, 70), (250, 178, 60), (190, 110, 235), (70, 200, 220), (240, 120, 180), (150, 210, 80))


def desenhar(v, montagem, caixa, destino, linhas=()) -> str:
    from .externa import camadas
    c = montagem[0]
    x0, z0, x1, z1 = caixa
    E = ESCALA
    y, ag = (m[z0:z1, x0:x1].astype(int) for m in (c.y, c.agua))
    fundo = np.where(ag > y, ag - y, 0)
    nivel = int(np.median(ag[fundo > 0])) if (fundo > 0).any() else int(np.median(y))
    sobe = np.clip(y - nivel, -6, 26)[..., None]
    luz = np.gradient(y.astype(float))
    img = np.array([92, 128, 70]) + sobe * np.array([5, 4, 5]) + ((luz[0] + luz[1]) * -9).clip(-40, 40)[..., None]
    agua = np.stack([90 - fundo * 8, 160 - fundo * 11, 235 - fundo * 9], -1)
    img = np.where((fundo > 0)[..., None], agua, img)
    im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).resize(((x1 - x0) * E, (z1 - z0) * E), 0)
    d = ImageDraw.Draw(im, "RGBA")

    def cel(x, z, cor):
        if x0 <= x < x1 and z0 <= z < z1:
            d.rectangle([(x - x0) * E, (z - z0) * E, (x - x0 + 1) * E - 1, (z - z0 + 1) * E - 1], fill=cor)

    n = 0
    for nome, bl in camadas(v, montagem, (x0 - 48, z0 - 48, x1 + 48, z1 + 48)):
        if nome.startswith(("arvore:", "folha:", "rocha:", "fundo_", "queda_")):
            ve = {}
            for (x, h, z), s in bl.items():
                if s.name == plantas.FOLHA:
                    ve[x, z] = (70, 205, 95, 170)
                elif nome.startswith("rocha:"):
                    ve[x, z] = (205, 205, 215, 235) if h <= nivel + 3 else ve.get((x, z), (205, 205, 215, 90))
                elif s.name.endswith(("_wood", "_log")):
                    ve[x, z] = (90, 55, 30, 235) if h <= nivel + 3 else ve.get((x, z), (120, 70, 40, 80))
            for (x, z), cor in ve.items():
                cel(x, z, cor)
            continue
        cor, n = CORES[n % len(CORES)], n + 1
        cols = {(p[0], p[2]) for p in bl}
        for x, z in cols:
            cel(x, z, (*cor, 90 if all((x + i, z + k) in cols for i, k in ((1, 0), (-1, 0), (0, 1), (0, -1))) else 220))
        a, b = min((q[0] for q in cols), default=x1), min((q[1] for q in cols), default=z1)
        if x0 <= a < x1 and z0 <= b < z1:
            d.text(((a - x0) * E, (b - z0) * E - 11), nome.removeprefix("obra_"), fill=(255, 255, 255, 255), stroke_width=2, stroke_fill=(0, 0, 0, 200))
    for z in range(z0 + 4, z1, 8):
        for x in range(x0 + 4, x1, 8):
            if (f := fundo[z - z0, x - x0]) > 0:
                d.text(((x - x0) * E - 3, (z - z0) * E - 5), str(f), fill=(200, 225, 255, 190))
    for pts in linhas:
        d.line([((x - x0 + .5) * E, (z - z0 + .5) * E) for x, z in pts], fill=(255, 255, 255, 230), width=3)
    for eixo, (a, b) in enumerate(((x0, x1), (z0, z1))):
        for g in range((a // 10 + 1) * 10, b, 10):
            t = (g - a) * E
            d.line([t, 0, t, im.height] if eixo == 0 else [0, t, im.width, t], fill=(255, 255, 255, 40 if g % 50 else 140))
            d.text((t + 1, 1) if eixo == 0 else (1, t + 1), str(g), fill=(255, 255, 255, 255), stroke_width=1, stroke_fill=(0, 0, 0, 160))
    destino.parent.mkdir(parents=True, exist_ok=True)
    im.save(destino)
    return str(destino)


def rodar(v, a) -> int:
    if not guardado.existe(v.id):
        print("ERRO: sem montagem guardada da vitrine, rode mesa terreno")
        return 1
    *montagem, meta = guardado.carregar(v.id)
    tx, tz = (v.config["tamanho"][k] for k in "xz")
    try:
        if len(a.onde) == 1:
            p = pontos.ler(v, a.onde[0])
            nome, linhas, caixa = a.onde[0], [t["linha"] for t in p["percurso"]], pontos.caixa_do_lugar(v, p, 24)
        else:
            caixa = [int(k) for k in a.onde]
            if len(caixa) != 4 or caixa[0] >= caixa[2] or caixa[1] >= caixa[3]:
                raise ValueError("diga o lugar, ou o recorte x z X Z")
            nome, linhas = "recorte", ()
    except (OSError, ValueError) as e:
        print(f"ERRO: {e}")
        return 1
    caixa = (max(0, caixa[0]), max(0, caixa[1]), min(tx, caixa[2]), min(tz, caixa[3]))
    print(f"montagem de {meta['quando']}")
    print(f"{desenhar(v, montagem, caixa, arte.SAIDA / v.id / nome / 'planta.png', linhas)}")
    return 0
