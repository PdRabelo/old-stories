"""Leitura dos arquivos .mca do jogo (blocos, block entities e entidades), só o que o `mesa recolher` precisa.

Formato do 1.18+ (1.21.1): 4 KiB de posições, 4 KiB de datas, cada chunk em setores de 4 KiB com tamanho, tipo de
compressão e o NBT. Os blocos de cada seção são índices de uma paleta empacotados em longs, sem cruzar de um long para o
outro.
"""

from __future__ import annotations

import gzip
import struct
import zlib
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from . import nbt
from ..build.template import State


@dataclass
class Chunk:
    cx: int
    cz: int
    y0: int                                 # y do primeiro bloco
    blocos: np.ndarray                      # [y - y0, z, x] int32, índice em `paleta`
    paleta: list[State]
    entidades_de_bloco: dict[tuple[int, int, int], dict] = field(default_factory=dict)   # posição de mundo -> NBT
    status: str = ""

    def estado(self, x: int, y: int, z: int) -> State:
        k = y - self.y0
        if not 0 <= k < self.blocos.shape[0]:
            return State("minecraft:air")
        return self.paleta[self.blocos[k, z & 15, x & 15]]


def _raw(mca: Path, cx: int, cz: int) -> dict | None:
    if not mca.exists():
        return None
    with open(mca, "rb") as f:
        f.seek(4 * ((cx & 31) + (cz & 31) * 32))
        loc = f.read(4)
        if len(loc) < 4:
            return None
        setor, n = int.from_bytes(loc[:3], "big"), loc[3]
        if setor == 0 or n == 0:
            return None
        f.seek(setor * 4096)
        tam, tipo = struct.unpack(">IB", f.read(5))
        if tipo & 0x80:                     # chunk grande demais: num arquivo à parte
            dados = (mca.parent / f"c.{cx}.{cz}.mcc").read_bytes()
        else:
            dados = f.read(tam - 1)
    tipo &= 0x7F
    if tipo == 2:
        dados = zlib.decompress(dados)
    elif tipo == 1:
        dados = gzip.decompress(dados)
    elif tipo != 3:
        raise ValueError(f"{mca.name}: compressão {tipo} do chunk ({cx}, {cz}) não é lida aqui")
    return nbt.decode(dados)


def _arquivo(save: Path, sub: str, cx: int, cz: int) -> Path:
    return Path(save) / sub / f"r.{cx >> 5}.{cz >> 5}.mca"


def _desempacotar(longs, n_paleta: int) -> np.ndarray:
    bits = max(4, (n_paleta - 1).bit_length())
    por_long = 64 // bits
    a = np.array(longs, dtype=np.int64).view(np.uint64)
    desl = (np.arange(por_long, dtype=np.uint64) * np.uint64(bits))
    v = (a[:, None] >> desl[None, :]) & np.uint64((1 << bits) - 1)
    return v.reshape(-1)[:4096].astype(np.int32)


def ler_chunk(save: Path, cx: int, cz: int) -> Chunk | None:
    """O chunk do overworld, ou None se ainda não foi gerado até o fim."""
    d = _raw(_arquivo(save, "region", cx, cz), cx, cz)
    if d is None:
        return None
    status = str(d.get("Status", ""))
    if not status.endswith("full"):
        return None
    secoes = [s for s in d["sections"].items if "block_states" in s]
    ys = [s["Y"].value for s in secoes]
    y0, y1 = min(ys), max(ys)
    ar = State("minecraft:air")
    paleta, indice = [ar], {ar: 0}
    blocos = np.zeros(((y1 - y0 + 1) * 16, 16, 16), dtype=np.int32)
    for s in secoes:
        bs = s["block_states"]
        local = []
        for e in bs["palette"].items:
            st = State.of(e["Name"], **e.get("Properties", {}))
            if st not in indice:
                indice[st] = len(paleta)
                paleta.append(st)
            local.append(indice[st])
        k = (s["Y"].value - y0) * 16
        if "data" in bs:
            v = np.array(local, dtype=np.int32)[_desempacotar(bs["data"].values, len(local))]
            blocos[k:k + 16] = v.reshape(16, 16, 16)
        else:
            blocos[k:k + 16] = local[0]
    be = {}
    for e in d.get("block_entities", nbt.List(nbt.END, [])).items:
        be[(e["x"].value, e["y"].value, e["z"].value)] = e
    return Chunk(cx, cz, y0 * 16, blocos, paleta, be, status)


def ler_entidades(save: Path, cx: int, cz: int) -> list[dict]:
    d = _raw(_arquivo(save, "entities", cx, cz), cx, cz)
    return list(d["Entities"].items) if d is not None and "Entities" in d else []


def chunks_gerados(mca: Path) -> list[tuple[int, int]]:
    """(cx, cz) dos chunks presentes no arquivo r.<rx>.<rz>.mca (em qualquer estágio)."""
    _, rx, rz, _ = mca.name.split(".")
    with open(mca, "rb") as f:
        cab = f.read(4096)
    return [(int(rx) * 32 + i % 32, int(rz) * 32 + i // 32) for i in range(len(cab) // 4) if any(cab[4 * i:4 * i + 4])]
