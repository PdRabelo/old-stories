"""Prévia da Investida inteira, com o jogador correndo: a animação cozida (as contas do jogo), os efeitos da skill, o
rastro e o acerto da arma e os sons, tudo nos ticks do `CONST`.

    python -m forge.melee.investida            as cinco formas e a folha art/forge/out/melee/investida/index.html
    python -m forge.melee.investida espada     só uma (sem refazer a página)

Rode antes `python -m forge.fx.v2 build warrior_charge`. Nada é escrito no mod: a animação sai em out/.
Espaço dos efeitos: +X frente, +Y cima, +Z direita (blocos). O do jogador: −Z frente, +X direita.
"""
from __future__ import annotations

import html
import json
import sys
import zipfile

import numpy as np
from PIL import Image, ImageDraw

from ..fx.preview import FONT, Cam
from ..fx.skills import warrior_charge as W
from ..fx.v2 import Fx, sim, textures
from ..fx.v2.onmob import _our_sounds
from ..fx.v2.preview import Painter
from ..fx.v2.sprites import ASSETS, Sprites
from ..render import raster_into, sc
from ..sound import bank, mix
from . import golpe as G
from . import previa as P
from . import rig
from .golpes import charge

OUT = P.OUT / "investida"
C = W.CONST
LEAD, SIZE, GROUND = 5, (900, 420), "#7d6a48"
DASH = LEAD + C["start"]                       # o tick em que começa a andar
STOP = DASH + C["run"]
STRIKE = STOP + C["strike_delay"]
TOTAL = STRIKE + 32
D = C["distance"]
#: forma -> nome, corrida, chegada, família (rastro e acerto), itens, onde ficam os mobs (x, z) e quando cada um leva
FORMAS = {
    "espada": ("Espada (e machado, maça, adaga, katar)", "lean", "strike", "sword", {}, [(D + 1.6, 0)]),
    "lanca": ("Lança", "spear", "thrust", "spear", {"d": ("trident", 1.9)}, [(D + 1.6, 0)]),
    "escudo": ("Espada e escudo", "guard", "bash", "sword", {}, [(D + 1.6, 0)]),
    "espadao": ("Espadão", "low", "sweep", "greatsword", {"d": ("netherite_sword", 1.55)},
                [(2.2, 0.55), (3.8, -0.5), (D + 1.6, 0)]),
    "adagas": ("Adagas duplas", "twin", "cross", "dagger", {"d": ("iron_sword", 0.62), "e": ("iron_sword", 0.62)},
               [(D - 2.6, 0)]),
}
TO_FX = np.array([[0, 0, -1.0], [0, 1, 0], [1, 0, 0]])


def anda(t):
    return D * min(1.0, max(0.0, (t - DASH) / C["run"]))


def _lerp(a, b, u):
    """Transição entre duas poses do arquivo (a biblioteca funde 1 tick ao trocar de animação)."""
    out = {}
    for osso in set(a) | set(b):
        out[osso] = {}
        for k in set(a.get(osso, {})) | set(b.get(osso, {})):
            va, vb = (np.asarray(x.get(osso, {}).get(k, np.zeros(3)), float) for x in (a, b))
            if k == "rotation":
                vb = va + (vb - va + 180) % 360 - 180
            out[osso][k] = va * (1 - u) + vb * u
    return out


class Cena:
    def __init__(self, forma):
        self.nome, corr, cheg, self.fam, itens, self.mobs = FORMAS[forma]
        self.forma = forma
        P.configurar(itens)
        gs = {g.nome: g for g in charge.golpes()}
        self.gc, self.gs = gs[f"charge_{corr}"], gs[f"charge_{cheg}"]
        self.corrida, self.chegada = self.gc.exportar(), self.gs.exportar()
        self.cache = {}

    def pose(self, t):
        if t < LEAD:
            return P.pose_em(self.corrida, 0)
        k = t - LEAD
        ini, fim = self.gc.loop_desde, self.gc.duracao
        volta = k if k < fim else ini + (k - ini) % (fim - ini)
        if t < STOP:
            return P.pose_em(self.corrida, volta)
        s = t - STOP
        b = P.pose_em(self.chegada, min(s, self.gs.fim))
        return _lerp(P.pose_em(self.corrida, volta), b, s) if s < 1 else b

    def mats(self, t):
        k = round(t * 8) / 8
        if k not in self.cache:
            self.cache[k] = P.matrizes(self.pose(k))
        return self.cache[k]

    def giro(self, t):
        """O jogador no espaço dos efeitos (nas adagas quem gira é a animação; a câmera fica com o jogador)."""
        return TO_FX

    def lamina(self, t, a, b, lado="d"):
        ponta, punho = P.ponta(self.mats(t), lado)
        o, R = np.array([anda(t), 0, 0]), self.giro(t)
        return tuple(tuple(R @ (punho + (ponta - punho) * f) + o) for f in (a, b))

    def golpe_do_mob(self, i):
        """O tick em que o mob `i` leva: o espadão e as adagas acertam na passagem."""
        x = self.mobs[i][0]
        if self.forma == "adagas" or (self.forma == "espadao" and x < D):
            return int(np.ceil(DASH + (x - 0.4) / D * C["run"]))
        return STRIKE


