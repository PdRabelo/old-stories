"""`mesa recolher`: guarda no git o que foi feito à mão no jogo (docs/MUNDO_METODO.md, seção 4).

1. O mod anota onde alguém mexeu (osw.regen.ler_diario). Mudança que ele não vê (WorldEdit sem `/oldstories wg anotar`)
   entra com `--area`.
2. Um servidor sem tela gera os mesmos chunks num mundo-gabarito (run-mesa/gabarito), só com o pacote que está no save.
3. A diferença entre o save e o gabarito é a edição. O que muda sozinho no jogo (grama, água, folha, plantação) sai,
   a não ser que esteja do lado de um bloco anotado.
4. Cada grupo de chunks vizinhos vira uma unidade da camada manual (manual.py), e o diário perde essas linhas.
"""

from __future__ import annotations

import json
import re
import shutil
import time
from pathlib import Path

import numpy as np

from osw.build.template import State
from osw.core import anvil, nbt
from osw.regen import (diario, ler_diario, regiao_do_chunk, tirar_do_diario)

from . import manual, mundo

GABARITO = "gabarito"
DECORACOES = {"minecraft:item_frame", "minecraft:glow_item_frame", "minecraft:painting", "minecraft:armor_stand",
              "minecraft:block_display", "minecraft:item_display", "minecraft:text_display", "minecraft:leash_knot"}
# o que o jogo muda sozinho no mesmo bloco
PROPS_SOLTAS = {"distance", "age", "moisture", "level", "snowy", "stage"}
AR = {"minecraft:air", "minecraft:cave_air", "minecraft:void_air"}
CRESCE = {"minecraft:vine", "minecraft:sugar_cane", "minecraft:cactus", "minecraft:bamboo", "minecraft:kelp",
          "minecraft:kelp_plant", "minecraft:fire", "minecraft:snow", "minecraft:cave_vines", "minecraft:twisting_vines",
          "minecraft:weeping_vines", "minecraft:cave_vines_plant",
          # o capim solto espalha de um chunk para o outro: some na borda do que foi gerado de novo
          "minecraft:short_grass", "minecraft:tall_grass", "minecraft:fern"}
AGUA = {"minecraft:water", "minecraft:bubble_column", "minecraft:ice"}
TERRA = {"minecraft:grass_block", "minecraft:dirt", "minecraft:farmland", "minecraft:mycelium"}
# dados de bloco que mudam sozinhos
DADOS_SOLTOS = {"TransferCooldown", "Delay", "BurnTime", "CookTime", "CookTimeTotal", "keepPacked", "x", "y", "z"}


def ruido(a: State, b: State) -> bool:
    """A mudança de `a` (gabarito) para `b` (save) acontece sozinha no jogo?"""
    if a.name == b.name:
        pa, pb = dict(a.props), dict(b.props)
        return {k for k in pa.keys() | pb.keys() if pa.get(k) != pb.get(k)} <= PROPS_SOLTAS
    nomes = {a.name, b.name}
    if nomes <= TERRA or nomes <= AGUA | AR:
        return True
    if nomes & AR:
        outro = next(iter(nomes - AR), "")
        return outro in CRESCE or (a.name.endswith("_leaves") and a.get("persistent") != "true")
    return bool(nomes & AGUA) and bool(nomes & CRESCE)


def _limpo(e: dict | None) -> dict:
    return {k: x for k, x in (e or {}).items() if k not in DADOS_SOLTOS}


def diferenca(antes: anvil.Chunk, depois: anvil.Chunk, tocados: set) -> tuple[dict, dict]:
    """(blocos, dados) que o save tem e o gabarito não. `tocados`: posições anotadas, com as vizinhas."""
    y0 = min(antes.y0, depois.y0)
    y1 = max(antes.y0 + antes.blocos.shape[0], depois.y0 + depois.blocos.shape[0])
    juntos: dict[State, int] = {}

    def grade(c):
        tr = np.array([juntos.setdefault(s, len(juntos)) for s in c.paleta], dtype=np.int32)
        g = np.full((y1 - y0, 16, 16), juntos.setdefault(State("minecraft:air"), len(juntos)), dtype=np.int32)
        g[c.y0 - y0:c.y0 - y0 + c.blocos.shape[0]] = tr[c.blocos]
        return g

    a, b = grade(antes), grade(depois)
    nomes = list(juntos)
    blocos, dados = {}, {}
    bx, bz = depois.cx * 16, depois.cz * 16
    for k, j, i in zip(*np.nonzero(a != b)):
        p = (bx + int(i), int(k) + y0, bz + int(j))
        sa, sb = nomes[a[k, j, i]], nomes[b[k, j, i]]
        if p in tocados or not ruido(sa, sb):
            blocos[p] = sb
    for p, e in depois.entidades_de_bloco.items():
        mudou = _limpo(e) != _limpo(antes.entidades_de_bloco.get(p))
        if p in blocos or (mudou and (p in tocados or "Items" in e or "front_text" in e)):
            blocos.setdefault(p, depois.estado(*p))
            dados[p] = {k: x for k, x in e.items() if k not in ("x", "y", "z", "keepPacked")}
    return blocos, dados


