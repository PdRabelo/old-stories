"""Prévia do Golpe Esmagador com o jogador: animação cozida, efeitos, rastro, acertos e sons nos ticks do `CONST`.

    python -m forge.melee.esmagador            todas as formas e a folha art/forge/out/melee/esmagador/index.html
    python -m forge.melee.esmagador maca       só uma (sem refazer a página)

Rode antes `python -m forge.fx.v2 build crushing_blow`. Nada é escrito no mod. O desenho dos corpos é o da `investida.py`.
"""
from __future__ import annotations

import html
import json
import sys
from functools import lru_cache

import numpy as np
import soundfile as sf
from PIL import Image, ImageDraw

from ..fx.preview import FONT, Cam
from ..fx.skills import crushing_blow as K
from ..fx.v2 import sim, textures
from ..fx.v2.onmob import _our_sounds
from ..fx.v2.preview import Painter
from ..fx.v2.sprites import ASSETS, Sprites
from ..sound import bank, mix
from ..render import rx, ry, rz
from . import golpe as G
from . import previa as P
from . import rig, sons
from .golpes import crushing
from .investida import TO_FX, _corpos, _do_mod

OUT = P.OUT / "esmagador"
C = K.CONST
LEAD, SIZE, GROUND = 5, (900, 440), "#7d6a48"
HIT = LEAD + C["windup"]
TOTAL = HIT + 44
#: forma -> nome, animação, família, passo à frente, mobs (x, z), centro da câmera, pixels por bloco, inclinação
FORMAS = {
    "espada": ("Espada", "sword", "sword", C["sword_step"], [(2.6, 0), (4.9, 0.2)], 2.8, 92, 20),
    "espadao": ("Espadão", "greatsword", "greatsword", 0.0, [(2.4, 0), (4.4, 0.7), (6.4, -0.5)], 3.6, 78, 24),
    "machado": ("Machado", "axe", "axe", 0.0, [(2.15, 0)], 1.4, 112, 18),
    "maca": ("Maça", "mace", "mace", 0.0, [(2.4, 0.4), (-1.9, -1.3), (0.4, -2.7)], 0.3, 88, 30),
    "lanca": ("Lança", "spear", "spear", C["spear_step"], [(4.0, 0), (5.4, 0.1), (6.9, -0.1), (8.2, 0.1)], 4.2, 78, 20),
    "adaga": ("Adaga", "dagger", "dagger", 0.0, [(1.55, 0)], 1.1, 116, 18),
    "adagas": ("Adagas duplas", "dual_daggers", "dagger", 0.0, [(1.55, 0)], 1.1, 116, 18),
    "katar": ("Katar", "katar", "katar", 0.0, [(1.9, 0)], 1.1, 116, 18),
}
AREA = {"espada": ("line", 1.0, C["sword"]), "espadao": ("line", 2.0, C["greatsword"]), "maca": ("circle", C["mace"]),
        "lanca": ("line", 1.0, C["spear"]), "machado": ("arc", 45, C["axe"])}
ITENS = {f: __import__(f"forge.melee.golpes.{f}", fromlist=["ITENS"]) for f in
         ("greatsword", "axe", "mace", "spear", "dagger", "dual_daggers", "katar")}


class Cena:
    def __init__(self, forma):
        self.forma = forma
        self.nome, anim, self.fam, self.passo, self.mobs, *_ = FORMAS[forma]
        P.configurar(getattr(ITENS.get(anim), "ITENS", None))
        self.g = {g.nome: g for g in crushing.golpes()}[f"crushing_{anim}"]
        self.anim, self.cache = self.g.exportar(), {}

    def x(self, t):
        u = min(1.0, max(0.0, (t - (HIT - 2)) / 2))
        return self.passo * u * u

    def mats(self, t):
        k = round(t * 8) / 8
        if k not in self.cache:
            self.cache[k] = P.matrizes(P.pose_em(self.anim, min(max(0.0, k - LEAD), self.g.fim)))
        return self.cache[k]

    def lamina(self, t, a, b, lado="d"):
        ponta, punho = P.ponta(self.mats(t), lado)
        o = np.array([self.x(t), 0, 0])
        return tuple(tuple(TO_FX @ (punho + (ponta - punho) * f) + o) for f in (a, b))

    def golpe_do_mob(self, i):
        x = self.mobs[i][0]
        if self.forma == "espadao":
            return HIT + max(0, int(round((x - 1.0) / C["rift_speed"])))
        return HIT + (self.forma not in AREA)


