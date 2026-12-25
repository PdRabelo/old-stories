"""Ajudas da prévia do ramo do Sacrifício: a linha de verdade de cada arma (modelo e `display` instalados), a do braço, e o
rastro como o cliente o grava (`MeleeHandFrames.world`): do peito na direção da ponta até o alcance, preso ao ângulo da forma;
na linha, a faixa atravessada que avança. `folha`: os momentos-chave das nove armas numa imagem só."""
import copy
import math

import numpy as np
from PIL import Image, ImageDraw, ImageSequence

from .. import cena as C
from .. import previa as P
from .. import rig
from ..cena import LEAD, NOVE
from ...fx.preview import Cam
from ...fx.v2 import sim, textures
from ...fx.v2.sprites import Sprites
from ..esmagador import _modelo

#: forma -> ((x, y) do começo, (x, y) do fim) do gume, em espaço do modelo (z = 0,5; o cabo é o eixo y)
FIO = {"espada": ((0.5, 0.5), (0.5, 1.64)), "espadao": ((0.37, 0.55), (0.37, 1.86)), "machado": ((0.98, 0.68), (0.98, 1.66)),
       "maca": ((0.5, 0.7), (0.5, 1.48)), "lanca": ((0.5, 1.2), (0.5, 1.96)), "adaga": ((0.5, 0.34), (0.5, 1.2)),
       "katar": ((0.5, 0.25), (0.5, 0.97))}
FIO["escudo"], FIO["adagas"] = FIO["espada"], FIO["adaga"]
PEITO = 1.3
#: a luz de uma noite sem lua cheia, na cena de prova de cada skill
NOITE = (0.2, 0.22, 0.34)
_DISP = {}


def _display(nome):
    if nome not in _DISP:
        _DISP[nome] = _modelo(nome)[1]
    return _DISP[nome]


def no_modelo(c, t, x, y, lado="d"):
    """Um ponto do modelo da arma no mundo."""
    vals = c.pose(t).get("right_item" if lado == "d" else "left_item", {})
    disp = _display(c.modelo)["thirdperson_righthand" if lado == "d" else "thirdperson_lefthand"]
    M = c.mats(t)["right_arm" if lado == "d" else "left_arm"] @ rig.hand_to_item(
        lado == "e", vals.get("position", (0, 0, 0)), vals.get("rotation", (0, 0, 0)), disp)
    R, o = c.corpo(t)
    return R @ (M @ np.array([x, y, 0.5, 1.0]))[:3] + o


def fio(c, t, a=0.0, b=1.0, lado="d", cabo=False):
    """O gume (ou, com `cabo`, a arma toda do punho à ponta) nas frações `a` e `b`."""
    p, q = (np.array(v) for v in FIO[c.forma])
    if cabo:
        p, q = np.array([0.5, 0.12]), np.array([0.5, q[1]])
    return tuple(tuple(no_modelo(c, t, *(p + (q - p) * f), lado)) for f in (a, b))


def no_corpo(c, t, peca, p):
    """Um ponto de uma peça do corpo ("torso", "head", "right_arm"...), em blocos a partir do pivô dela (+y desce)."""
    R, o = c.corpo(t)
    return R @ (c.mats(t)[peca] @ np.array([*p, 1.0]))[:3] + o


def braco(c, t, a=0.0, b=1.0, lado="d"):
    """Do ombro ao punho, pelo meio do braço (o osso `player:arm`)."""
    peca = "right_arm" if lado == "d" else "left_arm"
    return tuple(tuple(no_corpo(c, t, peca, (0.0, -0.1 + 0.72 * f, 0.0))) for f in (a, b))


#: quanto a tira de `line` tem de vir para a câmera para não ficar dentro da peça (blocos): a arma e o braço
SOBE_ARMA, SOBE_BRACO = 0.1, 0.2


