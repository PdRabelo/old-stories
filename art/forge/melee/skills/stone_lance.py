"""Prévia da Lança de Pedra: `python -m forge.melee.skills.stone_lance [cena ...]` (rode antes o build da skill).
`uso`: carga cheia no rank 1, atravessa um mob e para no segundo. `rank5`: atravessa dois e deixa Rachado. `mira`: toque rápido, para
baixo e para cima. `primeira`: o que o jogador vê. `noite`: a do uso, de noite."""
import math
import sys

import numpy as np

from .. import cena as C, mago
from ...fx.skills import stone_lance as K, tremor
from . import _jogador as J
from ._jogador import primeira_pessoa

ID, LEAD, T = "stone_lance", C.LEAD, K.CONST


def _sons(skill, so=C._our_sounds):
    """Os sons novos no lugar dos instalados de mesmo nome: `_our_sounds` junta os dois como variantes e a prévia sorteava o
    velho. Junta também os das três skills de terra, que o combo mistura."""
    import soundfile as sf
    out = so(skill)
    for s in ("tremor", "stone_lance", "crush"):
        novos = {}
        for p in sorted((C.P.OUT.parent / "fx" / s / "sounds").rglob("*.ogg")):
            novos.setdefault("oldstories:fx." + p.stem.rsplit("_", 1)[0], []).append(sf.read(str(p))[0])
        out.update(novos)
    return out


C._our_sounds = J._our_sounds = _sons
NOITE = (0.3, 0.34, 0.46)


def _fx():
    return {f.ident: f for f in K.fx()}


def _carga(f, n):
    """O relógio do efeito `20 / n` vezes mais rápido (o que o Java faz com o `timeScale`)."""
    k = n / T["charge_ref"]
    for l in f.layers:
        l["from"], l["to"] = int(l["from"] * k), int(math.ceil(l["to"] * k)) if l["to"] > l["from"] else int(l["from"] * k)
    f.length = n
    return f


def _solta(f, n):
    """`stop()` no tick n: o que ainda ia nascer não nasce."""
    f.layers = [dict(l, to=min(l["to"], n - 1)) if l["type"] != "mesh" else l for l in f.layers if l["from"] < n]
    f.length = n
    return f


def rumo(alvo):
    m = np.array([T["muzzle"][0], T["eye"] - T["muzzle"][1], T["muzzle"][2]])
    d = np.asarray(alvo, float) - m
    return m, d / np.linalg.norm(d), float(np.linalg.norm(d))


def lanca(c, t0, alvo, carga, segura=0, cheia=20, passa=(), fim="corpo", ricochete=0.0):
    """Uma lança inteira a partir do tick `t0`. `alvo`: onde ela para; `passa`: [x dos mobs que atravessa]. Devolve o tick da parada."""
    fx = _fx()
    olho = np.array([0, T["eye"], 0])
    olha = tuple((np.asarray(alvo, float) - olho) / np.linalg.norm(np.asarray(alvo, float) - olho))
    preso = {"motion": {"ticks": 0, "aim": olha}}
    ch = _carga(fx["stone_lance_charge"], cheia)
    if carga < cheia:
        ch = _solta(ch, carga)
    c.efeito(ch, t0, _corta=carga, **preso)
    solta = t0 + carga + segura
    if segura:
        h = fx["stone_lance_hold"]
        c.efeito(h, t0 + carga, _corta=segura, **preso)
    c.efeito(fx["stone_lance_throw"], solta)
    k = (carga - T["charge_min"]) / (cheia - T["charge_min"])
    esc = T["flight_scale"][0] + (T["flight_scale"][1] - T["flight_scale"][0]) * k
    m, d, dist = rumo(alvo)
    n = max(1, int(math.ceil(dist / T["speed"])))
    v = fx["stone_lance_flight"]
    v.hold = n
    c.efeito(v, solta, motion={"start": tuple(m), "velocity": tuple(d * dist / n), "ticks": n}, radius=esc)
    for x in passa:
        q = m + d * (x - m[0]) / d[0]
        c.efeito(fx["stone_lance_pierce"], solta + round(np.linalg.norm(q - m) / dist * n), tuple(q), radius=esc)
    if fim == "esmaga":                            # a reação toma o lugar dela: só a terra do acerto
        c.efeito({f.ident: f for f in K.fx()}["stone_lance_pierce"], solta + n, tuple(alvo), radius=esc)
    else:
        g = fx["stone_lance_body" if fim == "corpo" else "stone_lance_impact"]
        c.efeito(g, solta + n, tuple(alvo), radius=esc, motion={"ticks": 0, "aim": tuple(d)})
    return solta, solta + n, [solta + round((x - m[0]) / (alvo[0] - m[0]) * n) for x in passa]


