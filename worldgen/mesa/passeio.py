"""O lugar como quem anda por ele vê: uma foto a cada tantos blocos, na altura dos olhos, olhando para a frente (docs/LUGAR_METODO.md).

    python -m mesa passeio <lugar> [--cada N] [--so linha ...] [--volta]

Câmera escolhida a dedo mostra o que o autor quer mostrar. Estas saem da linha por onde se anda (percurso, estrada e trilha), então pegam também o
trecho em que ninguém pensou. Saem dois lotes do mesmo material:

- `passeio/<linha>_<n>.png` e a folha `passeio/folha.png`, para o autor, com a nota da densidade de cada lugar;
- `critica/NN.png` numa pasta temporária de nome neutro, **embaralhadas**, com a chave guardada do lado do autor. É isso que se entrega ao crítico
  cego: ele não sabe que lugar é, em que ordem se anda nem qual trecho o autor acha bom.
"""

from __future__ import annotations

import json
import math
import random
import shutil
import tempfile
from pathlib import Path

from . import densidade, externa, pontos

OLHO = 1.62
A_FRENTE = 13                   # para onde se olha: o ponto da linha a esta distância
VAZADO = ("air", "short_grass", "tall_grass", "fern", "large_fern", "moss_carpet", "light", "vine", "river_reed", "water")


def em_pe(b, c, x, z) -> float:
    """A altura dos olhos de quem está na coluna: o piso mais perto do chão com dois blocos livres em cima. Coluna tapada (um poste, um cesto) vale pela vizinha;
    só sem piso nenhum em volta é que se está a nado."""
    for i, j in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1)):
        y = _piso(b, c, x + i, z + j)
        if y is not None:
            return y + OLHO
    chao, agua = int(c.y[z, x]), int(c.agua[z, x])
    return agua + 1.4 if agua > chao else chao + 1 + OLHO


def _piso(b, c, x, z):
    livre = lambda y: (s := b.get((x, y, z))) is None or s.name.split(":")[-1] in VAZADO
    chao, agua = int(c.y[z, x]), int(c.agua[z, x])
    base = max(chao, agua)
    for y in range(base, base + 7):
        s = b.get((x, y, z))
        if s is not None and not livre(y) and livre(y + 1) and livre(y + 2):
            return y + 1
    return None


def cameras(v, p, montagem, b, caixa, cada, so=(), volta=False) -> dict[str, dict]:
    out, vistos = {}, []                                   # (x, z, rumo): a estrada e o percurso que andam juntos não se repetem
    for nome, ps in densidade.caminhos(v, p, caixa).items():
        if so and nome not in so:
            continue
        ps = ps[::-1] if volta else ps
        salto, frente = max(1, round(cada / densidade.PASSO)), max(1, round(A_FRENTE / densidade.PASSO))
        for n, i in enumerate(range(0, len(ps), salto)):
            x, z = ps[i]
            if i + frente < len(ps):
                X, Z = ps[i + frente]
            else:                                          # no fim da linha, segue a direção em que se vinha
                a = ps[max(0, i - frente)]
                d = math.dist(a, (x, z)) or 1
                X, Z = x + (x - a[0]) / d * A_FRENTE, z + (z - a[1]) / d * A_FRENTE
            rumo = math.atan2(Z - z, X - x)
            if any(math.dist((x, z), q[:2]) < cada / 2 and math.cos(rumo - q[2]) > 0.5 for q in vistos):
                continue
            vistos.append((x, z, rumo))
            y = em_pe(b, montagem[0], int(x), int(z))
            Y = em_pe(b, montagem[0], min(max(int(X), caixa[0]), caixa[2] - 1), min(max(int(Z), caixa[1]), caixa[3] - 1))
            out[f"{nome}_{n:02d}"] = dict(olho=[x + 0.5, y, z + 0.5], alvo=[X + 0.5, (y + Y) / 2, Z + 0.5], fov=75)
    return out


def folha(imagens, legenda, arq, colunas=4, largura=560):
    from PIL import Image, ImageDraw
    ims = [(n, Image.open(a).convert("RGB")) for n, a in imagens.items()]
    w, h = ims[0][1].size
    alto = round(largura * h / w)
    f = Image.new("RGB", (colunas * largura, -(-len(ims) // colunas) * alto))
    d = ImageDraw.Draw(f)
    for k, (n, im) in enumerate(ims):
        x, y = k % colunas * largura, k // colunas * alto
        f.paste(im.resize((largura, alto)), (x, y))
        d.rectangle((x, y, x + 8 * len(legenda[n]) + 6, y + 16), fill=(0, 0, 0))
        d.text((x + 4, y + 2), legenda[n], fill=(255, 255, 255))
    f.save(arq)
    return arq


def rodar(v, a) -> int:
    from .avaliar import SAIDA
    from .terreno import guardado
    m = guardado.carregar_ou_montar(v)[:3]
    r = densidade.medir(v, a.id, m)
    p = pontos.ler(v, a.id)
    b = externa.blocos(v, m, r["caixa"])
    cams = cameras(v, p, m, b, r["caixa"], a.cada, a.so or (), a.volta)
    pasta = SAIDA / v.id / a.id / "passeio"
    shutil.rmtree(pasta, ignore_errors=True)
    imagens = externa.fotografar(b, cams, pasta, (externa.TAMANHO[0] * 3 // 4, externa.TAMANHO[1] * 3 // 4))
    nota = {n: r["nota"](r["campo"].em(d["olho"][0], d["olho"][2])) for n, d in cams.items()}
    for n, d in cams.items():
        print(f"  {n:14} ({d['olho'][0]:.0f}, {d['olho'][1]:.0f}, {d['olho'][2]:.0f})  {nota[n]:.0%} da régua")
    print(folha(imagens, {n: f"{n}  {cams[n]['olho'][0]:.0f},{cams[n]['olho'][2]:.0f}  {nota[n]:.0%}" for n in cams}, pasta / "folha.png"))
    cega = Path(tempfile.mkdtemp(prefix="imagens_"))
    ordem = list(imagens)
    random.shuffle(ordem)
    for k, n in enumerate(ordem, 1):
        shutil.copyfile(imagens[n], cega / f"{k:02d}.png")
    (pasta / "chave.json").write_text(json.dumps({f"{k:02d}": n for k, n in enumerate(ordem, 1)}, indent=1), encoding="utf-8")
    print(f"para o crítico cego: {cega}\na chave: {pasta / 'chave.json'}")
    return 0
