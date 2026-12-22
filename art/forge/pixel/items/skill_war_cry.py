"""Brado (V3). Skill do Guerreiro: um elmo de aço de perfil, a boca aberta no brado, e a onda vermelha que sai dela.
Conteúdo do ícone; a moldura "ferro" é outra camada."""
import numpy as np

from forge.pixel.core import Sprite, Canvas, Mask

META = dict(name="Brado", name_en="War Cry", kind="skill", frame="ferro", out="item/skill_war_cry.png",
            focus=(17, 18), silhouette="elmo",
            desc="Ícone de skill (Guerreiro): elmo de perfil bradando, onda vermelha.")

ACO = [(34, 38, 50), (66, 72, 88), (112, 120, 136), (166, 174, 186), (222, 228, 234)]
PELE = [(74, 40, 30), (120, 72, 52), (168, 110, 80), (204, 148, 112)]
BOCA = [(24, 6, 8), (52, 12, 14)]
SANGUE = [(96, 14, 14), (150, 24, 20), (204, 42, 32), (240, 92, 70)]
CRINA = [(70, 12, 14), (118, 20, 20), (168, 36, 30)]


def _arc(c, centro, r, larg, a0, a1):
    """Um trecho de anel em volta da boca, de a0 a a1 graus (0 = direita, + = para baixo), afinando nas pontas."""
    d = np.hypot(c.X - centro[0], c.Y - centro[1])
    a = np.degrees(np.arctan2(c.Y - centro[1], c.X - centro[0]))
    k = np.clip(1 - np.abs((a - (a0 + a1) / 2) / ((a1 - a0) / 2)) ** 3, 0, 1)
    return Mask((np.abs(d - r) <= larg * k) & (a >= a0) & (a <= a1))


def _shape(c, kind="elmo"):
    cupula = (c.ellipse((11.4, 12.4), (5.4, 6.0)) & c.rect(4, 4, 27, 13)) | c.poly([(6, 12.4), (16.8, 12.4), (17.0, 14.4), (6, 14.4)])
    nuca = c.poly([(6, 14), (10.2, 14), (11.2, 19), (10.0, 24.5), (7.0, 25.2), (6.0, 20)])
    nasal = c.poly([(15.0, 14), (17.0, 14), (17.4, 17.4), (16.0, 17.4)])
    rosto = c.poly([(10, 14), (15.8, 14), (16.2, 17.6), (13.0, 18.4), (12.4, 21.4), (15.6, 23.6), (14.6, 26.0), (10.2, 25.6), (9.4, 20)])
    boca = c.poly([(12.2, 18.2), (16.2, 17.6), (15.8, 23.8), (12.0, 21.8)])
    crina = c.path([(5.6, 14), (5.6, 9.6), (8.0, 6.4), (11.6, 5.6), (15.0, 7.0)], 1.0)
    m = (12.6, 20.4)
    ondas = [_arc(c, m, 6.6, 0.8, -40, 36), _arc(c, m, 9.8, 0.95, -52, 30), _arc(c, m, 13.2, 0.95, -58, 20)]
    return dict(cupula=cupula, nuca=nuca, nasal=nasal, rosto=rosto, boca=boca, crina=crina, ondas=ondas)


def silhouettes():
    c = Canvas(32)
    p = _shape(c)
    m = p["cupula"] | p["nuca"] | p["nasal"] | p["rosto"] | p["boca"] | p["crina"]
    for o in p["ondas"]:
        m = m | o
    return {"elmo": m}


def build():
    s = Sprite("skill_war_cry", size=32, color="free", focus=META["focus"], max_colors=26)
    c = s.c
    s.silhouette = silhouettes()["elmo"]
    p = _shape(c)
    s.part("crina", p["crina"] - p["cupula"], CRINA, profile="round", depth=1.0, z=0)
    s.part("boca", p["boca"], BOCA, profile="flat", z=1, cast=False)
    s.part("rosto", p["rosto"] - p["boca"], PELE, profile="round", depth=1.0, z=2)
    s.part("nuca", p["nuca"], ACO, material="metal", band=0.4, z=3, sep="dark")
    s.part("cupula", p["cupula"], ACO, material="metal", band=0.42, z=4, sep="dark")
    s.parts[-1].mark(c.rect(6, 13, 17, 13), -1.2)            # o aro da testa
    s.part("nasal", p["nasal"], ACO, material="metal", z=5, sep="dark")
    s.touch(c.rect(13, 15, 13, 15), (250, 236, 210))         # o olho, no escuro do elmo
    for i, o in enumerate(p["ondas"]):
        s.part(f"onda{i}", o, SANGUE, profile="flat", z=6, cast=False, bias=0.2 - 0.18 * i, outer=None)
    return s
