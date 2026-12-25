"""Prévia do Revide: `python -m forge.melee.skills.riposte [forma]` (rode antes o build de `riposte` e de `shield_bash`).
Três golpes bloqueados acendem os três rebites; o Golpe de Escudo solta o clarão. `uma_carga`, `duas_cargas`: o golpe sem o clarão.
`primeira_pessoa`: o mesmo, visto pelo dono."""
import sys

import numpy as np
from PIL import Image, ImageDraw

from .. import cena as C
from .. import previa as P
from .. import rig
from ...fx.preview import FONT, Cam
from ...fx.skills import riposte as K
from ...fx.skills import shield_bash as B
from ...fx.v2 import sim, textures
from ...fx.v2.onmob import _our_sounds
from ...fx.v2.pov import Pov, _blit, _decals
from ...fx.v2.preview import Painter, _tick_of
from ...fx.v2.sprites import Sprites
from ...render import raster_into
from ...sound import mix
from ..esmagador import _instalados, _modelo
from ..golpes import bash
from .shield_bash import ANIM, NOTAS, curva

C._our_sounds = lambda s: {**_our_sounds("shield_bash"), **_our_sounds(s)}      # só nesta prévia: o golpe é o da outra skill
ID, LEAD, T = "riposte", C.LEAD, K.CONST
BLOQ = [LEAD + 7, LEAD + 19, LEAD + 31]         # os golpes do mob
SKILL = LEAD + 44
HIT = SKILL + T["hit"]
PASSO = T["step"]
MURO = dict(quadril=(4, 12, 0), tronco=(4, 40, 0), cabeca=(-4, -48, 0), mao_e=(0.55, 0.05, -0.84), frente=(0.0, 0.05, -1.0),
            perna_d=(16, 0, 4), perna_e=(-18, 0, -4))


def bloqueio(arma, ticks):
    """Só da prévia: no jogo a pose de bloquear é a do Minecraft."""
    d = bash.ARMA[arma][1]
    g = bash.G("previa_bloqueio", "bash", None, duracao=SKILL - LEAD + 4)
    base = {**MURO, "lamina_d": d["lamina_d"], "mao_d": d["mao_d"], "quadril_pos": (0, -1.6, 0)}
    g.chave(0, **base)
    for t in ticks:
        k = t - LEAD
        g.chave(k - 0.6, "linear", **base)
        g.chave(k + 0.8, "easeOutQuad", **{**base, "quadril_pos": (0, -2.2, 2.2), "quadril": (-3, 12, 0)})
        g.chave(k + 6, "easeInOutSine", **base)
    g.chave(SKILL - LEAD + 3, "linear", **base)
    return g


def passo(t):
    u = min(1.0, max(0.0, (t - (HIT - 1.5)) / 1.5))
    return (PASSO * u * u, 0.0, 0.0)


def agressor(x, ticks):
    """O mob que bate no escudo: inclina para trás e desaba na chapa."""
    def giro(t):
        a = [(0, 0)]
        for q in ticks:
            a += [(q - 6, 0), (q - 2, -14), (q, 16), (q + 2, 8), (q + 5.5, 0)]
        return (180.0, -curva(t, a) + curva(t, [(HIT - 1, 0), (HIT + 1, 30), (HIT + 9, 14), (HIT + 18, 0)]), 0.0)

    def pos(t):
        k = max(0.0, t - HIT)
        return (x + B.CONST["push"] * (1 - np.exp(-k / 2.2)), 0.16 * np.sin(np.pi * min(1.0, k / 4)), 0.0)
    return C.Mob(x, 0.0, pos, giro, (HIT,))


def longe(x, z):
    """Só o clarão alcança: balança, não voa."""
    q = HIT + 2
    olha = 180 - np.degrees(np.arctan2(z, x - PASSO)) * 0.6
    return C.Mob(x, z, None, lambda t: (olha, curva(t, [(q - 1, 0), (q + 1, 17), (q + 8, 6), (q + 14, 0)]), 0.0), (q,))


def cargas(n):
    """[(efeito, acende, solta)] das `n` cargas, já com o tempo de sustentação certo."""
    fx, out = {f.ident: f for f in K.fx()}, []
    for i in range(n):
        f = fx[f"riposte_charge_{i + 1}"]
        f.hold = HIT - BLOQ[i] - f.sustain[1]
        out.append((f, BLOQ[i]))
    return out


