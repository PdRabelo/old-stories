"""A galeria dos pincéis (MESA_RELEVO.md, R0): um exemplo de cada pincel, desenhado pela prévia, para a ficha
docs/MESA_PINCEIS.md. Os mesmos exemplos são o teste de fumaça (tests/test_relevo_fumaca.py): pincel novo entra
aqui, ganha imagem e teste juntos.

    python -m mesa relevo pinceis        # refaz docs/pinceis/<pincel>.png (~1 min)
"""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import numpy as np
from PIL import Image, ImageDraw

from .campo import Grade

PASTA = Path(__file__).resolve().parents[3] / "docs" / "pinceis"
BASE = {"id": "base", "pincel": "base", "altura": 76, "ondulacao": 3}
QUADRADO = [[60, 60], [190, 60], [190, 190], [60, 190]]
EXEMPLOS = {
    "base": BASE,
    "colina": {"pincel": "colina", "pontos": [[128, 128]], "raio": 70, "altura": 20, "degraus": 3},
    "vale": {"pincel": "vale", "pontos": [[20, 128], [236, 128]], "largura": 40, "profundidade": 6},
    "planalto": {"pincel": "planalto", "pontos": QUADRADO, "topo": 120, "patamar": False, "recorte": 1.5},
    "serra": {"pincel": "serra", "pontos": [[20, 100], [236, 120]], "largura": 60, "altura": 50,
              "dentro": QUADRADO, "borda_dentro": 6},
    "mar": {"pincel": "mar", "pontos": [[0, 200], [256, 200], [256, 256], [0, 256]], "profundidade": 10, "praia": 8},
    "suavizar": {"pincel": "suavizar", "pontos": [[128, 128]], "raio": 40, "forca": 0.8},
    "rugosidade": {"pincel": "rugosidade", "pontos": [[128, 128]], "raio": 80, "amplitude": 3},
    "agulhas": {"pincel": "agulhas", "pontos": [[128, 128]], "quantidade": 3, "espalhar": 30, "raio": 6,
                "altura": 30},
    "desfiladeiro": {"pincel": "desfiladeiro", "pontos": [[128, 10], [128, 246]], "largura": 50, "fundo": 16,
                     "profundidade": 20, "piso": 70},
    "vulcao": {"pincel": "vulcao", "pontos": [[128, 128]], "raio": 100, "pe": 76, "topo": 180, "cratera": 18,
               "profundidade": 15, "degraus": 6, "cones": [[60, 190, 20, 12]]},
    "camara": {"pincel": "camara", "centro": [128, 128], "piso": 70, "raio": [30, 12, 20], "elevar": 4},
    "nivelar": {"pincel": "nivelar", "pontos": QUADRADO, "altura": 80, "borda": "talude", "largura": 6},
    "deslocar": {"pincel": "deslocar", "pontos": QUADRADO, "quanto": 5, "largura": 8},
    "estrada": {"pincel": "estrada", "pontos": [[10, 128], [246, 140]], "largura": 5},
    # pedra no ar (rochas.py): não mexem no relevo, viram peça
    "salao": {"pincel": "salao", "pontos": [[70, 120], [130, 100], [190, 125], [180, 205], [128, 215], [75, 200]],
              "piso": 76, "altura": [14, 34], "aspero": 8},
    "arco": {"pincel": "arco", "pontos": [[70, 150], [186, 160]], "vao": 26, "grossura": 9, "largura": 11},
    "beiral": {"pincel": "beiral", "pontos": [[66, 188], [128, 192], [184, 186]], "avanco": 13, "grossura": 7},
    "cogumelo": {"pincel": "cogumelo", "pontos": [[90, 120], [150, 140], [120, 190]], "altura": [12, 20],
                 "chapeu": [8, 11]},
    # a água esculpe a cena inteira (erosao.py)
    "erosao": {"pincel": "erosao", "passos": 60, "torcer": 20, "nascente": 1500, "saidas": ["oeste", "sul"]},
    # trepadeira na face sul de um paredão (a beira em z ~190): cortinas penduradas, algumas até o chão
    "cipo": {"pincel": "cipo", "pontos": [[90, 196], [130, 198], [170, 196]], "raio": 10},
}
# a câmara só aparece com um paredão em volta: o exemplo da galeria põe um planalto e a boca na face sul
CENA = {"camara": [dict(EXEMPLOS["planalto"], id="paredao", topo=130),
                   dict(EXEMPLOS["camara"], id="ex_camara", centro=[128, 190], piso=76, raio=[40, 18, 30])],
        "serra": [dict(EXEMPLOS["planalto"], id="paredao", topo=110)],
        "erosao": [dict(EXEMPLOS["planalto"], id="paredao", topo=112)],
        # o beiral é o lábio de um paredão: um planalto reto (sem recorte), com a beira em z ~190
        "beiral": [dict(EXEMPLOS["planalto"], id="paredao", topo=120, recorte=0.0)],
        "cipo": [dict(EXEMPLOS["planalto"], id="paredao", topo=120, recorte=0.0)],
        # o salão debaixo de um paredão, com a boca na face sul (a planta passa da beira em z ~190)
        "salao": [dict(EXEMPLOS["planalto"], id="paredao", topo=130, recorte=0.0)]}


