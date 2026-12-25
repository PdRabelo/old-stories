"""Prévia do Último Suspiro: por arma, em terceira pessoa (o que os outros veem), e uma cena extra com a tela de quem usa. De
dentro de art/: `python -m forge.melee.skills.last_breath [arma | tela]`."""
import copy
import importlib
import sys

import numpy as np
from PIL import Image, ImageDraw

from ...fx.preview import FONT, Cam
from ...fx.skills import last_breath as S
from ...fx.v2 import sim, textures
from ...fx.v2.onmob import _our_sounds
from ...fx.v2.pov import Pov
from ...fx.v2.preview import Painter
from ...fx.v2.sprites import Sprites
from ...sound import mix
from .. import cena as C
from .. import previa as P
from ..esmagador import _instalados
from ..golpes import breath
from ..investida import _corpos
from . import _sangue as X
from .blood_strike import FAM

LEAD, K = C.LEAD, S.CONST
#  ticks da skill nos vídeos (encurtada: 80 a 120 no jogo)
GOLPE, NEGA, FIM = 14, 44, 88
VOLTA = FIM - K["last"]
NOTAS = {
    "espada": "A espada pende; ele ataca logo em seguida: nada o prende.",
    "espadao": "A ponta do espadão crava e segura o corpo por um instante.",
    "machado": "O machado pende ao lado da perna.",
    "maca": "O peso da maça puxa o ombro.",
    "lanca": "A haste em pé vira bengala.",
    "adaga": "A mão livre no peito.",
    "adagas": "O punho esquerdo vem ao peito com a adaga em pé.",
    "katar": "O punho esquerdo vem ao peito, a lâmina para cima.",
    "escudo": "O escudo fecha na frente do peito.",
}


def _sem_tela(fx):
    """Uma cópia sem o que é só da tela de quem usa: a cena é vista de fora."""
    f = copy.copy(fx)
    f.layers = [l for l in fx.layers if l["type"] not in ("screen", "hue_keep")]
    return f


def cena(forma):
    fam = FAM[forma]
    g = next(g for g in breath.golpes() if g.nome == f"breath_{fam}")
    a = next(q for q in importlib.import_module(f"forge.melee.golpes.{fam}").golpes() if q.indice == 0)
    bate, nega, fim = LEAD + GOLPE + a.W, LEAD + NEGA, LEAD + FIM

    def pos(t):
        rec = 0.2 * (1 - np.exp(-(t - bate) / 2.5)) if t > bate else 0
        bote = 0.75 * np.exp(-((t - nega) / 2.2) ** 2) if t < nega else 0.75 * np.exp(-(t - nega) / 3.5)
        return (2.3 + rec - bote, 0, 0)

    def giro(t):
        k = np.exp(-(t - bate) / 4) * min(1, t - bate) if t > bate else 0
        p = np.exp(-((t - nega) / 2.4) ** 2)
        return (180, -12 * k + 24 * p, 0)

    def anda(t):                                                  # o golpe que mataria o empurra um palmo
        return (-0.22 * (1 - np.exp(-(t - nega) / 2)) if t > nega else 0.0, 0, 0)

    c = C.Cena("last_breath", forma, total=fim + 26, golpes=[(LEAD, g), (LEAD + GOLPE, a), (nega, g), (fim, g)], anda=anda,
               mobs=[C.Mob(2.3, 0, pos, giro, (bate,))],
               fases=[(LEAD, "ativou (nada trava)"), (LEAD + GOLPE, "ataca"), (LEAD + GOLPE + a.fim, "no estado"),
                      (nega, "golpe que mataria"), (nega + 8, "no estado"), (LEAD + VOLTA, "último segundo"), (fim, "a conta")],
               picks=[LEAD + 2, LEAD + 9, LEAD + 34, nega + 1, nega + 3, nega + 5, LEAD + VOLTA + 14, fim + 7],
               lento=(LEAD, LEAD + 30), centro=(0.35, 1.12, 0), ppb=86)
    fx = {f.ident[len("last_breath_"):]: f for f in S.fx()}
    c.efeito(_sem_tela(fx["enter"]), LEAD)
    r = _sem_tela(fx["rim"])
    r.hold = VOLTA - r.sustain[1]
    X.no_corpo_todo(c, r, LEAD, S)
    for nome, t in (("deny", nega), ("toll", fim)):
        X.no_corpo_todo(c, _sem_tela(fx[nome]), t, S)
    c.rastro(bate, bate + a.A)
    c.efeito("melee_hit_blunt" if fam == "mace" else f"melee_hit_{'dagger' if fam == 'dual_daggers' else fam}", bate, (2.05, 1.15, 0))
    if a.offhand:
        c.rastro(bate + a.offhand["delay"], bate + a.offhand["delay"] + a.A, "e", som=False)
    return c


