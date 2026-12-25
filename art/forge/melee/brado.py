"""Prévia do Brado com o jogador: os seis gestos, a onda, os mobs virando quando ela chega e os sons, nos ticks do `CONST`.

    python -m forge.melee.brado             todas as formas e a folha art/forge/out/melee/brado/index.html
    python -m forge.melee.brado escudo      só uma (sem refazer a página)

Rode antes `python -m forge.fx.v2 build war_cry`. Nada é escrito no mod. Corpos e armas: `esmagador.py` e `investida.py`.
"""
from __future__ import annotations

import html
import sys

import numpy as np
from PIL import Image, ImageDraw

from ..fx.preview import FONT, Cam
from ..fx.skills import war_cry as K
from ..fx.v2 import sim, textures
from ..fx.v2.onmob import _our_sounds
from ..fx.v2.preview import Painter
from ..fx.v2.sprites import Sprites
from ..sound import bank, mix
from . import golpe as G
from . import previa as P
from . import rig
from .esmagador import _arma, _modelo
from .golpes import cry
from .investida import TO_FX, _corpos

OUT = P.OUT / "brado"
C = K.CONST
LEAD, SIZE, GROUND = 5, (960, 480), "#7d6a48"
SAI = LEAD + C["windup"]
TOTAL = SAI + 40
R = C["radius"][0]
DUPLA = {"d": ("iron_sword", 0.62), "e": ("iron_sword", 0.62)}
#: forma -> nome, gesto, batida, modelo, itens das mãos
FORMAS = {
    "escudo": ("Arma e escudo", "shield", "shield", "steel_short_sword", None),
    "espada": ("Espada", "chest", "chest", "steel_short_sword", None),
    "machado": ("Machado", "chest", "chest", "iron_war_axe", None),
    "adaga": ("Adaga", "chest", "chest", "iron_dagger", None),
    "maca": ("Maça, sem escudo", "mace", "mace", "iron_mace", None),
    "espadao": ("Espadão", "greatsword", "greatsword", "iron_greatsword", None),
    "lanca": ("Lança", "spear", "spear", "iron_spear", None),
    "adagas": ("Adagas duplas", "blade", "blade", "iron_dagger", DUPLA),
    "katar": ("Katar", "blade", "blade", "iron_katar", DUPLA),
}
#: (x, z, para onde olhava em graus): o último fica fora do raio
MOBS = [(3.2, 1.4, 60), (-2.6, -3.4, 200), (6.3, -2.6, 310), (-7.6, 2.4, 120), (8.6, 3.2, 20), (10.9, -5.4, 90)]


def _gira(graus):
    """Quem olha para +X (graus 0) no espaço dos efeitos, girado em volta do prumo."""
    a = np.radians(graus)
    c, s = np.cos(a), np.sin(a)
    return np.array([[c, 0, -s], [0, 1, 0], [s, 0, c]]) @ TO_FX


def _escudo(m, vals=None):
    """O escudo na mão esquerda; `vals` = a pose do arquivo, quando a animação gira o pulso esquerdo (osso `left_item`)."""
    faces, disp = _modelo("ford_shield")
    v = (vals or {}).get("left_item", {})
    M = m["left_arm"] @ rig.hand_to_item(True, v.get("position", (0, 0, 0)), v.get("rotation", (0, 0, 0)),
                                         disp["thirdperson_lefthand"])
    for V, uv, n, t in faces:
        nn = M[:3, :3] @ n
        yield (np.c_[V, np.ones(4)] @ M.T)[:, :3], uv, nn / (np.linalg.norm(nn) or 1), t


def chega(x, z):
    d = float(np.hypot(x, z))
    return None if d > R else SAI + int(np.ceil(d / R * C["travel"]))


