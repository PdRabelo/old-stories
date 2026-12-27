"""O mundo de uma vitrine: a moldura (tamanho, canto, semente) e as regiões que moram nele.

Dois casos:
- **vitrine solta** (o ensaio): `mundo: {save: ...}` no vitrine.yaml. O mundo é só dela, com a moldura de sempre
  (8192 x 8192 centrado no spawn), e a semente e o id saem do nome dela;
- **mundo oficial**: `mundo: {oficial: true}`. Tudo vem de worldgen/mundo/mundo.yaml, igual para todas as regiões, e o
  pacote junta todas elas (docs/MUNDO_METODO.md, seção 3).

A moldura pode crescer para qualquer lado sem mudar o que existe: as contas são em coordenada de mundo e o hash das
regiões não a inclui. Ela só anda em passos de 8192 blocos (um quadro do raster).
"""

from __future__ import annotations

import hashlib
import pickle
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import yaml

from osw.core import seeds

RAIZ = Path(__file__).resolve().parent.parent           # worldgen/
PASTA = RAIZ / "mundo"
PARCELAS = RAIZ / "out" / "mundo"
RASTER = 16
QUADRO = 8192
FUNDO = 38


@dataclass(frozen=True)
class Moldura:
    id: str
    semente: int                # inteira, de onde saem as sementes do pacote
    x: int
    z: int
    tam_x: int
    tam_z: int
    mar: int
    fundo: int
    y_min: int
    altura: int
    oficial: bool = False
    biomas: tuple[str, ...] = ()        # além dos da campina

    @property
    def forma(self) -> tuple[int, int]:
        return self.tam_z // RASTER, self.tam_x // RASTER

    def pixel(self, x: int, z: int) -> tuple[int, int]:
        """(linha, coluna) do raster na posição de mundo (múltipla de 16)."""
        return (z - self.z) // RASTER, (x - self.x) // RASTER


class ErroMundo(ValueError):
    pass


def oficial(v) -> bool:
    return bool((v.config.get("mundo") or {}).get("oficial"))


def ler(pasta: Path | None = None) -> dict:
    arq = (pasta or PASTA) / "mundo.yaml"
    if not arq.exists():
        raise ErroMundo(f"falta {arq}")
    d = yaml.safe_load(arq.read_text(encoding="utf-8")) or {}
    m = d.get("moldura") or {}
    erros = [f"falta '{k}'" for k in ("id", "semente", "save", "regioes", "nivel_do_mar", "y_min", "altura") if k not in d]
    erros += [f"moldura: falta '{k}'" for k in ("x", "z", "tam_x", "tam_z") if k not in m]
    if not erros:
        erros += [f"moldura.{k} = {m[k]}: precisa ser múltiplo de {QUADRO}" for k in ("x", "z", "tam_x", "tam_z")
                  if int(m[k]) % QUADRO]
    if erros:
        raise ErroMundo(f"{arq.name}: " + "; ".join(erros))
    return d


def moldura(v) -> Moldura:
    c = v.config
    if oficial(v):
        d = ler()
        m = d["moldura"]
        mo = Moldura(id=str(d["id"]), semente=seeds.seed("mundo", str(d["semente"])), x=int(m["x"]), z=int(m["z"]),
                     tam_x=int(m["tam_x"]), tam_z=int(m["tam_z"]), mar=int(d["nivel_do_mar"]),
                     fundo=int(d.get("fundo_do_mar", FUNDO)), y_min=int(d["y_min"]), altura=int(d["altura"]),
                     oficial=True, biomas=tuple(d.get("biomas") or ()))
        if v.id not in d["regioes"]:
            raise ErroMundo(f"a região '{v.id}' não está em mundo.yaml (regioes: {d['regioes']})")
        o, t = c["origem_mundo"], c["tamanho"]
        if o["x"] % 512 or o["z"] % 512 or t["x"] % 512 or t["z"] % 512:
            raise ErroMundo(f"{v.id}: no mundo oficial, origem_mundo e tamanho são múltiplos de 512 (um arquivo de região)")
        if not (mo.x <= o["x"] and o["x"] + t["x"] <= mo.x + mo.tam_x and mo.z <= o["z"]
                and o["z"] + t["z"] <= mo.z + mo.tam_z):
            raise ErroMundo(f"{v.id}: a região sai da moldura do mundo; aumente a moldura em mundo.yaml")
        return mo
    return Moldura(id=f"vitrine_{v.id}", semente=seeds.seed("mesa", getattr(v, "semente", None) or v.id),
                   x=-4096, z=-4096, tam_x=8192, tam_z=8192, mar=int(c["nivel_do_mar"]), fundo=FUNDO,
                   y_min=int(c["y_min"]), altura=int(c["altura"]))


def save(v) -> Path:
    if oficial(v):
        return (PASTA / ler()["save"]).resolve()
    return (v.pasta / v.config["mundo"]["save"]).resolve()