def alvo(x, z, t, empurra=0.35):
    """Um mob que leva em `t` e recua."""
    def pos(q):
        k = min(1.0, max(0.0, (q - t) / 6))
        return np.array([x + empurra * (1 - (1 - k) ** 2), 0.0, z])
    return C.Mob(x, z, pos, lambda q: (180.0, 16 * max(0.0, 1 - abs(q - t - 2) / 4) if q >= t else 0.0, 0.0), (t,))


def uso(nome="uso", noite=None, primeira=False):
    m, _, _ = rumo((7.75, 1.05, 0))
    c = mago.cena(ID, 104, nome="Rank 1, carga cheia", forma=nome, noite=noite, area=C.linha(T["range"], 1.0),
                  centro=(3.6, 0.9, 0.0), vista=(22, 16), ppb=84, size=(1000, 470))
    solta, fim, (p,) = lanca(c, LEAD, (7.72, 1.1, 0.0), 20, 9, passa=(4.3,))
    c.mobs = [alvo(4.6, 0.0, p), alvo(8.05, 0.0, fim), C.Mob(6.2, 2.4, fora=True)]
    c.fases = [(LEAD, "carga"), (LEAD + 20, "cheia: trava"), (solta, "solta"), (p, "atravessa"), (fim, "crava"), (fim + 9, "esfarela")]
    c.picks = [LEAD + 4, LEAD + 9, LEAD + 15, LEAD + 21, solta + 1, p, fim, fim + 5]
    c.lento = (LEAD, fim + 18)
    return c


def rank5():
    n = T["charge"][4]
    c = mago.cena(ID, 100, nome="Rank 5: enche em 0,8 s, atravessa dois, Rachado", forma="rank5", area=C.linha(T["range"], 1.0),
                  centro=(4.2, 0.9, 0.0), vista=(22, 16), ppb=80, size=(1000, 470))
    solta, fim, (a, b) = lanca(c, LEAD, (9.2, 1.0, 0.0), n, 4, cheia=n, passa=(3.6, 6.4))
    c.mobs = [alvo(3.9, 0.0, a), alvo(6.7, 0.0, b), alvo(9.5, 0.0, fim)]
    c.fases = [(LEAD, "carga"), (LEAD + n, "cheia"), (solta, "solta"), (a, "atravessa 1"), (b, "atravessa 2"), (fim, "crava")]
    c.picks = [LEAD + 6, LEAD + n - 2, LEAD + n + 1, solta + 1, a, b, fim, fim + 4]
    c.lento = (LEAD, fim + 16)
    return c


def mira():
    """Toque rápido (5 ticks) num mob, a lança cheia no chão, a cheia para cima numa parede."""
    c = mago.cena(ID, 190, nome="Toque rápido, para baixo, para cima", forma="mira", paredes=[(7, 0, -2, 8, 6, 2)],
                  centro=(3.2, 1.6, 0.0), vista=(18, 14), ppb=78, size=(1000, 560))
    s1, f1, _ = lanca(c, LEAD, (5.2, 1.1, 0.9), 5)
    t2 = f1 + 24
    s2, f2, _ = lanca(c, t2, (4.6, 0.02, -0.5), 20, 5, fim="chao")
    t3 = f2 + 14
    s3, f3, _ = lanca(c, t3, (6.98, 4.6, 0.0), 20, 5, fim="chao")
    c.mobs = [alvo(5.5, 0.9, f1)]
    c.fases = [(LEAD, "toque rápido"), (s1, "voa pequena"), (f1, "acerta"), (t2, "carga, olhando para baixo"), (s2, "voa"),
               (f2, "crava no chão"), (t3, "carga, olhando para cima"), (s3, "voa"), (f3, "crava na parede")]
    c.picks = [LEAD + 4, s1 + 2, t2 + 18, s2 + 2, f2 + 4, t3 + 18, s3 + 3, f3 + 4]
    c.lento = (LEAD, f1 + 14)
    return c


