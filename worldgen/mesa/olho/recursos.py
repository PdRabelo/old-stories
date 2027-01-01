"""Recursos do jogo para o olho: blockstates, modelos e texturas, lidos como o jogo lê.

Fontes, nesta ordem (a primeira que tiver o arquivo vence):
  0. as pastas `extra`, se houver (o ensaio da forja: `art/forge/out/ensaio`, com assets/ e
     oldstories_blocks.json, para ver um bloco antes de instalar);
  1. os assets do mod em src/main/resources/assets/<ns>/ (o que a forja instalou);
  2. o jar de recursos do cliente (build/moddev/artifacts/neoforge-*-client-extra-aka-minecraft-resources.jar),
     que o Gradle baixa. Só lido, nunca copiado para o repositório.
"""

from __future__ import annotations

import glob
import json
import zipfile
from functools import lru_cache
from io import BytesIO
from pathlib import Path

import numpy as np
from PIL import Image

REPO = Path(__file__).resolve().parents[3]
MOD_ASSETS = REPO / "src" / "main" / "resources" / "assets"
MOD_BLOCKS = REPO / "src" / "main" / "resources" / "oldstories_blocks.json"
ENSAIO = REPO / "art" / "forge" / "out" / "ensaio"
JAR_GLOB = str(REPO / "build/moddev/artifacts/neoforge-*-client-extra-aka-minecraft-resources.jar")


class SemRecurso(Exception):
    pass


def _ns(name: str, default="minecraft") -> tuple[str, str]:
    if ":" in name:
        a, b = name.split(":", 1)
        return a, b
    return default, name


class Recursos:
    def __init__(self, jar: str | None = None, mod_assets: Path = MOD_ASSETS, extra=()):
        jars = [jar] if jar else glob.glob(JAR_GLOB)
        if not jars:
            raise SemRecurso("jar de recursos do jogo não encontrado em build/moddev/artifacts "
                             "(rode uma vez o Gradle para baixar)")
        self.jar = zipfile.ZipFile(jars[0])
        self._nomes = set(self.jar.namelist())
        self.mod = mod_assets
        self.extra = [Path(e) for e in extra]
        self._modelos: dict[str, dict] = {}
        self._texturas: dict[str, np.ndarray] = {}
        self.luz_mod = _luz_mod(MOD_BLOCKS)
        for e in reversed(self.extra):
            self.luz_mod.update(_luz_mod(e / "oldstories_blocks.json"))
        self.movimento = _movimento(MOD_BLOCKS)          # peças com partes móveis (o fole)
        for e in reversed(self.extra):
            self.movimento.update(_movimento(e / "oldstories_blocks.json"))
        self.padrao = _padrao(MOD_BLOCKS)                # estado de quem não diz tudo (o braseiro: calor e carvão)
        for e in reversed(self.extra):
            self.padrao.update(_padrao(e / "oldstories_blocks.json"))

    # ------------------------------------------------------------ arquivos
    def ler(self, caminho: str) -> bytes | None:
        """caminho = 'assets/<ns>/...' ou 'data/<ns>/...'."""
        if caminho.startswith("assets/"):
            for raiz in (*self.extra, self.mod.parent):
                local = raiz / caminho
                if local.exists():
                    return local.read_bytes()
        if caminho in self._nomes:
            return self.jar.read(caminho)
        return None

    def json(self, caminho: str):
        raw = self.ler(caminho)
        return None if raw is None else json.loads(raw)

    # ------------------------------------------------------------ blockstate
    @lru_cache(maxsize=4096)
    def variantes(self, nome: str, props: tuple[tuple[str, str], ...]) -> tuple:
        """As partes de um estado; cada parte é a lista sorteável ((modelo, x, y, uvlock, peso), ...).
        Um blockstate `variants` dá uma parte; um `multipart`, uma por `apply` que casa. Vazio se não há
        blockstate."""
        ns, path = _ns(nome)
        bs = self.json(f"assets/{ns}/blockstates/{path}.json")
        if bs is None:
            return ()
        p = {**self.padrao.get(nome, {}), **dict(props)}
        out = []
        if "variants" in bs:
            escolhida = None
            for chave, v in bs["variants"].items():
                if _casa_variante(chave, p):
                    escolhida = v
                    break
            if escolhida is None:
                return ()
            out.append(_opcoes(escolhida))
        else:
            for parte in bs.get("multipart", []):
                if "when" not in parte or _casa_when(parte["when"], p):
                    out.append(_opcoes(parte["apply"]))
        return tuple(tuple((v["model"], v.get("x", 0), v.get("y", 0), bool(v.get("uvlock", False)),
                            int(v.get("weight", 1))) for v in parte) for parte in out)

    # ------------------------------------------------------------ modelo
    def modelo(self, nome: str) -> dict:
        """Modelo resolvido: pais aplicados, texturas resolvidas para nomes de arquivo."""
        if nome in self._modelos:
            return self._modelos[nome]
        cadeia = []
        atual = nome
        while atual:
            ns, path = _ns(atual)
            if path.startswith("builtin/"):
                cadeia.append({"builtin": path})
                break
            j = self.json(f"assets/{ns}/models/{path}.json")
            if j is None:
                raise SemRecurso(f"modelo {atual} não encontrado")
            cadeia.append(j)
            atual = j.get("parent")
        m: dict = {"textures": {}, "ambientocclusion": True}
        for j in reversed(cadeia):              # do avô para o filho: o filho sobrescreve
            for k, v in j.items():
                if k == "textures":
                    m["textures"].update(v)
                elif k == "elements":
                    m["elements"] = v
                elif k != "parent":
                    m[k] = v
        tex = {}
        for k in m["textures"]:
            alvo, n = m["textures"][k], 0
            while isinstance(alvo, str) and alvo.startswith("#") and n < 10:
                alvo, n = m["textures"].get(alvo[1:]), n + 1
            if isinstance(alvo, str) and not alvo.startswith("#"):
                tex[k] = alvo
        m["textures"] = tex
        self._modelos[nome] = m
        return m

    # ------------------------------------------------------------ textura
    def textura(self, nome: str) -> np.ndarray:
        """RGBA float 0..1 (h, w, 4). Textura animada: só o primeiro quadro. Falta: xadrez roxo."""
        if nome in self._texturas:
            return self._texturas[nome]
        ns, path = _ns(nome)
        raw = self.ler(f"assets/{ns}/textures/{path}.png")
        if raw is None:
            a = np.zeros((16, 16, 4), np.float32)
            a[..., 3] = 1
            a[::2, ::2, [0, 2]] = 1
            a[1::2, 1::2, [0, 2]] = 1
        else:
            img = Image.open(BytesIO(raw)).convert("RGBA")
            a = np.asarray(img, np.float32) / 255.0
            meta = self.json(f"assets/{ns}/textures/{path}.png.mcmeta")
            if a.shape[0] > a.shape[1] and (meta is None or "animation" in meta):
                a = a[: (meta or {}).get("animation", {}).get("height", a.shape[1])]   # quadro pode não ser quadrado
        self._texturas[nome] = a
        return a