def regioes(v) -> list[str]:
    """As vitrines que dividem o mundo com esta (ela mesma incluída)."""
    return list(ler()["regioes"]) if oficial(v) else [v.id]


def pastas(v) -> list[Path]:
    return [v.pasta.parent / r for r in regioes(v)] if oficial(v) else [v.pasta]


# ---------------------------------------------------------------- o mapa-mãe

def continente(mo: Moldura, biomas: list[str]):
    """(altura [z, x] float = primeiro ar, bioma [z, x] índice em `biomas`) do mundo inteiro, sem as regiões.

    Sai de worldgen/mundo/continente.npz: `x`, `z` (canto, múltiplos de 16), `altura` (float32), `bioma` (índices) e
    `biomas` (nomes). Fora dele, ou sem ele, é mar."""
    h = np.full(mo.forma, float(mo.fundo + 1))
    b = np.full(mo.forma, biomas.index("oldstories:mar"), dtype=np.uint8)
    arq = PASTA / "continente.npz"
    if mo.oficial and arq.exists():
        with np.load(arq, allow_pickle=False) as d:
            i0, j0 = mo.pixel(int(d["x"]), int(d["z"]))
            alt, bio, nomes = d["altura"], d["bioma"], [str(n) for n in d["biomas"]]
        falta = [n for n in nomes if n not in biomas]
        if falta:
            raise ErroMundo(f"continente.npz usa biomas fora de mundo.yaml: {falta}")
        tr = np.array([biomas.index(n) for n in nomes], dtype=np.uint8)
        colar(h, alt, i0, j0)
        colar(b, tr[bio], i0, j0)
    return h, b


def colar(grade, recorte, i0: int, j0: int) -> None:
    """Põe o recorte na grade com o canto em (i0, j0), cortando o que sair dela."""
    r, c = grade.shape
    a0, b0 = max(i0, 0), max(j0, 0)
    a1, b1 = min(i0 + recorte.shape[0], r), min(j0 + recorte.shape[1], c)
    if a1 > a0 and b1 > b0:
        grade[a0:a1, b0:b1] = recorte[a0 - i0:a1 - i0, b0 - j0:b1 - j0]


# ---------------------------------------------------------------- as parcelas (o que cada região dá ao pacote)

@dataclass
class Parcela:
    regiao: str
    x: int
    z: int
    altura: np.ndarray          # raster grosso da região (float, canto do pixel)
    bioma: np.ndarray
    biomas: list[str]
    itens: object               # osw WorldItems só com o que é dela
    templates: dict[str, bytes] = field(default_factory=dict)
    cave: object = None
    fontes: str = ""            # digest dos arquivos da vitrine quando foi montada


def digest(pasta: Path) -> str:
    """Resumo dos arquivos de dados de uma vitrine (o que muda o mundo; postos.json é saída)."""
    h = hashlib.sha1()
    for f in sorted(p for p in pasta.rglob("*") if p.is_file()):
        rel = f.relative_to(pasta).as_posix()
        if "__pycache__" in rel or rel == "postos.json" or rel.endswith(".tmp"):
            continue
        h.update(rel.encode() + b"\0" + f.read_bytes() + b"\0")
    return h.hexdigest()


def guardar(p: Parcela) -> Path:
    PARCELAS.mkdir(parents=True, exist_ok=True)
    arq = PARCELAS / f"{p.regiao}.pkl"
    tmp = arq.with_suffix(".tmp")
    tmp.write_bytes(pickle.dumps(p, protocol=5))
    tmp.replace(arq)
    return arq


def guardada(regiao: str) -> Parcela | None:
    arq = PARCELAS / f"{regiao}.pkl"
    return pickle.loads(arq.read_bytes()) if arq.exists() else None


def emendas(altura, parcelas: list[Parcela], mo: Moldura) -> list[tuple[str, str, float]]:
    """(região, lado, maior degrau em blocos) entre a borda de cada região e o pixel vizinho de fora."""
    out = []
    for p in parcelas:
        i0, j0 = mo.pixel(p.x, p.z)
        r, c = p.altura.shape
        for lado, dentro, fora in (("norte", (i0, slice(j0, j0 + c)), (i0 - 1, slice(j0, j0 + c))),
                                   ("sul", (i0 + r - 1, slice(j0, j0 + c)), (i0 + r, slice(j0, j0 + c))),
                                   ("oeste", (slice(i0, i0 + r), j0), (slice(i0, i0 + r), j0 - 1)),
                                   ("leste", (slice(i0, i0 + r), j0 + c - 1), (slice(i0, i0 + r), j0 + c))):
            k = [x for x in fora if not isinstance(x, slice)][0]
            if not 0 <= k < altura.shape[0 if isinstance(fora[1], slice) else 1]:
                continue
            out.append((p.regiao, lado, float(np.abs(altura[dentro] - altura[fora]).max())))
    return out
