"""Prévia comum das skills corporais: a skill declara a cena (quem anda, quem leva, que efeito toca em que tick) e este
módulo desenha o jogador com a arma de verdade na mão, os mobs, a parede, os efeitos, os sons, o vídeo e a página.

    from ..cena import Cena, Mob, ARMAS, render, pagina

    def cena(forma):                                    # forma: chave de ARMAS
        c = Cena("shield_bash", forma, total=50, golpes=[(LEAD, anim)], anda=lambda t: (x, y, 0), ...)
        c.efeito(fx, tick, origem)                      # quantos quiser, nos ticks do vídeo (LEAD = tick 0 da skill)
        return c

Espaço dos efeitos: +X frente, +Y cima, +Z direita (blocos). Todos os ticks da `Cena` são do vídeo: some `LEAD`.
Nada é escrito no mod. A Investida, o Golpe Esmagador e o Brado têm a prévia própria, de antes deste módulo.
"""
from __future__ import annotations

import copy
import html
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, field
from typing import Callable

import numpy as np
from PIL import Image, ImageDraw

from ..fx.preview import FONT, Cam
from ..fx.v2 import sim, textures
from ..fx.v2.onmob import _our_sounds
from ..fx.v2.preview import Painter
from ..fx.v2.sprites import Sprites
from ..sound import bank, mix
from . import golpe as G
from . import previa as P
from . import rig
from .brado import _escudo
from .esmagador import LADO, TOPO, _arma, _instalados
from .esmagador import _colunas as _do_chao
from .investida import TO_FX, _corpos, _do_mod

LEAD, GROUND = 5, "#7d6a48"
DUPLA = {"d": ("iron_sword", 0.62), "e": ("iron_sword", 0.62)}
#: forma -> (nome, modelo da forja, itens das duas mãos ou None, família do rastro e do acerto, escudo na outra mão)
ARMAS = {
    "espada": ("Espada", "steel_short_sword", None, "sword", False),
    "espadao": ("Espadão", "iron_greatsword", None, "greatsword", False),
    "machado": ("Machado", "iron_war_axe", None, "axe", False),
    "maca": ("Maça", "iron_mace", None, "mace", False),
    "lanca": ("Lança", "iron_spear", None, "spear", False),
    "adaga": ("Adaga", "iron_dagger", None, "dagger", False),
    "adagas": ("Adagas duplas", "iron_dagger", DUPLA, "dagger", False),
    "katar": ("Katar", "iron_katar", DUPLA, "katar", False),
    "escudo": ("Espada e escudo", "steel_short_sword", None, "sword", True),
    "machado_escudo": ("Machado e escudo", "iron_war_axe", None, "axe", True),
    "maca_escudo": ("Maça e escudo", "iron_mace", None, "mace", True),
    "lanca_escudo": ("Lança e escudo", "iron_spear", None, "spear", True),
    "adaga_escudo": ("Adaga e escudo", "iron_dagger", None, "dagger", True),
}
#: as nove da regra do projeto (skill de arma) e as cinco de quem exige escudo
NOVE = ("espada", "espadao", "machado", "maca", "lanca", "adaga", "adagas", "katar", "escudo")
COM_ESCUDO = ("escudo", "machado_escudo", "maca_escudo", "lanca_escudo", "adaga_escudo")


@dataclass
class Mob:
    """Um boneco. `pos(t)` = onde ele está no tick `t` (padrão: parado em x, z); `giro(t)` = (guinada, arfagem, rolagem)
    em graus, com guinada 180 = de frente para o jogador; `leva` = ticks em que pisca de vermelho; `escala` = porte."""
    x: float
    z: float = 0.0
    pos: Callable | None = None
    giro: Callable | None = None
    leva: tuple = ()
    escala: float = 1.0
    fora: bool = False              # azulado: está fora da área e não leva

    def onde(self, t):
        return np.asarray(self.pos(t) if self.pos else (self.x, 0.0, self.z), float)

    def matriz(self, t):
        y, p, r = self.giro(t) if self.giro else (180.0, 0.0, 0.0)
        a, b, c = np.radians((y, p, r))
        Y = np.array([[np.cos(a), 0, -np.sin(a)], [0, 1, 0], [np.sin(a), 0, np.cos(a)]])
        Z = np.array([[np.cos(b), -np.sin(b), 0], [np.sin(b), np.cos(b), 0], [0, 0, 1]])
        X = np.array([[1, 0, 0], [0, np.cos(c), -np.sin(c)], [0, np.sin(c), np.cos(c)]])
        return Y @ Z @ X @ TO_FX * self.escala


