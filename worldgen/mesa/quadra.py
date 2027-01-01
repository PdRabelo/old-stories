"""`mesa quadra`: os estudos lado a lado no jogo, para andar entre eles e escolher (docs/MESA_OBRA.md, "A quadra").

O mundo `ensaio` tem um campo plano de teste, fora da vitrine. `vitrines/ensaio/quadra.yaml` diz o que fica onde:

    chao: 64                                   # o y do bloco de cima do campo
    itens:
      - {obra: torre_do_sinal, paleta: barro, em: [140, 110]}       # a borda oeste e o z da origem, contados do canto do campo

    encravadas:                                # obra com terreno próprio, no morro ao lado do campo (mesa/encravar.py)
      - {obra: abadia_da_gota, paleta: tabuinha, em: [112, 368], chao: 75, faixa: 20}    # o eixo da obra; o y do primeiro ar do chão dela

Tudo é posto no estúdio (a cópia do save), de onde saem as fotos; com `--instalar`, só os arquivos de região do campo vão para o save do
ensaio. Um arquivo que já existe lá e não foi escrito pela quadra nunca é trocado.
"""

from __future__ import annotations

import json
import shutil
import time
from pathlib import Path

import yaml

from . import encravar

MARCA = "quadra.json"                # no save: os arquivos que a quadra escreveu


class ErroQuadra(ValueError):
    pass


def ler(v) -> tuple[dict, list[dict]]:
    arq = v.pasta / "quadra.yaml"
    if not arq.exists():
        raise ErroQuadra(f"não há {arq}")
    d = yaml.safe_load(arq.read_text(encoding="utf-8"))
    campo = v.config["mundo"]["bancada"]
    return {"x": campo["x"], "z": campo["z"], "tamanho": campo["tamanho"], "chao": d.get("chao", campo["y"]), "fotos": d.get("fotos") or [],
            "encravadas": d.get("encravadas") or []}, d["itens"]


def regioes(campo: dict, caixas=()) -> list[tuple[int, int]]:
    t = campo["tamanho"] - 1
    todas = [(campo["x"], campo["z"], campo["x"] + t, campo["z"] + t), *caixas]
    return sorted({(i, j) for a, b, c, d in todas for i in range(a >> 9, (c >> 9) + 1) for j in range(b >> 9, (d >> 9) + 1)})


class Encravada:
    """Uma obra com terreno próprio, a caminho do morro: construída antes de o servidor ligar, porque a caixa dela nasce de novo."""

    def __init__(self, it: dict, campo: dict):
        from . import encravar as en
        from . import mundo
        from .distritos import obra as construcao
        from .obra import construir
        self.nome, self.paleta, self.faixa = it["obra"], it.get("paleta"), it.get("faixa", en.FAIXA)
        self.arq = construcao(mundo.RAIZ / "vitrines" / "ensaio", self.nome)
        self.o, _ = construir(self.arq, self.paleta)
        self.em = campo["x"] + it["em"][0], campo["z"] + it["em"][1]
        self.chao = it["chao"]
        self.y0 = self.chao - self.o.campo - 1
        self.caixa = en.caixa_de(self.o, self.em, self.faixa)
        x0, z0, x1, z1 = self.caixa
        t = campo["tamanho"]
        if x0 < campo["x"] + t and x1 >= campo["x"] and z0 < campo["z"] + t and z1 >= campo["z"]:
            raise ErroQuadra(f"{self.nome} encravada em {self.caixa} entra no campo de teste")

    def assentar(self, e, local) -> list:
        from . import encravar as en
        from .foto import cameras
        from .obra import DATA_VERSION
        mundo_, (x0, z0, x1, z1) = e.s.mundo, self.caixa
        for i in range(x0 >> 4, (x1 >> 4) + 1, 8):
            for j in range(z0 >> 4, (z1 >> 4) + 1, 8):
                e.s.cmd(f"forceload add {i * 16} {j * 16} {min(i + 7, x1 >> 4) * 16} {min(j + 7, z1 >> 4) * 16}")
        for _ in range(60):                                                    # o morro nasce, é gravado, e só então se lê
            time.sleep(1)
            e.s.cmd("save-all flush")
            try:
                nat = en.Natural.ler(mundo_, self.caixa)
                break
            except ValueError as falta:
                erro = falta
        else:
            raise ErroQuadra(str(erro))
        self.blocos = en.encravar(self.o, nat, self.em, self.y0, self.faixa)
        pasta = mundo_ / "generated" / "oldstories" / "structures" / "bancada"
        pasta.mkdir(parents=True, exist_ok=True)
        rotulo = self.nome + (f"_{self.paleta}" if self.paleta else "")
        e.s.cmd("tick freeze")                                                 # a água que corre com meia obra no lugar deixa uma língua que o jogo
        try:                                                                   # nunca mais recolhe: o tempo só anda com a última fatia assentada
            for k, ((x, y, z), t) in enumerate(en.fatias(self.blocos)):
                (pasta / f"{rotulo}_{k}.nbt").write_bytes(t.to_nbt(DATA_VERSION))
                r = e.s.cmd(f"place template oldstories:bancada/{rotulo}_{k} {x} {y} {z}")
                if "not loaded" in r or "carregad" in r or "nvalid" in r:
                    raise ErroQuadra(f"a fatia {k} de {rotulo} não assentou: {r.strip()[:160]}")
        finally:
            e.s.cmd("tick unfreeze")
        time.sleep(1)
        e.s.cmd("kill @e[type=item]")                                          # o capim arrancado larga semente no chão
        print(f"  {rotulo} encravada em {self.em}, y0={self.y0}: {len(self.blocos)} blocos, morro {nat.topo.min()}..{nat.topo.max()}", flush=True)
        origem = self.em[0] - local[0], self.em[1] - local[1]
        return cameras(e, self.arq, rotulo, origem, self.y0, {(x - self.em[0], z - self.em[1]) for x, _, z in self.blocos}, None)