def _terra(topo):
    """Uma textura 16×16 com ruído, para ler o bloco sem fingir que é o do jogo."""
    rng = np.random.default_rng(3)
    cor = np.array((118, 138, 75) if topo else (121, 86, 58), float) * rng.uniform(0.82, 1.12, (16, 16))[..., None]
    if not topo:
        cor[:3] = np.array((104, 124, 66)) * rng.uniform(0.85, 1.1, (3, 16))[..., None]
    return np.dstack([cor, np.full((16, 16), 255.0)])


TOPO, LADO = _terra(True), _terra(False)


def _colunas(parts):
    """As colunas do `ground_wave` acima do chão, com profundidade (o desenho comum as mostra inteiras, por cima de tudo)."""
    uv = np.array([[0, 0], [16, 0], [16, 16], [0, 16]], float)
    for x, y, z, *_ in parts:
        h = y + 0.5
        a, b, c, d = x - 0.5, x + 0.5, z - 0.5, z + 0.5
        yield np.array([[a, h, c], [b, h, c], [b, h, d], [a, h, d]]), uv, np.array([0, 1.0, 0]), TOPO
        baixo = np.array([[0, 0], [16, 0], [16, 16 * h], [0, 16 * h]])
        for p, q, n in (((a, d), (b, d), (0, 0, 1.0)), ((b, c), (a, c), (0, 0, -1.0)), ((b, d), (b, c), (1.0, 0, 0)),
                        ((a, c), (a, d), (-1.0, 0, 0))):
            yield np.array([[p[0], h, p[1]], [q[0], h, q[1]], [q[0], 0, q[1]], [p[0], 0, p[1]]]), baixo, np.array(n), LADO


MODELO = {"espada": "steel_short_sword", "espadao": "iron_greatsword", "machado": "iron_war_axe", "maca": "iron_mace",
          "lanca": "iron_spear", "adaga": "iron_dagger", "adagas": "iron_dagger", "katar": "iron_katar"}


