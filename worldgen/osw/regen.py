"""Apaga do save as regiões que mudaram, para o jogo gerar de novo. Só com o servidor DESLIGADO.

Duas proteções (docs/MUNDO_METODO.md, seção 4):
- **trava**: área com edição à mão ainda não recolhida não é apagada. O mod anota as edições em
  <save>/oldstories/manual/diario.txt (HandEdits.java); quem limpa o diário é o `mesa recolher`;
- **cópia**: tudo o que vai ser apagado é copiado antes para <pasta dos saves>/copias/<save>/<data-hora>/.
"""

from __future__ import annotations

import json
import shutil
import time
from pathlib import Path

SUBDIRS = ("region", "entities", "poi")
CHUNKS = 32                             # chunks por lado de um arquivo de região


class EdicaoNaoRecolhida(Exception):
    """Há trabalho feito à mão nas regiões que seriam apagadas."""

    def __init__(self, regioes: dict[str, int]):
        self.regioes = regioes
        super().__init__(
            "há edição à mão não recolhida no que seria apagado:\n"
            + "\n".join(f"  {r}: {n} chunk(s) editado(s)" for r, n in sorted(regioes.items()))
            + "\nnada foi apagado nem escrito. Rode 'python -m mesa recolher' para guardar as edições, ou repita com "
              "--descartar-edicoes para jogá-las fora (a cópia do que for apagado é feita do mesmo jeito)")


def diario(save_dir: Path) -> Path:
    return Path(save_dir) / "oldstories" / "manual" / "diario.txt"


def ler_diario(save_dir: Path) -> tuple[set[tuple[int, int, int]], set[tuple[int, int]]]:
    """(posições de bloco mexidas, chunks a conferir inteiros)."""
    blocos, chunks = set(), set()
    arq = diario(save_dir)
    if not arq.exists():
        return blocos, chunks
    for linha in arq.read_text(encoding="utf-8").splitlines():
        p = linha.split()
        try:
            if p[:1] == ["b"] and len(p) == 4:
                blocos.add((int(p[1]), int(p[2]), int(p[3])))
            elif p[:1] == ["a"] and len(p) == 3:
                chunks.add((int(p[1]), int(p[2])))
        except ValueError:              # linha cortada por uma queda do servidor
            continue
    return blocos, chunks


def chunks_editados(save_dir: Path) -> set[tuple[int, int]]:
    blocos, chunks = ler_diario(save_dir)
    return chunks | {(x >> 4, z >> 4) for x, _, z in blocos}


def regiao_do_chunk(cx: int, cz: int) -> str:
    return f"r.{cx // CHUNKS}.{cz // CHUNKS}"


def conferir(save_dir: Path, regioes=None) -> None:
    """Levanta EdicaoNaoRecolhida se alguma das `regioes` (None = todas) existe no save e tem edição no diário."""
    presas: dict[str, int] = {}
    for c in chunks_editados(save_dir):
        r = regiao_do_chunk(*c)
        if (regioes is None or r in regioes) and (Path(save_dir) / "region" / f"{r}.mca").exists():
            presas[r] = presas.get(r, 0) + 1
    if presas:
        raise EdicaoNaoRecolhida(presas)


def pasta_das_copias(save_dir: Path) -> Path:
    save_dir = Path(save_dir).resolve()
    return save_dir.parent / "copias" / save_dir.name


def copiar(save_dir: Path, arquivos: list[Path]) -> Path | None:
    """Copia os arquivos (de dentro do save) para uma pasta nova, com o diário e o manifesto do pacote junto."""
    if not arquivos:
        return None
    save_dir = Path(save_dir)
    raiz = pasta_das_copias(save_dir)
    base = destino = raiz / time.strftime("%Y-%m-%d_%Hh%Mm%S")
    n = 2
    while destino.exists():
        destino = base.with_name(f"{base.name}_{n}")
        n += 1
    extras = [diario(save_dir), save_dir / "oldstories" / "worldgen" / "manifest.json"]
    for f in [*arquivos, *(e for e in extras if e.exists())]:
        alvo = destino / f.relative_to(save_dir)
        alvo.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(f, alvo)
    return destino


def regen(save_dir: Path, everything: bool = False, descartar: bool = False) -> list[Path]:
    save_dir = Path(save_dir)
    pkg = save_dir / "oldstories" / "worldgen"
    dirty_file = pkg / "dirty.json"
    if everything:
        names = None
    else:
        if not dirty_file.exists():
            return []
        names = set(json.loads(dirty_file.read_text(encoding="utf-8")))
        if descartar:                   # jogar fora a edição à mão é pôr o pacote de volta, mesmo onde ele não mudou
            names |= {regiao_do_chunk(*c) for c in chunks_editados(save_dir)}
    if not descartar:
        conferir(save_dir, names)
    alvos = [f for sub in SUBDIRS if (save_dir / sub).is_dir() for f in sorted((save_dir / sub).glob("r.*.*.mca"))
             if names is None or f.stem in names]
    copia = copiar(save_dir, alvos)
    if copia is not None:
        print(f"cópia do que vai ser apagado: {copia}")
    for f in alvos:
        f.unlink()
    if descartar and diario(save_dir).exists():
        tirar_do_diario(save_dir, names)
    if dirty_file.exists():
        dirty_file.write_text("[]\n", encoding="utf-8")
    return alvos


def tirar_do_diario(save_dir: Path, regioes=None, chunks=None) -> None:
    """Tira do diário as linhas das `regioes` (None = todas) ou, se dados, só as desses `chunks`."""
    arq = diario(save_dir)
    if not arq.exists():
        return
    fica = []
    for linha in arq.read_text(encoding="utf-8").splitlines():
        p = linha.split()
        try:
            c = (int(p[1]) >> 4, int(p[3]) >> 4) if p[0] == "b" else (int(p[1]), int(p[2]))
        except (IndexError, ValueError):
            continue
        sai = c in chunks if chunks is not None else (regioes is None or regiao_do_chunk(*c) in regioes)
        if not sai:
            fica.append(linha)
    if fica:
        arq.write_text("\n".join(fica) + "\n", encoding="utf-8")
    else:
        arq.unlink()