def chave_entidade(e: dict) -> str:
    solto = {"UUID", "Pos", "Motion", "OnGround", "Air", "Fire", "FallDistance", "PortalCooldown", "Rotation", "Health",
             "HurtTime", "HurtByTimestamp", "DeathTime", "AbsorptionAmount", "attributes", "Brain", "Attributes"}
    pos = tuple(round(c, 2) for c in manual.pos_da_entidade(e))
    return repr((pos, sorted((k, repr(x)) for k, x in e.items() if k not in solto)))


def decoracoes(save: Path, c: tuple[int, int]) -> list[dict]:
    return [{k: x for k, x in e.items() if k != "UUID"} for e in anvil.ler_entidades(save, *c)
            if e.get("id") in DECORACOES]


# ---------------------------------------------------------------- o chão do pacote

class ChaoDoPacote:
    """O y do bloco do chão numa coluna, pelos patches do pacote que gerou o save."""

    def __init__(self, pkg: Path):
        self.pkg = pkg
        self.y_min = json.loads((pkg / "world.json").read_text())["min_y"]
        self.caixas = [(f.with_suffix(""), json.loads(f.read_text())) for f in sorted((pkg / "patch").glob("*.json"))]
        self.lidos: dict = {}

    def __call__(self, x: int, z: int) -> int:
        for f, c in self.caixas:
            if c["x0"] <= x < c["x0"] + c["w"] and c["z0"] <= z < c["z0"] + c["d"]:
                if f not in self.lidos:
                    self.lidos[f] = np.fromfile(f"{f}.u16", "<u2").reshape(c["d"], c["w"])
                h = self.lidos[f][z - c["z0"], x - c["x0"]] / 16.0 + self.y_min
                return int(np.ceil(h - 0.5)) - 1
        return manual.SEM_CHAO


# ---------------------------------------------------------------- o gabarito

def preparar_gabarito(save: Path, destino: Path) -> None:
    """Um save novo com o mesmo gerador, semente e pacote, sem nenhum chunk e com o tempo parado."""
    if destino.exists():
        shutil.rmtree(destino)
    destino.mkdir(parents=True)
    nome, raiz = nbt.decode_named((save / "level.dat").read_bytes())
    regras = raiz["Data"].setdefault("GameRules", {})
    for k, x in {"randomTickSpeed": "0", "doFireTick": "false", "doMobSpawning": "false", "spawnChunkRadius": "0",
                 "doDaylightCycle": "false", "doWeatherCycle": "false"}.items():
        regras[k] = x
    (destino / "level.dat").write_bytes(nbt.write_gzip(raiz, nome))
    for sub in ("datapacks", "serverconfig"):
        if (save / sub).is_dir():
            shutil.copytree(save / sub, destino / sub)
    shutil.copytree(save / "oldstories" / "worldgen", destino / "oldstories" / "worldgen")


def gerou(resposta: str, quantos: int) -> bool:
    """A resposta do comando termina no total de chunks. O texto em volta muda com o idioma do servidor."""
    return re.search(rf"(?<![\d,-]){quantos}$", resposta.strip()) is not None


def gerar_gabarito(save: Path, chunks) -> Path:
    from .jogo import ServidorMesa
    s = ServidorMesa(GABARITO)
    preparar_gabarito(save, s.mundo)
    chunks = sorted(chunks)
    s.ligar()
    try:
        for i in range(0, len(chunks), 40):
            lote = chunks[i:i + 40]
            r = s.cmd("oldstories wg gerar " + " ".join(f"{x},{z}" for x, z in lote))
            if not gerou(r, len(lote)):
                raise RuntimeError(f"o gabarito não gerou os chunks: {r}")
        s.cmd("save-all flush")
    finally:
        s.desligar()
    return s.mundo


