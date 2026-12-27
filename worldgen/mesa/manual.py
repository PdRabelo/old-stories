"""A camada manual: o que alguém construiu, tirou ou mudou à mão no jogo, guardado no git (docs/MUNDO_METODO.md, 4).

Cada unidade são dois arquivos em vitrines/<id>/manual/:
- `<nome>.nbt`: um template do jogo só com os blocos que mudaram (bloco tirado = ar), os dados deles (baú, placa) e as
  decorações (quadro, moldura, suporte de armadura), mais a posição no mundo e a altura do chão embaixo na hora em que
  foi recolhida;
- `<nome>.yaml`: o que é, para gente ler, e `chao`: o que fazer se o terreno embaixo mudar (`avisar`, `manter`,
  `acompanhar`).

Quem escreve é o `mesa recolher`. No pacote elas são as últimas peças, com `manual: true`, e ganham de tudo.
Para jogar uma fora: apague os dois arquivos.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import yaml

from osw.build.template import State
from osw.core import nbt
from osw.core.items import Piece

MODOS_CHAO = ("avisar", "manter", "acompanhar")
SEM_CHAO = -(10 ** 6)
AR = State("minecraft:air")


class ChaoMudou(ValueError):
    pass


@dataclass
class Unidade:
    nome: str
    blocos: dict[tuple[int, int, int], State] = field(default_factory=dict)     # posição de mundo -> estado
    dados: dict[tuple[int, int, int], dict] = field(default_factory=dict)       # posição de mundo -> NBT do bloco
    entidades: list[dict] = field(default_factory=list)                         # NBT inteiro, com Pos de mundo
    chao: dict[tuple[int, int], int] = field(default_factory=dict)              # coluna -> y do bloco do chão
    info: dict = field(default_factory=dict)                                    # o .yaml

    def chunks(self) -> set[tuple[int, int]]:
        return {(x >> 4, z >> 4) for x, _, z in self.blocos} | {chunk_da_entidade(e) for e in self.entidades}

    def caixa(self):
        ps = list(self.blocos) + [tuple(int(np.floor(c)) for c in pos_da_entidade(e)) for e in self.entidades]
        a = np.array(ps)
        return tuple(int(v) for v in a.min(axis=0)), tuple(int(v) for v in a.max(axis=0))

    def vazia(self) -> bool:
        return not self.blocos and not self.entidades


def pos_da_entidade(e: dict) -> tuple[float, float, float]:
    return tuple(p.value for p in e["Pos"].items)


def chunk_da_entidade(e: dict) -> tuple[int, int]:
    x, _, z = pos_da_entidade(e)
    return int(np.floor(x)) >> 4, int(np.floor(z)) >> 4


# ---------------------------------------------------------------- arquivo

def pasta(vitrine: Path) -> Path:
    return Path(vitrine) / "manual"


def _subir(e: dict, dy: int) -> dict:
    """A entidade `dy` blocos mais alta (a posição e, no quadro e na moldura, o bloco em que está presa)."""
    if not dy:
        return e
    x, y, z = pos_da_entidade(e)
    e = {**e, "Pos": nbt.List(nbt.DOUBLE, [nbt.Double(x), nbt.Double(y + dy), nbt.Double(z)])}
    if "TileY" in e:
        e["TileY"] = nbt.Int(e["TileY"].value + dy)
    return e


def para_nbt(u: Unidade, data_version: int, dy: int = 0) -> tuple[bytes, tuple, tuple]:
    """(template gzip, canto no mundo, tamanho)."""
    (x0, y0, z0), (x1, y1, z1) = u.caixa()
    paleta, indice, blocos = [], {}, []
    for (x, y, z) in sorted(u.blocos, key=lambda p: (p[1], p[2], p[0])):
        s = u.blocos[(x, y, z)]
        if s not in indice:
            indice[s] = len(paleta)
            paleta.append({"Name": s.name, **({"Properties": dict(s.props)} if s.props else {})})
        b = {"pos": nbt.List(nbt.INT, [nbt.Int(x - x0), nbt.Int(y - y0), nbt.Int(z - z0)]), "state": nbt.Int(indice[s])}
        if (x, y, z) in u.dados:
            b["nbt"] = u.dados[(x, y, z)]
        blocos.append(b)
    ents = []
    for e in u.entidades:
        ex, ey, ez = pos_da_entidade(e)
        # nos presos a um bloco, o que diz em que chunk ele nasce é o bloco em que estão
        bx, by, bz = ((e["TileX"].value, e["TileY"].value, e["TileZ"].value) if "TileX" in e
                      else (int(np.floor(ex)), int(np.floor(ey)), int(np.floor(ez))))
        ents.append({"pos": nbt.List(nbt.DOUBLE, [nbt.Double(ex - x0), nbt.Double(ey - y0), nbt.Double(ez - z0)]),
                     "blockPos": nbt.List(nbt.INT, [nbt.Int(bx - x0), nbt.Int(by - y0), nbt.Int(bz - z0)]),
                     "nbt": _subir(e, dy)})
    tam = (x1 - x0 + 1, y1 - y0 + 1, z1 - z0 + 1)
    raiz = {"DataVersion": nbt.Int(data_version), "size": nbt.List(nbt.INT, [nbt.Int(v) for v in tam]),
            "palette": nbt.List(nbt.COMPOUND, paleta), "blocks": nbt.List(nbt.COMPOUND, blocos),
            "entities": nbt.List(nbt.COMPOUND, ents),
            "os_origem": nbt.Array(nbt.INT_ARRAY, [x0, y0, z0]),
            "os_chao": nbt.Array(nbt.INT_ARRAY, [v for (x, z), y in sorted(u.chao.items()) for v in (x, z, y)])}
    return nbt.write_gzip(raiz), (x0, y0 + dy, z0), tam


def gravar(u: Unidade, vitrine: Path, data_version: int) -> Path:
    p = pasta(vitrine)
    p.mkdir(parents=True, exist_ok=True)
    dados, _, _ = para_nbt(u, data_version)
    (a, b) = u.caixa()
    tirados = sum(1 for s in u.blocos.values() if s == AR)
    info = {"nome": u.nome, "o_que_e": u.info.get("o_que_e", ""), "chao": u.info.get("chao", "avisar"),
            "recolhida_em": u.info.get("recolhida_em", ""),
            "de": list(a), "ate": list(b),
            "blocos": {"postos_ou_mudados": len(u.blocos) - tirados, "tirados": tirados, "com_dados": len(u.dados)},
            "decoracoes": len(u.entidades)}
    (p / f"{u.nome}.nbt").write_bytes(dados)
    (p / f"{u.nome}.yaml").write_text(
        "# Feito à mão no jogo e guardado pelo `mesa recolher`. Pode editar `o_que_e` e `chao` (avisar, manter,\n"
        "# acompanhar: o que fazer se o terreno embaixo mudar). Para jogar fora, apague este arquivo e o .nbt.\n"
        + yaml.safe_dump(info, allow_unicode=True, sort_keys=False), encoding="utf-8")
    return p / f"{u.nome}.nbt"


def ler(arq: Path) -> Unidade:
    r = nbt.decode(arq.read_bytes())
    x0, y0, z0 = r["os_origem"].values
    pal = [State.of(e["Name"], **e.get("Properties", {})) for e in r["palette"].items]
    u = Unidade(arq.stem)
    for b in r["blocks"].items:
        px, py, pz = (v.value for v in b["pos"].items)
        k = (px + x0, py + y0, pz + z0)
        u.blocos[k] = pal[b["state"].value]
        if "nbt" in b:
            u.dados[k] = b["nbt"]
    u.entidades = [e["nbt"] for e in r["entities"].items]
    ch = r["os_chao"].values
    u.chao = {(ch[i], ch[i + 1]): ch[i + 2] for i in range(0, len(ch), 3)}
    y = arq.with_suffix(".yaml")
    u.info = (yaml.safe_load(y.read_text(encoding="utf-8")) or {}) if y.exists() else {}
    modo = u.info.get("chao", "avisar")
    if modo not in MODOS_CHAO:
        raise ValueError(f"{y.name}: chao '{modo}' não é um de {MODOS_CHAO}")
    return u


def unidades(vitrine: Path) -> list[Unidade]:
    return [ler(f) for f in sorted(pasta(vitrine).glob("*.nbt"))]


def digest(vitrines: list[Path]) -> str:
    h = hashlib.sha1()
    for v in vitrines:
        for f in sorted(pasta(v).glob("*.*")):
            h.update(f"{v.name}/{f.name}\0".encode() + f.read_bytes())
    return h.hexdigest()


# ---------------------------------------------------------------- o pacote

def _desnivel(u: Unidade, t) -> tuple[int, float, int]:
    """(mediana, fração das colunas que mudaram, maior mudança) do chão embaixo, do dia em que foi recolhida para
    agora."""
    ox, oz = t.origem
    tx, tz = t.tamanho
    d = []
    for (x, z), y in u.chao.items():
        i, j = z - oz, x - ox
        if y != SEM_CHAO and 0 <= i < tz and 0 <= j < tx:
            d.append(int(np.ceil(t.h[i, j] - 0.5)) - 1 - y)
    if not d:
        return 0, 0.0, 0
    a = np.array(d)
    return int(np.median(a)), float((a != 0).mean()), int(np.abs(a).max())


def pecas(t, data_version: int):
    """(peças, templates) da camada manual da vitrine de `t`. Levanta ChaoMudou se o terreno mudou debaixo de uma
    unidade que pede para avisar."""
    v = t.vitrine
    ps, ts, presas = [], {}, []
    for u in unidades(v.pasta):
        med, fracao, maior = _desnivel(u, t)
        modo = u.info.get("chao", "avisar")
        dy = med if modo == "acompanhar" else 0
        if modo == "avisar" and (fracao > 0.1 or maior >= 3):
            presas.append(f"  {u.nome}: o chão mudou em {fracao:.0%} das colunas (mediana {med:+d}, maior {maior})")
        dados, canto, tam = para_nbt(u, data_version, dy)
        nome = f"mesa/{v.id}/manual/{u.nome}"
        ts[nome] = dados
        ps.append(Piece(id=nome, template=nome, pos=canto, size=tam, reserve=False, manual=True))
    if presas:
        raise ChaoMudou("o terreno mudou debaixo do que foi feito à mão:\n" + "\n".join(presas)
                        + f"\nEm {pasta(v.pasta)}/<nome>.yaml, escolha chao: manter (fica na altura em que estava) ou "
                          "acompanhar (sobe e desce junto), ou apague a unidade")
    return ps, ts