def rebite(c, i):
    """O ponto do rebite `i` no mundo, na face do escudo virada para a câmera."""
    disp = _modelo("ford_shield")[1]["thirdperson_lefthand"]
    y, p = np.radians(c.vista[0]), np.radians(c.vista[1])
    olho = np.array([np.sin(y) * np.cos(p), np.sin(p), np.cos(y) * np.cos(p)])

    def f(t):
        v = c.pose(t).get("left_item", {})
        M = c.mats(t)["left_arm"] @ rig.hand_to_item(True, v.get("position", (0, 0, 0)), v.get("rotation", (0, 0, 0)), disp)
        R, o = c.corpo(t)
        frente = (R @ (M[:3, :3] @ (0, 0, 1.0))) @ olho > 0
        x, yy = K.RIVETS[i]
        return tuple(R @ (M @ np.array([x / 16, yy / 16, K.FACES[0 if frente else 1] / 16, 1.0]))[:3] + o)
    return f


def cena(forma, n=3):
    a = ANIM[forma]
    ticks = BLOQ[:n]
    mobs = [agressor(1.75, ticks)]
    if n == 3:
        mobs += [longe(4.4, 1.35), longe(5.5, -1.4), C.Mob(4.0, -2.9, fora=True)]
    c = C.Cena(ID, forma, total=HIT + 34, anda=passo, mobs=mobs,
               golpes=[(LEAD, bloqueio(a, ticks)), (SKILL, next(g for g in bash.golpes() if g.nome == f"bash_{a}"))],
               area=C.arco(T["arc"], T["range"], PASSO) if n == 3 else C.arco(B.CONST["arc"], B.CONST["range"], PASSO),
               fases=[(LEAD, "bloqueia"), *((t, f"carga {i + 1}") for i, t in enumerate(ticks)), (SKILL, "Golpe de Escudo"),
                      (HIT, "clarão" if n == 3 else "gasta"), (HIT + 8, "livre")],
               picks=[BLOQ[0] + 4, BLOQ[min(1, n - 1)] + 4, BLOQ[n - 1] + 4, HIT - 1, HIT, HIT + 2, HIT + 4, HIT + 9],
               lento=(BLOQ[n - 1] - 2, HIT + 16), centro=(2.7, 0.35, 0.7), vista=(34, 22), ppb=94)
    fx = {f.ident: f for f in K.fx()}
    for i, (f, t) in enumerate(cargas(n)):
        c.efeito(f, t, segue=rebite(c, i))
        c.extra_sons.append((t, "minecraft:item.shield.block", 0.8, 0.95, None))
    bx = {f.ident: f for f in B.fx()}
    c.efeito(bx["shield_bash_fan"], HIT, (PASSO, 0, 0))
    c.efeito(bx["shield_bash_hit"], HIT, (1.4, 1.15, 0))
    if n == 3:
        c.efeito(fx["riposte_flash"], HIT, (PASSO, 0, 0))
    else:
        c.efeito(fx[f"riposte_spend_{n}"], HIT, (PASSO, 1.17, 0))
        c.forma, c.nome = {1: ("uma_carga", "1 carga"), 2: ("duas_cargas", "2 cargas")}[n]
    return c


# ------------------------------------------------------------------------------------------------ primeira pessoa


def _VINHETA(size):
    y, x = np.mgrid[0:size[1], 0:size[0]]
    return np.clip((np.hypot((x / size[0] - 0.5) * 2, (y / size[1] - 0.5) * 2) - 0.55) / 0.75, 0, 1).astype(np.float32) ** 1.4


class Olho(Pov):
    """O olho do jogador, na origem do efeito dos pés, olhando +X e um pouco para baixo."""

    def __init__(self, size, x=0.0, baixa=5.0):
        super().__init__(1.0, 0.0, size)
        a = np.radians(baixa)
        self.eye = np.array([x, 1.62, 0.0])
        self.f, self.r, self.u = np.array([np.cos(a), -np.sin(a), 0]), np.array([0, 0, 1.0]), np.array([np.sin(a), np.cos(a), 0])
        xs, ys = np.meshgrid(np.arange(self.w) + 0.5, np.arange(self.h) + 0.5)
        self.rays = self.f + ((xs - self.w / 2) / self.foc)[..., None] * self.r - ((ys - self.h / 2) / self.foc)[..., None] * self.u

    def tela(self, p):
        q = self.project(p)
        q[:, 2] = 1 / np.maximum(q[:, 2], 1e-3)
        return q