# ---------------------------------------------------------------- recolher

def _vizinhos(p):
    x, y, z = p
    return {(x + i, y + j, z + k) for i in (-1, 0, 1) for j in (-1, 0, 1) for k in (-1, 0, 1)}


def grupos(chunks) -> list[set]:
    """Grupos de chunks que se tocam (também na diagonal)."""
    falta, out = set(chunks), []
    while falta:
        pilha, g = [falta.pop()], set()
        while pilha:
            c = pilha.pop()
            g.add(c)
            for i in (-1, 0, 1):
                for j in (-1, 0, 1):
                    n = (c[0] + i, c[1] + j)
                    if n in falta:
                        falta.remove(n)
                        pilha.append(n)
        out.append(g)
    return sorted(out, key=min)


def alvos(save: Path, area=None) -> tuple[set, set]:
    """(chunks a comparar que existem no save, posições anotadas com as vizinhas)."""
    blocos, chunks = ler_diario(save)
    cs = chunks | {(x >> 4, z >> 4) for x, _, z in blocos}
    if area:
        x0, z0, x1, z1 = min(area[0], area[2]), min(area[1], area[3]), max(area[0], area[2]), max(area[1], area[3])
        cs |= {(x, z) for x in range(x0 >> 4, (x1 >> 4) + 1) for z in range(z0 >> 4, (z1 >> 4) + 1)}
    tocados = set()
    for p in blocos:
        tocados |= _vizinhos(p)
    return {c for c in cs if anvil.ler_chunk(save, *c) is not None}, tocados


def comparar(save: Path, gabarito: Path, chunks, tocados, existentes: list[manual.Unidade]):
    """Atualiza as unidades existentes e devolve (unidades mexidas, {chunk: (blocos, dados, decorações)} do que é novo).

    Vale tanto quando o pacote do save já traz a camada manual quanto quando ainda não: a célula de uma unidade que o
    jogo mostra diferente passa a valer como está no jogo."""
    mexidas, novo = {}, {}
    for c in sorted(chunks):
        antes, depois = anvil.ler_chunk(gabarito, *c), anvil.ler_chunk(save, *c)
        if antes is None:
            raise RuntimeError(f"o gabarito não tem o chunk {c}")
        blocos, dados = diferenca(antes, depois, tocados)
        dono_do_chunk = None
        de_unidade = set()
        for u in existentes:
            minhas = [p for p in u.blocos if (p[0] >> 4, p[2] >> 4) == c]
            if minhas or any(manual.chunk_da_entidade(e) == c for e in u.entidades):
                dono_do_chunk = dono_do_chunk or u
            for p in minhas:
                agora = depois.estado(*p)
                e = depois.entidades_de_bloco.get(p)
                nd = {k: x for k, x in e.items() if k not in ("x", "y", "z", "keepPacked")} if e else None
                if (agora != u.blocos[p] and (p in tocados or not ruido(u.blocos[p], agora))) \
                        or _limpo(nd) != _limpo(u.dados.get(p)):
                    u.blocos[p] = agora
                    u.dados.pop(p, None)
                    if nd:
                        u.dados[p] = nd
                    mexidas[u.nome] = u
                blocos.pop(p, None)
                dados.pop(p, None)
            de_unidade |= {chave_entidade(e) for e in u.entidades}
        da_ferramenta = {chave_entidade(e) for e in decoracoes(gabarito, c)} - de_unidade
        no_save = {chave_entidade(e): e for e in decoracoes(save, c)}
        for u in existentes:
            ficam = [e for e in u.entidades if manual.chunk_da_entidade(e) != c or chave_entidade(e) in no_save]
            if len(ficam) != len(u.entidades):
                u.entidades = ficam
                mexidas[u.nome] = u
        ents = [e for k, e in no_save.items() if k not in da_ferramenta and k not in de_unidade]
        if not (blocos or ents):
            continue
        if dono_do_chunk is not None:
            dono_do_chunk.blocos.update(blocos)
            dono_do_chunk.dados.update(dados)
            dono_do_chunk.entidades += ents
            mexidas[dono_do_chunk.nome] = dono_do_chunk
        else:
            novo[c] = (blocos, dados, ents)
    return mexidas, novo