def _tiras(c):
    """As camadas `line` como quadrados virados para a câmera, com profundidade: a arma atrás do corpo esconde o risco, como no jogo."""
    if hasattr(c, "tiras"):
        return c.tiras
    c.tiras, cam, tex = [], Cam(*c.vista, c.ppb, c.centro, c.size), {}
    luz = np.array([0.3, 0.9, 0.6])
    c.malhas = []

    def placas(t):
        out = [f for m in c.malhas for f in m(t, luz)]
        for l, t0, linha, mundo, sobe in c.tiras:
            k = t - t0
            if not l["from"] <= k <= l["to"]:
                continue
            u = (k - l["from"] + 0.5) / (l["to"] - l["from"] + 1)
            g = float(np.clip(sim.Curve(l.get("grow"), 1.0).at(u), 0, 1))
            a, b = (np.array(v, float) + cam.R[2] * sobe for v in linha(t0 + k, l["inner"], l["outer"]))
            b = a + (b - a) * g
            w = np.cross(b - a, -cam.R[2])
            if g < 0.01 or np.linalg.norm(w) < 1e-6:
                continue
            w *= l["line"] / 2 / np.linalg.norm(w)
            nome = l["texture"].split(":")[1]
            if nome not in tex:
                tex[nome] = np.asarray(mundo["fx/" + nome].convert("RGBA"), float)
            h, q = tex[nome].shape[:2]
            out.append((np.array([a - w, b - w, b + w, a + w]), np.array([[0, 0], [q, 0], [q, h], [0, h]], float), luz, tex[nome]))
        return out
    c.placas = placas
    return c.tiras


def ligado(c, fx, t0, de, para, mundo, semente=7):
    """Um efeito que nasce em `de(t)` e mira `para(t)`, como `FxNet.playToBone`: a frente e o raio seguem o alvo a cada quadro. As
    malhas saem com profundidade; o resto nasce em `de(t0)`."""
    _tiras(c)
    tex = {}

    def malha(t, luz):
        k, out = t - t0, []
        for l in fx.layers:
            if l["type"] != "mesh" or not l["from"] <= k <= l["to"]:
                continue
            L, a, b = sim.MeshLayer(l), np.array(de(t), float), np.array(para(t), float)
            d = b - a
            f = d / np.linalg.norm(d)
            lado = np.array([-f[2], 0, f[0]]) / np.hypot(f[0], f[2])
            B = np.array([f, np.cross(lado, f), lado])
            pos, nrm, u, v, _ = L.surface(L.progress(k), k, semente, fx.radius, np.linalg.norm(d) / fx.radius)
            pos = pos @ B + a
            nome = l["texture"].split(":")[1]
            if nome not in tex:
                tex[nome] = np.asarray(mundo["fx/" + nome].convert("RGBA"), float)
            h, w = tex[nome].shape[:2]
            for j in range(L.rings):
                for i in range(L.segments):
                    q = [(j + 1, i), (j + 1, i + 1), (j, i + 1), (j, i)]
                    iu, iv = np.floor(min(u[p] for p in q) + 1e-6), np.floor(min(v[p] for p in q) + 1e-6)
                    out.append((np.array([pos[p] for p in q]), np.array([((u[p] - iu) * w, ((v[p] - iv) * h) % (h + 1e-6)) for p in q]), luz, tex[nome]))
        return out
    c.malhas.append(malha)
    g = copy.copy(fx)
    g.layers = [l for l in fx.layers if l["type"] != "mesh"]
    c.efeito(g, t0, de(t0))


