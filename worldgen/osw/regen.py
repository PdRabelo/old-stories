"""Apaga do save as regiões que mudaram, para o jogo gerar de novo. Só com o servidor DESLIGADO.

O mapa é indestrutível (M9), então nada de jogador se perde: a região volta igual ao pacote.
"""

from __future__ import annotations

import json
from pathlib import Path

SUBDIRS = ("region", "entities", "poi")


def regen(save_dir: Path, everything: bool = False) -> list[Path]:
    pkg = save_dir / "oldstories" / "worldgen"
    dirty_file = pkg / "dirty.json"
    removed: list[Path] = []
    if everything:
        names = None
    else:
        if not dirty_file.exists():
            return removed
        names = set(json.loads(dirty_file.read_text(encoding="utf-8")))
    for sub in SUBDIRS:
        folder = save_dir / sub
        if not folder.is_dir():
            continue
        for f in sorted(folder.glob("r.*.*.mca")):
            if names is None or f.stem in names:
                f.unlink()
                removed.append(f)
    if dirty_file.exists():
        dirty_file.write_text("[]\n", encoding="utf-8")
    return removed