def _cilindro(img, pov, painter, L, t, R0, prof):
    """A parede de ar vista de dentro (o olho está no eixo): um raio, um ponto. `prof`: a profundidade dos corpos."""
    d = np.hypot(pov.rays[..., 0], pov.rays[..., 2])
    k = R0 * L.radius.at(t) / d
    alt = L.height.at(t)
    v = (pov.eye[1] + pov.rays[..., 1] * k - L.offset[1]) / alt
    u = np.arctan2(pov.rays[..., 2], pov.rays[..., 0]) / (2 * np.pi) % 1.0
    tex = painter._texture(L.texture)
    s = tex[np.clip(((1 - v) * tex.shape[0]).astype(int), 0, tex.shape[0] - 1), (u * tex.shape[1]).astype(int) % tex.shape[1]]
    ok = (v >= 0) & (v <= 1) & (k < prof)
    al = L.alpha.at(t) * L._fade(np.clip(v, 0, 1)) * s[..., 3] * ok
    rgb = s[..., :3] * np.asarray(L.color.at(t), np.float32)
    if L.blend == "additive":
        img += rgb * al[..., None]
    else:
        img *= 1 - al[..., None]
        img += rgb * al[..., None]


def primeira_pessoa(n=3, size=(900, 506)):
    """`n` cargas gastas; 0 = o Golpe de Escudo comum, para comparar."""
    escudos = []
    for nome in ("ford_shield_raised", "ford_shield"):                      # bloqueando, e com o escudo abaixado
        faces, disp = _modelo(nome)
        escudos.append((faces, rig.item_display(disp["firstperson_lefthand"], True) @ rig.tr(-0.5, -0.5, -0.5)))
    baixa = (max(BLOQ[:n], default=LEAD) + 5, SKILL)
    sprites = Sprites({**textures.common(), **K.textures()}, {**textures.common_world(), **B.world_textures(), **K.world_textures()})
    P.configurar(None)
    boneco = list(P._faces({k: v for k, v in P.matrizes({}).items() if not k.startswith("item")}))
    mobs = [agressor(1.95, BLOQ[:n]), longe(4.4, 1.35), longe(5.5, -1.4)]
    pf = lambda f, x, y=0.0: (f, sim.simulate(f, sprites.frames, seed=5, ground=C.GROUND), x, y)
    toca = [(HIT, *pf(f, PASSO)) for f in ([f for f in B.fx() if f.ident == "shield_bash_fan"] + [f for f in K.fx() if n == 3 and f.ident == "riposte_flash"])]
    toca += [(HIT, *pf(f, PASSO, 1.17)) for f in K.fx() if f.ident == f"riposte_spend_{n}" and n in (1, 2)]
    toca.append((HIT, *pf(B.hit(), 1.5, 1.15)))
    luz = [(t, f, sim.simulate(f, sprites.frames, seed=5)) for f, t in cargas(n)]
    sons = [(t, "minecraft:item.shield.block", 0.8, 0.95, None) for t in BLOQ[:n]]
    for t0, res in [(t, r) for t, _, r in luz] + [(t, r) for t, _, r, _, _ in toca]:
        sons += [(s.tick + t0, s.sound, s.volume, s.pitch, None if s.until is None else s.until + t0) for s in res.sounds]
    pinta = {id(res): Painter(sprites, Cam(0, 30, 20, (0, 0, 0), size), size, seed=5, scale=res.scale, ground=res.ground)
             for res in [r for _, _, r in luz] + [r for _, _, r, _, _ in toca]}
    quadros = []
    for t in range(HIT + 30):
        x0 = passo(t)[0]
        pov = Olho(size, x0)
        dt, gx, gz = pov.plane(0.0)
        ok = np.isfinite(dt)
        xadrez = (np.floor(np.where(ok, gx, 0)) + np.floor(np.where(ok, gz, 0))) % 2
        chao = np.where(xadrez[..., None] > 0, (0.475, 0.557, 0.306), (0.443, 0.525, 0.282)) / (1 + np.where(ok, dt, 0) / 60)[..., None]
        img = np.where(ok[..., None], chao, np.array([0.59, 0.67, 0.75])).astype(np.float32)
        vivos = [(f, res, pinta[id(res)], t - t0, x, y) for t0, f, res, x, y in toca if 0 <= t - t0 < len(res.frames)]
        for f, res, pt, k, x, y in vivos:
            if k < len(res.decals) and res.decals[k]:
                _decals(img, pov, pt, res.decals[k], f.radius, k, _tick_of(res, k), (dt, gx - x, gz))
        zb = np.where(ok, 1 / np.maximum(np.where(ok, dt, 1e9), 1e-3), 1e-9)
        buf = img * 255.0
        for m in mobs:
            R, o = m.matriz(t), m.onde(t)
            tinta = np.array((1.5, 0.75, 0.7) if any(0 <= t - q < 5 for q in m.leva) else (0.85, 1.05, 0.85))
            for V, uv, nn, tex in boneco:
                claro = 0.55 + 0.45 * max(0.0, float((R @ nn) @ (-0.6, 0.7, 0.4)))

                def cor(u, v, tex=tex, claro=claro):
                    q = tex[np.clip(np.floor(v - 1e-4), 0, tex.shape[0] - 1).astype(int), np.clip(np.floor(u - 1e-4), 0, tex.shape[1] - 1).astype(int)]
                    return (q[..., :3].mean(-1, keepdims=True) * claro) * tinta, q[..., 3] / 255
                raster_into(buf, zb, pov.tela(V @ R.T + o), uv, cor)
        img = np.clip(buf / 255, 0, 1).astype(np.float32)
        prof = np.where(zb > 1e-6, 1 / np.maximum(zb, 1e-9), 1e9)
        for f, res, pt, k, x, y in vivos:
            for M, u in (res.meshes[k] if k < len(res.meshes) else ()):
                _cilindro(img, pov, pt, M, u, f.radius, prof)
            _pontos(img, pov, pt, sprites, res, k, np.array([x, y, 0.0]), prof)
        faces, item = escudos[baixa[0] <= t < baixa[1]]
        #  a mão: o escudo no espaço da câmera, recuando a cada golpe bloqueado; no Golpe de Escudo ele é jogado para a frente
        rec = sum(np.exp(-(t - q) / 2.2) for q in BLOQ[:n] if t >= q) * 0.09
        z = curva(t, [(SKILL, 0), (SKILL + 3, 0.14), (HIT, -0.5), (HIT + 3, -0.45), (HIT + 8, 0)])
        xx = curva(t, [(SKILL, 0), (SKILL + 3, -0.05), (HIT, 0.3), (HIT + 3, 0.28), (HIT + 8, 0)])
        M = rig.tr(-0.56 + xx, -0.52 - rec * 0.5, -0.72 + z + rec) @ item
        mao = Olho(size)
        mao.eye, mao.f, mao.r, mao.u = np.zeros(3), np.array([0, 0, -1.0]), np.array([1.0, 0, 0]), np.array([0, 1.0, 0])
        buf, zb = img * 255.0, np.full(img.shape[:2], -1e9)
        for V, uv, nn, tex in faces:
            claro = 0.62 + 0.3 * abs(float((M[:3, :3] @ nn)[1]))

            def cor(u, v, tex=tex, claro=claro):
                q = tex[np.clip(np.floor(v), 0, tex.shape[0] - 1).astype(int), np.clip(np.floor(u - 1e-4), 0, tex.shape[1] - 1).astype(int)]
                return q[..., :3] * claro, q[..., 3] / 255
            raster_into(buf, zb, mao.tela((np.c_[V, np.ones(4)] @ M.T)[:, :3]), uv, cor)
        img = np.clip(buf / 255, 0, 1).astype(np.float32)
        for i, (t0, f, res) in enumerate(luz):
            if 0 <= t - t0 < len(res.frames):
                p = (M @ np.array([K.RIVETS[i][0] / 16, K.RIVETS[i][1] / 16, K.FACES[1] / 16, 1.0]))[:3]
                #  +X do efeito = para fora da face, aqui para o dono
                gira = lambda q: p + np.array([q[2], q[1], q[0]])
                _pontos(img, mao, pinta[id(res)], sprites, res, t - t0, gira, None)
        #  a beira da tela (camada `screen`, só do dono)
        for f, res, pt, k, x, y in vivos:
            for L in (c for c in f.layers if c["type"] == "screen" and c["from"] <= k <= c["to"]):
                u = (k - L["from"]) / max(1, L["to"] - L["from"] + 1)
                al = np.interp(u, *zip(*(L["alpha"]["points"] if isinstance(L["alpha"], dict) else L["alpha"]))) * _VINHETA(size)[..., None]
                img = img * (1 - al) + np.array([int(L["color"][i:i + 2], 16) / 255 for i in (1, 3, 5)], np.float32) * al
        im = Image.fromarray((np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8))
        d = ImageDraw.Draw(im)
        d.line((size[0] / 2 - 7, size[1] / 2, size[0] / 2 + 7, size[1] / 2), fill=(235, 235, 235))
        d.line((size[0] / 2, size[1] / 2 - 7, size[0] / 2, size[1] / 2 + 7), fill=(235, 235, 235))
        d.text((8, 6), f"Primeira pessoa  tick {t - LEAD}", fill=(20, 20, 24), font=FONT)
        quadros.append(im)
    out = P.OUT / ID
    out.mkdir(parents=True, exist_ok=True)
    trilha, falta = mix.track(sons, len(quadros), {**_instalados(), **_our_sounds(ID), **_our_sounds("shield_bash")})
    nome = f"primeira_pessoa_{n}"
    mix.video(quadros, trilha, out / f"{nome}.mp4")
    folha = Image.new("RGB", (size[0] * 2, size[1] * 3))
    for i, t in enumerate((BLOQ[0] + 3, BLOQ[max(0, min(n, 3) - 1)] + 4, SKILL - 3, HIT, HIT + 2, HIT + 5)):
        folha.paste(quadros[t], (i % 2 * size[0], i // 2 * size[1]))
    folha.save(out / f"{nome}.png")
    print("ok primeira pessoa; sem som:", falta or "nenhum", flush=True)


def _pontos(img, pov, pt, sprites, res, k, lugar, prof):
    """Partículas e luzes em perspectiva. `lugar`: a origem, ou a função local -> espaço do olho."""
    leva = lugar if callable(lugar) else (lambda q: np.asarray(q, float) + lugar)
    todo = [(leva(p[0:3]), 2 * p[3], p[4], p[5], p[7], ("p", p[6], p[8])) for p in res.frames[k] if p[6] != "@cube"]
    for L, t, a, _s, *_ in (res.lights[k] if k < len(res.lights) else ()):
        todo.append((leva(L.offset), L.size.at(t), L.color.at(t), a, True, ("l", L.texture)))
    for p, s, rgb, a, add, spr in todo:
        x, y, z = pov.project([p])[0]
        n = int(round(pov.foc * s / max(z, 1e-3)))
        if z < 0.2 or n < 1 or n > 900 or a <= 0.003:
            continue
        if prof is not None and 0 <= int(x) < pov.w and 0 <= int(y) < pov.h and prof[int(y), int(x)] < z:
            continue
        if spr[0] == "p":
            c, al = pt._sprite(spr[1], n, spr[2])
        else:
            c = np.asarray(sprites.texture(spr[1]).convert("RGB").resize((n, n), Image.BILINEAR), np.float32) / 255
            al = np.ones((n, n, 1), np.float32)
        _blit(img, c * np.asarray(rgb, np.float32), al, x, y, add, a)
    np.clip(img, 0, 1, out=img)


def fazer(forma):
    if forma.startswith("primeira_pessoa"):
        return primeira_pessoa(int(forma[-1]) if forma[-1].isdigit() else 3)
    n = {"uma_carga": 1, "duas_cargas": 2}.get(forma)
    C.render(cena("escudo", n) if n else cena(forma), K, (B,))


def main(argv):
    formas = argv or [*C.COM_ESCUDO, "uma_carga", "duas_cargas", *(f"primeira_pessoa_{n}" for n in range(4))]
    C.todas(fazer, formas) if len(formas) > 1 else fazer(formas[0])
    if not argv:
        C.pagina(ID, "Revide", "Três golpes bloqueados acendem os três rebites; o Golpe de Escudo solta tudo num clarão de 60° por 5 "
                 "blocos. O corpo é o do Golpe de Escudo. O azulado está fora do cone.", C.COM_ESCUDO, K, NOTAS,
                 [*((f"Primeira pessoa: {q}", f"primeira_pessoa_{n}.mp4", "As brasas no topo do escudo, bloqueando e com ele abaixado.") for n, q in
                    enumerate(("golpe comum, sem carga", "1 carga", "2 cargas"))),
                  ("Primeira pessoa: 3 cargas", "primeira_pessoa_3.mp4", "O escudo do jogo, na posição de bloqueio do jogo. O movimento da mão no "
                   "golpe é aproximado."),
                  ("Gastando 1 carga", "uma_carga.mp4", "Sem o clarão: as brasas saem com o golpe."),
                  ("Gastando 2 cargas", "duas_cargas.mp4", "Idem.")])


if __name__ == "__main__":
    main(sys.argv[1:])