def _do_mod(nome):
    d = json.loads((ASSETS / "oldstories/fx" / f"{nome}.json").read_text(encoding="utf-8"))
    f = Fx(nome, d["name"], d.get("radius", 1.0), d.get("length"))
    f.layers = d["layers"]
    return f


def _escudo(m):
    disp = {"rotation": (0.0, 90.0, 0.0), "translation": (10.0, 6.0, 12.0), "scale": (1.0, 1.0, 1.0)}
    M = m["left_arm"] @ rig.hand_to_item(True, display=disp) @ sc(1, -1, -1)
    with zipfile.ZipFile(P.MC_JAR) as z, z.open("assets/minecraft/textures/entity/shield_base_nopattern.png") as f:
        tex = np.asarray(Image.open(f).convert("RGBA"), float)
    for origem, tam, uv in (((-6, -11, -2), (12, 22, 1), (0, 0)), ((-1, -3, -1), (2, 6, 6), (26, 0))):
        for v, uvs, n in rig.cube_faces(origem, tam, uv):
            nn = M[:3, :3] @ n
            yield (np.c_[v * rig.PX, np.ones(4)] @ M.T)[:, :3], uvs, nn / np.linalg.norm(nn), tex


def _espessura(mats):
    """Os lados do item (1/16 de bloco, como o jogo extruda o ícone): sem eles a arma some vista de lado."""
    for lado in ("d", "e"):
        M = mats.get("item_" + lado)
        if M is None:
            continue
        tex = P.item_tex(P.ITENS[lado][0])
        n = tex.shape[0]
        cheio = np.pad(tex[..., 3] > 127, 1)
        z0, z1 = 0.5 - 0.5 / 16, 0.5 + 0.5 / 16
        for y in range(n):
            for x in range(n):
                if not cheio[y + 1, x + 1]:
                    continue
                a, b, c, d = x / n, (x + 1) / n, 1 - (y + 1) / n, 1 - y / n
                for dx, dy, p, q in ((-1, 0, (a, c), (a, d)), (1, 0, (b, c), (b, d)), (0, 1, (a, c), (b, c)),
                                     (0, -1, (a, d), (b, d))):
                    if cheio[y + 1 + dy, x + 1 + dx]:
                        continue
                    V = np.array([[*p, z0, 1], [*q, z0, 1], [*q, z1, 1], [*p, z1, 1]]) @ M.T
                    nn = M[:3, :3] @ np.array([dx, -dy, 0.0])
                    yield V[:, :3], np.full((4, 2), 0.5) + [x, y], nn / (np.linalg.norm(nn) or 1), tex


def _corpos(img, cam, corpos, chao=False):
    """Desenha os jogadores/mobs (faces, giro+posição, tinta) com um z-buffer só. `img` 0..1.
    `chao`: o plano y = 0 esconde o que está enterrado (câmera ortográfica: a profundidade dele é linear na tela)."""
    zb = np.full(img.shape[:2], -1e9)
    if chao:
        p = cam.project([(0, 0, 0), (4, 0, 0), (0, 0, 4)])
        a, b, c = np.linalg.solve(np.c_[p[:, :2], np.ones(3)], p[:, 2])
        y, x = np.mgrid[0:img.shape[0], 0:img.shape[1]] + 0.5
        zb = a * x + b * y + c - 0.03
    buf = img * 255.0
    L = np.array([0.3, 0.9, 0.6]) / np.linalg.norm([0.3, 0.9, 0.6])
    for faces, R, o, tinta in corpos:
        for V, uv, n, tex in faces:
            luz = 0.5 + 0.5 * max(0.0, float((R @ n) @ L))
            th, tw = tex.shape[:2]

            def cor(u, v, luz=luz, tex=tex, tw=tw, th=th, tinta=tinta):
                iu = np.clip(np.floor(u - 1e-4 * np.sign(u)), 0, tw - 1).astype(int)
                iv = np.clip(np.floor(v - 1e-4 * np.sign(v)), 0, th - 1).astype(int)
                t = tex[iv, iu]
                c = t[..., :3] * luz
                if tinta is not None:
                    c = c.mean(-1, keepdims=True) * np.array(tinta)
                return c, t[..., 3] / 255.0
            raster_into(buf, zb, cam.project(V @ R.T + o), uv, cor)
    return np.clip(buf / 255.0, 0, 1).astype(np.float32)