def no_corpo_todo(c, fx, t0, modulo, semente=11):
    """Um efeito que anda com o jogador, com as partículas escondidas pelo corpo como no jogo (a prévia comum as desenha por cima)."""
    _tiras(c)
    sprites = Sprites({**textures.common(), **modulo.textures()}, {})
    res, cam, tex = sim.simulate(fx, sprites.frames, seed=semente, ground=C.GROUND), Cam(*c.vista, c.ppb, c.centro, c.size), {}

    def quadros(t, luz):
        k, out = t - t0, []
        if not 0 <= k < len(res.frames):
            return out
        o = np.asarray(c.anda(t), float)
        for x, y, z, raio, cor, a, nome, _soma, tomba, *_ in res.frames[k]:
            if a < 0.02:
                continue
            if nome not in tex:
                tex[nome] = np.asarray(sprites.image(nome).convert("RGBA"), float)
            im = tex[nome] * np.array([*(np.asarray(cor, float)[:3]), a])
            h, w = im.shape[:2]
            d, s = (cam.R[0] * math.cos(tomba) + cam.R[1] * math.sin(tomba)) * raio, (cam.R[1] * math.cos(tomba) - cam.R[0] * math.sin(tomba)) * raio
            p = np.array([x, y, z]) + o
            out.append((np.array([p - d + s, p + d + s, p + d - s, p - d - s]), np.array([[0, 0], [w, 0], [w, h], [0, h]], float), luz, im))
        return out
    c.malhas.append(quadros)
    g = copy.copy(fx)
    g.layers = [l for l in fx.layers if l["type"] != "particle"]
    if g.layers:
        c.efeito(g, t0, c.anda(t0))


def preso(c, fx, t0, linha, mundo, meio=0.5, sobe=SOBE_ARMA):
    """Um efeito preso a um osso: as camadas `blade` pela linha `linha(t, a, b)` (as de `line`, com profundidade); o resto nasce em
    `meio` dela. `mundo`: as texturas do módulo da skill."""
    for l in fx.layers:
        if l["type"] == "blade" and l.get("line"):
            _tiras(c).append((l, t0, linha, mundo, sobe))
    rastros = [l for l in fx.layers if l["type"] == "blade" and not l.get("line")]
    if rastros:
        f = copy.copy(fx)
        f.layers = rastros
        c.efeito(f, t0, blade_ends=lambda t, a, b: linha(t0 + t, a, b))
    f = copy.copy(fx)
    f.layers = [l for l in fx.layers if l["type"] != "blade"]
    if f.layers:
        solta(c, f, t0, lambda t: linha(t, meio, meio)[0])


def liso(c):
    """Matrizes a 1/40 de tick: com o 1/8 da `Cena`, o rastro de um golpe rápido sai quebrado em leque (só na prévia)."""
    fino = {}

    def mats(t):
        k = round(t * 40) / 40
        if k not in fino:
            fino[k] = P.matrizes(c.pose(k))
        return fino[k]
    c.mats = mats
    sim.BladeLayer.SUB = 20


def solta(c, f, t0, onde, fim=None):
    """Partículas que nascem num ponto que anda: um efeito por tick, para a gota ficar para trás em vez de ir com a mão.
    `fim`: até que tick da cena o trecho de sustentação se repete."""
    ps = [l for l in f.layers if l["type"] == "particle"]
    resto = copy.copy(f)
    resto.layers = [l for l in f.layers if l["type"] != "particle"]
    if resto.layers:
        c.efeito(resto, t0, onde(t0))
    if not ps:
        return
    ate = min(c.total - t0, fim - t0 if fim else max(l["to"] for l in ps) + 1)
    for k in range(ate):
        q = k
        if f.sustain and k >= f.sustain[1]:
            q = f.sustain[0] + (k - f.sustain[0]) % (f.sustain[1] - f.sustain[0])
        g = copy.copy(f)
        g.layers, g.sustain, g.length = [], None, 1
        for i, l in enumerate(ps):
            if l["from"] <= q <= l["to"]:
                r = l.get("rate", 0)
                r = r if isinstance(r, (int, float)) else r[0][1]
                n = (l.get("burst", 0) if q == l["from"] else 0) + int(r)
                n += np.random.default_rng(k * 7 + i).random() < r - int(r)
                if n:
                    g.layers.append({**{a: v for a, v in l.items() if a != "rate"}, "from": 0, "to": 0, "burst": int(n)})
        if g.layers:
            c.efeito(g, t0 + k, onde(t0 + k))