@dataclass
class Cena:
    skill: str                      # id: acha os sons do build e as texturas do módulo
    forma: str
    total: int                      # quadros do vídeo
    golpes: list                    # [(tick em que começa, Golpe)], em ordem; o último segura a pose final
    anda: Callable = lambda t: (0.0, 0.0, 0.0)
    gira: Callable = lambda t: 0.0  # guinada do jogador em graus (a câmera do jogador, quando a skill deixa mirar)
    mobs: list = field(default_factory=list)
    paredes: list = field(default_factory=list)     # [(x0, y0, z0, x1, y1, z1)] em blocos
    area: list | None = None        # [(x, z)] o contorno da área de jogo, em vermelho na câmera lenta
    fases: list = field(default_factory=list)       # [(tick, nome)]
    picks: list | None = None       # os 8 ticks da folha parada
    lento: tuple | None = None      # (de, até) da câmera lenta
    centro: tuple = (1.8, 0.35, 0.0)
    vista: tuple = (20, 20)         # guinada e inclinação da câmera
    ppb: float = 90
    size: tuple = (900, 440)
    nome: str | None = None
    extra_sons: list = field(default_factory=list)  # [(tick, som, volume, tom, None)]
    tinta: Callable | None = None   # t -> None ou (r, g, b): o corpo do jogador
    chao: bool = True               # o que está abaixo do chão some
    veu: Callable | None = None     # t -> None ou (r, g, b): multiplica a pele do jogador (o tinto de um estado), sem mexer na arma
    placas: Callable | None = None  # t -> [(cantos, uv, normal, textura)]: o que está colado numa parede (a rachadura), com profundidade
    noite: tuple | None = None      # (r, g, b): a luz do lugar. O que tem `bright`, `emissive` ou soma não escurece
    arquivo: str | None = None      # nome dos arquivos de saída (padrão: a forma)
    terra_noite: bool = False       # de noite, as colunas e os torrões do chão também escurecem (no jogo é sempre assim)
    fx: list = field(default_factory=list)

    def __post_init__(self):
        rotulo, self.modelo, self.itens, self.fam, self.escudo = ARMAS[self.forma]
        self.nome = self.nome or rotulo
        P.configurar(self.itens)
        self._anims = [(t, g, g.exportar()) for t, g in self.golpes]
        self._mats = {}

    # ---------------------------------------------------------------------------------------- o corpo
    def pose(self, t):
        atual = None
        for t0, g, anim in self._anims:
            if t >= t0 or atual is None:
                atual = (t0, g, anim)
        t0, g, anim = atual
        k = max(0.0, t - t0)
        ini = getattr(g, "loop_desde", None)
        if ini is not None and k >= g.duracao:
            k = ini + (k - ini) % (g.duracao - ini)
        return P.pose_em(anim, min(k, g.fim if ini is None else g.duracao))

    def mats(self, t):
        k = round(t * 8) / 8
        if k not in self._mats:
            self._mats[k] = P.matrizes(self.pose(k))
        return self._mats[k]

    def corpo(self, t):
        """O giro e a posição do jogador no espaço dos efeitos."""
        a = np.radians(self.gira(t))
        Y = np.array([[np.cos(a), 0, -np.sin(a)], [0, 1, 0], [np.sin(a), 0, np.cos(a)]])
        return Y @ TO_FX, np.asarray(self.anda(t), float)

    def lamina(self, t, a=0.0, b=1.0, lado="d"):
        """(punho, ponta) da arma no mundo, nas frações `a` e `b` da lâmina. Use para nascer efeito na arma."""
        ponta, punho = P.ponta(self.mats(t), lado)
        R, o = self.corpo(t)
        return tuple(tuple(R @ (punho + (ponta - punho) * f) + o) for f in (a, b))

    def mao(self, t, lado="e", desce=0.62):
        """A palma no mundo (a esquerda não tem item nas armas de uma mão)."""
        m = self.mats(t)["left_arm" if lado == "e" else "right_arm"]
        R, o = self.corpo(t)
        return tuple(R @ (m @ np.array([0.0, desce, 0.0, 1.0]))[:3] + o)

    # ---------------------------------------------------------------------------------------- os efeitos
    def efeito(self, fx, tick, origem=(0, 0, 0), segue=None, vira=None, **op):
        """`fx`: um Fx ou o nome de um efeito já instalado no mod ("melee_heavy_axe"). `segue(t)`: posição por quadro, para o
        que anda preso a alguém (some ou muda de lugar inteiro; rastro que fica para trás pede `motion=`). `vira(t)`: guinada do
        efeito em graus (a mesma conta de `gira`), para o que nasce virado para a mira."""
        if vira is not None:
            op["_vira"] = vira
        self.fx.append((_do_mod(fx) if isinstance(fx, str) else fx, int(tick), tuple(map(float, origem)), segue, op))

    def rastro(self, t0, t1, lado="d", som=True):
        """O rastro da arma da família, preso à lâmina de verdade."""
        f = _do_mod(f"melee_trail_{self.fam}")
        f.layers = [c for c in f.layers if som or c["type"] != "sound"]
        for c in f.layers:
            if c["type"] == "blade":
                c["to"] = t1 - t0
        self.fx.append((f, t0, (0.0, 0.0, 0.0), None, {"blade_ends": lambda t, a, b: self.lamina(t0 + t, a, b, lado)}))