def efeitos(cena):
    """[(efeito, tick, origem, opções)] como o jogo vai tocar."""
    fx = {f.ident: f for f in W.fx()}
    for f in fx.values():
        if f.ident.startswith("warrior_charge_run"):
            f.hold = C["run"] - 3          # no jogo, o servidor solta na chegada
    out = [(fx["warrior_charge_start"], LEAD, (0, 0, 0), {}),
           (fx["warrior_charge_run" + ("_drag" if cena.forma == "espadao" else "")], DASH, (0, 0, 0),
            {"motion": {"start": (0, 0, 0), "velocity": (D / C["run"], 0, 0), "ticks": C["run"]}}),
           (fx["warrior_charge_stop"], STOP, (D, 0, 0), {})]
    for i, (x, z) in enumerate(cena.mobs):
        t, peito = cena.golpe_do_mob(i), (x - 0.3, 1.1, z)
        if cena.forma == "escudo":
            out.append((fx["warrior_charge_shield"], t, peito, {}))
            continue
        out.append((fx["warrior_charge_hit_greatsword"] if cena.fam == "greatsword" else
                    _do_mod(f"melee_heavy_{cena.fam}"), t, peito, {}))
        if cena.forma == "adagas":
            out.append((fx["warrior_charge_cross"], t, (x, 1.1, z), {}))
    if cena.forma != "escudo":
        t0 = DASH if cena.forma in ("adagas", "espadao") else STOP
        for lado in ("d", "e") if cena.forma == "adagas" else ("d",):
            rastro = _do_mod(f"melee_trail_{cena.fam}")
            for camada in rastro.layers:
                if camada["type"] == "blade":
                    camada["to"] = STRIKE + 2 - t0
            if lado == "e" or cena.forma == "espadao":
                rastro.layers = [c for c in rastro.layers if c["type"] != "sound"]
            out.append((rastro, t0, (0, 0, 0),
                        {"blade_ends": lambda t, a, b, t0=t0, lado=lado: cena.lamina(t0 + t, a, b, lado)}))
        if cena.forma == "espadao":
            som = _do_mod("melee_trail_greatsword")
            som.layers = [c for c in som.layers if c["type"] == "sound"]
            out.append((som, STOP, (0, 0, 0), {}))
    return out


