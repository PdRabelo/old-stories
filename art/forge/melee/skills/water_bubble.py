"""Prévia da Bolha d'Água: `python -m forge.melee.skills.water_bubble [uso|contato|rank5|parede|primeira|noite|corpos|pagina ...]`
(rode antes `python -m forge.fx.v2 build water_bubble`). Sem nome: tudo e a página. `corpos`: a bolha em volta dos modelos de verdade
(o `onbody` só desenha partícula)."""
from __future__ import annotations

import sys

import numpy as np
from PIL import Image, ImageDraw

from .. import cena as C
from .. import mago
from .. import previa as P
from ...fx.skills import water_bubble as K

ID, L, T = "water_bubble", C.LEAD, K.CONST
FX = lambda: {f.ident.removeprefix("water_bubble_"): f for f in K.fx()}         # noqa: E731
MAO = np.array([T["muzzle"][0], T["eye"] - T["muzzle"][1], T["muzzle"][2]])


BOIA = T["rise_at"] + T["rise"]           # do contato até estar no alto: soma ao `hold`
PEITO = 0.9                               # a mira vai ao meio da caixa do alvo (`SpellProjectile.aimPoint`)
ENCOSTA = 0.6                             # meia caixa + 0,3: onde o jogo diz que o projétil encostou


def sobe(k):
    """A altura do corpo `k` ticks depois do contato: a conta do `Airborne.hover`."""
    u = min(1.0, max(0.0, (k + 1 - T["rise_at"]) / T["rise"]))
    return T["lift"] * u * u * (3 - 2 * u)


def _mob(x, z, pega, solta, leva, escala=1.0, ate=None):
    """O mob: anda até `ate`, espera a água fechar, sobe e boia reto como no jogo, e cai no estouro. `pega` None = só leva o estouro."""
    def pos(t):
        if pega is None or t < pega:
            px = x if ate is None else x + max(0.0, ((pega or leva) - t)) * ate
            return np.array([px, 0.0, z])
        y = sobe(min(t, solta) - pega)
        if t > solta:
            n = t - solta
            y = max(0.0, y - 0.04 * n * (n + 1))        # a gravidade do jogo
        return np.array([x, y, z])

    def giro(t):
        k = max(0.0, t - leva)
        return 180.0, 0.0 if pega is not None else 16 * np.sin(np.pi * min(1.0, k / 8)), 0.0
    return C.Mob(x, z, pos, giro, (leva,), escala)


def _voo(c, fx, t0, alvo):
    """A bolha da mão até o alvo; devolve o tick em que chega."""
    d = np.asarray(alvo, float) - MAO
    n = max(1, int(np.ceil(np.linalg.norm(d) / T["speed"])))
    c.efeito(fx["cast"], t0)
    fx["flight"].hold = max(0, n - fx["flight"].sustain[1])
    c.efeito(fx["flight"], t0, motion={"start": tuple(MAO), "to": tuple(map(float, alvo)), "arc": 0, "ticks": n}, _corta=n)
    return t0 + n


def _presa(c, mob, pega, solta, treme=True, som=True, k=1.0, rumo=None):
    """`rumo`: para onde o contato empurra, em graus (o jogo vira o efeito para lá); None = o rumo do voo da cena."""
    fx = FX()
    if not som:
        for f in fx.values():
            f.layers = [l for l in f.layers if l["type"] != "sound"]
    h = fx["hold"]
    h.hold = solta - pega - h.sustain[1]
    raio = {} if k == 1.0 else {"radius": k}
    c.efeito(h, pega, segue=mob.onde if rumo is None else (mob.onde, lambda t: rumo), **raio)
    if treme:
        c.efeito(fx["tremble"], solta - T["tremble"], segue=mob.onde, **raio)


def _estouro(c, tick, onde, rank):
    wide = rank >= T["wide_from"]
    c.efeito(FX()["burst_wide" if wide else "burst"], tick, onde, radius=T["radii"][rank - 1])


