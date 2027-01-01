"""NBT mínimo (escrita e leitura), suficiente para templates de estrutura e level.dat.

Tipos Python -> NBT:
  Int(v), Byte(v), Short(v), Long(v), Float(v), Double(v)   valores numéricos explícitos
  str -> TAG_String, dict -> TAG_Compound, List(tipo, itens) -> TAG_List
A escrita é determinística: chaves de compound na ordem de inserção e gzip com mtime 0.
"""

from __future__ import annotations

import gzip
import io
import struct
from dataclasses import dataclass

END, BYTE, SHORT, INT, LONG, FLOAT, DOUBLE, BYTE_ARRAY, STRING, LIST, COMPOUND, INT_ARRAY, LONG_ARRAY = range(13)


@dataclass(frozen=True)
class _Num:
    value: int | float


class Byte(_Num): pass
class Short(_Num): pass
class Int(_Num): pass
class Long(_Num): pass
class Float(_Num): pass
class Double(_Num): pass


@dataclass
class List:
    tag: int
    items: list


@dataclass
class Array:
    """TAG_Byte_Array, TAG_Int_Array ou TAG_Long_Array (lido e escrito sem mudança)."""
    tag: int
    values: list


@dataclass
class ListaPronta:
    """TAG_List já codificada: `quantos` itens do tipo `tag` em `dados` (a lista de blocos de um template vem do numpy)."""
    tag: int
    quantos: int
    dados: bytes


_NUM = {Byte: (BYTE, ">b"), Short: (SHORT, ">h"), Int: (INT, ">i"), Long: (LONG, ">q"),
        Float: (FLOAT, ">f"), Double: (DOUBLE, ">d")}


def _tag_of(v) -> int:
    if isinstance(v, _Num):
        return _NUM[type(v)][0]
    if isinstance(v, str):
        return STRING
    if isinstance(v, dict):
        return COMPOUND
    if isinstance(v, (List, ListaPronta)):
        return LIST
    if isinstance(v, Array):
        return v.tag
    raise TypeError(f"tipo NBT desconhecido: {type(v)}")


def _write_payload(out: io.BytesIO, v) -> None:
    if isinstance(v, _Num):
        out.write(struct.pack(_NUM[type(v)][1], v.value))
    elif isinstance(v, str):
        b = v.encode("utf-8")
        out.write(struct.pack(">H", len(b)))
        out.write(b)
    elif isinstance(v, dict):
        for k, item in v.items():
            out.write(bytes([_tag_of(item)]))
            _write_payload(out, k)
            _write_payload(out, item)
        out.write(bytes([END]))
    elif isinstance(v, List):
        out.write(bytes([v.tag if v.items else END]))
        out.write(struct.pack(">i", len(v.items)))
        for item in v.items:
            _write_payload(out, item)
    elif isinstance(v, ListaPronta):
        out.write(struct.pack(">bi", v.tag if v.quantos else END, v.quantos))
        out.write(v.dados)
    elif isinstance(v, Array):
        fmt = {BYTE_ARRAY: "b", INT_ARRAY: "i", LONG_ARRAY: "q"}[v.tag]
        out.write(struct.pack(">i", len(v.values)))
        out.write(struct.pack(f">{len(v.values)}{fmt}", *v.values))
    else:
        raise TypeError(type(v))


def encode(root: dict, name: str = "") -> bytes:
    out = io.BytesIO()
    out.write(bytes([COMPOUND]))
    _write_payload(out, name)
    _write_payload(out, root)
    return out.getvalue()


def write_gzip(root: dict, name: str = "") -> bytes:
    buf = io.BytesIO()
    with gzip.GzipFile(fileobj=buf, mode="wb", mtime=0, filename="") as gz:
        gz.write(encode(root, name))
    return buf.getvalue()


# ---------------------------------------------------------------- leitura (testes e level.dat)

def _read(data: memoryview, pos: int, tag: int):
    if tag == BYTE:
        return Byte(struct.unpack_from(">b", data, pos)[0]), pos + 1
    if tag == SHORT:
        return Short(struct.unpack_from(">h", data, pos)[0]), pos + 2
    if tag == INT:
        return Int(struct.unpack_from(">i", data, pos)[0]), pos + 4
    if tag == LONG:
        return Long(struct.unpack_from(">q", data, pos)[0]), pos + 8
    if tag == FLOAT:
        return Float(struct.unpack_from(">f", data, pos)[0]), pos + 4
    if tag == DOUBLE:
        return Double(struct.unpack_from(">d", data, pos)[0]), pos + 8
    if tag == STRING:
        n = struct.unpack_from(">H", data, pos)[0]
        return bytes(data[pos + 2:pos + 2 + n]).decode("utf-8"), pos + 2 + n
    if tag == LIST:
        sub = data[pos]
        n = struct.unpack_from(">i", data, pos + 1)[0]
        pos += 5
        items = []
        for _ in range(n):
            item, pos = _read(data, pos, sub)
            items.append(item)
        return List(sub, items), pos
    if tag == COMPOUND:
        out = {}
        while True:
            t = data[pos]
            pos += 1
            if t == END:
                return out, pos
            key, pos = _read(data, pos, STRING)
            out[key], pos = _read(data, pos, t)
    if tag in (BYTE_ARRAY, INT_ARRAY, LONG_ARRAY):
        n = struct.unpack_from(">i", data, pos)[0]
        width = {BYTE_ARRAY: 1, INT_ARRAY: 4, LONG_ARRAY: 8}[tag]
        fmt = {BYTE_ARRAY: "b", INT_ARRAY: "i", LONG_ARRAY: "q"}[tag]
        vals = list(struct.unpack_from(f">{n}{fmt}", data, pos + 4))
        return Array(tag, vals), pos + 4 + n * width
    raise ValueError(f"tag NBT {tag}")


def decode_named(raw: bytes) -> tuple[str, dict]:
    if raw[:2] == b"\x1f\x8b":
        raw = gzip.decompress(raw)
    data = memoryview(raw)
    assert data[0] == COMPOUND
    name, pos = _read(data, 1, STRING)
    root, _ = _read(data, pos, COMPOUND)
    return name, root


def decode(raw: bytes) -> dict:
    return decode_named(raw)[1]