def render(forma, vista=(20, 15), ppb=88, sufixo=""):
    cena = Cena(forma)
    sprites = Sprites(dict(textures.common()), {**textures.common_world(), **W.world_textures()})
    centro = np.array([D / 2 + 0.7, 0.15, 0.0])
    cam = Cam(*vista, ppb, centro, SIZE)
    chao = Painter(sprites, cam, SIZE, ground=sim.ColorCurve(GROUND).at(0))
    fundo = Image.new("RGB", SIZE, (150, 170, 190))
    d = ImageDraw.Draw(fundo)
    for i in range(-14, 22):
        for j in range(-16, 12):
            q = cam.project([(i, 0, j), (i + 1, 0, j), (i + 1, 0, j + 1), (i, 0, j + 1)])
            d.polygon([tuple(p[:2]) for p in q], fill=(121, 142, 78) if (i + j) % 2 else (113, 134, 72))
    fundo = np.asarray(fundo, np.float32) / 255
    camadas, sons = [], []
    for n, (f, t0, o, op) in enumerate(efeitos(cena)):
        res = sim.simulate(f, sprites.frames, seed=11 + n, ground=GROUND, **op)
        painter = Painter(sprites, Cam(*vista, ppb, centro - np.array(o, float), SIZE), SIZE, seed=11 + n,
                          scale=res.scale, ground=res.ground)
        camadas.append((res, painter, t0, f.radius))
        sons += [(s.tick + t0, s.sound, s.volume, s.pitch, None if s.until is None else s.until + t0)
                 for s in res.sounds]
    parado = [list(P._faces({k: v for k, v in P.matrizes({}).items() if not k.startswith("item")}))][0]
    quadros = []
    for t in range(TOTAL):
        img = fundo.copy()
        for res, painter, t0, raio in camadas:                     # o que fica no chão vai por baixo dos corpos
            k = t - t0
            if 0 <= k < len(res.decals) and res.decals[k]:
                img = painter.ground(img, res.decals[k], raio, None, k, k)
        m = cena.mats(t)
        faces = list(P._faces(m)) + list(_espessura(m)) + (list(_escudo(m)) if forma == "escudo" else [])
        corpos = [(faces, cena.giro(t), np.array([anda(t), 0, 0]), None)]
        for i, (x, z) in enumerate(cena.mobs):
            dt = t - cena.golpe_do_mob(i)
            empurra = (2.0 if forma == "escudo" else 0.45) * (1 - np.exp(-max(0, dt) / 2.5))
            corpos.append((parado, np.array([[0, 0, 1.0], [0, 1, 0], [-1, 0, 0]]), np.array([x + empurra, 0, z]),
                           (1.5, 0.75, 0.7) if 0 <= dt < 6 else (0.85, 1.05, 0.85)))
        img = _corpos(img, cam, corpos)
        for res, painter, t0, raio in camadas:
            k = t - t0
            if not 0 <= k < len(res.frames):
                continue
            pega = lambda l: l[k] if k < len(l) else ()
            painter.background = img
            img = painter.draw(res.frames[k], 1.0, (), raio, None, k, pega(res.meshes), pega(res.bolts),
                               pega(res.lights), (), 0.0, k, pega(res.ribbons), pega(getattr(res, "blades", [])))
        im = Image.fromarray((np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8))
        fase = ("parado" if t < LEAD else "arranque" if t < DASH else "corrida" if t < STOP else
                "freada" if t < STRIKE else "golpe" if t < STRIKE + 3 else "recuperação" if t <= STRIKE + C["recover"]
                else "livre")
        ImageDraw.Draw(im).text((8, 6), f"{cena.nome}  tick {t - LEAD}  {fase}", fill=(20, 20, 24), font=FONT)
        quadros.append(im)
    OUT.mkdir(parents=True, exist_ok=True)
    base = OUT / f"{forma}{sufixo}"
    nossos = _our_sounds("warrior_charge")
    trilha, falta = mix.track(sons, len(quadros), nossos)
    if falta:
        print("sem som:", falta)
    mix.video(quadros, trilha, base.with_suffix(".mp4"))
    lento = [q for q in quadros[LEAD - 1:STRIKE + 16] for _ in range(4)]
    lento[0].save(base.with_name(base.name + "_lento.gif"), save_all=True, append_images=lento[1:], duration=50, loop=0)
    picks = [LEAD + 1, DASH + 1, DASH + 3, STOP - 1, STOP, STRIKE, STRIKE + 1, STRIKE + 4]
    w, h = SIZE[0] * 3 // 4, SIZE[1] * 3 // 4
    folha = Image.new("RGB", (w * 2, h * 4))
    for i, t in enumerate(picks):
        folha.paste(quadros[t].resize((w, h), Image.LANCZOS), ((i % 2) * w, (i // 2) * h))
    folha.save(base.with_suffix(".png"))
    print("ok", base.with_suffix(".mp4"))


def pagina():
    secoes = []
    for forma, (nome, corr, cheg, *_x) in FORMAS.items():
        notas = {g.nome: g.nota for g in charge.golpes()}
        secoes.append(f"""<section><h2>{html.escape(nome)}</h2>
<p>{html.escape(notas['charge_' + corr])} {html.escape(notas['charge_' + cheg])}</p>
<div class="par"><figure><video controls loop preload="auto" src="{forma}.mp4"></video><figcaption>tempo real, com som</figcaption></figure>
<figure><img src="{forma}_lento.gif"><figcaption>4× mais lento</figcaption></figure></div></section>""")
    ours = _our_sounds("warrior_charge")
    soltos = []
    for s in W.sounds():
        partes = []
        for x in ours[s.id]:
            partes += [x, np.zeros(int(0.4 * mix.SR))]
        bank.write_ogg(OUT / f"{s.name}.ogg", np.concatenate(partes))
        soltos.append(f'<tr><th>{html.escape(s.subtitle[0])}</th><td><audio controls src="{s.name}.ogg"></audio></td></tr>')
    (OUT / "index.html").write_text(f"""<!doctype html><html lang="pt-br"><meta charset="utf-8">
<meta name="viewport" content="width=device-width"><title>Investida</title>
<style>:root{{color-scheme:light dark}}body{{font:16px/1.5 system-ui;max-width:1760px;margin:2rem auto;padding:0 16px}}
.par{{display:flex;flex-wrap:wrap;gap:16px}}figure{{margin:0;flex:1 1 480px}}video,img{{width:100%;border-radius:8px}}
figcaption{{opacity:.7;font-size:14px}}section{{margin:0 0 2.5rem}}th{{text-align:left;padding-right:1rem}}</style>
<h1>Investida: rank 1, 5 blocos</h1>
<p>As armas e os mobs são só para ler o tamanho. Nas adagas, ele atravessa o alvo e o corpo gira; a câmera do jogador não. A vista é de lado; tremor, luz do mundo e primeira pessoa só no jogo.</p>
{''.join(secoes)}<h2>Sons novos, sozinhos</h2><table>{''.join(soltos)}</table></html>""", encoding="utf-8")
    print("folha:", OUT / "index.html")


def main(argv):
    for f in argv or FORMAS:
        render(f)
    if not argv:
        pagina()
    for a in sorted(G.AVISOS):
        print("aviso:", a)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