def uso(nome="uso", noite=None):
    x = 4.6
    pega = L + int(np.ceil(np.linalg.norm(np.array([x - ENCOSTA, PEITO, 0]) - MAO) / T["speed"]))
    solta = pega + BOIA + T["hold"][0]
    m = _mob(x, 0.0, pega, solta, solta, ate=0.05)
    perto = _mob(x + 1.2, 1.15, None, 0, solta)
    c = mago.cena(ID, total=solta + 40, forma=nome, nome="Bolha d'Água, rank 1" + (" (noite)" if noite else ""), mobs=[m, perto, C.Mob(x + 1.9, -1.9, fora=True)],
                  area=C.circulo(T["radii"][0], x), centro=(3.1, 0.15, 0.0), vista=(18, 16), ppb=100, noite=noite,
                  fases=[(L, "voo"), (pega, "encosta, estica e engole"), (pega + T["rise_at"], "ergue"), (pega + BOIA, "no alto: 2 s inteiros"), (solta - T["tremble"], "treme"), (solta, "ESTOURA: dano e Molhado")],
                  picks=[pega - 1, pega + 3, pega + 7, pega + BOIA + 12, solta - 3, solta + 1, solta + 4, solta + 9], lento=(L, solta + 16))
    _voo(c, FX(), L, (x - ENCOSTA, PEITO, 0))
    _presa(c, m, pega, solta)
    _estouro(c, solta, (x, 0, 0), 1)
    return c