def _opcoes(v):
    return v if isinstance(v, list) else [v]        # lista = sorteio com peso (sorteio.py escolhe pela posição)


def _casa_variante(chave: str, p: dict) -> bool:
    if chave in ("", "normal"):
        return True
    for par in chave.split(","):
        k, _, val = par.partition("=")
        if p.get(k) != val:
            return False
    return True


def _casa_when(w: dict, p: dict) -> bool:
    if "OR" in w:
        return any(_casa_when(x, p) for x in w["OR"])
    if "AND" in w:
        return all(_casa_when(x, p) for x in w["AND"])
    for k, val in w.items():
        if p.get(k) not in str(val).split("|"):
            return False
    return True


def _movimento(arquivo: Path) -> dict[str, dict]:
    if not arquivo.exists():
        return {}
    d = json.loads(arquivo.read_text(encoding="utf-8"))
    return {f"oldstories:{b['id']}": b["motion"] for b in d.get("blocks", []) if b.get("motion")}


def _padrao(arquivo: Path) -> dict[str, dict]:
    if not arquivo.exists():
        return {}
    d = json.loads(arquivo.read_text(encoding="utf-8"))
    out = {}
    for b in d.get("blocks", []):
        faces = {"face": "floor" if "floor" in b["faces"] else b["faces"][0], "facing": "north"} if b.get("faces") else {}
        if faces or b.get("state_default"):
            out[f"oldstories:{b['id']}"] = {**faces, **{k: str(v).lower() for k, v in b.get("state_default", {}).items()}}
    return out


def _luz_mod(arquivo: Path) -> dict[str, int]:
    if not arquivo.exists():
        return {}
    d = json.loads(arquivo.read_text(encoding="utf-8"))
    return {f"oldstories:{b['id']}": int(b["light"]) for b in d.get("blocks", []) if b.get("light")}
