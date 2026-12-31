"""A prévia das animações de golpe: lê o arquivo exportado (os valores que a biblioteca lê) e desenha o jogador pelas
contas do jogo (rig.py), com a pele padrão e a espada de ferro do jogo na mão, a forma do golpe no chão e o caminho
da ponta da lâmina. Gera GIFs (tempo real e câmera lenta) e a folha de revisão em HTML.
"""
from __future__ import annotations

import html
import io
import json
import math
import zipfile
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from ..color import ROOT
from ..render import Camera, raster_into, rx, ry, rz, sc, tr
from . import golpe as G
from . import rig

MC_JAR = ROOT.parent / "build" / "moddev" / "artifacts" / "neoforge-21.1.267-client-extra-aka-minecraft-resources.jar"
OUT = ROOT / "forge" / "out" / "melee"
BG = (236, 233, 240)
_L0 = np.array([-0.2, 1.0, 0.7]); _L0 /= np.linalg.norm(_L0)
_L1 = np.array([0.2, 1.0, -0.7]); _L1 /= np.linalg.norm(_L1)

VIEWS = (("frente 3/4", 35, 18), ("lado", 90, 6), ("de cima", 20, 68))

# a arma de cada mão na prévia: (textura de item do jogo, escala em volta do punho[, giro no cabo]); a família diz no ITENS do módulo
# dela (o item de verdade sai da /forja-item; aqui é só para ler o tamanho)
ITENS = {"d": ("iron_sword", 1.0), "e": None}
COR_RASTRO = {"d": (40, 110, 220), "e": (230, 130, 30)}


def configurar(itens=None):
    global ITENS
    ITENS = {"d": ("iron_sword", 1.0), "e": None}
    if itens:
        ITENS.update(itens)


def _escala(s, giro=0):
    """A escala em volta do punho e, com ``giro`` (graus), a arma rodada em volta do cabo (display do modelo 3D)."""
    g = rig.GRIP_ITEM
    m = tr(*g) @ sc(s, s, s)
    if giro:
        m = m @ rig.m4(G._axis_angle(rig.TIP_ITEM - g, math.radians(giro)))
    return m @ tr(*(-g))


@lru_cache(None)
def _tex(path):
    with zipfile.ZipFile(MC_JAR) as z:
        return np.asarray(Image.open(io.BytesIO(z.read(path))).convert("RGBA"), float)


def skin():
    return _tex("assets/minecraft/textures/entity/player/wide/steve.png")


def _forja(lado):
    """O item da mão, se for um modelo 3D da forja ("3d:<id>" no ITENS): (faces, display instalado)."""
    nome = ITENS[lado][0]
    if not nome.startswith("3d:"):
        return None
    from .esmagador import _modelo
    faces, disp = _modelo(nome[3:])
    return faces, disp["thirdperson_lefthand" if lado == "e" else "thirdperson_righthand"]


def item_tex(name="iron_sword"):
    return _tex(f"assets/minecraft/textures/item/{name}.png")

# ---------------------------------------------------------------------------------------------------- o arquivo

def _sample_track(track, t_s):
    keys = sorted((float(k), np.array(v, float)) for k, v in track.items())
    if t_s <= keys[0][0]:
        return keys[0][1]
    for (ta, va), (tb, vb) in zip(keys, keys[1:]):
        if t_s <= tb:
            u = (t_s - ta) / max(1e-9, tb - ta)
            return va * (1 - u) + vb * u
    return keys[-1][1]


def pose_em(anim, t_ticks):
    """Os valores do arquivo no tick t (interpolação linear, como a biblioteca com as chaves cozidas)."""
    t_s = t_ticks / 20.0
    out = {}
    for bone, tracks in anim["bones"].items():
        out[bone] = {k: _sample_track(v, t_s) for k, v in tracks.items()}
    return out


