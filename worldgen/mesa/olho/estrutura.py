"""Estruturas para o olho: de .nbt (do jogo, do osw ou do E2) para {(x, y, z): State}."""

from __future__ import annotations

from pathlib import Path

from osw.build.template import State
from osw.core import nbt

from .recursos import Recursos


def de_nbt(raw: bytes) -> dict:
    root = nbt.decode(raw)
    pal = []
    for e in root["palette"].items:
        props = tuple(sorted((k, str(v)) for k, v in (e.get("Properties") or {}).items()))
        pal.append(State(e["Name"], props))
    out = {}
    for b in root["blocks"].items:
        x, y, z = (int(v.value) for v in b["pos"].items)
        out[(x, y, z)] = pal[int(b["state"].value)]
    return out


def carregar(fonte: str, rec: Recursos) -> dict:
    """fonte: caminho de um .nbt, ou 'vanilla:<caminho em data/minecraft/structure sem .nbt>'."""
    if fonte.startswith("vanilla:"):
        raw = rec.ler(f"data/minecraft/structure/{fonte[8:]}.nbt")
        if raw is None:
            raise FileNotFoundError(f"estrutura vanilla {fonte} não existe no jar")
        return de_nbt(raw)
    return de_nbt(Path(fonte).read_bytes())


def com_chao(blocos: dict, margem=4, bloco="minecraft:grass_block", y0=None) -> dict:
    """Põe um chão de grama em volta (e por baixo) do pé da estrutura, onde não há nada. y0: a camada do chão
    (padrão: logo abaixo do bloco mais baixo)."""
    if not blocos:
        return blocos
    xs, ys, zs = zip(*blocos)
    y0 = min(ys) - 1 if y0 is None else y0
    out = dict(blocos)
    chao = State(bloco, (("snowy", "false"),))
    terra = State("minecraft:dirt")
    for x in range(min(xs) - margem, max(xs) + margem + 1):
        for z in range(min(zs) - margem, max(zs) + margem + 1):
            out.setdefault((x, y0, z), chao)
            out.setdefault((x, y0 - 1, z), terra)
    return out
