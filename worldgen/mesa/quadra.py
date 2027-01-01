"""`mesa quadra`: os estudos lado a lado no jogo, para andar entre eles e escolher (docs/MESA_OBRA.md, "A quadra").

O mundo `ensaio` tem um campo plano de teste, fora da vitrine. `vitrines/ensaio/quadra.yaml` diz o que fica onde:

    chao: 64                                   # o y do bloco de cima do campo
    itens:
      - {obra: torre_do_sinal, paleta: barro, em: [140, 110]}       # a borda oeste e o z da origem, contados do canto do campo

Tudo é posto no estúdio (a cópia do save), de onde saem as fotos; com `--instalar`, só os arquivos de região do campo vão para o save do
ensaio. Um arquivo que já existe lá e não foi escrito pela quadra nunca é trocado.
"""

from __future__ import annotations

import json
import shutil
import time
from pathlib import Path

import yaml

MARCA = "quadra.json"                # no save: os arquivos que a quadra escreveu


class ErroQuadra(ValueError):
    pass


def ler(v) -> tuple[dict, list[dict]]:
    arq = v.pasta / "quadra.yaml"
    if not arq.exists():
        raise ErroQuadra(f"não há {arq}")
    d = yaml.safe_load(arq.read_text(encoding="utf-8"))
    campo = v.config["mundo"]["bancada"]
    return {"x": campo["x"], "z": campo["z"], "tamanho": campo["tamanho"], "chao": d.get("chao", campo["y"]), "fotos": d.get("fotos") or []}, d["itens"]


def regioes(campo: dict) -> list[tuple[int, int]]:
    a, b = campo["x"] >> 9, (campo["x"] + campo["tamanho"] - 1) >> 9
    c, d = campo["z"] >> 9, (campo["z"] + campo["tamanho"] - 1) >> 9
    return [(i, j) for i in range(a, b + 1) for j in range(c, d + 1)]


def instalar(estudio: Path, save: Path, campo: dict) -> list[str]:
    """Copia do estúdio para o save os arquivos de região do campo, e só eles."""
    marca = save / "oldstories" / MARCA
    nossos = set(json.loads(marca.read_text(encoding="utf-8"))) if marca.exists() else set()
    nomes = [f"{sub}/r.{i}.{j}.mca" for sub in ("region", "entities", "poi") for i, j in regioes(campo)]
    alheios = [n for n in nomes if (save / n).exists() and n not in nossos]
    if alheios:
        raise ErroQuadra(f"o save já tem {', '.join(alheios)}, que a quadra não escreveu: veja o que há lá antes de trocar")
    postos = []
    for n in nomes:
        if (estudio / n).exists():
            (save / n).parent.mkdir(exist_ok=True)
            shutil.copy2(estudio / n, save / n)
            postos.append(n)
    marca.parent.mkdir(exist_ok=True)
    marca.write_text(json.dumps(postos), encoding="utf-8")
    return postos


def rodar(v, so: list[str] | None = None, vistas: list[str] | None = None, shaders=False, grava=False, sem_fotos=False) -> int:
    from . import mundo
    from .__main__ import _servidor_ligado
    from .foto import SAIDA, Estudio, Ponto, _hora, assentar, folha
    campo, itens = ler(v)
    save = mundo.save(v)
    if grava and _servidor_ligado(save):
        raise ErroQuadra(f"o servidor está ligado em {save.name}: desligue antes de instalar")
    t0 = time.time()
    with Estudio(v, "save", 12, True, shaders) as e:
        print(f"estúdio pronto em {time.time() - t0:.0f} s", flush=True)
        canto = v.config["origem_mundo"]
        ox, oz = campo["x"] - canto["x"], campo["z"] - canto["z"]
        achado = e.topo(campo["x"] + 8, campo["z"] + 8)
        if round(achado) != campo["chao"] + 1:
            raise ErroQuadra(f"o campo está em y={achado:g}, e a quadra espera {campo['chao'] + 1}")
        ps = []
        for it in itens:
            mais, _ = assentar(e, it["obra"], (ox + it["em"][0], oz + it["em"][1]), it.get("paleta"), chao=campo["chao"] + 1)
            ps += [p for p in mais if not so or it["obra"] in so]
        time.sleep(2)
        if not sem_fotos:
            pasta = SAIDA / v.id / ("shaders" if shaders else "")
            ps = [p for p in ps if not vistas or any(p.id.endswith("_" + k) for k in vistas)]
            ps += [Ponto(f["id"], (float(ox + f["de"][0]), float(oz + f["de"][1])), f["y"], 0,
                         (float(ox + f["para"][0]), f["para"][1], float(oz + f["para"][2])), _hora(f.get("hora", "dia")), 14, f.get("fov", 70), f["id"])
                   for f in campo["fotos"] if not so]
            for p in ps:
                t1 = time.time()
                print(f"  {e.foto(p, pasta / f'{p.id}.png')}  ({time.time() - t1:.0f} s)", flush=True)
            print(folha(v, ps, pasta))
        e.s.cmd("save-all flush")
        time.sleep(1)
        estudio = e.s.mundo
    if grava:
        print("no save do ensaio:", ", ".join(instalar(estudio, save, campo)))
    return 0