# ------------------------------------------------------------------------------------------------ contornos de área

def linha(comp, larg, x0=0.0):
    w = larg / 2
    return [(x0, -w), (x0 + comp, -w), (x0 + comp, w), (x0, w), (x0, -w)]


def circulo(r, x=0.0, z=0.0):
    return [(x + r * np.cos(a), z + r * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 61)]


def arco(graus, r, x0=0.0):
    h = np.radians(graus / 2)
    return [(x0, 0)] + [(x0 + r * np.cos(a), r * np.sin(a)) for a in np.linspace(-h, h, 25)] + [(x0, 0)]


# ------------------------------------------------------------------------------------------------ desenho

_UV = np.array([[0, 0], [16, 0], [16, 16], [0, 16]], float)


def _pedra():
    rng = np.random.default_rng(4)
    c = np.full((16, 16, 3), 128.0) * rng.uniform(0.86, 1.08, (16, 16))[..., None]
    c[[0, 5, 10], :] *= 0.72
    c[1:5, 7] *= 0.72
    c[6:10, 3] *= 0.72
    c[11:16, 11] *= 0.72
    return np.dstack([c, np.full((16, 16), 255.0)])


_PEDRA = _pedra()


def _bloco(x0, y0, z0, x1, y1, z1):
    """A parede em faces de 1 bloco."""
    for eixo, lado in ((0, 0), (0, 1), (1, 1), (2, 0), (2, 1)):
        lo, hi = np.array((x0, y0, z0), float), np.array((x1, y1, z1), float)
        u, v = [e for e in range(3) if e != eixo]
        if eixo == 0:
            u, v = 2, 1
        n = np.zeros(3)
        n[eixo] = 1 if lado else -1
        for a in np.arange(lo[u], hi[u], 1.0):
            for b in np.arange(lo[v], hi[v], 1.0):
                V = np.zeros((4, 3))
                V[:, eixo] = (hi if lado else lo)[eixo]
                V[:, u] = (a, a + 1, a + 1, a)
                V[:, v] = (b + 1, b + 1, b, b)
                yield V, _UV, n, _PEDRA


_CUBO = (((-1, 1, -1), (1, 1, -1), (1, 1, 1), (-1, 1, 1)), ((-1, 1, 1), (1, 1, 1), (1, -1, 1), (-1, -1, 1)),
         ((1, 1, -1), (-1, 1, -1), (-1, -1, -1), (1, -1, -1)), ((1, 1, 1), (1, 1, -1), (1, -1, -1), (1, -1, 1)),
         ((-1, 1, -1), (-1, 1, 1), (-1, -1, 1), (-1, -1, -1)), ((-1, -1, 1), (1, -1, 1), (1, -1, -1), (-1, -1, -1)))


