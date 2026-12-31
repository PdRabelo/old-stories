"""Um comando para a volta inteira: `mesa conferir <lugar> [--fotos]`.

Roda ao mesmo tempo, cada um no seu processo, o que se mede da montagem guardada: as leis (nada cortado, solto, pela metade
nem furado), os pontos (o que se vê, ritmo, travessia), a planta e, com `--fotos`, as vistas do Olho numa folha só. Devolve 2
se alguma coisa pede revisão. É a leitura entre uma mudança e outra; `mesa construir` confere as leis de novo antes do jogo.
"""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

from . import arte

RAIZ = Path(__file__).resolve().parents[1]


def folha(fotos, destino, largura=880) -> str:
    """As fotos lado a lado, duas por linha, com o nome."""
    from PIL import Image, ImageDraw
    ims = []
    for f in fotos:
        im = Image.open(f).convert("RGB")
        im = im.resize((largura, im.height * largura // im.width))
        ImageDraw.Draw(im).text((8, 8), f.stem, fill=(255, 255, 0), stroke_width=2, stroke_fill=(0, 0, 0))
        ims.append(im)
    alto = max(im.height for im in ims)
    tela = Image.new("RGB", (2 * largura, (len(ims) + 1) // 2 * alto))
    for k, im in enumerate(ims):
        tela.paste(im, (k % 2 * largura, k // 2 * alto))
    tela.save(destino)
    return str(destino)


def limpar(pasta) -> None:
    """Tira a leitura `conferir` anterior: o nome é deste comando, e o avaliar não escreve por cima de leitura guardada."""
    (pasta / "conferir.json").unlink(missing_ok=True)
    shutil.rmtree(pasta / "olho" / "conferir", ignore_errors=True)
    (pasta / "folha.png").unlink(missing_ok=True)


def rodar(v, a) -> int:
    pasta = arte.SAIDA / v.id / a.id
    partes = {"leis": ["leis"], "pontos": ["pontos", a.id, "--exigir"], "planta": ["planta", a.id]}
    if a.fotos:
        limpar(pasta)
        partes["fotos"] = ["avaliar", a.id, "--externa", "--guardar", "conferir", "--exigir"]
    rodando = {nome: subprocess.Popen([sys.executable, "-X", "utf8", "-m", "mesa", "--vitrine", v.id, *cmd], cwd=RAIZ, stdout=subprocess.PIPE,
                                      stderr=subprocess.STDOUT, text=True, encoding="utf-8") for nome, cmd in partes.items()}
    pior = 0
    for nome, proc in rodando.items():
        texto, _ = proc.communicate()
        pior = max(pior, proc.returncode)
        print(f"── {nome}{'' if not proc.returncode else '  (revisar)' if proc.returncode == 2 else '  (ERRO)'}")
        print("\n".join(k for k in texto.splitlines() if not k.startswith("montagem de ")))
    if a.fotos and (fotos := sorted((pasta / "olho" / "conferir").glob("*.png"))):
        print("── folha:", folha(fotos, pasta / "folha.png"))
    return pior