def fazer(forma):
    if forma == "tela":
        return tela()
    c = cena("espada" if forma in ("noite", "frente") else forma)
    if forma == "noite":
        c.noite, c.arquivo, c.nome = X.NOITE, "noite", "Espada, de noite"
    if forma == "frente":
        c.arquivo, c.nome, c.vista = "frente", "Espada, visto de frente", (64, 10)
    C.render(c, S)


def tela(size=(720, 405)):
    """O que o próprio jogador vê: um campo de dia, três mobs, a barra de vida. Só as telas (a cor que sai é a camada `hue_keep`), o tremor e os
    sons dos efeitos. Um campo de flores: vermelha e amarela perdem a cor, a roxa fica."""
    pov = Pov(3.4, 0, size)
    h, w = size[1], size[0]
    img0 = np.zeros((h, w, 3), np.float32)
    t = np.clip(pov.rays[..., 1] * 2.2 + 0.1, 0, 1)[..., None]
    img0[:] = np.array([0.72, 0.84, 0.96]) * (1 - t) + np.array([0.42, 0.64, 0.95]) * t
    d, x, z = pov.plane(0.0)
    chao = np.isfinite(d) & (d < 90)
    tom = 0.86 + 0.14 * ((np.floor(x) * 12.9898 + np.floor(z) * 78.233) * 0.7137 % 1.0)
    gr = np.array([0.47, 0.6, 0.29]) * tom[..., None]
    #  tufos de flor no pasto, para a faixa preservada aparecer
    cel = (np.floor(np.nan_to_num(x) * 4) * 12.9898 + np.floor(np.nan_to_num(z) * 4) * 78.233)
    cel = np.sin(cel) * 43758.5453 % 1.0
    for a, cor in ((0.012, (0.8, 0.12, 0.1)), (0.03, (0.95, 0.8, 0.15)), (0.055, (0.45, 0.16, 0.78))):
        gr[(cel < a) & (cel >= a - 0.018 - 0.007 * (a > 0.05))] = cor
    k = np.clip(d / 90, 0, 1)[..., None] ** 1.5
    img0[chao] = (gr * (1 - k) + np.array([0.68, 0.8, 0.86]) * k)[chao]

    class Olho:                                                   # o z-buffer dos corpos quer "maior = mais perto"
        ppb = 100

        @staticmethod
        def project(p):
            q = pov.project(p)
            return np.c_[q[:, :2], -q[:, 2]]
    fx = {f.ident[len("last_breath_"):]: f for f in S.fx()}
    r = copy.copy(fx["rim"])
    r.hold = VOLTA - r.sustain[1]
    sprites = Sprites({**textures.common(), **getattr(S, "textures", dict)()}, {**textures.common_world(), **S.world_textures()})
    plano, sons = [], []
    for f, t0 in ((fx["enter"], 0), (r, 0), (fx["deny"], NEGA), (fx["toll"], FIM)):
        res = sim.simulate(f, sprites.frames, seed=5, ground=C.GROUND)
        plano.append((res, t0))
        sons += [(s.tick + t0 + LEAD, s.sound, s.volume, s.pitch, None if s.until is None else s.until + t0 + LEAD) for s in res.sounds]
    pintor = Painter(sprites, Cam(0, 30, 20, (0, 0, 0), size), size, seed=5)
    boneco = list(P._faces({a: b for a, b in P.matrizes({}).items() if not a.startswith("item")}))
    quadros = []
    vidas = lambda q: 9 if q < 0 else 3 if q < NEGA else 1 if q < FIM - 12 else 14 if q < FIM else 7       # noqa: E731
    for i in range(LEAD + FIM + 30):
        q = i - LEAD
        bote = np.exp(-((q - NEGA) / 2.2) ** 2)
        corpos = []
        for mx, mz, lunge in ((0.0, 0.0, 1.5), (-1.6, -1.9, 0), (-2.4, 2.2, 0)):
            m = C.Mob(mx, mz, giro=lambda _t, k=lunge: (0.0 + mz * -12, 22 * bote * (k > 0), 0))
            corpos.append((boneco, m.matriz(q), np.array([mx + lunge * bote, 0.0, mz]), (0.85, 1.05, 0.85)))
        img = _corpos(img0.copy(), Olho, corpos)
        treme = 0.0
        for res, t0 in plano:
            n = q - t0
            if 0 <= n < len(res.frames):
                if n < len(res.screens) and res.screens[n]:
                    img = pintor.screens(np.array(img, np.float32), res.screens[n])
                treme += res.shake[n] if n < len(res.shake) else 0.0
        img = Painter.shake(np.clip(img, 0, 1), treme, q)
        im = Image.fromarray((img * 255 + 0.5).astype(np.uint8))
        dr = ImageDraw.Draw(im)
        dr.line([(w / 2 - 7, h / 2), (w / 2 + 7, h / 2)], fill=(235, 235, 235), width=2)
        dr.line([(w / 2, h / 2 - 7), (w / 2, h / 2 + 7)], fill=(235, 235, 235), width=2)
        dr.rectangle([w / 2 - 121, h - 27, w / 2 + 121, h - 14], fill=(24, 18, 18))
        dr.rectangle([w / 2 - 120, h - 26, w / 2 - 120 + 12 * vidas(q), h - 15], fill=(176, 34, 28))
        fase = ("antes" if q < 0 else "ativou" if q < 10 else "no estado" if q < NEGA else "golpe que mataria" if q < NEGA + 8 else
                "no estado" if q < VOLTA else "último segundo" if q < FIM else "a conta")
        dr.text((8, 6), f"tela de quem usa  tick {q}  {fase}", fill=(20, 20, 24), font=FONT)
        quadros.append(im)
    out = P.OUT / "last_breath"
    out.mkdir(parents=True, exist_ok=True)
    trilha, falta = mix.track(sons, len(quadros), {**_instalados(), **_our_sounds("last_breath")})
    if falta:
        print("sem som:", falta)
    mix.video(quadros, trilha, out / "tela.mp4")
    F = Image.new("RGB", (w * 2, h * 3))
    for i, q in enumerate((-2, 20, NEGA + 1, VOLTA + 5, VOLTA + 8, FIM + 1)):
        F.paste(quadros[q + LEAD], (i % 2 * w, i // 2 * h))
    F.save(out / "tela.png")
    print("ok tela")


def folha():
    """Uma linha por arma: o tranco, o estado, o pisca, a conta (tirados da folha parada de cada arma)."""
    out, linhas = P.OUT / "last_breath", []
    for f in C.NOVE:
        im = Image.open(out / f"{f}.png")
        w, h = im.width // 2, im.height // 4
        linhas.append([im.crop((i % 2 * w + w // 8, i // 2 * h, i % 2 * w + w * 6 // 8, i // 2 * h + h)) for i in (0, 2, 4, 6)])
    w, h = linhas[0][0].size
    F = Image.new("RGB", (w * 4, h * len(linhas)))
    for j, l in enumerate(linhas):
        for i, q in enumerate(l):
            F.paste(q, (i * w, j * h))
    F.save(out / "_folha.png")
    return out / "_folha.png"


def pagina():
    C.pagina("last_breath", "Último Suspiro", "Instantâneo: ele prende o ar e já pode atacar; uns poucos fiapos escuros sobem dos ombros. No golpe que "
             "mataria, um baque escuro no peito com uma onda quebrada. No vídeo o estado dura 88 ticks (80 a 120 no jogo): aos 44 chega um "
             "golpe que mataria, o último segundo começa aos 68 e a conta vem aos 88. A câmera lenta mostra a entrada.", C.NOVE, S, NOTAS,
             [("A tela de quem usa", "tela.mp4", "Primeira pessoa: o mundo desbota e o roxo fica (veja as flores); no último segundo a cor volta em "
                                                 "dois pulsos. A arma na mão não aparece aqui."),
              ("De frente (espada)", "frente.mp4", "O baque no peito e a onda quebrada; os fiapos ficam atrás da cabeça."),
              ("De noite (espada)", "noite.mp4", "Os fiapos no escuro.")])


def main():
    formas = sys.argv[1:] or [*C.NOVE, "tela", "noite", "frente"]
    C.todas(fazer, formas)
    if not sys.argv[1:]:
        pagina()
        print(folha())


if __name__ == "__main__":
    main()