def rachaduras(tex, cor, w):
    """A conta de `cracks` no `DirtTextures`: barro seco. Cada casa de `cel` texels tem um ponto sorteado; é rachadura o
    texel quase tão perto do segundo ponto quanto do primeiro (F2 - F1 < w), menos onde o ruído grande falha a linha. Fora da
    linha, nada: a pele do mob fica inteira. Devolve (cor, alfa) como `onbody.dirt`."""
    from ...fx.v2 import onbody as B
    t = np.asarray(tex.convert("RGBA"), float)
    h, larg = t.shape[:2]
    y, x = np.mgrid[0:h, 0:larg]
    cel = 9.0 if larg > 64 else 4.5
    cx, cy = np.floor(x / cel).astype(int), np.floor(y / cel).astype(int)
    ds = []
    for i in (-1, 0, 1):
        for j in (-1, 0, 1):
            px, py = cx + i + 8, cy + j + 8                                    # +8: nunca negativo
            qx, qy = (cx + i + B._hash(px, py, 5)) * cel, (cy + j + B._hash(px, py, 6)) * cel
            ds.append(np.hypot(x + 0.5 - qx, y + 0.5 - qy))
    f = np.sort(np.stack(ds), 0)
    linha = (f[1] - f[0] < w * cel / 4.5) & (B._noise(x / cel, y / cel, 7) > 0.27)
    return np.broadcast_to(np.array(cor) * 255, (h, larg, 3)), linha.astype(float)


def rachado():
    """out/melee/stone_lance/rachado.png: em cima, a mancha de barro (`dirt`), para comparar; embaixo, o Rachado (`cracks`)."""
    from PIL import Image, ImageDraw
    from ...fx.v2 import onbody as B
    cor, a, _, _, larg = (K.status_fx()["cracked"]["tint"][k] for k in ("color", "alpha", "below", "fade", "cracks"))
    mobs, size, velha = ["humano", "wolf", "mud_boar", "wendigo", "tower_gargoyle"], (300, 300), B.dirt
    folha = Image.new("RGB", (size[0] * len(mobs), size[1] * 2))
    for linha, (conta, q, rotulo) in enumerate(((velha, 0.36, "dirt 0.36"), (rachaduras, larg, f"cracks {larg}"))):
        B.dirt = conta
        for i, m in enumerate(mobs):
            im = B.Scene(m, 40, size, (cor, a, 1.0, 0.05, q)).draw([], None, {})[0]
            ImageDraw.Draw(im).text((6, 5), f"{m}  {rotulo}", fill=(255, 255, 255))
            folha.paste(im, (i * size[0], linha * size[1]))
    B.dirt = velha
    folha.save(C.P.OUT / ID / "rachado.png")


CENAS = {"uso": uso, "rank5": rank5, "mira": mira, "noite": lambda: uso("noite", NOITE)}


def fazer(nome):
    if nome == "rachado":
        rachado()
    elif nome == "primeira":
        c = uso()
        fim = next(t for t, n in c.fases if n == "crava")
        primeira_pessoa(c, K, "primeira", arfagem=-4, texturas_de=(tremor,), malhas=True, picks=c.picks)
    else:
        C.render(CENAS[nome](), K, (tremor,))


def main(argv):
    nomes = argv or [*CENAS, "primeira", "rachado"]
    C.todas(fazer, nomes, 2) if len(nomes) > 1 else fazer(nomes[0])
    if not argv:
        pagina()


def pagina():
    C.pagina(ID, "Lança de Pedra", "Segure para montar a lança, solte para atirar. Rank 1: enche em 1 s, 10 blocos, atravessa um mob.", (), K,
             extras=[("Uso, rank 1", "uso.mp4", "Carga cheia: atravessa o primeiro, crava no segundo e esfarela. O azulado está fora."),
                     ("Uso, 4× mais lento", "uso_lento.gif", "Em vermelho, o caminho da lança."),
                     ("Rank 5", "rank5.mp4", "Enche em 0,8 s, atravessa dois e deixa Rachado."),
                     ("Toque rápido, para baixo e para cima", "mira.mp4", "O toque atira só uma lança pequena. A lança aponta para onde vai e crava nesse ângulo."),
                     ("O que você vê", "primeira.mp4", "Primeira pessoa: a lança se monta no canto direito e não tapa a mira."),
                     ("De noite", "noite.mp4", "Pedra não brilha: escurece com o lugar."),
                     ("Rachado no corpo", "rachado.png", "Só a pele, sem partícula. Em cima, a mancha de barro, só para comparar; embaixo, o Rachado como fica no jogo.")])


if __name__ == "__main__":
    main(sys.argv[1:])
