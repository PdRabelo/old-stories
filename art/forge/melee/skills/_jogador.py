"""O que o próprio jogador vê (primeira pessoa) numa `Cena`: a mesma cena e os mesmos efeitos, câmera no olho dele.

    primeira_pessoa(cena, modulo, "primeira", arfagem=-15)      # grava <nome>.mp4 e <nome>.png em out/melee/<skill>/

A câmera não gira com o corpo, como no jogo; do corpo aparecem só os braços, a arma e o escudo (o golpe desenha o modelo de
terceira pessoa). Fitas, malhas e raios não são desenhados (como em `fx/v2/pov.py`), e partícula não é escondida por corpo."""
from __future__ import annotations

import copy
import math

import numpy as np
from PIL import Image, ImageDraw

from ...fx.preview import FONT, Cam
from ...fx.v2 import sim, textures
from ...fx.v2.onmob import _our_sounds
from ...fx.v2.pov import EYE, Pov, _blit, _decals
from ...fx.v2.preview import Painter
from ...fx.v2.sprites import Sprites
from ...sound import mix
from .. import previa as P
from ..brado import _escudo
from ..cena import GROUND, LEAD, _arma, _colunas, _corpos, _instalados, _saida, _solidas

PERTO, FUNDO = 0.12, 100.0          # corte perto do olho; escala da profundidade (100 / distância)


class Olho(Pov):
    def __init__(self, size, arfagem, fov=70.0):
        a = math.radians(arfagem)
        self.eye = np.array([0.0, EYE, 0.0])
        self.f = np.array([math.cos(a), math.sin(a), 0.0])
        self.r = np.array([0.0, 0.0, 1.0])
        self.u = np.cross(self.r, self.f)
        self.w, self.h = size
        self.foc = self.h / 2 / math.tan(math.radians(fov) / 2)
        xs, ys = np.meshgrid(np.arange(self.w) + 0.5, np.arange(self.h) + 0.5)
        self.rays = (self.f[None, None] + ((xs - self.w / 2) / self.foc)[..., None] * self.r
                     - ((ys - self.h / 2) / self.foc)[..., None] * self.u)

    def project(self, p):
        """(x, y, 100 / distância): maior = mais perto, e linear na tela, como o z-buffer da forja pede."""
        q = np.asarray(p, float).reshape(-1, 3) - self.eye
        z = q @ self.f
        z = np.where(np.abs(z) < 1e-4, 1e-4, z)
        return np.c_[self.w / 2 + self.foc * (q @ self.r) / z, self.h / 2 - self.foc * (q @ self.u) / z, FUNDO / z]

    def vale(self, V):
        return ((V - self.eye) @ self.f).min() > PERTO

    def campo(self):
        t, x, z = self.plane(0.0)
        ceu = np.array([0.55, 0.68, 0.82]) + np.clip(self.rays[..., 1:2], 0, 1) * np.array([-0.15, -0.1, 0.05])
        q = ((np.floor(x) + np.floor(z)) % 2)[..., None]
        chao = q * np.array([121, 142, 78]) / 255 + (1 - q) * np.array([113, 134, 72]) / 255
        nevoa = np.clip(np.where(np.isfinite(t), t, 200) / 70, 0, 1)[..., None]
        return np.where(np.isfinite(t)[..., None], chao * (1 - nevoa) + ceu * nevoa, ceu).astype(np.float32)


def _bracos(m):
    """Só os braços do corpo: as outras partes encolhem para um ponto (o item de folha plana, quando há, continua)."""
    fora = np.zeros((4, 4))
    fora[3, 3] = 1
    fora[:3, 3] = (0, -50, 0)
    return P._faces({k: v if k.endswith("_arm") or k.startswith("item") else fora for k, v in m.items()})


def _visiveis(olho, faces, R, o):
    return [f for f in faces if olho.vale(f[0] @ R.T + o)]