def recolher(v, area=None, nome: str | None = None, seco: bool = False, gabarito: Path | None = None) -> int:
    from .dados import carregar
    save = mundo.save(v)
    pkg = save / "oldstories" / "worldgen"
    if not (save / "level.dat").exists() or not pkg.exists():
        print(f"ERRO: {save} não tem mundo gerado pela mesa")
        return 1
    chunks, tocados = alvos(save, area)
    if not chunks:
        print("nada para recolher: o diário de edições está vazio (e não há --area)")
        return 0
    sujas = set(json.loads((pkg / "dirty.json").read_text())) if (pkg / "dirty.json").exists() else set()
    presas = sorted({regiao_do_chunk(*c) for c in chunks} & sujas)
    if presas:
        print(f"ERRO: {', '.join(presas)} ainda têm o terreno do pacote anterior (falta o regen), e a comparação daria "
              "diferença falsa. O caminho: restaurar o pacote com que elas foram geradas")
        return 1
    print(f"{len(chunks)} chunk(s) com edição em {save.name}: " + " ".join(f"{x},{z}" for x, z in sorted(chunks)[:12])
          + (" ..." if len(chunks) > 12 else ""))
    if seco:
        return 0
    if gabarito is None:
        print("gerando o gabarito (servidor sem tela, ~1 min)...", flush=True)
        gabarito = gerar_gabarito(save, chunks)

    vits = [v if p.name == v.pasta.name else carregar(p) for p in mundo.pastas(v)]
    existentes, dono = [], {}
    for x in vits:
        for u in manual.unidades(x.pasta):
            existentes.append(u)
            dono[u.nome] = x
    mexidas, novo = comparar(save, gabarito, chunks, tocados, existentes)

    chao = ChaoDoPacote(pkg)
    hoje = time.strftime("%Y-%m-%d")
    for i, g in enumerate(grupos(novo)):
        u = manual.Unidade("")
        for c in g:
            blocos, dados, ents = novo[c]
            u.blocos.update(blocos)
            u.dados.update(dados)
            u.entidades += ents
        (x0, _, z0), (x1, _, z1) = u.caixa()
        base = (nome if i == 0 else f"{nome}_{i + 1}") if nome else f"edicao_{hoje.replace('-', '')}_{x0}_{z0}".replace("-", "m")
        u.nome, k = base, 2
        while u.nome in dono:
            u.nome = f"{base}_{k}"
            k += 1
        cx, cz = (x0 + x1) // 2, (z0 + z1) // 2
        dono[u.nome] = next((x for x in vits if 0 <= cx - x.config["origem_mundo"]["x"] < x.config["tamanho"]["x"]
                             and 0 <= cz - x.config["origem_mundo"]["z"] < x.config["tamanho"]["z"]), v)
        mexidas[u.nome] = u
    dv = nbt.decode((save / "level.dat").read_bytes())["Data"]["DataVersion"].value
    for u in mexidas.values():
        destino = manual.pasta(dono[u.nome].pasta) / f"{u.nome}.nbt"
        if u.vazia():
            for f in (destino, destino.with_suffix(".yaml")):
                f.unlink(missing_ok=True)
            print(f"  {u.nome}: ficou vazia, removida")
            continue
        for x, _, z in u.blocos:
            u.chao.setdefault((x, z), chao(x, z))
        u.info["recolhida_em"] = hoje
        manual.gravar(u, dono[u.nome].pasta, dv)
        a, b = u.caixa()
        tirados = sum(1 for s in u.blocos.values() if s == manual.AR)
        print(f"  {destino.relative_to(mundo.RAIZ) if destino.is_relative_to(mundo.RAIZ) else destino}: "
              f"{len(u.blocos) - tirados} bloco(s) postos ou mudados, {tirados} tirados, {len(u.dados)} com dados, "
              f"{len(u.entidades)} decoração(ões); de {a} a {b}")
    if not mexidas:
        print("nenhuma diferença de verdade entre o save e o pacote")
    if diario(save).exists():
        shutil.copy2(diario(save), diario(save).with_suffix(".recolhido.txt"))
        tirar_do_diario(save, chunks=chunks)
    print("guardado. O próximo 'mesa construir' já leva isto por cima de tudo")
    return 0