def folha(skill, ticks, formas=NOVE, larg=560, corte=(0, 0, 1, 1)):
    """out/melee/<skill>/_folha.png: uma linha por arma, uma coluna por tick da skill (`ticks`: lista, ou {forma: lista})."""
    out, linhas = P.OUT / skill, []
    for f in formas:
        ts = ticks[f] if isinstance(ticks, dict) else ticks
        quadros, dur = [], 0
        for q in ImageSequence.Iterator(Image.open(out / f"{f}_lento.gif")):
            w, h = q.size
            quadros.append((dur, q.convert("RGB").crop(tuple(int(a * b) for a, b in zip(corte, (w, h, w, h))))))
            dur += q.info.get("duration", 50)
        linha = []
        for t in ts:
            q = [i for d, i in quadros if d <= max(0, t) * 200][-1]
            linha.append(q.resize((larg, larg * q.height // q.width), Image.LANCZOS))
            ImageDraw.Draw(linha[-1]).text((6, linha[-1].height - 14), f"{f} {t}", fill=(20, 20, 20))
        linhas.append(linha)
    w, h = linhas[0][0].size
    F = Image.new("RGB", (w * max(len(l) for l in linhas), h * len(linhas)))
    for j, l in enumerate(linhas):
        for i, q in enumerate(l):
            F.paste(q, (i * w, j * h))
    F.save(out / "_folha.png")
    return out / "_folha.png"


class _Quadros(Exception):
    """Sai do `render` com os quadros na mão, antes de gravar qualquer arquivo."""


def _quadros(c, modulo):
    def pega(quadros, *_a):
        raise _Quadros([np.asarray(q, np.int16)[24:] for q in quadros])             # sem a linha do letreiro
    guarda, C.mix.video = C.mix.video, pega
    try:
        C.render(c, modulo)
    except _Quadros as q:
        return q.args[0]
    finally:
        C.mix.video = guarda


def cobertura(c, modulo):
    """Quanto o efeito da skill cobre, tick a tick, em % dos pixels **visíveis**: {"arma", "corpo", "mob"} -> lista. O que já existe
    sem a skill (rastro e acerto comuns da arma) não conta. Coberto = algum canal mudou mais de 28 de 255."""
    def com(fx=(), **kw):
        d = copy.copy(c)
        d.fx = list(fx)
        d.placas = None
        for k, v in kw.items():
            setattr(d, k, v)
        return _quadros(d, modulo)

    def difere(a, b, lim=6):
        return [np.abs(p - q).max(-1) > lim for p, q in zip(a, b)]

    def vazio(f):
        g = copy.copy(f)
        g.layers = []
        return g
    sem = [(vazio(e[0]) if e[0].ident.startswith(c.skill) else e[0], *e[1:]) for e in c.fx]          # a mesma ordem = a mesma semente
    nu = com(veu=None)
    guarda, C._arma = C._arma, lambda *_a: []
    try:
        arma = difere(nu, com(veu=None))
    finally:
        C._arma = guarda
    corpo = [a & ~b for a, b in zip(difere(nu, com(veu=lambda _t: (0.3, 0.3, 3.0))), arma)]
    mob = [np.zeros_like(a) for a in arma] if not c.mobs else difere(nu, com(veu=None, mobs=[]))
    muda = difere(com(c.fx, placas=c.placas), com(sem, veu=None), 28)
    return {n: [100.0 * (m & e).sum() / max(1, m.sum()) if m.sum() > 60 else 0.0 for m, e in zip(ms, muda)]
            for n, ms in (("arma", arma), ("corpo", corpo), ("mob", mob))}


def relata(c, modulo):
    q, out = cobertura(c, modulo), []
    for n, lim in (("arma", 15), ("corpo", 10), ("mob", 25)):
        v = np.array(q[n])
        out.append(f"{n} pico {v.max():.0f}% (tick {int(v.argmax()) - LEAD}), acima de {lim}%: {[int(t) - LEAD for t in np.nonzero(v > lim)[0]] or 'nunca'}")
    print(f"cobertura {c.skill}/{c.arquivo or c.forma}: " + "; ".join(out), flush=True)
