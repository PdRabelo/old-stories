"""De uma estrutura (posição -> estado) para quads texturizados com luz, como o jogo monta a seção.

O que é fiel ao jogo:
- blockstates (variants e multipart), herança de modelos, elementos com rotação e rescale, rotação x/y do
  blockstate, uvlock (pela posição), rotação de UV da face, cullface, faces entre vidros iguais;
- a textura conectada da forja (carregador oldstories:ctm), com a mesma conta do CtmModel.java;
- tinta de bioma (planície) em grama, folhas e água;
- luz de face (topo 1,0; norte/sul 0,8; leste/oeste 0,6; baixo 0,5) e oclusão de ambiente suave nos cantos;
- luz de bloco propagada (noite), com a cor quente do lightmap.

Aproximações (marcadas na folha): baú e cama são desenhados pelo jogo em código (block entity); aqui viram
caixas com a textura certa. Placas, estandartes, cabeças, sino e vaso não são desenhados (lista `faltando`).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np
from numba import njit, prange

from . import sorteio
from .recursos import Recursos, SemRecurso

IGNORA = {"minecraft:air", "minecraft:cave_air", "minecraft:void_air", "minecraft:structure_void",
          "minecraft:jigsaw", "minecraft:barrier", "minecraft:light", "minecraft:structure_block"}

DIRS = {"down": (0, -1, 0), "up": (0, 1, 0), "north": (0, 0, -1), "south": (0, 0, 1),
        "west": (-1, 0, 0), "east": (1, 0, 0)}
NOME_DIR = {v: k for k, v in DIRS.items()}

GRAMA, FOLHA, AGUA = (0x91, 0xBD, 0x59), (0x77, 0xAB, 0x2F), (0x3F, 0x76, 0xE4)
TINTA = {
    "minecraft:birch_leaves": (0x80, 0xA7, 0x55), "minecraft:spruce_leaves": (0x61, 0x99, 0x61),
    "minecraft:lily_pad": (0x20, 0x80, 0x30), "minecraft:water": AGUA, "minecraft:water_cauldron": AGUA,
    "minecraft:redstone_wire": (0xB0, 0x10, 0x10),
    "minecraft:cherry_leaves": (0xFF, 0xFF, 0xFF),   # o modelo pede tinta, mas o jogo não registra cor para ela
}
_GRAMA_PALAVRAS = ("grass", "fern", "sugar_cane", "bush")

LUZ = {  # emissão de luz dos blocos vanilla mais comuns em construção
    "lantern": 15, "soul_lantern": 10, "torch": 14, "wall_torch": 14, "soul_torch": 10, "soul_wall_torch": 10,
    "glowstone": 15, "sea_lantern": 15, "jack_o_lantern": 15, "shroomlight": 15, "lava": 15, "fire": 15,
    "end_rod": 14, "beacon": 15, "ochre_froglight": 15, "verdant_froglight": 15, "pearlescent_froglight": 15,
    "magma_block": 3, "glow_lichen": 7, "brewing_stand": 1, "conduit": 15, "crying_obsidian": 10,
}
LUZ_SE_ACESO = {"campfire": 15, "soul_campfire": 10, "redstone_lamp": 15, "furnace": 13, "smoker": 13,
                "blast_furnace": 13, "redstone_torch": 7, "redstone_wall_torch": 7}

TRANSLUCIDO = ("stained_glass", "slime_block", "honey_block", "tinted_glass")
SEM_CULL_PROPRIO = ("glass", "ice")          # vidro ao lado do mesmo vidro não desenha a face entre eles


@dataclass
class Quad:
    P: np.ndarray            # (4, 3) em blocos
    UV: np.ndarray           # (4, 2) em px da textura
    tex: np.ndarray          # RGBA float
    cor: np.ndarray          # (4, 3) multiplicador de dia (tinta x luz de face x oclusão)
    cor_noite: np.ndarray    # (4, 3) idem, com o lightmap da noite
    translucido: bool
    brilha: bool = False


@dataclass
class Malha:
    quads: list[Quad] = field(default_factory=list)
    faltando: dict[str, int] = field(default_factory=dict)
    aproximados: dict[str, int] = field(default_factory=dict)

    def pontos(self) -> np.ndarray:
        return np.concatenate([q.P for q in self.quads]) if self.quads else np.zeros((1, 3))


# ============================================================ matrizes (em px, bloco = 0..16)

def _rx(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def _ry(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def _rz(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def rot_blockstate(x: int, y: int) -> np.ndarray:
    """BlockModelRotation: rotateYXZ(-y, -x, 0) -> Ry(-y) @ Rx(-x)."""
    return _ry(-math.radians(y)) @ _rx(-math.radians(x))


# cantos de cada face (TL, TR, BR, BL vistos de fora) como índices em (from, to): 0 = from, 1 = to
_CANTOS = {
    "north": [(1, 1, 0), (0, 1, 0), (0, 0, 0), (1, 0, 0)],
    "south": [(0, 1, 1), (1, 1, 1), (1, 0, 1), (0, 0, 1)],
    "west": [(0, 1, 0), (0, 1, 1), (0, 0, 1), (0, 0, 0)],
    "east": [(1, 1, 1), (1, 1, 0), (1, 0, 0), (1, 0, 1)],
    "up": [(0, 1, 0), (1, 1, 0), (1, 1, 1), (0, 1, 1)],
    "down": [(0, 0, 1), (1, 0, 1), (1, 0, 0), (0, 0, 0)],
}


def _cantos(f, t, face):
    ft = (f, t)
    return np.array([[ft[i][0], ft[j][1], ft[k][2]] for i, j, k in _CANTOS[face]], float)


def uv_padrao(f, t, face):
    """BlockElement.uvsByFace."""
    return {
        "down": [f[0], 16 - t[2], t[0], 16 - f[2]], "up": [f[0], f[2], t[0], t[2]],
        "north": [16 - t[0], 16 - t[1], 16 - f[0], 16 - f[1]], "south": [f[0], 16 - t[1], t[0], 16 - f[1]],
        "west": [f[2], 16 - t[1], t[2], 16 - f[1]], "east": [16 - t[2], 16 - t[1], 16 - f[2], 16 - f[1]],
    }[face]


def _uv_cantos(uv, rot):
    u0, v0, u1, v1 = uv
    c = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    k = (rot // 90) % 4
    return np.array([c[(i - k) % 4] for i in range(4)], float)


def _uv_travado(P, face):
    """uvlock: a UV sai da posição (px) na direção final da face, como se o bloco não tivesse girado."""
    x, y, z = P[:, 0], P[:, 1], P[:, 2]
    u, v = {
        "up": (x, z), "down": (x, 16 - z), "north": (16 - x, 16 - y), "south": (x, 16 - y),
        "west": (z, 16 - y), "east": (16 - z, 16 - y),
    }[face]
    return np.c_[u, v]


def _rot_elemento(P, rot):
    if not rot:
        return P
    o = np.array(rot.get("origin", [8, 8, 8]), float)
    a = math.radians(rot.get("angle", 0))
    eixo = rot.get("axis", "y")
    M = {"x": _rx, "y": _ry, "z": _rz}[eixo](a)
    Q = (P - o) @ M.T
    if rot.get("rescale"):
        k = 1 / math.cos(a) if a else 1
        esc = np.array([1.0 if eixo == "x" else k, 1.0 if eixo == "y" else k, 1.0 if eixo == "z" else k])
        Q = Q * esc
    return Q + o


def _pose_giro(mov, follow):
    """(matriz, deslocamento) de uma parte de giro a pedal na pose de repouso; a mesma conta de
    art/forge/block/motion.py (linkage e spin_matrix), com as medidas em px do bloco."""
    _, ay, az = mov["axle"]
    _, hy, hz = mov["hinge"]
    giro = math.radians(mov["rest"])
    cy, cz = ay + mov["crank"] * math.cos(giro), az - mov["crank"] * math.sin(giro)
    vy, vz, d = cy - hy, cz - hz, mov["reach"]
    k = (vy * vy + vz * vz + d * d - mov["rod"] ** 2) / (2 * d)
    fi = math.asin(k / math.hypot(vy, vz)) - math.atan2(-vz, vy)
    by, bz = hy + d * math.sin(fi), hz - d * math.cos(fi)
    psi = math.atan2(-(cz - bz), cy - by)
    de, para, ang = {"wheel": ((ay, az), (ay, az), -giro), "pedal": ((hy, hz), (hy, hz), fi),
                     "rod": ((ay - mov["rod"], az), (by, bz), -psi)}[follow]
    M = _rx(ang)
    return M, np.array([0.0, *para]) - M @ np.array([0.0, *de])


def _dir_de(v) -> str:
    v = np.round(v).astype(int)
    return NOME_DIR.get(tuple(int(c) for c in v), "up")


def sombra_face(n) -> float:
    """Luz de face do jogo para uma normal qualquer (média pelos quadrados, como o NeoForge)."""
    x, y, z = n
    return x * x * 0.6 + z * z * 0.8 + y * y * (1.0 if y > 0 else 0.5)


# ============================================================ lightmap

def _brilho(nivel: float) -> float:
    f = nivel / 15.0
    b = f / (4.0 - 3.0 * f)
    gamma = 0.5                                       # brilho "moderado" das opções
    return b * (1 - gamma) + (1 - (1 - b) ** 4) * gamma


def cor_luz_bloco(nivel: float) -> np.ndarray:
    b = _brilho(nivel)
    return np.stack([b, b * ((b * 0.6 + 0.4) * 0.6 + 0.4), b * (b * b * 0.6 + 0.4)], axis=-1)


NOITE_CEU = np.array([0.13, 0.15, 0.25])            # céu aberto à meia-noite, com lua


def cor_noite(bloco: float, ceu: float) -> np.ndarray:
    """Aceita um nível só ou uma grade deles; a cor fica no último eixo."""
    return np.clip(cor_luz_bloco(bloco) + NOITE_CEU * (np.asarray(_brilho(ceu)) / _brilho(15))[..., None], 0, 1)


# ============================================================ montagem

def _molhado(s) -> bool:
    """Água, ou bloco com água dentro: entre os dois não há superfície."""
    return s is not None and (s.name in ("minecraft:water", "minecraft:kelp", "minecraft:kelp_plant", "minecraft:seagrass",
                                         "minecraft:tall_seagrass") or s.get("waterlogged") == "true")


@njit(cache=True, parallel=True)
def _espalha_luz(g, op):
    """14 passos em que cada bloco vazado fica com o maior dos seis vizinhos menos 1, ou com o que já tinha."""
    X, Y, Z = g.shape
    for _ in range(14):
        novo = g.copy()
        mudou = np.zeros(X, np.bool_)
        for x in prange(X):
            for y in range(Y):
                for z in range(Z):
                    if op[x, y, z]:
                        continue
                    v = 0
                    if x and g[x - 1, y, z] > v: v = g[x - 1, y, z]
                    if x + 1 < X and g[x + 1, y, z] > v: v = g[x + 1, y, z]
                    if y and g[x, y - 1, z] > v: v = g[x, y - 1, z]
                    if y + 1 < Y and g[x, y + 1, z] > v: v = g[x, y + 1, z]
                    if z and g[x, y, z - 1] > v: v = g[x, y, z - 1]
                    if z + 1 < Z and g[x, y, z + 1] > v: v = g[x, y, z + 1]
                    if v - 1 > g[x, y, z]:
                        novo[x, y, z] = v - 1
                        mudou[x] = True
        g = novo
        if not mudou.any():
            break
    return g


class Montador:
    def __init__(self, rec: Recursos):
        self.rec = rec

    def montar(self, blocos: dict, com_luz=True) -> Malha:
        """blocos: {(x, y, z): State} (osw.build.template.State)."""
        self.blocos = {p: s for p, s in blocos.items() if s.name not in IGNORA}
        self.acesos = {p: int(s.get("level", 15)) for p, s in blocos.items() if s.name == "minecraft:light"}   # não se vê, mas ilumina
        self.malha = Malha()
        self._info: dict = {}
        self._moldes: dict = {}
        self._luzes: list = []
        self.opaco = {p for p, s in self.blocos.items() if self._info_de(s)["opaco"]}
        dentro = self._enterrados()
        for p, s in self.blocos.items():
            if p not in dentro:
                self._bloco(p, s)
        self._sombrear(com_luz)
        return self.malha

    def _enterrados(self) -> set:
        """Os cubos cheios com cubo cheio nos seis lados: não têm face à vista, e num morro são quase tudo."""
        if not self.opaco:
            return set()
        ps = np.array(list(self.opaco), int)
        lo = ps.min(axis=0) - 1
        g = np.zeros(tuple(ps.max(axis=0) - lo + 2), bool)
        x, y, z = (ps - lo).T
        g[x, y, z] = True
        d = g[x + 1, y, z] & g[x - 1, y, z] & g[x, y + 1, z] & g[x, y - 1, z] & g[x, y, z + 1] & g[x, y, z - 1]
        fora = set(map(tuple, ps[d].tolist()))
        agua = [p for p, s in self.blocos.items() if s.name == "minecraft:water"]            # e a água no meio da água, com água em cima
        if agua:
            ps = np.array(agua, int)
            lo = np.minimum(lo, ps.min(axis=0) - 1)
            a = np.zeros(tuple(np.maximum(ps.max(axis=0), np.array(list(self.opaco), int).max(axis=0)) - lo + 2), bool)
            x, y, z = (ps - lo).T
            a[x, y, z] = True
            cima = a[x, y + 1, z]
            a[tuple((np.array(list(self.opaco), int) - lo).T)] = True
            d = cima & a[x + 1, y, z] & a[x - 1, y, z] & a[x, y - 1, z] & a[x, y, z + 1] & a[x, y, z - 1]
            fora |= set(map(tuple, ps[d].tolist()))
        return fora

    # ---------------------------------------------------- classificação
    def _info_de(self, s):
        k = (s.name, s.props)
        if k in self._info:
            return self._info[k]
        try:
            vs = self.rec.variantes(s.name, s.props)
        except SemRecurso:
            vs = ()
        partes = []
        for parte in vs:
            ops = []
            for nome, x, y, uvl, w in parte:
                try:
                    ops.append((self.rec.modelo(nome), x, y, uvl, w))
                except SemRecurso:
                    pass
            if ops:
                partes.append(ops)
        modelos = [ops[0][:4] for ops in partes]      # a primeira opção de cada parte decide forma e luz
        curto = s.name.split(":", 1)[1]
        opaco = False
        if len(modelos) == 1 and modelos[0][0].get("loader") is None:
            els = modelos[0][0].get("elements", [])
            if (len(els) == 1 and els[0]["from"] == [0, 0, 0] and els[0]["to"] == [16, 16, 16]
                    and not els[0].get("rotation")
                    and modelos[0][0].get("render_type") in (None, "minecraft:solid")):
                texs = modelos[0][0]["textures"]
                opaco = all(self.rec.textura(texs.get(f.get("texture", "#")[1:], "")).min(axis=(0, 1))[3] > 0.99
                            for f in els[0]["faces"].values() if f.get("texture", "#")[1:] in texs)
                opaco = opaco and "glass" not in curto and "ice" != curto and "leaves" not in curto
        if modelos and modelos[0][0].get("loader") == "oldstories:ctm":
            opaco = modelos[0][0].get("render_type") in (None, "minecraft:solid")
        luz = LUZ.get(curto, 0)
        if curto in LUZ_SE_ACESO and s.get("lit") == "true":
            luz = LUZ_SE_ACESO[curto]
        if "candle" in curto and s.get("lit") == "true":
            luz = 3 * int(s.get("candles", "1"))
        luz = max(luz, self.rec.luz_mod.get(s.name, 0))
        transl = any(t in curto for t in TRANSLUCIDO) or curto in ("ice", "frosted_ice") \
            or any(m.get("render_type") == "minecraft:translucent" for m, *_ in modelos)
        info = {"modelos": modelos, "partes": partes, "opaco": opaco, "luz": luz, "translucido": transl, "curto": curto}
        self._info[k] = info
        return info

    # ---------------------------------------------------- luz (a do motor de luz, só dentro da caixa)
    def _grades(self, com_luz):
        """(canto, opaco, luz de bloco, luz do céu) em grades densas, com uma folga em volta. Fora da caixa o céu é
        aberto (15); dentro, a luz perde 1 por bloco e não atravessa opaco: 14 passos chegam no mesmo que o BFS."""
        pos = np.array([*self.blocos, *self.acesos], int)
        lo, hi = pos.min(axis=0) - (2, 2, 2), pos.max(axis=0) + (2, 3, 2)
        canto = lo - 2                                      # 2 de folga: o canto da oclusão olha até 2 blocos fora
        forma = tuple(hi - canto + 3)
        opaco = np.zeros(forma, bool)
        if self.opaco:
            opaco[tuple((np.array(list(self.opaco), int) - canto).T)] = True
        bloco, ceu = np.zeros(forma, np.int8), np.full(forma, 15, np.int8)
        if not com_luz:
            return canto, opaco, bloco, ceu
        for p, n in [*((p, self._info_de(s)["luz"]) for p, s in self.blocos.items()), *self.acesos.items()]:
            if n:
                bloco[p[0] - canto[0], p[1] - canto[1], p[2] - canto[2]] = n
        dentro = (slice(2, -2),) * 3
        op = opaco[dentro]
        tapado = np.logical_or.accumulate(op[:, ::-1], axis=1)[:, ::-1]
        ceu[dentro] = np.where(tapado, 0, 15)
        for luz in (bloco, ceu):
            luz[dentro] = _espalha_luz(np.ascontiguousarray(luz[dentro]), np.ascontiguousarray(op))
        return canto, opaco, bloco, ceu

    def _sombrear(self, com_luz):
        """A cor de dia e de noite por vértice de todos os quads de uma vez (oclusão, luz de face, lightmap)."""
        if not self._luzes:
            return
        pos, P, n, base, sombra, ao, brilha = (np.array(c) for c in zip(*self._luzes))
        canto, opaco, lbloco, lceu = self._grades(com_luz)
        N = len(pos)
        ii = np.arange(N)
        k = np.where(sombra, n[:, 0] ** 2 * 0.6 + n[:, 2] ** 2 * 0.8 + n[:, 1] ** 2 * np.where(n[:, 1] > 0, 1.0, 0.5), 1.0)
        eixo = np.argmax(np.abs(n), axis=1)
        ne = n[ii, eixo]
        alinhada = np.abs(ne) > 0.99
        plano = P[ii, 0, eixo]
        na_borda = alinhada & ((np.abs(plano) < 1e-6) | (np.abs(plano - 16) < 1e-6)) & ((ne > 0) == (plano > 8))
        frente = pos - canto
        frente[ii, eixo] += np.where(na_borda, np.where(ne > 0, 1, -1), 0)
        outros = np.array([[1, 2], [0, 2], [0, 1]])[eixo]
        suave = alinhada & ao
        dia, noite = np.empty((N, 4, 3)), np.empty((N, 4, 3))

        def em(grade, c):
            return grade[c[:, 0], c[:, 1], c[:, 2]]

        b0, c0 = em(lbloco, frente).astype(float), em(lceu, frente).astype(float)
        for v in range(4):
            lado = np.where(P[:, v] > 8 + 1e-6, 1, np.where(P[:, v] < 8 - 1e-6, -1, 0))
            c1, c2 = frente.copy(), frente.copy()
            c1[ii, outros[:, 0]] += lado[ii, outros[:, 0]]
            c2[ii, outros[:, 1]] += lado[ii, outros[:, 1]]
            cc = c1 + c2 - frente
            o1, o2, oc = em(opaco, c1), em(opaco, c2), em(opaco, cc)
            soma = sum(np.where(o, 0.2, 1.0) for o in (o1, o2, oc | (o1 & o2)))
            occ = np.where(suave, (1.0 + soma) / 4.0, 1.0)
            conta = 1.0 + ~o1 + ~o2 + ~oc
            media = [(x0 + sum(np.where(o, 0, em(g, c)) for o, c in ((o1, c1), (o2, c2), (oc, cc)))) / conta
                     for x0, g in ((b0, lbloco), (c0, lceu))]
            lb, lc = np.where(suave, media[0], b0), np.where(suave, media[1], c0)
            dia[:, v] = base * (k * occ)[:, None]
            noite[:, v] = np.where(brilha[:, None], base * k[:, None], dia[:, v] * cor_noite(lb, lc))
        for q, d, e in zip(self.malha.quads, dia, noite):
            q.cor, q.cor_noite = d, e

    # ---------------------------------------------------- um bloco
    def _bloco(self, pos, s):
        info = self._info_de(s)
        curto = info["curto"]
        if curto in ("water", "lava"):
            return self._fluido(pos, s, curto)
        if _molhado(s):
            self._fluido(pos, s, "water")                       # a água que está dentro do bloco alagado
        if curto.endswith("chest") and curto != "chest_minecart":
            return self._bau(pos, s, curto)
        if curto.endswith("_bed"):
            return self._cama(pos, s, curto)
        modelos = info["modelos"]
        if not modelos or all("elements" not in m and m.get("loader") != "oldstories:ctm" for m, *_ in modelos):
            self.malha.faltando[s.name] = self.malha.faltando.get(s.name, 0) + 1
            return
        for ops in info["partes"]:
            m, x, y, uvl, _ = ops[sorteio.indice(*pos, [o[4] for o in ops])] if len(ops) > 1 else ops[0]
            if m.get("loader") == "oldstories:ctm":
                self._ctm(pos, s, m, info)
            else:
                self._modelo(pos, s, m, x, y, uvl, info)
        if s.name in self.rec.movimento and info["partes"]:
            self._partes_moveis(pos, s, info)

    def _partes_moveis(self, pos, s, info):
        """As partes móveis não estão no blockstate (o jogo as desenha à parte): entram na pose de repouso,
        giradas na charneira e com o mesmo giro em Y do corpo."""
        mov = self.rec.movimento[s.name]
        _, x, y, _, _ = info["partes"][0][0]
        for parte in mov["parts"]:
            m = self.rec.modelo(parte["model"])
            if mov.get("type") == "spin":                  # giro a pedal: a pose entra depois do giro do elemento
                pose = _pose_giro(mov, parte["follow"])
                els = [{**el, "pose": pose} for el in m.get("elements", [])]
                self._modelo(pos, s, {**m, "elements": els}, x, y, False, info, molde=False)
                continue
            giro = {"origin": mov["pivot"], "axis": "x", "angle": -mov["rest"] * parte["frac"]}
            els = [{**el, "rotation": giro} for el in m.get("elements", [])]   # as partes vêm sem rotação própria
            self._modelo(pos, s, {**m, "elements": els}, x, y, False, info, molde=False)

    def _cull(self, pos, s, direcao: str, info) -> bool:
        d = DIRS[direcao]
        q = (pos[0] + d[0], pos[1] + d[1], pos[2] + d[2])
        if q in self.opaco:
            return True
        o = self.blocos.get(q)
        if o is not None and o.name == s.name and any(k in info["curto"] for k in SEM_CULL_PROPRIO) \
                and "pane" not in info["curto"]:
            return True
        return False

    def _modelo(self, pos, s, m, rx, ry, uvlock, info, molde=True):
        """As faces do modelo já giradas valem para todo bloco igual; por posição só mudam o corte e a luz."""
        k = (id(m), rx, ry, uvlock)
        faces = self._moldes.get(k) if molde else None
        if faces is None:
            faces = list(self._faces(m, rx, ry, uvlock))
            if molde:
                self._moldes[k] = faces
        ao = m.get("ambientocclusion", True)
        for cf, P, UV, tex, n, tinge, sombra, brilha in faces:
            if cf and self._cull(pos, s, cf, info):
                continue
            self._emite(pos, P, UV, tex, n, self._tinta(s.name) if tinge else None, sombra=sombra, ao=ao,
                        transl=info["translucido"], brilha=brilha or info["luz"] >= 15)

    def _faces(self, m, rx, ry, uvlock):
        R = rot_blockstate(rx, ry)
        texs = m["textures"]
        for el in m.get("elements", []):
            f, t = el["from"], el["to"]
            brilha = el.get("neoforge_data", {}).get("block_light", 0) >= 15 or el.get("light_emission", 0) >= 15
            for face, fd in el.get("faces", {}).items():
                cf = fd.get("cullface")
                ref = fd.get("texture", "")
                nome_tex = texs.get(ref[1:]) if ref.startswith("#") else texs.get(ref, ref)          # o heavy_core do vanilla refere a chave sem o #
                if not nome_tex:
                    continue
                tex = self.rec.textura(nome_tex)
                P = _rot_elemento(_cantos(f, t, face), el.get("rotation"))
                if "pose" in el:                           # parte móvel: (matriz 3x3, deslocamento) em px
                    P = P @ el["pose"][0].T + el["pose"][1]
                P = (P - 8) @ R.T + 8
                n = np.cross(P[3] - P[0], P[1] - P[0])
                nn = np.linalg.norm(n)
                if nn < 1e-9:
                    continue
                n = n / nn
                face_final = _dir_de(n) if max(abs(n)) > 0.99 else None
                if uvlock and face_final and (rx or ry):
                    UV = _uv_travado(P, face_final)
                else:
                    UV = _uv_cantos(fd.get("uv") or uv_padrao(f, t, face), fd.get("rotation", 0))
                UV = UV * np.array([tex.shape[1] / 16.0, tex.shape[0] / 16.0])
                yield (_dir_de(R @ np.array(DIRS[cf], float)) if cf else None, P, UV, tex, n, "tintindex" in fd,
                       el.get("shade", True), brilha)

    def _tinta(self, nome):
        if nome in TINTA:
            return TINTA[nome]
        if any(k in nome for k in _GRAMA_PALAVRAS):
            return GRAMA
        return FOLHA

    def _emite(self, pos, P, UV, tex, n, tinta, sombra=True, ao=True, transl=False, brilha=False):
        """P em px dentro do bloco (0..16). A cor por vértice sai toda junta no fim, em `_sombrear`."""
        base = (1.0, 1.0, 1.0) if tinta is None else (tinta[0] / 255.0, tinta[1] / 255.0, tinta[2] / 255.0)
        self._luzes.append((pos, P, n, base, bool(sombra), bool(ao), bool(brilha)))
        self.malha.quads.append(Quad(P / 16.0 + pos, UV.astype(float), tex, None, None, transl, brilha))

    # ---------------------------------------------------- textura conectada (CtmModel.java)
    _R = {"down": (1, 0, 0), "up": (1, 0, 0), "north": (-1, 0, 0), "south": (1, 0, 0), "west": (0, 0, 1),
          "east": (0, 0, -1)}
    _U = {"down": (0, 0, 1), "up": (0, 0, -1), "north": (0, 1, 0), "south": (0, 1, 0), "west": (0, 1, 0),
          "east": (0, 1, 0)}

    def _ctm(self, pos, s, m, info):
        for face, d in DIRS.items():
            if self._cull(pos, s, face, info):
                continue
            r, u = self._R[face], self._U[face]
            mask = 0
            for a, b, bit in ((-1, 1, 1), (0, 1, 2), (1, 1, 4), (-1, 0, 8), (1, 0, 16), (-1, -1, 32),
                              (0, -1, 64), (1, -1, 128)):
                q = tuple(pos[i] + a * r[i] + b * u[i] for i in range(3))
                o = self.blocos.get(q)
                if o is not None and o.name == s.name:
                    mask |= bit
            dr = sum(pos[i] * r[i] for i in range(3))
            du = sum(pos[i] * u[i] for i in range(3))
            for layer in m.get("layers", []):
                self._ctm_layer(pos, face, layer, m, mask, dr, du, info)

    def _ctm_layer(self, pos, face, layer, m, mask, dr, du, info):
        def tex_de(ref):
            return self.rec.textura(m["textures"].get(ref[1:], "") if ref.startswith("#") else m["textures"].get(ref, ref))

        n_, m_ = (layer.get("size") or [1, 1])[:2]
        sozinho = (mask & (8 | 16 | 2 | 64)) == 0
        quads = []                                   # (u0, v0, u1, v1 na face; tu0, tv0, tu1, tv1 em 0..16; tex)
        if layer["type"] == "pattern":
            tex = tex_de(layer["texture"])
            if "isolated" in layer and sozinho:
                quads.append((0, 0, 16, 16, 0, 0, 16, 16, tex_de(layer["isolated"])))
            else:
                i, j = dr % n_, (-du) % m_
                quads.append((0, 0, 16, 16, 16 * i / n_, 16 * j / m_, 16 * (i + 1) / n_, 16 * (j + 1) / m_, tex))
        elif layer["type"] == "composed":
            tex = tex_de(layer["texture"])
            pecas = n_ * m_
            linhas = pecas + (1 if layer.get("isolated") else 0)
            p = pecas if (layer.get("isolated") and sozinho) else ((-du) % m_) * n_ + (dr % n_)
            for q in range(4):
                u0, v0 = 8 * (q & 1), 8 * (q >> 1)
                t = _tipo_conexao(mask, q)
                tu0 = (16 * t + u0) * 16 / 80
                tv0 = (16 * p + v0) * 16 / (16 * linhas)
                quads.append((u0, v0, u0 + 8, v0 + 8, tu0, tv0, tu0 + 8 * 16 / 80, tv0 + 8 * 16 / (16 * linhas), tex))
        else:
            texs = [tex_de(r) for r in layer["textures"]]
            for q in range(4):
                u0, v0 = 8 * (q & 1), 8 * (q >> 1)
                quads.append((u0, v0, u0 + 8, v0 + 8, u0, v0, u0 + 8, v0 + 8, texs[_tipo_conexao(mask, q)]))
        n = np.array(DIRS[face], float)
        for u0, v0, u1, v1, tu0, tv0, tu1, tv1, tex in quads:
            f, t = _face_para_caixa(face, u0, v0, u1, v1)
            P = _cantos(f, t, face)
            UV = _uv_cantos([tu0, tv0, tu1, tv1], 0) * np.array([tex.shape[1] / 16.0, tex.shape[0] / 16.0])
            self._emite(pos, P, UV, tex, n, None, transl=info["translucido"], brilha=info["luz"] >= 15)

    # ---------------------------------------------------- especiais
    def _fluido(self, pos, s, curto):
        lava = curto == "lava"
        mesmo = (lambda o: o is not None and o.name == "minecraft:lava") if lava else _molhado
        h = 16 if mesmo(self.blocos.get((pos[0], pos[1] + 1, pos[2]))) else 14.2
        tex = self.rec.textura(f"minecraft:block/{curto}_still")
        for face, d in DIRS.items():
            q = (pos[0] + d[0], pos[1] + d[1], pos[2] + d[2])
            if q in self.opaco or mesmo(self.blocos.get(q)):
                continue
            f, t = [0, 0, 0], [16, h, 16]
            P = _cantos(f, t, face)
            UV = _uv_cantos(uv_padrao(f, t, face), 0) * (tex.shape[1] / 16.0)
            self._emite(pos, P, UV, tex, np.array(d, float), None if lava else AGUA,
                        transl=not lava, brilha=lava)

    def _aprox(self, nome):
        self.malha.aproximados[nome] = self.malha.aproximados.get(nome, 0) + 1

    def _caixas(self, pos, s, caixas, textura, ry):
        """caixas: [(from, to, {face: uv em px da textura 64x64}, rotação de uv por face)]"""
        tex = self.rec.textura(textura)
        R = rot_blockstate(0, ry)
        esc = np.array([tex.shape[1] / 64.0, tex.shape[0] / 64.0])
        for f, t, faces in caixas:
            for face, (uv, rot) in faces.items():
                P = (_cantos(f, t, face) - 8) @ R.T + 8
                n = R @ np.array(DIRS[face], float)
                cf = _dir_de(n)
                borda = {"down": f[1] == 0, "up": t[1] == 16, "north": f[2] == 0, "south": t[2] == 16,
                         "west": f[0] == 0, "east": t[0] == 16}[face]
                if borda and self._cull(pos, s, cf, {"curto": ""}):
                    continue
                UV = _uv_cantos(uv, rot) * esc
                self._emite(pos, P, UV, tex, n, None)

    def _bau(self, pos, s, curto):
        self._aprox(s.name)
        nome = {"trapped_chest": "trapped", "ender_chest": "ender"}.get(curto, "normal")
        ry = {"north": 0, "east": 90, "south": 180, "west": 270}.get(s.get("facing", "north"), 0)
        tampa_lado = ([14, 14, 28, 19], 0)
        base_lado = ([14, 33, 28, 43], 0)
        caixas = [
            ([1, 0, 1], [15, 10, 15], {k: base_lado for k in ("north", "south", "east", "west")}
             | {"down": ([28, 19, 42, 33], 0)}),
            ([1, 10, 1], [15, 14, 15], {k: tampa_lado for k in ("north", "south", "east", "west")}
             | {"up": ([14, 0, 28, 14], 0)}),
            ([7, 7, 0], [9, 11, 1], {"north": ([1, 1, 3, 5], 0), "east": ([0, 1, 1, 5], 0),
                                     "west": ([3, 1, 4, 5], 0), "up": ([1, 0, 3, 1], 0)}),
        ]
        self._caixas(pos, s, caixas, f"minecraft:entity/chest/{nome}", ry)

    def _cama(self, pos, s, curto):
        self._aprox(s.name)
        cor = curto[: -len("_bed")]
        cabeca = s.get("part", "head") == "head"
        ry = {"north": 0, "east": 90, "south": 180, "west": 270}.get(s.get("facing", "north"), 0)
        topo = [6, 6, 22, 22] if cabeca else [6, 28, 22, 44]
        lado = [0, 6, 6, 22] if cabeca else [0, 28, 6, 44]
        ponta = [6, 0, 22, 6] if cabeca else [22, 22, 38, 28]
        faces = {"up": (topo, 0), "west": (lado, 90), "east": (lado, 270)}
        faces["north" if cabeca else "south"] = (ponta, 0)
        pe = {"north": ([50, 3, 53, 6], 0), "south": ([50, 3, 53, 6], 0), "east": ([50, 3, 53, 6], 0),
              "west": ([50, 3, 53, 6], 0)}
        z_pe = 0 if cabeca else 13
        caixas = [([0, 3, 0], [16, 9, 16], faces),
                  ([0, 0, z_pe], [3, 3, z_pe + 3], pe), ([13, 0, z_pe], [16, 3, z_pe + 3], pe)]
        self._caixas(pos, s, caixas, f"minecraft:entity/bed/{cor}", ry)


def _tipo_conexao(mask, q):
    direita, baixo = (q & 1) == 1, (q >> 1) == 1
    a = (mask & (16 if direita else 8)) != 0
    b = (mask & (64 if baixo else 2)) != 0
    c = (mask & ((128 if baixo else 4) if direita else (32 if baixo else 1))) != 0
    return (4 if c else 3) if (a and b) else 1 if a else 2 if b else 0


def _face_para_caixa(face, u0, v0, u1, v1):
    """Inversa de uvsByFace (CtmModel.quad): retângulo da face -> (from, to) em px."""
    return {
        "down": ([u0, 0, 16 - v1], [u1, 0, 16 - v0]), "up": ([u0, 16, v0], [u1, 16, v1]),
        "north": ([16 - u1, 16 - v1, 0], [16 - u0, 16 - v0, 0]), "south": ([u0, 16 - v1, 16], [u1, 16 - v0, 16]),
        "west": ([0, 16 - v1, u0], [0, 16 - v0, u1]), "east": ([16, 16 - v1, 16 - u1], [16, 16 - v0, 16 - u0]),
    }[face]