def matrizes(vals):
    """Matriz de cada peça e do item (espaço da prévia, blocos) a partir dos valores do arquivo."""
    body = vals.get("body", {})
    B = rig.body_matrix(body.get("position", (0, 0, 0)), body.get("rotation", (0, 0, 0))) @ rig.MODEL
    mats = {}
    for name, (pivot, _, _, _) in rig.PARTS.items():
        v = vals.get(name, {})
        p = v.get("position", np.zeros(3))
        r = v.get("rotation")
        x, y, z = p[0] + pivot[0], -p[1] + pivot[1], p[2] + pivot[2]
        e = np.radians(r) if r is not None else np.zeros(3)
        mats[name] = B @ tr(x * rig.PX, y * rig.PX, z * rig.PX) @ rz(e[2]) @ ry(e[1]) @ rx(e[0])
    for lado, braco, osso in (("d", "right_arm", "right_item"), ("e", "left_arm", "left_item")):
        if not ITENS.get(lado):
            continue
        item = vals.get(osso, {})
        mats["item_" + lado] = (mats[braco] @ rig.hand_to_item(lado == "e", item.get("position", (0, 0, 0)),
                                                              item.get("rotation", (0, 0, 0)),
                                                              (_forja(lado) or (None, None))[1])
                                @ _escala(*ITENS[lado][1:]))
    return mats


def ponta(mats, lado="d"):
    m = mats["item_" + lado]
    return (m @ np.r_[rig.TIP_ITEM, 1])[:3], (m @ np.r_[rig.GRIP_ITEM, 1])[:3]

# ---------------------------------------------------------------------------------------------------- desenho

def _faces(mats):
    for name, (pivot, (origin, size), uv, mirror) in rig.PARTS.items():
        m = mats[name]
        layers = [(uv, 0.0)]
        ov = rig.OVERLAYS.get(name)
        if ov:
            layers.append(ov)
        for (u, v), grow in layers:
            for verts, uvs, n in rig.cube_faces(origin, size, (u, v), grow, mirror):
                P = (np.c_[verts * rig.PX, np.ones(4)] @ m.T)[:, :3]
                nn = m[:3, :3] @ n
                yield P, uvs, nn / (np.linalg.norm(nn) or 1), skin()
    for lado in ("d", "e"):
        m = mats.get("item_" + lado)
        if m is None:
            continue
        if _forja(lado):
            for V, uv, n, t in _forja(lado)[0]:
                nn = m[:3, :3] @ n
                yield (np.c_[V, np.ones(4)] @ m.T)[:, :3], uv, nn / (np.linalg.norm(nn) or 1), t
            continue
        P = np.array([[0, 0, 0.5, 1], [1, 0, 0.5, 1], [1, 1, 0.5, 1], [0, 1, 0.5, 1]], float) @ m.T
        uvs = np.array([[0, 16], [16, 16], [16, 0], [0, 0]], float)
        n = m[:3, :3] @ np.array([0, 0, 1.0])
        yield P[:, :3], uvs, n / (np.linalg.norm(n) or 1), item_tex(ITENS[lado][0])


def desenhar(mats, cam, rastros=(), forma=None, ssaa=2):
    W, H = cam.size
    img = np.zeros((H * ssaa, W * ssaa, 3)); img[:] = BG
    zb = np.full((H * ssaa, W * ssaa), -1e9)
    cam2 = Camera(cam.yaw, cam.pitch, cam.scale * ssaa, cam.center, (W * ssaa, H * ssaa))
    # chão
    for i in range(-48, 48, 8):
        for j in range(-48, 48, 8):
            P = np.array([[i, 0, j], [i + 8, 0, j], [i + 8, 0, j + 8], [i, 0, j + 8]], float)
            shade = 0.9 if ((i + j) // 8) % 2 == 0 else 0.85
            base = np.array(BG) * shade
            raster_into(img, zb, cam2.project(P), np.zeros((4, 2)),
                        lambda u, v, base=base: (np.broadcast_to(base, u.shape + (3,)), np.ones(u.shape)))
    for P, UV, n, tex in _faces(mats):
        lit = min(1.0, 0.4 + 0.6 * (max(0.0, n @ _L0) + max(0.0, n @ _L1)))
        th, tw = tex.shape[:2]

        def color_fn(u, v, lit=lit, tex=tex, tw=tw, th=th):
            iu = np.clip(np.floor(u - 1e-4 * np.sign(u)), 0, tw - 1).astype(int)
            iv = np.clip(np.floor(v - 1e-4 * np.sign(v)), 0, th - 1).astype(int)
            t = tex[iv, iu]
            return t[..., :3] * lit, t[..., 3] / 255.0
        raster_into(img, zb, cam2.project(P * 16.0), UV, color_fn)
    out = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).resize((W, H), Image.LANCZOS)
    d = ImageDraw.Draw(out)
    if forma:
        pts = cam.project(np.array(forma) * 16.0)
        d.line([tuple(p[:2]) for p in pts], fill=(200, 60, 60), width=1)
    for lado, rastro in rastros:
        if len(rastro) > 1:
            pts = cam.project(np.array(rastro) * 16.0)
            d.line([tuple(p[:2]) for p in pts], fill=COR_RASTRO[lado], width=2)
    return out