def _colunas(parts):
    """Os cubos dos efeitos: a coluna do `ground_wave` (meio bloco de raio) desce até o chão; o torrão do `block_debris`, menor,
    voa solto e gira."""
    yield from _do_chao([q for q in parts if q[3] == 0.5])
    for x, y, z, raio, _cor, _a, _nome, _soma, tomba, *_ in (q for q in parts if q[3] != 0.5):
        a, b = np.cos(tomba), np.sin(tomba)
        R = np.array([[a, 0, -b], [0, 1, 0], [b, 0, a]]) @ np.array([[1, 0, 0], [0, a, -b], [0, b, a]])
        for i, f in enumerate(_CUBO):
            V = np.array(f, float) * raio @ R.T + (x, y, z)
            yield V, _UV, R @ (np.mean(f, 0)), LADO if i else TOPO


def _girar_colunas(fr, graus, o):
    """As colunas do `ground_wave` giradas em volta da origem e encaixadas de volta na grade do mundo (uma por bloco, a mais alta)."""
    a, soltas, cols = np.radians(graus), [], {}
    for q in fr:
        if q[6] != "@cube":
            soltas.append(q)
            continue
        x, z = q[0] * np.cos(a) - q[2] * np.sin(a), q[0] * np.sin(a) + q[2] * np.cos(a)
        if q[3] == 0.5:
            x, z = np.floor(x + o[0]) + 0.5 - o[0], np.floor(z + o[2]) + 0.5 - o[2]
        k = (round(float(x), 2), round(float(z), 2))
        if k not in cols or cols[k][1] < q[1]:
            cols[k] = (x, q[1], z, *q[3:])
    return soltas + list(cols.values())


def _saida(c):
    out = P.OUT / c.skill
    out.mkdir(parents=True, exist_ok=True)
    return out


def _fundo(cam, size):
    img = Image.new("RGB", size, (150, 170, 190))
    d = ImageDraw.Draw(img)
    cx, cz = int(cam.center[0]), int(cam.center[2])
    n = int(max(size) / cam.ppb) + 12
    for i in range(cx - n, cx + n):
        for j in range(cz - n, cz + n):
            q = cam.project([(i, 0, j), (i + 1, 0, j), (i + 1, 0, j + 1), (i, 0, j + 1)])
            d.polygon([tuple(p[:2]) for p in q], fill=(121, 142, 78) if (i + j) % 2 else (113, 134, 72))
    return np.asarray(img, np.float32) / 255


def _na_noite(f, k):
    """O efeito com a luz `k` do lugar: só as camadas que o jogo ilumina com a luz do mundo."""
    f = copy.copy(f)
    f.layers = [dict(l) for l in f.layers]

    def cor(v):
        v = v if isinstance(v, str) else "#ffffff"
        return "#" + "".join(f"{int(int(v[i:i + 2], 16) * q):02x}" for i, q in zip((1, 3, 5), k))
    for l in f.layers:
        if l["type"] in ("particle", "mesh", "ribbon", "blade") and l.get("blend", "translucent") == "translucent" and not l.get("bright"):
            v = l.get("color")
            l["color"] = [[t, cor(x)] for t, x in v] if isinstance(v, list) else cor(v)
        elif l["type"] == "decal":
            l["passes"] = [{**p, "color": cor(p.get("color"))} for p in l["passes"]]
    return f


def _solidas(malhas, k, seed, raio, escala, pintor, o, giro=0.0):
    """As malhas `depth: true` (o jogo grava a profundidade delas) em faces para o z-buffer dos corpos: a garra fica na frente
    ou atrás do mob de verdade. A luz do shader de entidade vem da normal, como nas outras peças."""
    a = np.radians(giro)
    Y = np.array([[np.cos(a), 0, -np.sin(a)], [0, 1, 0], [np.sin(a), 0, np.cos(a)]])
    out = []
    for L, t in malhas:
        if L.alpha.at(t) < 0.5:
            continue
        pos, nrm, u, v, _ = L.surface(t, k, seed, raio, escala, L.segments, L.rings)
        tex = pintor._texture(L.texture)
        h, w = tex.shape[:2]
        cor = np.asarray(L.color.at(t)) * (1 + (np.asarray(pintor.ground_rgb) - 1) * L.ground_tint)     # sem `ground_tint`: a própria cor
        tex = np.dstack([tex[..., :3] * cor * 255, tex[..., 3] * 255])
        pos, nrm = pos @ Y.T + o, nrm @ Y.T
        for j in range(L.rings):
            for i in range(L.segments):
                q = [(j + 1, i), (j + 1, i + 1), (j, i + 1), (j, i)]
                iu, iv = np.floor(min(u[p] for p in q) + 1e-6), np.floor(min(v[p] for p in q) + 1e-6)
                out.append((np.array([pos[p] for p in q]), np.array([((u[p] - iu) * w, (v[p] - iv) * h) for p in q]),
                            nrm[j, i] + nrm[j, i + 1], tex))
    return [(V, uv, n / (np.linalg.norm(n) + 1e-9), tx) for V, uv, n, tx in out]