def itens_de(nome: str) -> list[dict]:
    """A cena da galeria de um pincel: a base, o que ele precisa em volta e ele mesmo."""
    if nome == "base":
        return [dict(BASE)]
    extra = CENA.get(nome)
    if nome == "camara":
        return [dict(BASE)] + [dict(i) for i in extra]
    if nome == "salao":
        return [dict(BASE)] + [dict(i) for i in extra] + [dict(EXEMPLOS["salao"], id="ex_salao")]
    return [dict(BASE)] + [dict(i) for i in (extra or [])] + [dict(EXEMPLOS[nome], id=f"ex_{nome}")]


def gerar(v=None, pasta: Path = PASTA) -> list[Path]:
    from . import previa
    from .relevo import Contexto, relevo
    from .rochas import Chao, rochas
    from .vaos import camaras
    ctx = Contexto(vitrine="galeria", nivel_do_mar=63, tamanho=(256, 256))
    pasta.mkdir(parents=True, exist_ok=True)
    feitos = []
    g = Grade.blocos(0, 0, 256, 256)
    X, Z = g.malha()
    for nome in EXEMPLOS:
        itens = itens_de(nome)
        h = relevo(g, [dict(i) for i in itens], ctx)
        hp = np.pad(h, 1, mode="edge")
        incl = np.maximum(np.abs(hp[1:-1, 2:] - hp[1:-1, :-2]), np.abs(hp[2:, 1:-1] - hp[:-2, 1:-1])) / 2.0
        falso = SimpleNamespace(id="galeria", terreno=itens, vegetacao=(v.vegetacao if v is not None else {}),
                                config={"origem_mundo": {"x": 0, "z": 0}})
        cor = previa.pele(SimpleNamespace(vegetacao={}), h, X, Z, incl)
        cams = camaras(falso)
        from .vaos import teto as teto_de
        pr = rochas(itens, Chao(h), falso.vegetacao)
        from .caverna import vida
        pr += vida(falso, h, cams, teto_de(falso))[0]
        obl = previa.obliqua(h, cor, cams, 0, 0, de="sul", k=0.35, escala=2, rochas=pr, teto=teto_de(falso))
        cima = previa.de_cima(*previa._rochas_de_cima(h, cor, pr, 0, 0), escala=2)
        W = cima.width + obl.width + 12
        H = max(cima.height, obl.height) + 34
        img = Image.new("RGB", (W, H), (34, 38, 44))
        img.paste(cima, (0, 34))
        img.paste(obl, (cima.width + 12, 34 + max(0, cima.height - obl.height)))
        d = ImageDraw.Draw(img)
        from .mapa import _fonte
        d.text((8, 8), f"{nome}   (chão {h.min() - 1:.0f}..{h.max() - 1:.0f}; de cima | do sul)", fill=(236, 238, 240),
               font=_fonte(15))
        arq = pasta / f"{nome}.png"
        img.save(arq, optimize=True)
        feitos.append(arq)
        print(f"  {arq.name}")
    print(f"galeria: {len(feitos)} pincel(is) em {pasta}")
    return feitos