def forma_no_chao(shape):
    """O contorno da forma do golpe no chão (blocos, espaço da prévia: frente = −Z)."""
    if not shape:
        return None
    tipo = shape.get("type", "arc")
    if tipo == "arc":
        r, a = shape.get("range", 3.0), math.radians(shape.get("angle", 90))
        pts = [(0, 0.02, 0)]
        for i in range(25):
            th = -a / 2 + a * i / 24
            pts.append((math.sin(th) * r, 0.02, -math.cos(th) * r))
        pts.append((0, 0.02, 0))
        return pts
    if tipo == "line":
        r, w = shape.get("range", 3.0), shape.get("width", 1.0) / 2
        return [(-w, 0.02, 0), (-w, 0.02, -r), (w, 0.02, -r), (w, 0.02, 0), (-w, 0.02, 0)]
    if tipo == "circle":
        c, rad = shape.get("offset", 0.0), shape.get("radius", 2.0)
        return [(math.sin(2 * math.pi * i / 32) * rad, 0.02, -c - math.cos(2 * math.pi * i / 32) * rad)
                for i in range(33)]
    return None


def _barra(img, g, t):
    """A linha do tempo embaixo: preparo (amarelo), ativo (vermelho), recuperação (cinza), cursor."""
    W, H = img.size
    d = ImageDraw.Draw(img)
    fim = g.fim or 1
    y0 = H - 10
    if g.indice is not None:
        segs = ((0, g.W, (230, 190, 60)), (g.W, g.W + g.A, (215, 70, 60)), (g.W + g.A, fim, (150, 150, 160)))
    else:
        segs = ((0, g.loop_desde or 0, (230, 190, 60)), (g.loop_desde or 0, fim, (120, 160, 220)))
    for a, b, c in segs:
        d.rectangle([a / fim * (W - 1), y0, b / fim * (W - 1), H - 1], fill=c)
    x = min(t, fim) / fim * (W - 1)
    d.line([(x, y0 - 3), (x, H - 1)], fill=(20, 20, 20), width=2)
    return img


def quadro(g, anim, t, cams, rastro_ate=True):
    vals = pose_em(anim, t)
    mats = matrizes(vals)
    rastros = []
    if g.indice is not None and rastro_ate:
        janelas = [("d", g.W)]
        if g.offhand and ITENS.get("e"):
            janelas.append(("e", g.W + g.offhand.get("delay", 3)))
        for lado, a0 in janelas:
            steps = np.arange(max(0.0, a0 - 1), min(t, a0 + g.A + 1) + 1e-6, 0.25)
            rastros.append((lado, [ponta(matrizes(pose_em(anim, s)), lado)[0] for s in steps]))
    forma = forma_no_chao(g.forma)
    imgs = [desenhar(mats, cam, rastros, forma) for cam in cams]
    W, H = imgs[0].size
    out = Image.new("RGB", (W * len(imgs), H), BG)
    for i, im in enumerate(imgs):
        out.paste(_barra(im, g, t), (i * W, 0))
    return out


def cameras(size=(260, 260), scale=5.2):
    """Frente 3/4 e lado de perto; de cima mais longe, para caber a forma do golpe no chão."""
    out = []
    for nome, yaw, pitch in VIEWS:
        if nome == "de cima":
            out.append(Camera(yaw, pitch, scale * 0.42, (0, 0, -34), size))
        else:
            out.append(Camera(yaw, pitch, scale, (0, 15, -8), size))
    return out


def gif(g, anim, path, slow=1.0, fps=20):
    cams = cameras()
    dt = 20.0 / fps / slow
    n = int(math.ceil((g.fim + 6) / dt))
    frames = [quadro(g, anim, min(i * dt, g.fim), cams) for i in range(n)]
    frames[0].save(path, save_all=True, append_images=frames[1:], duration=int(1000 / fps), loop=0, disposal=2)