def render(c: Cena, modulo, texturas_de=()):
    """Desenha a cena e grava <forma>.mp4 (com som), <forma>_lento.gif e <forma>.png em out/melee/<skill>/.
    `modulo`: o módulo da skill em fx/skills. `texturas_de`: outros módulos cujas texturas os efeitos usam."""
    mundo, sprites = dict(textures.common_world()), dict(textures.common())
    for m in (*texturas_de, modulo):
        mundo.update(getattr(m, "world_textures", dict)())
        sprites.update(getattr(m, "textures", dict)())
    sprites = Sprites(sprites, mundo)
    centro, size = np.asarray(c.centro, float), c.size

    def nova_cam(o=(0, 0, 0), g=0.0):
        a = np.radians(g)
        x, y, z = centro - np.asarray(o, float)
        return Cam(c.vista[0] + g, c.vista[1], c.ppb, (x * np.cos(a) + z * np.sin(a), y, z * np.cos(a) - x * np.sin(a)), size)
    cam = nova_cam()
    fundo = _fundo(cam, size)
    luz = np.array((*c.noite, 1.0)) if c.noite else None
    noturno = (lambda fs: fs) if luz is None else (lambda fs: [(V, uv, n, tx * luz) for V, uv, n, tx in fs])
    if luz is not None:
        fundo *= np.asarray(c.noite, np.float32)
    opacas = []
    camadas, sons, erguido, pico = [], list(c.extra_sons), {}, np.zeros(c.total + 200)
    for n, (f, t0, o, segue, op) in enumerate(c.fx):
        op = dict(op)
        if c.noite:
            f = _na_noite(f, c.noite)
        vira = op.pop("_vira", None)
        if vira is not None:
            segue = (lambda t, s=segue, o=o: s(t) if s else o, vira)
        corta, gira_chao = op.pop("_corta", None), op.pop("_gira_chao", 0.0)
        res = sim.simulate(f, sprites.frames, seed=11 + n, ground=GROUND, **op)
        if corta is not None:                                    # o `stop()` do cliente: a malha some neste tick do efeito
            res.meshes[corta:] = [[] for _ in res.meshes[corta:]]
        if gira_chao:                                            # a onda de chão virada pega as colunas da grade nesse rumo
            res.frames = [_girar_colunas(fr, gira_chao, o) for fr in res.frames]
        painter = Painter(sprites, nova_cam(o), size, seed=11 + n, scale=res.scale, ground=res.ground)
        solidas = {}
        for k, ms in enumerate(res.meshes):
            if any(L.d.get("depth") for L, _ in ms):
                solidas[t0 + k] = [m for m in ms if m[0].d.get("depth")]
                res.meshes[k] = [m for m in ms if not m[0].d.get("depth")]
        if solidas:
            opacas.append((solidas, t0, 11 + n, f.radius, res.scale, painter, o, segue))
        for k, fr in enumerate(res.frames):                      # as colunas do ground_wave viram blocos com profundidade
            cubos = [q for q in fr if q[6] == "@cube"]
            if cubos:
                erguido.setdefault(t0 + k, []).append((cubos, np.array(o, float)))
                res.frames[k] = [q for q in fr if q[6] != "@cube"]
            pico[min(len(pico) - 1, t0 + k)] += len(res.frames[k])
        camadas.append((res, painter, t0, f.radius, segue))
        sons += [(s.tick + t0, s.sound, s.volume, s.pitch, None if s.until is None else s.until + t0) for s in res.sounds]
    boneco = list(P._faces({k: v for k, v in P.matrizes({}).items() if not k.startswith("item")}))
    boneco = noturno(boneco)
    paredes = [f for w in c.paredes for f in _bloco(*w)]
    area = None if c.area is None else np.array([(x, 0.02, z) for x, z in c.area])
    quadros, marcados = [], []
    for t in range(c.total):
        img = fundo.copy()
        for res, painter, t0, raio, segue in camadas:
            k = t - t0
            if segue is not None and k >= 0:
                painter.cam = nova_cam(segue[0](t), segue[1](t)) if isinstance(segue, tuple) else nova_cam(segue(t))
            if 0 <= k < len(res.decals) and res.decals[k]:
                img = painter.ground(img, res.decals[k], raio, None, k, k)
        m, vals = c.mats(t), c.pose(t)
        faces = list(P._faces({k: v for k, v in m.items() if not k.startswith("item")}))
        veu = c.veu(t) if c.veu else None
        if veu is not None:
            faces = [(V, uv, n, tx * np.array((*veu, 1.0))) for V, uv, n, tx in faces]
        faces += list(_arma(c.modelo, m, vals))
        if c.escudo:
            faces += list(_escudo(m, vals))
        faces = noturno(faces)
        R, o = c.corpo(t)
        corpos = [(faces, R, o, c.tinta(t) if c.tinta else None)]
        for b in c.mobs:
            dor = any(0 <= t - q < 5 for q in b.leva)
            corpos.append((boneco, b.matriz(t), b.onde(t),
                           (1.5, 0.75, 0.7) if dor else (0.8, 0.8, 0.95) if b.fora else (0.85, 1.05, 0.85)))
        if paredes:
            corpos.append((paredes, np.eye(3), np.zeros(3), None))
        if c.placas:
            corpos.append((c.placas(t), np.eye(3), np.zeros(3), None))
        corpos += [(noturno(list(_colunas(q))) if c.terra_noite else list(_colunas(q)), np.eye(3), p, None) for q, p in erguido.get(t, ())]
        for solidas, t0, seed, raio, escala, painter, oo, segue in opacas:
            if t in solidas:
                p, g = (segue[0](t), segue[1](t)) if isinstance(segue, tuple) else (segue(t) if segue else oo, 0.0)
                corpos.append((_solidas(solidas[t], t - t0, seed, raio, escala, painter, np.asarray(p, float), g), np.eye(3), np.zeros(3), None))
        img = _corpos(img, cam, corpos, chao=c.chao)
        for res, painter, t0, raio, _ in camadas:
            k = t - t0
            if not 0 <= k < len(res.frames):
                continue
            pega = lambda l: l[k] if k < len(l) else ()
            painter.background = img
            img = painter.draw(res.frames[k], 1.0, (), raio, None, k, pega(res.meshes), pega(res.bolts), pega(res.lights),
                               pega(getattr(res, "screens", [])), 0.0, k, pega(res.ribbons), pega(getattr(res, "blades", [])))
        im = Image.fromarray((np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8))
        fase = ([n for q, n in c.fases if t >= q] or ["parado"])[-1]
        ImageDraw.Draw(im).text((8, 6), f"{c.nome}  tick {t - LEAD}  {fase}", fill=(20, 20, 24), font=FONT)
        quadros.append(im)
        if area is not None:
            im = im.copy()
            ImageDraw.Draw(im).line([tuple(p[:2]) for p in cam.project(area)], fill=(215, 60, 50), width=1)
        marcados.append(im)
    base = _saida(c) / (c.arquivo or c.forma)
    trilha, falta = mix.track(sons, len(quadros), {**_instalados(), **_our_sounds(c.skill)})
    if falta:
        print("sem som:", falta)
    mix.video(quadros, trilha, base.with_suffix(".mp4"))
    a, b = c.lento or (LEAD, min(c.total, LEAD + 40))
    lento = [q for q in marcados[a:b] for _ in range(4)]
    lento[0].save(base.with_name(base.name + "_lento.gif"), save_all=True, append_images=lento[1:], duration=50, loop=0)
    picks = c.picks or [int(x) for x in np.linspace(a, b - 1, 8)]
    w, h = size[0] * 3 // 4, size[1] * 3 // 4
    folha = Image.new("RGB", (w * 2, h * ((len(picks) + 1) // 2)))
    for i, t in enumerate(picks):
        folha.paste(marcados[min(t, c.total - 1)].resize((w, h), Image.LANCZOS), ((i % 2) * w, (i // 2) * h))
    folha.save(base.with_suffix(".png"))
    print(f"ok {c.skill}/{c.forma}: pico {int(pico.max())} partículas; avisos: {sorted(G.AVISOS) or 'nenhum'}", flush=True)


def _um(args):
    fazer, forma = args
    fazer(forma)


def todas(fazer, formas, processos=3):
    """`fazer(forma)` (função de módulo) para cada arma, em paralelo. Poucos processos: há outros agentes na máquina."""
    with ProcessPoolExecutor(processos) as ex:
        list(ex.map(_um, [(fazer, f) for f in formas]))


# ------------------------------------------------------------------------------------------------ a página da skill

ESTILO = """:root{color-scheme:light dark}body{font:16px/1.5 system-ui;max-width:1760px;margin:2rem auto;padding:0 16px}
.par{display:flex;flex-wrap:wrap;gap:16px}figure{margin:0;flex:1 1 480px}video,img{max-width:100%;border-radius:8px}
.par video,.par img{width:100%}figcaption{opacity:.7;font-size:14px}section{margin:0 0 2.5rem}th{text-align:left;padding-right:1rem}
h1 img{width:96px;image-rendering:pixelated;vertical-align:middle}"""


def pagina(skill, titulo, intro, formas, modulo, notas=None, extras=()):
    """out/melee/<skill>/index.html: um vídeo e uma câmera lenta por arma e os sons soltos. `notas`: {forma: frase}.
    `extras`: [(título, arquivo em out/melee/<skill>/, legenda)] para o que não é de arma (primeira pessoa, corpo do mob)."""
    out = P.OUT / skill
    notas = notas or {}
    secoes = [f"""<section><h2>{html.escape(ARMAS[f][0])}</h2><p>{html.escape(notas.get(f, ''))}</p>
<div class="par"><figure><video controls loop preload="metadata" src="{f}.mp4"></video><figcaption>tempo real, com som</figcaption></figure>
<figure><img loading="lazy" src="{f}_lento.gif" alt=""><figcaption>4× mais lento; em vermelho, a área de jogo</figcaption></figure></div></section>"""
              for f in formas]
    for tit, arq, leg in extras:
        midia = (f'<video controls loop preload="metadata" src="{arq}"></video>' if arq.endswith(".mp4") else
                 f'<img loading="lazy" src="{arq}" alt="">')
        secoes.append(f"<section><h2>{html.escape(tit)}</h2><figure>{midia}<figcaption>{html.escape(leg)}</figcaption></figure></section>")
    nossos, soltos = _our_sounds(skill), []
    for s in modulo.sounds() if hasattr(modulo, "sounds") else ():
        partes = []
        for x in nossos.get(s.id, ()):
            partes += [x, np.zeros(int(0.4 * mix.SR))]
        if partes:
            bank.write_ogg(out / f"{s.name}.ogg", np.concatenate(partes))
            soltos.append(f'<tr><th>{html.escape(s.subtitle[0])}</th><td><audio controls preload="none" src="{s.name}.ogg"></audio></td></tr>')
    icone = P.OUT.parent / "pixel" / f"skill_{skill}_composed.png"
    if icone.exists():
        (out / "icone.png").write_bytes(icone.read_bytes())
    (out / "index.html").write_text(f"""<!doctype html><html lang="pt-br"><meta charset="utf-8">
<meta name="viewport" content="width=device-width"><title>{html.escape(titulo)}</title><style>{ESTILO}</style>
<h1><img src="icone.png" alt="" onerror="this.remove()"> {html.escape(titulo)}</h1><p>{html.escape(intro)}</p>
{''.join(secoes)}<h2>Sons novos, sozinhos</h2><p>No jogo eles tocam junto com gravações, como nos vídeos.</p>
<table>{''.join(soltos)}</table></html>""", encoding="utf-8")
    print("folha:", out / "index.html")