def instalar(estudio: Path, save: Path, campo: dict, caixas=()) -> list[str]:
    """Copia do estúdio para o save os arquivos de região do campo, e só eles."""
    marca = save / "oldstories" / MARCA
    nossos = set(json.loads(marca.read_text(encoding="utf-8"))) if marca.exists() else set()
    nomes = [f"{sub}/r.{i}.{j}.mca" for sub in ("region", "entities", "poi") for i, j in regioes(campo, caixas)]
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
    grandes = [Encravada(it, campo) for it in campo["encravadas"] if not so or it["obra"] in so or grava]
    caixas = [g.caixa for g in grandes]
    estudio_ = Estudio(v, "save", 12, True, shaders)
    for c in caixas:
        encravar.esquecer(estudio_.s.mundo, c)
    with estudio_ as e:
        print(f"estúdio pronto em {time.time() - t0:.0f} s", flush=True)
        canto = v.config["origem_mundo"]
        ox, oz = campo["x"] - canto["x"], campo["z"] - canto["z"]
        achado = e.topo(campo["x"] + 8, campo["z"] + 8)
        if round(achado) != campo["chao"] + 1:
            raise ErroQuadra(f"o campo está em y={achado:g}, e a quadra espera {campo['chao'] + 1}")
        ps = []
        for it in itens:
            if so and not grava and it["obra"] not in so:                      # só para ver: as outras já estão no save
                continue
            mais, _ = assentar(e, it["obra"], (ox + it["em"][0], oz + it["em"][1]), it.get("paleta"), chao=campo["chao"] + 1)
            ps += [p for p in mais if not so or it["obra"] in so]
        for g in grandes:
            ps += [p for p in g.assentar(e, (canto["x"], canto["z"])) if not so or g.nome in so]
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
        for g in grandes:
            fora = encravar.vazou(estudio, g.blocos, g.caixa)
            print(f"  água fora do lugar em {g.nome}: {len(fora)} bloco(s)" + (f", o primeiro na obra em {tuple(a - b for a, b in zip(fora[0], (g.em[0], g.y0, g.em[1])))}" if fora else ""))
            g.fora = fora
            (SAIDA / v.id).mkdir(parents=True, exist_ok=True)
            (SAIDA / v.id / f"{g.nome}_vazou.json").write_text(json.dumps([[a - b for a, b in zip(p, (g.em[0], g.y0, g.em[1]))] for p in fora]), encoding="utf-8")
    if grava:
        print("no save do ensaio:", ", ".join(instalar(estudio, save, campo, caixas)))
    return 0
