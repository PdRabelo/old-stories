"""Lista de biomas gravada no level.dat.

O jogo guarda o gerador do overworld dentro do level.dat (Data.WorldGenSettings.dimensions), inclusive a
lista "biomes" do nosso biome source. Bioma novo no design precisa entrar nessa lista, senão o mundo
existente não conhece o bioma. A ferramenta reescreve só essa lista, com o servidor DESLIGADO, e guarda
uma cópia em level.dat_osw_backup.
"""

from __future__ import annotations

import gzip
import shutil
from pathlib import Path

from ..core import nbt

SOURCE_TYPE = "oldstories:map"


def _source(root: dict):
    try:
        gen = root["Data"]["WorldGenSettings"]["dimensions"]["minecraft:overworld"]["generator"]
        src = gen["biome_source"]
    except (KeyError, TypeError):
        return None
    if src.get("type") != SOURCE_TYPE:
        return None
    return src


def read_biomes(level_dat: Path) -> list[str] | None:
    """Lista de biomas do level.dat, ou None se o mundo não usa o gerador do Old Stories."""
    _, root = nbt.decode_named(level_dat.read_bytes())
    src = _source(root)
    if src is None:
        return None
    return list(src["biomes"].items)


def update_biomes(level_dat: Path, biome_ids: list[str]) -> str:
    """Acrescenta à lista do level.dat os biomas que faltam. Devolve uma frase com o que aconteceu.

    A ordem no level.dat não importa para o mod (o índice vem de biomes.json do pacote), mas nada é
    removido: um bioma que sumiu do design pode ainda estar gravado em chunks já gerados."""
    raw = level_dat.read_bytes()
    name, root = nbt.decode_named(raw)
    src = _source(root)
    if src is None:
        return "level.dat não usa o gerador do Old Stories; nada a fazer"
    current = list(src["biomes"].items)
    missing = [b for b in biome_ids if b not in current]
    if not missing:
        return "level.dat já tem todos os biomas"
    src["biomes"] = nbt.List(nbt.STRING, current + missing)
    backup = level_dat.with_name("level.dat_osw_backup")
    shutil.copyfile(level_dat, backup)
    data = nbt.encode(root, name)
    level_dat.write_bytes(gzip.compress(data, mtime=0))
    return f"level.dat atualizado: {len(missing)} bioma(s) novo(s) ({', '.join(missing)}); cópia em {backup.name}"