def revisao(familia, golpes, notas="", slow=4.0, itens=None):
    """out/melee/<família>/index.html com os GIFs (tempo real e lento) de cada animação."""
    configurar(itens)
    pasta = OUT / familia
    pasta.mkdir(parents=True, exist_ok=True)
    data = json.loads((G.SAIDA / f"{familia}.json").read_text(encoding="utf-8"))["animations"]
    linhas = []
    for g in golpes:
        anim = data[g.nome]
        gif(g, anim, pasta / f"{g.nome}.gif")
        gif(g, anim, pasta / f"{g.nome}_lento.gif", slow=slow)
        fases = (f"preparo {g.W} · ativo {g.A} · recuperação {g.R} ticks" if g.indice is not None
                 else f"entra em {g.loop_desde:g} ticks, depois repete até sair" if g.loop_desde is not None else f"{g.fim:g} ticks")
        forma = g.forma
        fx = ""
        if forma:
            fx = f"{forma.get('type')} " + ", ".join(f"{k} {v}" for k, v in forma.items() if k != "type")
        linhas.append(f"""
<section><h2>{html.escape(g.nome)} · {html.escape(g.golpe_nome)}</h2>
<p class="meta">{fases}{' · forma: ' + html.escape(fx) if fx else ''}</p>
<p>{html.escape(g.nota)}</p>
<div class="par"><figure><img src="{g.nome}.gif"><figcaption>tempo real</figcaption></figure>
<figure><img src="{g.nome}_lento.gif"><figcaption>{slow:g}× mais lento</figcaption></figure></div></section>""")
    page = f"""<!DOCTYPE html><html lang="pt-br"><head><meta charset="utf-8">
<title>Golpes: {html.escape(familia)}</title>
<style>body{{font:15px/1.5 system-ui,sans-serif;margin:24px auto;max-width:1660px;background:#f6f5f8;color:#222}}
section{{background:#fff;border-radius:10px;padding:14px 18px;margin:16px 0;box-shadow:0 1px 3px #0002}}
h2{{margin:0 0 4px;font-size:18px}}.meta{{color:#666;margin:0 0 6px}}.par{{display:flex;gap:16px;flex-wrap:wrap}}
figure{{margin:0}}figcaption{{color:#777;font-size:13px}}img{{image-rendering:pixelated;max-width:100%}}</style>
</head><body><h1>Golpes do jogador: {html.escape(familia)}</h1>
<p>{html.escape(notas)}</p>
<p class="meta">Três vistas por quadro: frente 3/4, lado e de cima. Vermelho no chão: a área do golpe. Azul: o caminho
da ponta da lâmina no ativo (laranja: a da mão esquerda). A arma é um item do jogo em escala, só para ler o tamanho. Barra: preparo (amarelo), ativo (vermelho), recuperação (cinza); na carga, a entrada
(amarelo) e o loop (azul). Desenho pelas contas do jogo, a partir do arquivo que vai para o mod.</p>
{''.join(linhas)}</body></html>"""
    (pasta / "index.html").write_text(page, encoding="utf-8")
    indice()
    return pasta / "index.html"


def indice():
    """out/melee/index.html: uma linha por família que já tem folha, com o primeiro golpe de cada uma."""
    linhas = []
    for pasta in sorted(p for p in OUT.iterdir() if (p / "index.html").exists()):
        gifs = sorted(g.name for g in pasta.glob("*.gif") if not g.stem.endswith("_lento"))
        prim = next((g for g in gifs if g.endswith("_1.gif")), gifs[0] if gifs else "")
        linhas.append(f'<a href="{pasta.name}/index.html"><figure><img src="{pasta.name}/{prim}">'
                      f'<figcaption>{html.escape(pasta.name)} ({len(gifs)} animações)</figcaption></figure></a>')
    page = f"""<!DOCTYPE html><html lang="pt-br"><head><meta charset="utf-8"><title>Golpes do jogador</title>
<style>body{{font:15px/1.5 system-ui,sans-serif;margin:24px auto;max-width:1660px;background:#f6f5f8;color:#222}}
a{{color:inherit;text-decoration:none}}.grade{{display:flex;flex-wrap:wrap;gap:14px}}
figure{{margin:0;background:#fff;border-radius:10px;padding:8px;box-shadow:0 1px 3px #0002}}
img{{image-rendering:pixelated;width:520px}}figcaption{{font-weight:600}}</style></head><body>
<h1>Golpes do jogador: todas as famílias</h1><p>Clique numa família para a folha com todos os golpes.</p>
<div class="grade">{''.join(linhas)}</div></body></html>"""
    (OUT / "index.html").write_text(page, encoding="utf-8")
    return OUT / "index.html"