def primeira_pessoa(c, modulo, nome, arfagem=-15.0, size=(854, 480), texturas_de=(), picks=None, treme=1.0, malhas=False):
    """`malhas`: desenha também as malhas opacas (`depth: true`), com profundidade."""
    mundo, sprites = dict(textures.common_world()), dict(textures.common())
    for m in (*texturas_de, modulo):
        mundo.update(getattr(m, "world_textures", dict)())
        sprites.update(getattr(m, "textures", dict)())
    sprites = Sprites(sprites, mundo)
    olho = Olho(size, arfagem)
    camadas, sons, erguido = [], list(c.extra_sons), {}
    for n, (f, t0, o, segue, op) in enumerate(c.fx):
        corta = op.get("_corta")
        op = {k: v for k, v in op.items() if not k.startswith("_")}
        f = copy.copy(f)                                                    # `own_view: false`: o dono não vê
        f.layers = [q for q in f.layers if q.get("own_view", True)]
        res = sim.simulate(f, sprites.frames, seed=11 + n, ground=GROUND, **op)
        if corta is not None:                                               # `stop()` do cliente: a malha some no tick
            res.meshes[corta:] = [[] for _ in res.meshes[corta:]]
        pt = Painter(sprites, Cam(0, 30, 20, (0, 0, 0), size), size, seed=11 + n, scale=res.scale, ground=res.ground)
        for k, fr in enumerate(res.frames):
            cubos = [q for q in fr if q[6] == "@cube"]
            if cubos:
                erguido.setdefault(t0 + k, []).append((cubos, np.array(o, float)))
                res.frames[k] = [q for q in fr if q[6] != "@cube"]
        camadas.append((res, pt, t0, f, np.array(o, float), segue))
        sons += [(s.tick + t0, s.sound, s.volume, s.pitch, None if s.until is None else s.until + t0) for s in res.sounds]
    boneco = list(P._faces({k: v for k, v in P.matrizes({}).items() if not k.startswith("item")}))
    quadros = []
    for t in range(c.total):
        R, o = c.corpo(t)
        olho.eye = np.asarray(o, float) + (0, EYE, 0)
        img = olho.campo()
        vivas, treme_t = [], 0.0
        for res, pt, t0, f, og, segue in camadas:
            k = t - t0
            if not 0 <= k < len(res.frames):
                continue
            lugar = np.asarray(segue(t), float) if segue else og
            vivas.append((res, pt, k, lugar, lambda l, k=k: l[k] if k < len(l) else ()))
            if k < len(res.decals) and res.decals[k]:
                d, x, z = olho.plane(0.01)
                _decals(img, olho, pt, res.decals[k], f.radius * res.scale, k, k, (d, x - lugar[0], z - lugar[2]))
            treme_t += res.shake[k] if k < len(res.shake) else 0.0
        np.clip(img, 0, 1, out=img)
        m, vals = c.mats(t), c.pose(t)
        meu = [*_bracos(m), *_arma(c.modelo, m, vals)]
        if c.escudo:
            meu += list(_escudo(m, vals))
        corpos = [(_visiveis(olho, meu, R, o), R, o, None)]
        for b in c.mobs:
            dor = any(0 <= t - q < 5 for q in b.leva)
            Rb, ob = b.matriz(t), b.onde(t)
            corpos.append((_visiveis(olho, boneco, Rb, ob), Rb, ob,
                           (1.5, 0.75, 0.7) if dor else (0.8, 0.8, 0.95) if b.fora else (0.85, 1.05, 0.85)))
        corpos += [(_visiveis(olho, list(_colunas(q)), np.eye(3), p), np.eye(3), p, None) for q, p in erguido.get(t, ())]
        for res, pt, k, lugar, pega in vivas if malhas else ():
            duras = [q for q in pega(res.meshes) if q[0].d.get("depth")]
            if duras:
                f, sem = next((g, 11 + n) for n, (g, *_) in enumerate(c.fx) if camadas[n][0] is res)
                fs = _solidas(duras, k, sem, f.radius, res.scale, pt, lugar)
                corpos.append((_visiveis(olho, fs, np.eye(3), np.zeros(3)), np.eye(3), np.zeros(3), None))
        img = _corpos(img, olho, corpos, chao=True)
        todo = []
        for res, pt, k, lugar, pega in vivas:
            todo += [(np.asarray(p[0:3]) + lugar, 2 * p[3], p[4], p[5], p[7], pt._sprite, (p[6], p[8])) for p in pega(res.frames)]
        for q, s, cor, a, soma, sprite, quem in sorted(todo, key=lambda i: -((i[0] - olho.eye) @ olho.f)):
            z = float((q - olho.eye) @ olho.f)
            px = olho.foc * s / max(z, 1e-3)
            n = max(1, int(round(px)))
            if z < 0.15 or n > 1400 or a <= 0.003:
                continue
            x, y, _ = olho.project(q)[0]
            rgb, al = sprite(quem[0], n, quem[1])
            _blit(img, rgb * np.asarray(cor, np.float32), al, x, y, soma, a * min(1.0, px * px))
        np.clip(img, 0, 1, out=img)
        for res, pt, k, lugar, pega in vivas:
            if pega(getattr(res, "screens", [])):
                img = pt.screens(img, pega(res.screens))
        img = Painter.shake(img, treme_t * treme, t)
        im = Image.fromarray((np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8))
        d = ImageDraw.Draw(im)
        fase = ([n for q, n in c.fases if t >= q] or ["parado"])[-1]
        d.text((8, 6), f"primeira pessoa  tick {t - LEAD}  {fase}", fill=(20, 20, 24), font=FONT)
        w, h = size
        d.line([(w // 2 - 6, h // 2), (w // 2 + 6, h // 2)], fill=(240, 240, 240))
        d.line([(w // 2, h // 2 - 6), (w // 2, h // 2 + 6)], fill=(240, 240, 240))
        quadros.append(im)
    base = _saida(c) / nome
    trilha, falta = mix.track(sons, len(quadros), {**_instalados(), **_our_sounds(c.skill)})
    if falta:
        print("sem som:", falta)
    mix.video(quadros, trilha, base.with_suffix(".mp4"))
    picks = picks or c.picks
    w, h = size[0] * 3 // 4, size[1] * 3 // 4
    folha = Image.new("RGB", (w * 2, h * ((len(picks) + 1) // 2)))
    for i, t in enumerate(picks):
        folha.paste(quadros[min(t, c.total - 1)].resize((w, h), Image.LANCZOS), ((i % 2) * w, (i // 2) * h))
    folha.save(base.with_suffix(".png"))
    print("ok", base.with_suffix(".mp4"), flush=True)


def folha_unica(skill, formas, destino, linhas=2, recortes=None):
    """O momento-chave de todas as armas numa folha só: as primeiras `linhas` linhas da folha parada de cada uma."""
    ims = [Image.open(P.OUT / skill / f"{f}.png") for f in formas]
    if recortes:
        ims = [i.crop(recortes) for i in ims]
    w, h = ims[0].size
    out = Image.new("RGB", (w * 3, h * math.ceil(len(ims) / 3)))
    for n, i in enumerate(ims):
        out.paste(i, (n % 3 * w, n // 3 * h))
    out.save(destino)