def render(forma):
    nome, gesto, batida, modelo, itens = FORMAS[forma]
    P.configurar(itens)
    g = {g.nome: g for g in cry.golpes()}[f"cry_{gesto}"]
    anim = g.exportar()
    sprites = Sprites(dict(textures.common()), {**textures.common_world(), **K.world_textures()})
    centro = np.array([0.6, 0.6, 0.0])
    vista = (-24, 24, 62)       # com +24 a arma do brado aponta para a câmera e some
    cam = Cam(*vista, centro, SIZE)
    fundo = Image.new("RGB", SIZE, (150, 170, 190))
    d = ImageDraw.Draw(fundo)
    for i in range(-26, 26):
        for j in range(-26, 26):
            q = cam.project([(i, 0, j), (i + 1, 0, j), (i + 1, 0, j + 1), (i, 0, j + 1)])
            d.polygon([tuple(p[:2]) for p in q], fill=(121, 142, 78) if (i + j) % 2 else (113, 134, 72))
    fundo = np.asarray(fundo, np.float32) / 255
    fx = {f.ident.removeprefix("war_cry_"): f for f in K.fx()}
    marca = fx["mark"]
    marca.hold = 44
    lista = [(fx["ready"], LEAD, (0, 0, 0))] + [(fx[f"beat_{batida}"], LEAD + b, (0, 0, 0)) for b in C["beats"]]
    lista.append((fx["wave"], SAI, (0, 0, 0)))
    lista += [(marca, chega(x, z), (x, 0, z)) for x, z, _ in MOBS if chega(x, z)]
    camadas, sons = [], []
    for n, (f, t0, o) in enumerate(lista):
        res = sim.simulate(f, sprites.frames, seed=11 + n, ground=GROUND)
        painter = Painter(sprites, Cam(*vista, centro - np.array(o, float), SIZE), SIZE, seed=11 + n, scale=res.scale,
                          ground=res.ground)
        camadas.append((res, painter, t0, f.radius))
        sons += [(s.tick + t0, s.sound, s.volume, s.pitch, None if s.until is None else s.until + t0) for s in res.sounds]
    for i, (x, z, _) in enumerate(MOBS):                # no jogo, a voz é a do próprio mob
        if chega(x, z):
            sons.append((chega(x, z) + 2 + i % 3, f"minecraft:entity.pillager.{'celebrate' if i % 2 else 'ambient'}",
                         round(0.75 - 0.04 * np.hypot(x, z), 2), 0.86 + 0.06 * i, None))
    parado = list(P._faces({k: v for k, v in P.matrizes({}).items() if not k.startswith("item")}))
    area = np.array([(R * np.cos(a), 0.02, R * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 73)])
    quadros, marcados = [], []
    for t in range(TOTAL):
        img = fundo.copy()
        for res, painter, t0, raio in camadas:
            k = t - t0
            if 0 <= k < len(res.decals) and res.decals[k]:
                img = painter.ground(img, res.decals[k], raio, None, k, k)
        vals = P.pose_em(anim, min(max(0.0, t - LEAD), g.fim))
        m = P.matrizes(vals)
        faces = list(P._faces({k: v for k, v in m.items() if not k.startswith("item")})) + list(_arma(modelo, m, vals))
        if forma == "escudo":
            faces += list(_escudo(m))
        corpos = [(faces, TO_FX, np.zeros(3), None)]
        for x, z, olhava in MOBS:
            c = chega(x, z)
            u = 0.0 if c is None else min(1.0, max(0.0, (t - c) / 3))
            alvo = np.degrees(np.arctan2(-z, -x))
            falta = (alvo - olhava + 180) % 360 - 180
            anda = 0.0 if c is None else max(0, t - c - 7) * 0.085
            p = np.array([x, 0, z]) * (1 - min(anda, np.hypot(x, z) - 1.6) / np.hypot(x, z))
            p[1] = 0.12 * np.sin(np.pi * u)
            corpos.append((parado, _gira(olhava + falta * u), p, (0.85, 1.05, 0.85) if c else (0.8, 0.8, 0.95)))
        img = _corpos(img, cam, corpos, chao=True)
        for (res, painter, t0, raio), (f, _, o) in zip(camadas, lista):
            k = t - t0
            if not 0 <= k < len(res.frames):
                continue
            pega = lambda l: l[k] if k < len(l) else ()
            if f is marca:                              # a marca anda com o mob
                dist = float(np.hypot(o[0], o[2]))
                f2 = 1 - min(max(0, k - 7) * 0.085, dist - 1.6) / dist
                painter.cam = Cam(*vista, centro - np.array(o, float) * f2, SIZE)
            painter.background = img
            img = painter.draw(res.frames[k], 1.0, (), raio, None, k, pega(res.meshes), pega(res.bolts), pega(res.lights),
                               (), 0.0, k, pega(res.ribbons), pega(getattr(res, "blades", [])))
        im = Image.fromarray((np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8))
        k = t - LEAD
        fase = ("parado" if k < 0 else "batida" if k in C["beats"] else "preparo" if t < SAI else "BRADO" if t == SAI else
                "a onda corre" if t <= SAI + C["travel"] else "provocados")
        ImageDraw.Draw(im).text((8, 6), f"{nome}  tick {k}  {fase}", fill=(20, 20, 24), font=FONT)
        quadros.append(im)
        im = im.copy()
        ImageDraw.Draw(im).line([tuple(p[:2]) for p in cam.project(area)], fill=(215, 60, 50), width=1)
        marcados.append(im)
    OUT.mkdir(parents=True, exist_ok=True)
    base = OUT / forma
    trilha, falta = mix.track(sons, len(quadros), _our_sounds("war_cry"))
    if falta:
        print("sem som:", falta)
    mix.video(quadros, trilha, base.with_suffix(".mp4"))
    lento = [q for q in marcados[LEAD:SAI + 18] for _ in range(4)]
    lento[0].save(OUT / f"{forma}_lento.gif", save_all=True, append_images=lento[1:], duration=50, loop=0)
    b1, b2 = C["beats"]
    picks = [LEAD + b1 - 2, LEAD + b1, LEAD + b2 - 2, LEAD + b2, SAI - 2, SAI, SAI + 4, SAI + 7, SAI + 12, SAI + 30]
    w, h = SIZE[0] * 3 // 4, SIZE[1] * 3 // 4
    folha = Image.new("RGB", (w * 2, h * 5))
    for i, t in enumerate(picks):
        folha.paste(marcados[t].resize((w, h), Image.LANCZOS), ((i % 2) * w, (i // 2) * h))
    folha.save(base.with_suffix(".png"))
    print("ok", forma)


def pagina():
    notas = {g.nome: g.nota for g in cry.golpes()}
    secoes = [f"""<section><h2>{html.escape(nome)}</h2><p>{html.escape(notas['cry_' + gesto])}</p>
<div class="par"><figure><video controls loop preload="auto" src="{forma}.mp4"></video><figcaption>tempo real, com som</figcaption></figure>
<figure><img src="{forma}_lento.gif" alt=""><figcaption>4× mais lento; em vermelho, o raio de jogo</figcaption></figure></div></section>"""
              for forma, (nome, gesto, *_r) in FORMAS.items()]
    ours, soltos = _our_sounds("war_cry"), []
    for s in K.sounds():
        partes = []
        for x in ours[s.id]:
            partes += [x, np.zeros(int(0.4 * mix.SR))]
        bank.write_ogg(OUT / f"{s.name}.ogg", np.concatenate(partes))
        soltos.append(f'<tr><th>{html.escape(s.subtitle[0])}</th><td><audio controls src="{s.name}.ogg"></audio></td></tr>')
    icone = P.OUT.parent / "pixel" / "skill_war_cry_composed.png"
    if icone.exists():
        (OUT / "icone.png").write_bytes(icone.read_bytes())
    (OUT / "index.html").write_text(f"""<!doctype html><html lang="pt-br"><meta charset="utf-8">
<meta name="viewport" content="width=device-width"><title>Brado</title>
<style>:root{{color-scheme:light dark}}body{{font:16px/1.5 system-ui;max-width:1760px;margin:2rem auto;padding:0 16px}}
.par{{display:flex;flex-wrap:wrap;gap:16px}}figure{{margin:0;flex:1 1 480px}}video,img{{width:100%;border-radius:8px}}
figcaption{{opacity:.7;font-size:14px}}section{{margin:0 0 2.5rem}}th{{text-align:left;padding-right:1rem}}</style>
<h1><img src="icone.png" style="width:96px;image-rendering:pixelated;vertical-align:middle" alt=""> Brado: rank 1, raio de 10 blocos</h1>
<p>Os mobs são só para ler o tamanho; o azulado está fora do raio e não ouve. As vozes deles aqui são de saqueador: no jogo, cada
mob usa a própria. Tremor, luz do mundo e primeira pessoa só no jogo.</p>
{''.join(secoes)}<h2>Sons novos, sozinhos</h2><p>No jogo eles tocam junto com gravações, como nos vídeos.</p><table>{''.join(soltos)}</table></html>""",
                                  encoding="utf-8")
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