def contato():
    """Quadro a quadro, do tick -2 ao +12 do contato, de perto."""
    c = uso("contato")
    pega = L + int(np.ceil(np.linalg.norm(np.array([4.6 - ENCOSTA, PEITO, 0]) - MAO) / T["speed"]))
    c.centro, c.ppb, c.vista, c.mobs, c.area, c.total = (4.35, 0.8, 0.0), 112, (12, 10), c.mobs[:1], None, pega + 34
    c.picks, c.lento = list(range(pega - 2, pega + 13)), (pega - 4, pega + 22)
    C.render(c, K)
    f = Image.open(P.OUT / ID / "contato.png").convert("RGB")
    w, h, larg = f.width // 2, f.height // 8, 330
    out = Image.new("RGB", (larg * 5, h * 3))
    for i in range(15):
        x, y = (i % 2) * w, (i // 2) * h
        q = f.crop((x + (w - larg) // 2, y, x + (w + larg) // 2, y + h))
        d = ImageDraw.Draw(q)
        d.rectangle((0, 0, larg, 20), fill=(20, 22, 26))
        d.text((6, 4), f"contato {i - 2:+d}", fill=(255, 255, 255))
        out.paste(q, ((i % 5) * larg, (i // 5) * h))
    out.save(P.OUT / ID / "contato.png")


def rank5():
    x = 4.6
    pega = L + int(np.ceil(np.linalg.norm(np.array([x - ENCOSTA, PEITO, 0.4]) - MAO) / T["speed"]))
    solta = pega + BOIA + 27                            # usa de novo antes dos 3 s
    a, b = _mob(x, 0.4, pega, solta, solta), _mob(x + 1.5, -1.7, pega, solta, solta)
    c = mago.cena(ID, total=solta + 40, forma="rank5", nome="Bolha d'Água, rank 5 (prende dois; usar de novo estoura)",
                  mobs=[a, b, _mob(x + 2.4, 1.3, None, 0, solta)], area=C.circulo(T["radii"][4], x, 0.4), centro=(3.8, 0.2, -0.2), vista=(14, 20), ppb=84,
                  fases=[(L, "voo"), (pega, "engole os dois"), (pega + BOIA, "presos no alto"), (solta, "USA DE NOVO: estoura na hora")],
                  picks=[pega - 1, pega + 3, pega + 7, pega + BOIA + 8, solta - 1, solta + 1, solta + 4, solta + 9], lento=(L, solta + 14))
    _voo(c, FX(), L, (x - ENCOSTA, PEITO, 0.4))
    _presa(c, a, pega, solta, treme=False)
    _presa(c, b, pega, solta, treme=False, som=False, rumo=float(np.degrees(np.arctan2(-2.1, 1.5))))
    _estouro(c, solta, (x, 0, 0.4), 5)
    f = FX()["burst_wide"]
    f.layers = [l for l in f.layers if l["type"] != "sound"]
    c.efeito(f, solta, (x + 1.5, 0, -1.7), radius=T["radii"][4])
    return c


def parede():
    x = 5.0
    bate = L + int(np.ceil(np.linalg.norm(np.array([x - 0.3, 1.25, 0]) - MAO) / T["speed"]))
    perto = _mob(4.0, 1.2, None, 0, bate)
    c = mago.cena(ID, total=bate + 40, forma="parede", nome="Bolha d'Água, erra e estoura na parede", mobs=[perto], paredes=[(x, 0, -3, x + 1, 3, 3)],
                  area=C.circulo(T["radii"][0], x - 0.4), centro=(3.0, 0.25, 0.0), vista=(-24, 18), ppb=96,
                  fases=[(L, "voo"), (bate, "estoura onde bateu")], picks=[L + 1, L + 3, L + 5, bate, bate + 2, bate + 4, bate + 8, bate + 14], lento=(L, bate + 18))
    _voo(c, FX(), L, (x - 0.3, 1.25, 0))
    _estouro(c, bate, (x - 0.4, 0, 0), 1)
    return c


def primeira():
    from ._mago_olho import primeira as olho
    c = uso("primeira")
    c.gira = lambda t: 0.0
    pega = c.fases[1][0]
    c.picks = [pega - 1, pega, pega + 2, pega + 4, pega + 6, pega + 9, pega + BOIA, pega + BOIA + 36]
    olho(c, K, arfagem=-8)


CORPOS = ["humano", "wolf", "mud_boar", "bog_toad", "ford_pike", "wheel_hermit", "wendigo", "sky_bell"]


def raio_do_corpo(w, h):
    """O raio do `Captures.play`: meia diagonal da caixa mais `margin` (0,1)."""
    return float(np.hypot(w, h)) / 2 + 0.1


def corpos():
    """A bolha nos modelos do jogo, com a parede de trás atrás do corpo e a da frente na frente (mesmo z-buffer)."""
    from ...fx.v2 import onbody, sim
    from ...fx.v2.compose import _sprites
    from ...fx.v2.preview import Painter
    sprites, W = _sprites(K), 330
    folha = Image.new("RGB", (W * 4, W * -(-len(CORPOS) // 4)))
    fx = FX()["hold"]
    fx.hold = 60
    for i, nome in enumerate(CORPOS):
        s = onbody.Scene(nome, 40, (W, W))
        k = raio_do_corpo(s.w, s.h)
        #  a câmera da folha afasta para a bolha caber
        geo, tex, pose, *_ = onbody.body(nome)
        alto = 2.7 * k * s.unit
        s.cam = onbody.R.Camera(40, 14, W / alto, np.array([0, s.h / 2 * s.unit, 0]), (W, W))
        keep = {}
        onbody.R.render(geo, tex, pose, s.cam, bg=onbody.BG, ssaa=onbody.SS, over=lambda img, zb, cam: keep.update(img=img.copy(), zb=zb.copy(), cam=cam))
        s.img, s.zb, s.cam2 = keep["img"] / 255.0, keep["zb"], keep["cam"]
        res = sim.simulate(fx, sprites.frames, seed=11 + i, radius=k)
        q = 30
        h, w = s.img.shape[:2]
        img = s.img.astype(np.float32).copy()
        base = np.array([0, s.h / 2 - T["middle"] * k, 0])          # o meio da bolha no meio do corpo
        pt = Painter(sprites, C.Cam(0, 30, 20, (0, 0, 0), (w, h)), (w, h), seed=11 + i, scale=res.scale)
        camadas = []
        for M, t in res.meshes[q]:
            pos, nrm, u, v, al = M.surface(t, q, 11 + i, fx.radius, res.scale, 900, 420)
            tx = pt._texture(M.texture)
            smp = tx[(np.floor((v % 1) * tx.shape[0])).astype(int) % tx.shape[0], (np.floor((u % 1) * tx.shape[1])).astype(int) % tx.shape[1]].reshape(-1, 4)
            pp = s.cam2.project((pos.reshape(-1, 3) + base) * s.unit)
            mid = pp[:, 2].mean()
            for frente in (False, True):
                sel = (pp[:, 2] > mid) == frente
                x, y = pp[sel, 0].astype(int), pp[sel, 1].astype(int)
                ok = (x >= 0) & (x < w) & (y >= 0) & (y < h)
                x, y, z, sm, a = x[ok], y[ok], pp[sel, 2][ok], smp[sel][ok], (smp[sel, 3] * al.reshape(-1)[sel])[ok]
                livre = z > s.zb[y, x]
                idx = (y * w + x)[livre]
                cnt = np.bincount(idx, minlength=h * w)
                sa = np.bincount(idx, a[livre], h * w)
                rgb = np.stack([np.bincount(idx, a[livre] * sm[livre, ch], h * w) for ch in range(3)], 1) / np.maximum(sa, 1e-6)[:, None]
                camadas.append((frente, (rgb.reshape(h, w, 3), (sa / np.maximum(cnt, 1)).reshape(h, w, 1))))
        for _, (rgb, a) in sorted(camadas, key=lambda c: c[0]):
            img = img * (1 - a) + rgb * a
        for item in res.lights[q]:
            Li, t, a = item[0], item[1], item[2]
            d = int(Li.size.at(t) * res.scale * s.unit * s.cam2.scale)
            tx = np.asarray(sprites.texture(Li.texture).convert("RGB").resize((d, d), Image.BILINEAR), float) / 255
            onde = (np.asarray(Li.offset) * res.scale + base) * s.unit
            cx, cy, cz = s.cam2.project(onde[None])[0]
            x0, y0 = int(cx - d / 2), int(cy - d / 2)
            a0, b0 = max(0, y0), max(0, x0)
            reg = img[a0:min(h, y0 + d), b0:min(w, x0 + d)]
            zz = s.zb[a0:a0 + reg.shape[0], b0:b0 + reg.shape[1]]
            reg += tx[a0 - y0:a0 - y0 + reg.shape[0], b0 - x0:b0 - x0 + reg.shape[1]] * np.asarray(Li.color.at(t)) * a * (cz > zz)[..., None]
        s.img = np.clip(img, 0, 1)
        partes = [(p[0] + base[0], p[1] + base[1], p[2] + base[2], *p[3:]) for p in res.frames[q]]
        im = s.draw(partes, sprites, {})[0]
        ImageDraw.Draw(im).text((6, 5), f"{nome} {s.w:.2f} x {s.h:.2f}  raio {k:.2f}", fill=(255, 255, 255))
        folha.paste(im, ((i % 4) * W, (i // 4) * W))
    out = P.OUT / ID / "corpos.png"
    folha.save(out)
    print("ok", out)


FAZ = {"uso": lambda: C.render(uso(), K), "rank5": lambda: C.render(rank5(), K), "parede": lambda: C.render(parede(), K), "primeira": primeira,
       "contato": contato, "noite": lambda: C.render(uso("noite", (0.32, 0.36, 0.5)), K), "corpos": corpos}


def fazer(nome):
    FAZ[nome]()


def pag():
    C.pagina(ID, "Bolha d'Água", "Rank 1 no uso: voa 0,7 bloco por tick, encosta, estica pelo corpo e fecha em 9 ticks, ergue 1 bloco, segura 2 s no alto, "
             "treme no último meio segundo e estoura. "
             "O mob azulado está fora do raio.", (), K,
             extras=[("Uso, rank 1", "uso.mp4", "com som"), ("Uso, 4× mais lento", "uso_lento.gif", "em vermelho, o raio do estouro (2 blocos)"),
                     ("O contato, quadro a quadro", "contato.png", "do tick -2 ao +12: uma bolha só, da chegada até fechar; o corpo sobe do +5 em diante"),
                     ("O contato, 4× mais lento", "contato_lento.gif", ""),
                     ("Rank 5", "rank5.mp4", "prende dois mobs; usar de novo estoura na hora, raio 3"), ("Rank 5, 4× mais lento", "rank5_lento.gif", ""),
                     ("Erra e bate na parede", "parede.mp4", "estoura onde bateu, com o mesmo efeito"),
                     ("Primeira pessoa", "primeira.mp4", "aqui a água cobre o mob mais do que no jogo (a prévia não separa a parede de trás)"),
                     ("Noite", "noite.mp4", "a água escurece com o lugar"), ("Em corpos diferentes", "corpos.png", "o modelo de verdade, com profundidade")])


def main(argv):
    nomes = [a for a in argv if a != "pagina"] or ([] if argv else list(FAZ))
    C.todas(fazer, nomes, 2) if len(nomes) > 1 else [fazer(n) for n in nomes]
    if not argv or "pagina" in argv:
        pag()


if __name__ == "__main__":
    main(sys.argv[1:])