@lru_cache(None)
def _modelo(nome):
    base = ASSETS / "oldstories"
    m = json.loads((base / "models/item/3d" / f"{nome}.json").read_text(encoding="utf-8"))
    tex = {k: np.asarray(Image.open(base / "textures" / (v.split(":")[1] + ".png")).convert("RGBA"), float)
           for k, v in m["textures"].items()}
    faces = []
    for e in m["elements"]:
        (x0, y0, z0), (x1, y1, z1) = np.array(e["from"]) / 16, np.array(e["to"]) / 16
        R, o = np.eye(3), np.zeros(3)
        r = e.get("rotation")
        if r:
            a, eixo = np.radians(r["angle"]), r["axis"]
            R, o = {"x": rx, "y": ry, "z": rz}[eixo](a)[:3, :3], np.array(r["origin"]) / 16
        cantos = {"north": ([(x1, y1, z0), (x0, y1, z0), (x0, y0, z0), (x1, y0, z0)], (0, 0, -1)),
                  "south": ([(x0, y1, z1), (x1, y1, z1), (x1, y0, z1), (x0, y0, z1)], (0, 0, 1)),
                  "west": ([(x0, y1, z0), (x0, y1, z1), (x0, y0, z1), (x0, y0, z0)], (-1, 0, 0)),
                  "east": ([(x1, y1, z1), (x1, y1, z0), (x1, y0, z0), (x1, y0, z1)], (1, 0, 0)),
                  "up": ([(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)], (0, 1, 0)),
                  "down": ([(x0, y0, z1), (x1, y0, z1), (x1, y0, z0), (x0, y0, z0)], (0, -1, 0))}
        for lado, f in e["faces"].items():
            t = tex[f["texture"].lstrip("#")]
            u0, v0, u1, v1 = np.array(f["uv"]) / 16 * (t.shape[1], t.shape[0], t.shape[1], t.shape[0])
            uv = np.roll(np.array([(u0, v0), (u1, v0), (u1, v1), (u0, v1)], float), f.get("rotation", 0) // 90, axis=0)
            V, n = cantos[lado]
            faces.append(((np.array(V) - o) @ R.T + o, uv, R @ np.array(n, float), t))
    return faces, m["display"]


def _arma(nome, m, vals):
    """A arma da forja na mão, com o modelo e o `display` instalados."""
    faces, disp = _modelo(nome)
    for lado, braco, osso, chave in (("d", "right_arm", "right_item", "thirdperson_righthand"),
                                     ("e", "left_arm", "left_item", "thirdperson_lefthand")):
        if "item_" + lado not in m:
            continue
        v = vals.get(osso, {})
        M = m[braco] @ rig.hand_to_item(lado == "e", v.get("position", (0, 0, 0)), v.get("rotation", (0, 0, 0)), disp[chave])
        for V, uv, n, t in faces:
            nn = M[:3, :3] @ n
            yield (np.c_[V, np.ones(4)] @ M.T)[:, :3], uv, nn / (np.linalg.norm(nn) or 1), t


def _instalados():
    """Os sons nossos que já estão no mod (acertos e rastros das armas)."""
    base = ASSETS / "oldstories"
    out = {}
    for ev, d in json.loads((base / "sounds.json").read_text(encoding="utf-8")).items():
        if ev.startswith("fx.melee_"):
            out["oldstories:" + ev] = [_ogg(base / "sounds" / (_nome(s).split(":")[-1] + ".ogg")) for s in d["sounds"]]
    return out


def _nome(s):
    return s if isinstance(s, str) else s["name"]


def _ogg(p):
    return sf.read(str(p), always_2d=True)[0].mean(axis=1)


def _rastro(cena, lado="d", t0=HIT - 2, t1=HIT + 1, som=True):
    f = _do_mod(f"melee_trail_{cena.fam}")
    f.layers = [c for c in f.layers if som or c["type"] != "sound"]
    for c in f.layers:
        if c["type"] == "blade":
            c["to"] = t1 - t0
    if cena.forma == "lanca":                           # a faixa atravessada que avança até o alcance (15.6b do corpo a corpo)
        def pontas(t, a, b):
            d = 0.7 + (C["spear"] - 0.8) * min(1.0, max(0.0, t / (t1 - t0)))
            x = cena.x(HIT) + d
            return (x, 1.05, -0.22 + 0.44 * a), (x, 1.05, -0.22 + 0.44 * b)
        return f, HIT, (0, 0, 0), {"blade_ends": pontas}
    return f, t0, (0, 0, 0), {"blade_ends": lambda t, a, b: cena.lamina(t0 + t, a, b, lado)}


def efeitos(cena):
    """[(efeito, tick, origem, opções)] como o jogo vai tocar."""
    fx = {f.ident.removeprefix("crushing_blow_"): f for f in K.fx()}
    forma, pe = cena.forma, (cena.x(HIT), 0, 0)
    out = [(fx["ready"], LEAD, (0, 0, 0), {})]
    for lado in ("d", "e") if P.ITENS.get("e") else ("d",):
        t0 = LEAD + C["glint"]
        punho = np.array(cena.lamina(t0, 0, 1, lado)[0])
        ponta = np.array(cena.lamina(t0 + 3, 0, 1, lado)[1])
        out.append((fx["glint"], t0, tuple(punho), {"motion": {"start": (0, 0, 0), "velocity": tuple((ponta - punho) / 3),
                                                              "ticks": 3}}))
    peito = [((x - 0.3, 1.1, z), cena.golpe_do_mob(i)) for i, (x, z) in enumerate(cena.mobs)]
    if forma in ("espada", "espadao", "maca", "lanca"):
        out.append((fx[{"espada": "sword", "espadao": "greatsword", "maca": "mace", "lanca": "spear"}[forma]], HIT, pe, {}))
        acerto = fx[f"hit_{cena.fam}"] if forma in ("espadao", "maca") else _do_mod(f"melee_heavy_{cena.fam}")
        out += [(acerto, t, p, {}) for p, t in peito]
        out.append(_rastro(cena))
    elif forma == "machado":
        (p, _), rip = peito[0], HIT + C["rip_delay"]
        x, z = cena.mobs[0]
        out += [(_do_mod("melee_heavy_axe"), HIT, p, {}), (fx["axe"], HIT, p, {}), (fx["axe_rip"], rip, p, {}),
                (fx["axe_stain"], rip, (x - 0.25, 0, z), {}), _rastro(cena), _rastro(cena, "d", rip - 1, rip + 2, False)]
    else:
        out.append((fx["stab"], HIT, pe, {}))
        vezes = {"adaga": [1], "adagas": [1, 4], "katar": [1, 4, 7]}[forma]
        out += [(_do_mod(f"melee_heavy_{cena.fam}"), HIT + v, peito[0][0], {}) for v in vezes]
        out.append(_rastro(cena, "d", HIT - 1, HIT + (9 if forma == "katar" else 2)))
        if P.ITENS.get("e"):
            out.append(_rastro(cena, "e", HIT + 2, HIT + 5, False))
    return out


def _contorno(forma, x0):
    if forma not in AREA:
        return None
    tipo, *m = AREA[forma]
    if tipo == "line":
        w, r = m[0] / 2, m[1]
        pts = [(0, -w), (r, -w), (r, w), (0, w), (0, -w)]
    elif tipo == "circle":
        pts = [(m[0] * np.cos(a), m[0] * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 49)]
    else:
        h = np.radians(m[0] / 2)
        pts = [(0, 0)] + [(m[1] * np.cos(a), m[1] * np.sin(a)) for a in np.linspace(-h, h, 16)] + [(0, 0)]
    return np.array([(x + x0, 0.02, z) for x, z in pts])


def _empurra(forma, dt, x, z):
    """Quanto cada mob anda (x, y, z) depois de levar."""
    if dt < 0:
        return np.zeros(3)
    u = 1 - np.exp(-dt / 3.0)
    if forma == "espadao":
        return np.array([3.0 * u, 0.9 * np.sin(np.pi * min(1, dt / 9)), 0])
    if forma == "lanca" and x < 4.5:
        return np.array([0.4 * u, 0.3 * np.sin(np.pi * min(1, dt / 7)), 0])
    if forma == "machado":
        r = dt - C["rip_delay"]
        return np.array([0.25 * u - (0.55 * (1 - np.exp(-r / 2.0)) if r >= 0 else 0), 0, 0])
    if forma == "maca":
        return np.array([0, 0.18 * np.sin(np.pi * min(1, dt / 5)), 0])
    return np.array([0.35 * u, 0, 0])


def render(forma):
    cena = Cena(forma)
    *_, cx, ppb, pitch = FORMAS[forma]
    sprites = Sprites(dict(textures.common()), {**textures.common_world(), **K.world_textures()})
    centro = np.array([cx, 0.35, 0.0])
    cam = Cam(20, pitch, ppb, centro, SIZE)
    fundo = Image.new("RGB", SIZE, (150, 170, 190))
    d = ImageDraw.Draw(fundo)
    for i in range(-16, 26):
        for j in range(-18, 14):
            q = cam.project([(i, 0, j), (i + 1, 0, j), (i + 1, 0, j + 1), (i, 0, j + 1)])
            d.polygon([tuple(p[:2]) for p in q], fill=(121, 142, 78) if (i + j) % 2 else (113, 134, 72))
    fundo = np.asarray(fundo, np.float32) / 255
    erguido = {}
    camadas, sons, pico = [], [], np.zeros(TOTAL + 80)
    for n, (f, t0, o, op) in enumerate(efeitos(cena)):
        res = sim.simulate(f, sprites.frames, seed=11 + n, ground=GROUND, **op)
        painter = Painter(sprites, Cam(20, pitch, ppb, centro - np.array(o, float), SIZE), SIZE, seed=11 + n,
                          scale=res.scale, ground=res.ground)
        cubos = [[q for q in fr if q[6] == "@cube"] for fr in res.frames]
        res.frames = [[q for q in fr if q[6] != "@cube"] for fr in res.frames]
        for k, c in enumerate(cubos):
            if c:
                erguido.setdefault(t0 + k, []).append((c, np.array(o, float)))
        camadas.append((res, painter, t0, f.radius))
        for k, fr in enumerate(res.frames):
            pico[min(len(pico) - 1, t0 + k)] += len(fr)
        sons += [(s.tick + t0, s.sound, s.volume, s.pitch, None if s.until is None else s.until + t0) for s in res.sounds]
    parado = list(P._faces({k: v for k, v in P.matrizes({}).items() if not k.startswith("item")}))
    area = _contorno(forma, cena.x(HIT))
    quadros, marcados = [], []
    for t in range(TOTAL):
        img = fundo.copy()
        for res, painter, t0, raio in camadas:
            k = t - t0
            if 0 <= k < len(res.decals) and res.decals[k]:
                img = painter.ground(img, res.decals[k], raio, None, k, k)
        m = cena.mats(t)
        vals = P.pose_em(cena.anim, min(max(0.0, t - LEAD), cena.g.fim))
        corpo = {k: v for k, v in m.items() if not k.startswith("item")}
        corpos = [(list(P._faces(corpo)) + list(_arma(MODELO[forma], m, vals)), TO_FX, np.array([cena.x(t), 0, 0]), None)]
        for i, (x, z) in enumerate(cena.mobs):
            dt = t - cena.golpe_do_mob(i)
            vermelho = 0 <= dt < 5 or (forma == "machado" and 0 <= dt - C["rip_delay"] < 5)
            corpos.append((parado, np.array([[0, 0, 1.0], [0, 1, 0], [-1, 0, 0]]), np.array([x, 0, z]) + _empurra(forma, dt, x, z),
                           (1.5, 0.75, 0.7) if vermelho else (0.85, 1.05, 0.85)))
        corpos += [(list(_colunas(c)), np.eye(3), o, None) for c, o in erguido.get(t, ())]
        img = _corpos(img, cam, corpos)
        for res, painter, t0, raio in camadas:
            k = t - t0
            if not 0 <= k < len(res.frames):
                continue
            pega = lambda l: l[k] if k < len(l) else ()
            painter.background = img
            img = painter.draw(res.frames[k], 1.0, (), raio, None, k, pega(res.meshes), pega(res.bolts), pega(res.lights), (),
                               0.0, k, pega(res.ribbons), pega(getattr(res, "blades", [])))
        im = Image.fromarray((np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8))
        k = t - LEAD
        fase = ("parado" if k < 0 else "preparo" if t < HIT else ("impacto: corpo cravado" if forma in AREA else "golpe") if t < HIT + C["freeze"]
                else "recuperação" if k <= cena.g.fim else "livre")
        ImageDraw.Draw(im).text((8, 6), f"{cena.nome}  tick {k}  {fase}", fill=(20, 20, 24), font=FONT)
        quadros.append(im)
        if area is not None:
            im = im.copy()
            ImageDraw.Draw(im).line([tuple(p[:2]) for p in cam.project(area)], fill=(215, 60, 50), width=1)
        marcados.append(im)
    OUT.mkdir(parents=True, exist_ok=True)
    base = OUT / forma
    trilha, falta = mix.track(sons, len(quadros), {**_instalados(), **_our_sounds("crushing_blow")})
    if falta:
        print("sem som:", falta)
    mix.video(quadros, trilha, base.with_suffix(".mp4"))
    lento = [q for q in marcados[LEAD:HIT + 20] for _ in range(4)]
    lento[0].save(OUT / f"{forma}_lento.gif", save_all=True, append_images=lento[1:], duration=50, loop=0)
    picks = [LEAD + 4, LEAD + 7, HIT - 1, HIT, HIT + 1, HIT + 3, HIT + 6, HIT + 11]
    w, h = SIZE[0] * 3 // 4, SIZE[1] * 3 // 4
    folha = Image.new("RGB", (w * 2, h * 4))
    for i, t in enumerate(picks):
        folha.paste(marcados[t].resize((w, h), Image.LANCZOS), ((i % 2) * w, (i // 2) * h))
    folha.save(base.with_suffix(".png"))
    print(f"ok {forma}: pico {int(pico.max())} partículas")


def _comparar():
    """Só o impacto, sem normalizar entre um e outro: o pesado comum, o Golpe Esmagador instalado e o novo."""
    base = ASSETS / "oldstories"
    todos = json.loads((base / "sounds.json").read_text(encoding="utf-8"))
    antes = {"oldstories:" + e: [_ogg(base / "sounds" / (_nome(s).split(":")[-1] + ".ogg")) for s in d["sounds"]]
             for e, d in todos.items() if e.startswith("fx.melee_") or e.startswith("fx.crushing_blow")}
    novos = {**antes, **_our_sounds("crushing_blow")}
    fx = {f.ident: f for f in K.fx()}

    def camadas(f):
        return [(c["from"], c["sound"], c.get("volume", 1), c.get("pitch", 1)) for c in f.layers if c["type"] == "sound"]

    def seq(sons_, banco):
        partes = [mix.track([(t + 1, sid, 0.4 * min(1.0, v), tom) for t, sid, v, tom in sons_], 24, banco, 0.4)[0] for _ in range(2)]
        return np.concatenate(partes)
    linhas = []
    for forma, (nome, _a, fam, *_r) in FORMAS.items():
        if forma == "adagas":
            continue
        pesado = camadas(_do_mod(f"melee_heavy_{fam}"))
        proprio = fam in ("greatsword", "mace")
        q = f"crushing_blow_{fam}" if forma in AREA else None
        velho = camadas(_do_mod(q)) if q else []
        velho = velho + (camadas(_do_mod(f"crushing_blow_hit_{fam}")) if proprio else pesado)
        novo = camadas(fx[q or "crushing_blow_stab"]) + (camadas(fx[f"crushing_blow_hit_{fam}"]) if proprio else pesado)
        trilhas = {"pesado": seq(pesado, antes), "antes": seq(velho, antes), "novo": seq(novo, novos)}
        cel = ""
        for k, x in trilhas.items():
            bank.write_ogg(OUT / f"cmp_{forma}_{k}.ogg", x)
            cel += f'<td><audio controls preload="none" src="cmp_{forma}_{k}.ogg"></audio></td>'
        linhas.append(f"<tr><th>{html.escape(nome)}</th>{cel}</tr>")
    return ("<h2>Só o impacto, lado a lado</h2><table><tr><th></th><th>Golpe pesado comum</th><th>Esmagador, como está no jogo</th>"
            f"<th>Esmagador, novo</th></tr>{''.join(linhas)}</table>")


def pagina():
    notas = {g.nome: g.nota for g in crushing.golpes()}
    secoes = [f"""<section><h2>{html.escape(nome)}</h2><p>{html.escape(notas['crushing_' + anim])}</p>
<div class="par"><figure><video controls loop preload="auto" src="{forma}.mp4"></video><figcaption>tempo real, com som</figcaption></figure>
<figure><img src="{forma}_lento.gif" alt=""><figcaption>4× mais lento{'; em vermelho, a área que acerta' if forma in AREA else ''}</figcaption></figure></div></section>"""
              for forma, (nome, anim, *_r) in FORMAS.items()]
    ours, soltos = _our_sounds("crushing_blow"), []
    for s in K.sounds():
        partes = []
        for x in ours[s.id]:
            partes += [x, np.zeros(int(0.4 * mix.SR))]
        bank.write_ogg(OUT / f"{s.name}.ogg", np.concatenate(partes))
        soltos.append(f'<tr><th>{html.escape(s.subtitle[0])}</th><td><audio controls src="{s.name}.ogg"></audio></td></tr>')
    (OUT / "index.html").write_text(f"""<!doctype html><html lang="pt-br"><meta charset="utf-8">
<meta name="viewport" content="width=device-width"><title>Golpe Esmagador</title>
<style>:root{{color-scheme:light dark}}body{{font:16px/1.5 system-ui;max-width:1760px;margin:2rem auto;padding:0 16px}}
.par{{display:flex;flex-wrap:wrap;gap:16px}}figure{{margin:0;flex:1 1 480px}}video,img{{width:100%;border-radius:8px}}
figcaption{{opacity:.7;font-size:14px}}section{{margin:0 0 2.5rem}}th{{text-align:left;padding-right:1rem}}</style>
<h1>Golpe Esmagador: rank 1</h1>
<p>As armas são as da forja; os mobs são só para ler o tamanho. Tremor, luz do mundo, primeira pessoa e o bloco de verdade se erguendo só no jogo.</p>
{_comparar()}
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
