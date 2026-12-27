"""A partitura da luta do Campeão Caído. Tudo sai de uma canção de ninar de 8 compassos (3/4), a das crianças que ele protegia:

    A G F | E– D | F G A | G–– | C Bb A | G– F | E F D | D––

- **Fase 1, o duelo** (ré menor, 100 bpm, 48 compassos): pulso grave, a caixinha como lembrança; pulso, canção, pergunta e resposta, canção na
  orquestra, respiro da flauta, dominante que sobe.
- **Fase 2, a possessão** (dó menor: o chão afunda um tom; 120 bpm, 64 compassos): ostinato 3+3+2+2+2, a canção em aumentação nos metais graves,
  a caixinha com a segunda abaixada, baixo que desce por semitons, coro.
- **Fase 3, dois contra um** (volta a ré menor, 150 bpm, 80 compassos): a canção quebrada entre as vozes, em cânone consigo mesma (dois compassos
  de atraso dão só terças, quintas e uníssonos), o violino sozinho no meio, o clímax sobre o baixo de lamento, e o desmonte.
- **Fim**: a canção inteira, limpa; o último compasso vira ré maior.

`camada="tensao"`: a parte que só entra quando a luta aperta (o `BossMusic` sobe o volume dela com a vida do chefe)."""
from __future__ import annotations

from .escrita import Peca

CANCAO = "A4 G4 F4 | E4:2 D4 | F4 G4 A4 | G4:3 | C5 Bb4 A4 | G4:2 F4 | E4 F4 D4 | D4:3"
HARMONIA = "Dm | A/C#:2 Dm:1 | Bb | C | F/A | Gm | Gm6/Bb:2 A7sus4 | Dm"
CANCAO_DO = "G4 F4 Eb4 | D4:2 C4 | Eb4 F4 G4 | F4:3 | Bb4 Ab4 G4 | F4:2 Eb4 | D4 Eb4 C4 | C4:3"          # um tom abaixo: a possessão


# ---------------------------------------------------------------------------------------------- entrada

def entrada():
    """72 tiques: o salão acorda. O gongo longe, três notas da caixinha, as cordas graves que sobem até a porta da fase 1."""
    p = Peca("entrada", 12, 2, laco=False, cauda=3.2, lufs=-15.0)
    p.anota(1, "Dm | A7sus4:2 A7:1")
    p.bate("gongo", 1, "x", passo=3, v=0.42)
    p.toca("caixinha", 1, "A5:1 G5:1 F5:1 | E5:3", v=[0.62, 0.55])
    p.toca("baixos", 1, "D2:3 | A1:3", v=[0.3, 0.62], incha=0)
    p.toca("celos_trem", 1, "[D3 A3]:3 | [E3 A3]:2 [C#3 G3]:1", v=[0.2, 0.68], incha=0)
    p.toca("violas_trem", 1, "-:2 D4:1 | D4:2 E4:1", v=[0.2, 0.62], incha=0)
    p.toca("trompas", 2, "A3:2 G3:1", v=[0.25, 0.6], incha=0)
    p.rufo("timpano", 2, 3, v=(0.18, 0.78), nota="A2", passo=0.25)
    p.rufo("bumbo_seco", 2, 1.5, v=(0.3, 0.7), passo=0.5, inicio=1.5)
    p.toca("prato_cresce", 1, "-:1.5 C4:1", v=0.42, ligada=False)
    return p


# ---------------------------------------------------------------------------------------------- fase 1

def fase1():
    p = Peca("fase1", 12, 48, lufs=-15.0,
             secoes=(("pulso", 1, 2.5), ("canção", 9, 2.0), ("pergunta", 17, 0.5), ("orquestra", 25, -0.5), ("respiro", 33, 2.0, -3.0), ("subida", 41, 0.0)))
    # A (1-8): o pulso. Ré preso no baixo; a caixinha só lembra o começo de cada frase.
    a = p.anota(1, "Dm | Dm | Bb/D | Gm/D | Dm | Eb/D | A7sus4/D | Dm")
    p.bate("bumbo", 1, "x....o|......" * 4, v=[0.62, 0.66])
    p.bate("timpano", 1, "x..o..|x....." * 4, v=[0.52, 0.60], nota="D3")
    p.baixo("baixos_pizz", a, 38, v=[0.72, 0.76])
    p.ostinato("celos_curto", a, "R r . r t d R r . r s .", centro=50, v=[0.58, 0.66], usa_baixo=True)
    p.ostinato("violas_curto", a, ". . q . . . . . q . t .", centro=57, v=[0.50, 0.58])
    p.toca("caixinha", 2, "A5 G5 F5 | E5:2 D5", v=0.62)
    p.toca("caixinha", 6, "Bb5 A5 G5 | A5:3", v=0.58)
    p.coral("celos", a[4:], 2, (50, 60), v=[0.32, 0.50], divisi=2)
    p.toca("trompas", 7, "D3:3 | F3:3", v=[0.38, 0.52])
    # A' (9-16): a canção inteira na caixinha, sobre harpa e violas; o violoncelo canta por baixo quando ela para.
    b = p.anota(9, HARMONIA)
    p.toca("caixinha", 9, CANCAO, oitava=1, v=[0.60, 0.68, 0.62], ligada=False)
    p.coral("violas", b, 3, (50, 65), v=[0.32, 0.42, 0.36], divisi=2)
    p.toca("celos", 9, "D3:2 F3 | E3:2 F3 | D3:2 C3 | C3 E3 G3 | A3:2 F3 | Bb3 G3 D3 | G3:2 E3 | F3:3", v=[0.46, 0.56, 0.50])
    p.baixo("baixos_pizz", b, 36, v=0.62)
    p.toca("harpa", 9, "D3 A3 D4 | C#3 A3 E4 | Bb2 F3 D4 | C3 G3 E4 | A2 F3 C4 | G2 D3 Bb3 | Bb2 E3 G3 | D3 A3 F4", v=0.48, ligada=False)
    p.bate("bumbo", 9, "x....o|......" * 4, v=0.60)
    p.bate("timpano", 9, "x.....|......" * 4, v=0.54, nota="D3")
    p.ostinato("celos_curto", b[4:], "R . r . q . R . r . t .", centro=48, v=[0.36, 0.52])
    # B (17-24): pergunta (violoncelos e violas, no grave) e resposta (trompas); o passo do duelo no tambor grande.
    c = p.anota(17, "Gm | Dm/F | Bb | Gm | Eb | Gm/D | A7sus4/E | A7")
    p.toca("celos", 17, "D3 C3 Bb2 | A2:2 D3 | -:3 | -:3 | G3 F3 Eb3 | D3:2 G3 | A3 G3 E3 | E3 F3 G3", v=[0.56, 0.60, 0.76])
    p.toca("violas", 17, "D4 C4 Bb3 | A3:2 D4 | -:3 | -:3 | G4 F4 Eb4 | D4:2 G4 | A4 G4 E4 | E4 F4 G4", v=[0.52, 0.56, 0.76])
    p.toca("trompas", 19, "F4 Eb4 D4 | D4:2 Bb3", v=[0.55, 0.50])
    p.toca("trompas", 23, "D4:3 | C#4:3", v=[0.45, 0.70])
    p.toca("fagotes", 19, "D3:3 | G3:2 D3", v=0.46)
    p.baixo("baixos", c, 36, v=[0.48, 0.72])
    p.ostinato("baixos_curto", c, "R . . r . .", centro=36, v=[0.5, 0.66], usa_baixo=True)
    p.ostinato("violas_curto", c[2:4], "q r' q t' q r' q r' q t' r' q", centro=55, v=[0.46, 0.54])
    p.ostinato("celos_curto", c, "R r q r t r", centro=43, v=[0.42, 0.62])
    p.bate("gigante", 17, "X..x..|x...x.|X..x..|x...x.|X..x..|x..xx.|X..x..|x.xxxx", v=[0.55, 0.72])
    p.bate("timpano", 17, "x.....|......|x.....|......|x.....|......", v=[0.5, 0.6], nota="G2")
    p.rufo("timpano", 23, 6, v=(0.22, 0.74), nota="A2", passo=0.25)
    # C (25-32): a canção na orquestra. Violinos e violas em oitavas, trompas por dentro, trombones no chão.
    d = p.anota(25, "Dm | A/C#:2 Dm:1 | Bb | C | F/A | Gm7 | Gm6/Bb:2 A7sus4:1 | Bb")
    p.toca("violinos", 25, CANCAO, v=[0.74, 0.82, 0.70])
    p.toca("violas", 25, CANCAO, oitava=-1, v=[0.72, 0.80, 0.68])
    p.coral("trompas", d, 2, (53, 65), v=[0.50, 0.60, 0.46], divisi=1)
    p.coral("trombones", d, 3, (45, 58), v=[0.42, 0.55, 0.40], divisi=1)
    p.toca("celos", 25, "D3 F3 A3 | A3 G3 F3 | F3:2 D3 | E3 G3 C4 | A3 F3 C3 | D3 F3 Bb3 | G3:2 E3 | D3:3", v=[0.66, 0.74, 0.60])
    p.baixo(["baixos", "tuba"], d, 34, v=[0.58, 0.66, 0.5])
    p.ostinato("celos_curto", d, "R r q R r q R . r . q .", centro=43, v=[0.56, 0.62])
    p.bate("timpano", 25, "X..x..|x.....|", v=0.66, vezes=4, nota="D3")
    p.bate("bumbo", 25, "X.....|...x..|", v=0.62, vezes=4)
    p.bate("gigante", 25, "x..x.x|x..x..|", v=0.56, vezes=4)
    p.bate("prato", 25, "x", passo=3, v=0.40)
    # D (33-40): o respiro. A flauta canta uma segunda voz; a caixinha responde por cima; só o coração do pulso fica.
    e = p.anota(33, "Gm | F/A | Bb | F/A | Gm | Dm/F | Eb | A7")
    p.toca("flauta", 33, "Bb4:2 A4 | C5:2 A4 | D5:2 C5 | A4:3 | G4 A4 Bb4 | A4:2 F4 | G4:2 Bb4 | A4:3", v=[0.50, 0.62, 0.52])
    p.coral("violas", e, 3, (52, 67), v=[0.34, 0.40, 0.34], divisi=2)
    p.toca("celos", 33, "D3:3 | C3:2 F3 | F3:2 Bb3 | A3:3 | Bb3:2 G3 | F3:2 A3 | G3:3 | G3:2 E3", v=[0.36, 0.44, 0.38])
    p.baixo("baixos", e, 40, v=[0.34, 0.40, 0.36])
    p.toca("harpa", 33, "G2 D3 Bb3 | A2 F3 C4 | Bb2 F3 D4 | A2 F3 C4 | G2 D3 Bb3 | F2 D3 A3 | Eb3 Bb3 G4 | A2 G3 C#4", v=0.46, ligada=False)
    p.toca("caixinha", 36, "C6 Bb5 A5", v=0.54, ligada=False)
    p.toca("caixinha", 38, "A5 G5 F5 | -:3 | E5 F5 E5", v=0.52, ligada=False)
    p.bate("bumbo_seco", 33, "xo....", v=0.46, vezes=8)
    # E (41-48): dominante presa. O começo da canção sobe de degrau em degrau e a porta fecha.
    f = p.anota(41, "A7sus4 | Dm/A | Gm6/A | A7 | Bb/A | Gm/A | A7b9 | A7")
    p.ostinato("celos_curto", f, "R r . r o r R r r o r r", centro=45, v=[0.44, 0.74], usa_baixo=True)
    p.ostinato("baixos_curto", f, "R . . r . . R . r . r .", centro=33, v=[0.48, 0.74], usa_baixo=True)
    p.toca("violas", 41, "E4 D4 C#4 | D4:3 | G4 F4 E4 | E4:3 | Bb4 A4 F4 | G4:2 Bb4 | A4 Bb4 G4 | E4:3", v=[0.42, 0.76])
    p.toca("violinos", 45, "Bb4 A4 F4 | G4:2 Bb4 | A4 Bb4 G4 | C#5:3", v=[0.5, 0.82])
    p.toca("trompas", 42, "A3:3 | Bb3:3 | C#4:3 | D4:3 | D4:3 | E4:3 | G4:3", v=[0.34, 0.80])
    p.coral("trombones", f[3:], 3, (45, 58), v=[0.30, 0.74], divisi=1)
    p.toca("tuba", 45, "A1:3 | A1:3 | A1:3 | A1:3", v=[0.4, 0.72])
    p.bate("gigante", 41, "x.....|...x..|x..x..|x..x.x|x..x..|x.xx.x|x.xx.x|X.xXxx", v=[0.44, 0.80])
    p.bate("bumbo", 41, "x.....|......|" * 4, v=[0.46, 0.64])
    p.rufo("timpano", 46, 9, v=(0.2, 0.84), nota="A2", passo=0.25)
    p.toca("prato_cresce", 47, "-:1 C4:2", v=0.46, ligada=False)
    p.bate("tenor_grave", 24, "..xoxx", v=[0.44, 0.68])
    p.bate("tenor_grave", 32, "x..o..", v=0.44)
    # Tensão: tambores, cordas curtas em colcheias e metais secos. Mesma harmonia, o laço inteiro.
    todo = sorted(p.harmonia, key=lambda x: x[0])
    k = dict(camada="tensao")
    p.bate("tenor_medio", 1, "x.oxo.|x.o.xo|x.oxo.|xox.xx", v=0.52, vezes=12, **k)
    p.bate("tenor_grave", 1, "x..x..|x...x.|x..x..|x..xx.", v=0.62, vezes=12, **k)
    p.bate("bumbo_seco", 1, "X.....|...x..", v=0.60, vezes=24, **k)
    p.ostinato("violas_curto", todo, "R q r' q t' q R q t' r' q t", centro=50, v=0.58, **k)
    p.ostinato("violinos_curto", todo, "R . q r' . q r' . t' . q .", centro=62, v=0.50, **k)
    p.ostinato("trombones_curto", todo, "R . . . . . . . . . r .", centro=46, v=0.60, usa_baixo=True, **k)
    return p


# ---------------------------------------------------------------------------------------------- fase 2

OSTINATO = "R r t R r d R s R n R q,"                              # 3+3+2+2+2 em dois compassos: o acento anda contra o 3/4
GOLPES = "X..X..|X.X.X."


def fase2():
    p = Peca("fase2", 10, 64, lufs=-14.3,
             secoes=(("chão", 1, 2.5), ("ameaça", 9, 0.0), ("golpes", 25, 0.0), ("possessão", 33, -0.5), ("vazio", 49, 4.0, -3.5), ("volta", 57, 1.0)))
    # A (1-8): o chão novo. Dó preso, tambores no desenho quebrado, a caixinha com o ré abaixado.
    a = p.anota(1, "Cm | Cm | Cm | Cm | Cm | Cm | Db/C | Db/C")
    p.ostinato("celos_curto", a, OSTINATO, centro=48, v=[0.60, 0.72], usa_baixo=True)
    p.ostinato("baixos_curto", a, "R . . R . . R . R . R .", centro=36, v=[0.64, 0.74], usa_baixo=True)
    p.bate("gigante", 1, GOLPES, v=[0.58, 0.68], vezes=4)
    p.bate("bumbo", 1, "X.....|......", v=[0.62, 0.68], vezes=4)
    p.bate("timpano", 1, "x..x..|......", v=0.60, vezes=4, nota="C3")
    p.toca("garganta", 1, "C3:6 | C3:6", v=[0.34, 0.46], ligada=False)
    p.toca("coro", 3, "[C3 G3]:6 | [C3 G3]:6 | [Db3 Ab3]:6", v=[0.28, 0.52])
    p.toca("caixinha", 3, "G5 F5 Eb5 | Db5:2 C5 | -:3 | Eb5 F5 G5 | Ab5:3", v=0.62, ligada=False)
    p.toca(["trombones_curto", "tuba_curto"], 4, "-:2 C3:.5 Db3:.5*", v=0.72, ligada=False)
    p.toca(["trombones_curto", "tuba_curto"], 8, "Db3:.5* -:.5 Db3:.5 -:.5 C3:.5* B2:.5*", v=0.78, ligada=False)
    # B (9-24): a canção em aumentação, trombones com tuba e, na segunda metade, trompas. Cada acorde dura dois compassos.
    b = p.anota(9, "Cm:2 Fm/C:1 | Fm/C:1 Cm:2 | G7/B | G7/B:1 Cm:2 | Ab:2 Db/Ab:1 | Db/Ab:1 Eb/G:2 | Db | Db | "
                "Eb:2 Fm/Ab:1 | Fm/Ab:1 Eb/G:2 | Fm/Ab | Fm/Ab:1 Ab:2 | Ddim/F:2 Cm/Eb:1 | Cm/Eb:1 Ab:2 | Ab | G7")       # o acorde anda com a canção
    larga = CANCAO_DO.replace("C4:3", "C4:1.5 B3:1.5")                           # o fim não descansa: o dó cede para o si
    p.toca("trombones", 9, larga, passo=2, oitava=-1, v=[0.70, 0.80, 0.86, 0.80])
    p.toca("tuba", 9, larga, passo=2, oitava=-2, v=[0.60, 0.74, 0.70])
    p.toca("trompas", 17, "Bb3:2 Ab3:2 G3:2 | F3:4 Eb3:2 | D4:2 Eb4:2 C4:2 | C4:3 | B3:3", v=[0.70, 0.86])
    p.ostinato("celos_curto", b, OSTINATO, centro=45, v=[0.58, 0.70])
    p.ostinato("violas_curto", b, "R r t R r d R s R n R q", centro=57, v=[0.46, 0.64])
    p.ostinato("baixos_curto", b, "R . . R . . R . R . R .", centro=34, v=[0.64, 0.74], usa_baixo=True)
    p.baixo("baixos", b, 34, v=[0.44, 0.60])
    p.coral("coro", b, 3, (50, 64), v=[0.36, 0.60, 0.52])
    p.bate("gigante", 9, GOLPES, v=[0.60, 0.70], vezes=8)
    p.bate("bumbo", 9, "X.....|......", v=0.68, vezes=8)
    p.bate("timpano", 9, "x..x..|......", v=0.60, vezes=6, nota="C3")
    p.bate("tenor_grave", 17, "..x..x|.x.x.x", v=[0.44, 0.62], vezes=4)
    p.rufo("timpano", 23, 6, v=(0.25, 0.86), nota="G2", passo=0.25)
    p.bate("tenor_grave", 16, "...xxx", v=[0.44, 0.66])                                 # viradas: a frase respira antes da próxima
    p.bate("bumbo_seco", 12, "....xx", v=0.60)
    p.bate("tenor_grave", 24, "x.xxXX", v=[0.56, 0.80])
    # C (25-32): golpes. A orquestra vira tambor; as cordas correm entre as pancadas.
    c = p.anota(25, "Cm | Cm | Db | Db | Ddim/F | Ddim | G7b9 | G7b9")
    for i, (baixo, met) in enumerate((("C2", "[G3 C4 Eb4]"), ("Db2", "[Ab3 Db4 F4]"), ("D2", "[F3 Ab3 D4]"), ("G1", "[F3 Ab3 B3]"))):
        k = 25 + 2 * i
        v = 0.74 + 0.04 * i
        p.toca(["trombones_curto"], k, f"{met}:.5* -:1 {met}:.5* -:1 | {met}:.5* -:.5 {met}:.5* -:.5 {met}:.5* -:.5", v=v, ligada=False)
        p.toca(["tuba_curto", "baixos_curto"], k, f"{baixo}:.5* -:1 {baixo}:.5* -:1 | {baixo}:.5* -:.5 {baixo}:.5* -:.5 {baixo}:.5* -:.5",
               v=v, ligada=False, oitava=1 if baixo[-1] == "1" else 0)
        p.toca("trompas_curto", k, f"{met}:.5* -:1 {met}:.5* -:1 | {met}:.5* -:.5 {met}:.5* -:.5 {met}:.5* -:.5", v=v - 0.06, ligada=False)
    corre = ("C4 D4 Eb4 F4 G4 Ab4 | G4 F4 Eb4 D4 C4 B3", "Db4 Eb4 F4 Gb4 Ab4 Bb4 | Ab4 Gb4 F4 Eb4 Db4 C4",
             "D4 Eb4 F4 G4 Ab4 B4 | Ab4 G4 F4 Eb4 D4 F4", "G4 Ab4 B4 D5 F5 D5 | B4 Ab4 F4 D4 B3 G3")
    for i, l in enumerate(corre):
        p.toca("violas_curto", 25 + 2 * i, l, cada=0.5, v=[0.62 + 0.03 * i, 0.70 + 0.03 * i], ligada=False, oitava=0)
        p.toca("celos_curto", 25 + 2 * i, l, cada=0.5, v=[0.62 + 0.03 * i, 0.70 + 0.03 * i], ligada=False, oitava=-1)
    p.bate("gigante", 25, GOLPES, v=[0.72, 0.84], vezes=4)
    p.bate("bumbo", 25, "X..X..|X.X.X.", v=[0.70, 0.82], vezes=4)
    p.bate("tenor_grave", 25, "xooxoo|xoxoxo", v=[0.58, 0.74], vezes=4)
    p.bate("gongo", 25, "x", passo=3, v=0.56)
    p.rufo("timpano", 31, 6, v=(0.3, 0.9), nota="G2", passo=0.25)
    p.toca("coro", 31, "[G3 B3]:3 | [Ab3 D4]:3", v=[0.45, 0.8])
    # D (33-48): a possessão. A canção em oitavas nas cordas sobre o baixo que desce por semitons; na segunda volta ela sobe e não resolve.
    d = p.anota(33, "Cm | G/B:2 Cm:1 | Cm7/Bb | F7/A | Eb/G | Fm/Ab | G7b9 | Ab | Fm | C7/E | Db/F | Bbm/Db | Ab/C | Bdim7 | G7b9 | G7")
    alto = "G4 F4 Eb4 | D4:2 C4 | Eb4 F4 G4 | F4:3 | Bb4 Ab4 G4 | F4:2 Eb4 | D4 Eb4 D4 | C4:3 | " \
           "C5 Bb4 Ab4 | G4:2 F4 | Ab4 Bb4 C5 | Bb4:3 | Eb5 Db5 C5 | B4:2 C5 | D5 Eb5 D5 | B4:2 -:1"
    p.toca("violinos", 33, alto, v=[0.84, 0.86, 0.92])
    p.toca("violas", 33, alto, oitava=-1, v=[0.82, 0.84, 0.92])
    p.toca("trompas", 33, "Eb4:3 | D4:3 | Bb3:3 | C4:3 | Bb3:3 | Ab3:3 | Ab3:3 | Ab3:2 Bb3 | Ab3:3 | Bb3:3 | F3:2 Ab3 | F3:3 | Ab3:3 | D4:2 F4 | F4:3 | F4:2 -:1",
           v=[0.70, 0.76, 0.90])
    p.coral("trombones", d, 3, (43, 58), v=[0.62, 0.70, 0.86], divisi=1)
    p.baixo("tuba", d, 33, v=[0.66, 0.70, 0.84])
    p.baixo("baixos", d, 33, v=[0.60, 0.66, 0.80])
    p.coral("coro", d, 3, (52, 65), v=[0.58, 0.66, 0.84])
    p.ostinato("celos_curto", d, "R r r R r r R r R r R r", centro=42, v=[0.66, 0.82], usa_baixo=True)
    p.ostinato("baixos_curto", d, "R . . R . . R . R . R .", centro=34, v=[0.66, 0.80], usa_baixo=True)
    p.bate("gigante", 33, GOLPES, v=[0.70, 0.84], vezes=8)
    p.bate("bumbo", 33, "X.....|x.....", v=[0.72, 0.82], vezes=8)
    p.bate("tenor_grave", 33, "xoxxox|xxoxox", v=[0.52, 0.72], vezes=8)
    p.bate("timpano", 33, "X..x..|x.x.x.", v=[0.62, 0.76], vezes=7, nota="C3")
    p.bate("prato", 33, "x", passo=3, v=0.50)
    p.bate("gongo", 41, "x", passo=3, v=0.50)
    p.rufo("timpano", 47, 5, v=(0.35, 0.92), nota="G2", passo=0.25)
    p.bate("bumbo_seco", 36, "...xxx", v=0.70)
    p.bate("bumbo_seco", 40, "x.xxxX", v=[0.66, 0.82])
    # E (49-56): o vazio. Coro e pedal, acordes que não têm parentesco; a caixinha tenta a canção devagar e erra.
    e = p.anota(49, "Cm | Abm/Cb | Cm | Gb/Bb | Cm | Abm/Cb | Db | G7sus4:2 G7:1")
    p.coral("coro", e, 4, (47, 66), v=[0.50, 0.40, 0.46], incha=0.08)
    p.coral("orgao", e, 3, (48, 64), v=[0.34, 0.40], divisi=1)
    p.toca("garganta", 49, "C3:3 | -:3 | C3:3 | -:3 | C3:3", v=[0.50, 0.40], ligada=False)
    p.baixo("baixos", e, 35, v=[0.52, 0.42, 0.5])
    p.toca("caixinha", 49, "G5 F5 Eb5 | Eb5:2 Cb5 | Eb5 F5 G5 | Gb5:3 | -:3 | Eb5:2 Cb5 | F5:3 | D5:2 B4", v=0.62, ligada=False)
    p.coral("violas_trem", e, 2, (55, 68), v=[0.20, 0.42], incha=0, divisi=1)
    p.bate("bumbo_seco", 49, "x.o...|......", v=0.62, vezes=4)
    p.bate("gongo", 49, "x", passo=3, v=0.60)
    # F (57-64): a volta. Um degrau de semitom por compasso.
    f = p.anota(57, "Cm | Db/C | Ddim/C | Eb/Bb | Edim7 | Fm | F#dim7 | G7")
    p.ostinato("celos_curto", f, "R r r R r r R r R r R r", centro=48, v=[0.50, 0.84])
    p.ostinato("violas_curto", f, "R . r R . r R r R r R r", centro=60, v=[0.44, 0.80])
    p.ostinato("baixos_curto", f, "R . . R . . R . R . R .", centro=36, v=[0.56, 0.84])
    p.coral("trombones", f, 3, (47, 61), v=[0.42, 0.88], divisi=1)
    p.toca("trompas", 57, "Eb3:3 | F3:3 | Ab3:3 | Bb3:3 | Db4:3 | C4:3 | Eb4:3 | D4:2 -:1", v=[0.40, 0.88])
    p.toca("violinos_trem", 59, "D4:3 | Eb4:3 | E4:3 | F4:3 | F#4:3 | G4:2 -:1", v=[0.34, 0.86], incha=0)
    p.bate("gigante", 57, "X.....|x.....|X..x..|x..x..|X..x..|x.x.x.|X.xx.x|XxXx..", v=[0.56, 0.86])
    p.bate("bumbo", 57, "x.....", v=[0.56, 0.78], vezes=8)
    p.bate("tenor_grave", 61, "o.oo.o|xoxoxo|xoxoxo|XxXx..", v=[0.46, 0.80])
    p.rufo("timpano", 61, 11, v=(0.2, 0.92), nota="G2", passo=0.25)
    p.toca("prato_cresce", 63, "C4:2", v=0.50, ligada=False)
    # Tensão
    todo = sorted(p.harmonia, key=lambda x: x[0])
    k = dict(camada="tensao")
    p.bate("tenor_medio", 1, "x.oo x.oo x.oo | x.o. x.o. xoxo".replace(" ", ""), passo=0.25, v=0.60, vezes=32, **k)
    p.bate("tenor_grave", 1, "X..X..|X.X.Xx", v=0.66, vezes=32, **k)
    p.bate("aro", 1, "x..x..|x.x.x.", v=0.50, vezes=32, **k)
    p.ostinato("violinos_curto", todo, "R q t' R q t' R q R t' R q", centro=60, v=0.62, **k)
    p.ostinato("trombones_curto", todo, "R . . R . . R . R . R .", centro=48, v=0.66, usa_baixo=True, **k)
    p.ostinato("trompas_curto", todo, "Q . . Q . . T' . . . . .", centro=48, v=0.56, **k)
    return p


# ---------------------------------------------------------------------------------------------- fase 3

def fase3():
    p = Peca("fase3", 8, 80, lufs=-14.0,
             secoes=(("estilhaços", 1, 0.5), ("cânone", 17, 0.5), ("sozinho", 33, 4.0, -4.0), ("clímax", 49, -0.5), ("escada", 65, -0.5), ("desmonte", 73, 3.0)))
    # A (1-16): a canção em estilhaços, um compasso para cada voz. Segunda volta em sol menor.
    a = p.anota(1, HARMONIA.replace("Gm6/Bb:2 A7sus4 | Dm", "Gm6/Bb:2 A7:1 | Dm") + " | Gm | D7/F# | Eb | F | Bb/D | Cm | A7/C# | A7")
    frag = [("violinos", 1, "A4 G4 F4*"), ("trompas", 2, "E4:2 D4"), ("celos", 3, "F3 G3 A3*"), ("trombones", 4, "G3:3"),
            ("violinos", 5, "C5 Bb4 A4*"), ("violas", 6, "G4:2 F4"), ("trompas", 7, "E4 F4 D4*"), ("celos", 8, "D3:3"),
            ("violas", 9, "D4 C4 Bb3*"), ("trombones", 10, "A3:2 G3"), ("violinos", 11, "Bb4 C5 D5*"), ("trompas", 12, "C4:3"),
            ("violinos", 13, "F5 Eb5 D5*"), ("celos", 14, "C4:2 Bb3"), ("violas", 15, "A4 Bb4 G4*"), ("violinos", 15, "A4 Bb4 G4*"),
            ("trompas", 16, "A4:3"), ("violinos", 16, "A4:3")]
    for q, c, l in frag:
        p.toca(q, c, l, v=0.84 if c > 8 else 0.80)
    p.ostinato("violas_curto", a, "R r q R r t R q R t R q", centro=52, v=[0.56, 0.68])
    p.ostinato("celos_curto", a, "R r r R r r R r R r R r", centro=43, v=[0.62, 0.74], usa_baixo=True)
    p.ostinato("baixos_curto", a, "R . . R . . R . R . R .", centro=36, v=[0.66, 0.76], usa_baixo=True)
    p.coral("trombones", a, 3, (43, 57), v=[0.44, 0.62], divisi=1)
    p.baixo("tuba", a, 33, v=[0.52, 0.66])
    p.bate("gigante", 1, GOLPES, v=[0.66, 0.76], vezes=8)
    p.bate("bumbo", 1, "X.....|......|X.....|...x..", v=[0.66, 0.74], vezes=4)
    p.bate("timpano", 1, "X..x..|......", v=0.64, vezes=7, nota="D3")
    p.bate("tenor_grave", 9, "..xo.x|.x.xox", v=[0.52, 0.68], vezes=4)
    p.rufo("timpano", 15, 6, v=(0.3, 0.86), nota="A2", passo=0.25)
    # B (17-32): o cânone. Os violoncelos seguem os violinos a dois compassos; na segunda volta as trompas dobram quem segue.
    b = p.anota(17, "Dm | A/C# | Dm | C | F | Gm/Bb | C:1 Bb:1 Dm/A:1 | Gm7/Bb | A7:1 Gm7:1 Dm/F:1 | Gm6/Bb | Dm/F | C | F/A | Gm | C:1 Bb:1 Dm/A:1 | A7sus4")
    lider = CANCAO.split(" | ")
    p.toca("violinos", 17, CANCAO, v=[0.78, 0.84])
    p.toca("celos", 19, CANCAO, oitava=-1, v=[0.80, 0.86])
    p.toca("violinos", 25, " | ".join(lider[:7]) + " | E4:3", v=[0.84, 0.90])
    p.toca("violas", 25, " | ".join(lider[:7]) + " | E4:3", oitava=-1, v=[0.78, 0.86])
    p.toca(["celos", "trompas"], 27, " | ".join(lider[:5]) + " | D4:3", oitava=-1, v=[0.80, 0.88])
    p.ostinato("violas_curto", b[:8], "R q r' R q t' R q R q R t", centro=52, v=[0.52, 0.60])
    p.ostinato("celos_curto", b, "R r r R r r", centro=41, v=[0.58, 0.70], usa_baixo=True)
    p.baixo("baixos", b, 36, v=[0.56, 0.70])
    p.ostinato("baixos_curto", b, "R . . r . .", centro=36, v=[0.62, 0.74], usa_baixo=True)
    p.coral("trombones", b[8:], 3, (45, 58), v=[0.46, 0.72], divisi=1)
    p.bate("gigante", 17, "X..x..|x..x.x", v=[0.62, 0.74], vezes=8)
    p.bate("bumbo", 17, "X.....|......", v=[0.64, 0.72], vezes=8)
    p.bate("tenor_grave", 17, "x.o.x.|o.x.oo", v=[0.48, 0.62], vezes=8)
    p.bate("timpano", 17, "x.....|...x..", v=[0.56, 0.66], vezes=7, nota="D3")
    p.toca("trombones", 31, "C4 Bb3 A3 | A3:3", v=[0.74, 0.6])
    p.bate("bumbo_seco", 24, "...xxX", v=0.70)
    p.bate("bumbo_seco", 8, "...xxX", v=0.70)
    p.bate("tenor_grave", 32, "xoxoxo", v=[0.60, 0.30])
    # C (33-48): sozinho. Metade do andamento: o violino canta a canção inteira; o violoncelo responde; o resto da orquestra só respira.
    c = p.anota(33, "Dm | Dm/F | A/C# | A7/C#:1 Dm:2 | Bb | Bb:1 Dm/A:2 | C | C/E | F/A:2 C7/Bb:1 | C7/Bb:1 F/A:2 | Gm | Gm:1 Bb/D:2 | "
                "Gm6/Bb:2 Dm/A:1 | Dm/A:1 A7sus4:2 | Bb | A7")
    p.toca("solo", 33, "A4:2 G4:2 F4:2 | E4:4 D4:2 | F4:2 G4:2 A4:2 | G4:5 -:1", v=[0.62, 0.70, 0.62], vozes=1)
    p.toca("solo", 41, "C6:2 Bb5:2 A5:2 | G5:4 F5:2 | E5:2 F5:2 D5:2 | D5:3 | C#5:3", v=[0.80, 0.78, 0.60], vozes=1)
    p.toca("celos", 33, "D3:3 | A3:3 | A3:3 | G3:1 F3:2 | F3:3 | F3:1 D3:2 | E3:3 | G3:2 Bb3 | A3:2 G3:1 | G3:1 C4:2 | Bb3:3 | Bb3:1 D4:2 | "
           "Bb3:2 A3:1 | A3:3 | F3:3 | E3:3",
           v=[0.40, 0.50, 0.64, 0.50])
    p.coral("violas", c, 3, (52, 67), v=[0.30, 0.40, 0.52, 0.42], divisi=2)
    p.coral("coro", c[8:], 3, (50, 64), v=[0.34, 0.50, 0.40])
    p.baixo("baixos", c, 38, v=[0.36, 0.50, 0.44])
    p.toca("harpa", 33, "D3:1 A3:1 D4:1 | F3 A3 D4 | C#3 A3 E4 | C#3 F3 D4 | Bb2 F3 D4 | Bb2 A3 F4 | C3 G3 E4 | E3 C4 G4 | "
           "A2 F3 E4 | Bb2 F3 C4 | G2 D3 Bb3 | G2 F3 D4 | Bb2 G3 F4 | A2 D3 G4 | Bb2 F3 D4 | A2 E3 C#4", v=[0.46, 0.56, 0.46], ligada=False)
    p.bate("bumbo_seco", 33, "x.o...|......", v=0.50, vezes=8)
    p.toca("caixinha", 40, "-:1 G5:1 A5:1", v=0.50, ligada=False)
    p.rufo("timpano", 47, 6, v=(0.15, 0.80), nota="A2", passo=0.25)
    p.toca("prato_cresce", 47, "-:1 C4:3", v=0.50, ligada=False)
    p.ostinato("celos_curto", c[14:], "R r r R r r", centro=45, v=[0.40, 0.74], usa_baixo=True)
    # D (49-64): o clímax. A canção em aumentação, violinos e trompas; por baixo, o baixo de lamento: ré dó# dó si sib lá sol...
    d = p.anota(49, "Dm | Dm/C | E7/B | Gm6/Bb | Dm/A | F/A | C/G | C7/Bb | F/A:2 C7/G:1 | D7/F# | Gm | Bb/F | Gm6/E | Dm/A | Bb | Gm/Bb:2 A7:1")
    p.toca("violinos", 49, CANCAO, passo=2, v=[0.88, 0.94, 0.90])
    p.toca("trompas", 49, CANCAO, passo=2, v=[0.80, 0.92, 0.88])
    p.toca("violas", 49, CANCAO, passo=2, oitava=-1, v=[0.84, 0.92, 0.88])
    p.toca("celos", 49, "F3 G3 A3 | A3 F3 D3 | E3 G#3 B3 | Bb3 G3 E3 | D3 F3 A3 | C4 A3 F3 | E3 G3 C4 | Bb3 G3 E3 | "
           "F3 A3 Bb3 | C4 A3 F#3 | G3 Bb3 D4 | D4 Bb3 F3 | G3 Bb3 D4 | A3 F3 D3 | F3 Bb3 D4 | D4 Bb3 G3", v=[0.74, 0.84])
    p.coral("coro", d, 4, (48, 65), v=[0.68, 0.80, 0.74])
    p.coral("trombones", d, 3, (43, 58), v=[0.70, 0.84], divisi=1)
    p.baixo(["tuba", "baixos"], d, 34, v=[0.72, 0.84])
    p.ostinato("violas_curto", d, "R q r' R q t' R q R q R t", centro=52, v=[0.60, 0.70])
    p.ostinato("celos_curto", d, "R r r R r r R r R r R r", centro=41, v=[0.68, 0.80], usa_baixo=True)
    p.bate("gigante", 49, GOLPES, v=[0.76, 0.86], vezes=8)
    p.bate("bumbo", 49, "X.....|x.....", v=[0.76, 0.84], vezes=8)
    p.bate("tenor_grave", 49, "xoxxox|xxoxox", v=[0.58, 0.72], vezes=8)
    p.bate("timpano", 49, "X..x..|x.x.x.", v=[0.66, 0.78], vezes=8, nota="D3")
    p.bate("prato", 49, "x", passo=3, v=0.56)
    p.bate("prato", 57, "x", passo=3, v=0.52)
    p.bate("gongo", 49, "x", passo=3, v=0.52)
    p.bate("bumbo_seco", 56, "x.xxxX", v=[0.70, 0.84])
    p.bate("bumbo_seco", 64, "XxXxXX", v=[0.72, 0.86])
    # E (65-72): a escada. O começo da canção sobe até o lá agudo, e a escada acaba no ar.
    e = p.anota(65, "Dm | Gm | F/A | Bb | A7/C# | Dm | Gm6/E | A7")
    sobe = "A4 G4 F4 | Bb4 A4 G4 | C5 Bb4 A4 | D5 C5 Bb4 | E5 D5 C#5 | F5 E5 D5 | G5 F5 E5 | A5:2 -:1"
    p.toca("violinos", 65, sobe, v=[0.80, 0.96])
    p.toca("violas", 65, sobe, oitava=-1, v=[0.78, 0.94])
    p.toca("trompas", 65, "D4:3 | D4:3 | F4:3 | F4:3 | G4:3 | A4:3 | Bb4:3 | A4:2 -:1", v=[0.70, 0.94])
    p.coral("trombones", e[:7], 3, (45, 60), v=[0.66, 0.90], divisi=1)
    p.toca("trombones", 72, "[A2 E3 C#4]:2", v=0.92, ligada=False)
    p.baixo(["tuba", "baixos"], e, 34, v=[0.70, 0.90], dura=0.9)
    p.coral("coro", e, 4, (50, 67), v=[0.62, 0.88])
    p.ostinato("celos_curto", e, "R r r R r r", centro=41, v=[0.66, 0.86], usa_baixo=True)
    p.bate("gigante", 65, "X..x..|X..x.x|X..x..|X..x.x|X.xx.x|X.xx.x|XxXxXx|Xx....", v=[0.70, 0.90])
    p.bate("tenor_grave", 65, "x.x.x.|x.xxx.|x.x.x.|x.xxx.|xxxxxx|xxxxxx|xxxxxx|Xx....", v=[0.56, 0.82])
    p.bate("bumbo", 65, "X.....", v=[0.72, 0.86], vezes=8)
    p.rufo("timpano", 69, 11, v=(0.3, 0.94), nota="A2", passo=0.25)
    # F (73-80): o desmonte. Sobram pedaços: um golpe, o violino, a caixinha, o coração; depois a porta volta a girar.
    f = p.anota(73, "Dm | Dm | Gm6/Bb | Gm6/Bb | Eb | Eb | A7sus4 | A7")
    p.bate("bumbo", 73, "X", passo=3, v=0.76)
    p.toca("baixos", 73, "D2:6 | Bb1:6 | Eb2:6 | A1:6", v=[0.56, 0.44, 0.66])
    p.toca("solo", 73, "A5:1 G5:1 F5:1 | E5:2 D5:1", v=[0.72, 0.56], vozes=1)
    p.toca("caixinha", 75, "-:1 F5 G5 | A5:1 G5:2", v=0.60, ligada=False)
    p.coral("celos_trem", f[2:], 2, (45, 60), v=[0.24, 0.74], incha=0, divisi=2)
    p.coral("violas_trem", f[4:], 2, (58, 70), v=[0.28, 0.76], incha=0, divisi=2)
    p.toca("trombones", 77, "[Bb2 G3]:6 | [A2 E3]:6", v=[0.34, 0.82], incha=0)
    p.toca("trompas", 77, "Bb3 A3 G3 | Bb3:3 | D4:3 | C#4:3", v=[0.5, 0.84])
    p.bate("bumbo_seco", 74, "x.o...|......|x.o...|", v=0.62)
    p.bate("gigante", 77, "x.....|x..x..|x..x.x|XxXxXx", v=[0.56, 0.88])
    p.bate("tenor_grave", 78, "o..o..|x.xx.x|xxxxxx", v=[0.46, 0.80])
    p.rufo("timpano", 78, 9, v=(0.2, 0.90), nota="A2", passo=0.25)
    # Tensão
    todo = sorted(p.harmonia, key=lambda x: x[0])
    k = dict(camada="tensao")
    p.bate("tenor_medio", 1, "xoooxooo xoxo | xoooxo xoxoxo".replace(" ", ""), passo=0.25, v=0.62, vezes=40, **k)
    p.bate("tenor_grave", 1, "X.xX.x|X.X.Xx", v=0.66, vezes=40, **k)
    p.bate("bumbo_seco", 1, "X.....|x.....", v=0.66, vezes=40, **k)
    p.ostinato("violinos_curto", todo, "R t q r' q t R q R t R q", centro=62, v=0.64, **k)
    p.ostinato("trombones_curto", todo, "R . . R . . R . R . R .", centro=48, v=0.70, usa_baixo=True, **k)
    p.ostinato("trompas_curto", todo, "Q . . . . . T . . . . .", centro=52, v=0.58, **k)
    return p


# ---------------------------------------------------------------------------------------------- trocas de fase

def vinheta12():
    """60 tiques. O duelo quebra: a caixinha perde a corda enquanto o grave sobe; a pancada cai no tique 50 (o estouro da possessão)."""
    p = Peca("vinheta_1_2", 10, 2, laco=False, cauda=3.0, lufs=-13.5)
    p.anota(1, "A7b9 | Bdim7:2 Db/C:1")
    p.toca(["trombones_curto", "tuba_curto"], 1, "[A2 E3]:.5*", v=0.86, ligada=False, oitava=0)
    p.bate("gigante", 1, "X", v=0.84)
    p.bate("bumbo", 1, "X", v=0.80)
    p.toca("caixinha", 1, "A5:.8 G5:.9 F5:1.1 E5:1.3", v=[0.66, 0.5], ligada=False)
    p.toca("celos_trem", 1, "[A2 Bb3]:3 | [B2 Ab3]:1.9", v=[0.25, 0.92], incha=0)
    p.toca("violas_trem", 1, "[C#4 G4]:3 | [D4 Ab4]:1.9", v=[0.25, 0.92], incha=0)
    p.toca("violinos_trem", 1, "-:1.5 [G4 Bb4]:1.5 | [Ab4 B4]:1.9", v=[0.25, 0.92], incha=0)
    p.toca("trombones", 1, "-:1 [A2 G3]:2 | [B2 F3 Ab3]:1.9", v=[0.30, 0.96], incha=0)
    p.toca("coro", 1, "-:1 [E3 G3]:2 | [F3 B3]:1.9", v=[0.30, 0.90], incha=0)
    p.rufo("timpano", 1, 4.75, v=(0.1, 0.92), nota="G2", passo=0.25, inicio=0.25)
    p.toca("prato_cresce", 2, "C4:2", v=0.56, ligada=False)
    # a pancada: tempo 5 (tique 50)
    p.toca(["trombones", "tuba"], 2, "-:2 [Db2 Ab2 F3]:1", v=0.96, ligada=False)
    p.toca("trompas", 2, "-:2 [F3 Db4]:1", v=0.92, ligada=False)
    p.toca(["baixos", "celos"], 2, "-:2 C2:1", v=0.92, ligada=False)
    p.bate("gongo", 2, "....X", v=0.66)
    p.bate("bumbo", 2, "....X", v=0.88)
    p.bate("gigante", 2, "....Xx", v=0.88)
    p.toca("coro", 2, "-:2 [C3 Db4]:1", v=0.86, ligada=False)
    return p


def vinheta23():
    """70 tiques, em tempo livre (1 tempo = 1 tique): sobe até o rasgo (34), e do rasgo só sobra o violino, que cai."""
    p = Peca("vinheta_2_3", 1, 70, tempos=1, laco=False, cauda=2.6, lufs=-14.0)
    p.harmonia += [(0, 34, _ac("F#dim7")), (34, 14, _ac("Bb")), (48, 22, _ac("A7sus4"))]
    p.toca("trombones", 1, "[F#2 C3 A3]:33", v=[0.28, 0.98], incha=0)
    p.toca("trompas", 1, "[Eb4 F#4]:33", v=[0.24, 0.96], incha=0)
    p.toca("coro", 1, "[C4 Eb4]:33", v=[0.30, 0.94], incha=0)
    p.toca("celos_trem", 1, "[F#2 Eb3]:33", v=[0.25, 0.94], incha=0)
    p.toca("violinos_trem", 1, "[A4 C5]:17 | [C5 Eb5]:16", v=[0.25, 0.94], incha=0)
    p.bate("gigante", 1, "x.......x......x.....x....x...x..x", passo=1, v=[0.5, 0.9])
    p.rufo("timpano", 1, 33, v=(0.15, 0.92), nota="A2", passo=1.5)
    p.toca("prato_cresce", 14, "C4:20", v=0.56, ligada=False)
    p.bate("bumbo", 35, "X", v=0.92)
    p.bate("gigante", 35, "X", v=0.92)
    p.bate("gongo", 35, "X", v=0.62)
    p.toca(["trombones", "tuba"], 35, "[Bb1 F2 D3]:7", v=0.96, ligada=False)
    p.toca(["trompas"], 35, "[Bb3 F4]:7", v=0.92, ligada=False)
    p.toca("solo", 35, "-:5 | A5:9 | G5:7 | F5:7 | E5:14", v=[0.84, 0.74, 0.56], vozes=1)
    p.toca("baixos", 49, "A1:21", v=[0.34, 0.5], incha=0)
    p.toca("violas", 41, "D4:28", v=[0.34, 0.44], incha=0)
    p.rufo("timpano", 60, 11, v=(0.15, 0.6), nota="A2", passo=2)
    return p


def _ac(nome):
    from .escrita import Acorde
    return Acorde.de(nome)


# ---------------------------------------------------------------------------------------------- fim

def fim():
    """A queda (3 s) e a canção inteira, limpa. Primeira frase: caixinha e harpa. Segunda: o violino pega a melodia, as cordas abrem por baixo.
    O último compasso vira ré maior: a sétima e a quarta resolvem, e a caixinha fecha sozinha."""
    p = Peca("fim", 1, 1, laco=False, lufs=-16.0)
    comeco, q = 60, 17                                     # tiques: espera a queda; 17 tiques por tempo (70 bpm)
    p.compassos, p.tempos, p.cauda = comeco + 24 * q + 100, 1, 1.0
    p.toca(["baixos", "celos"], 1, "D2:34", v=[0.66, 0.2], ligada=False, incha=0)
    p.toca("coro", 1, "[D3 A3]:40", v=[0.56, 0.15], ligada=False, incha=0)
    p.bate("gongo", 1, "x", v=0.44)
    corda = [1.0, 1.0, 1.0, 1.0, 1.0, 1.02, 1.10, 1.25]                 # a corda da caixinha acaba no fim
    def onde(c, b):
        return comeco + 3 * q * sum(corda[:c]) + b * q * corda[min(c, 7)]
    from .escrita import altura, progressao
    prog = [progressao(x) for x in "Dm | A/C#:2 Dm:1 | Bb | C/E | F | Gm:2 Gm7:1 | Gm6/Bb:2 A7sus4 | Dsus4:1 D:2".split(" | ")]
    for c, barra in enumerate(prog):
        for t, d, a in barra:
            p.harmonia.append((onde(c, t), d * q * corda[c], a))
    def linha(quem, inicio, barras, v, oit=0, **k):
        lig = k.pop("ligada", False)
        ant = None
        n = len(barras)
        for i, b in enumerate(barras):
            t = 0.0
            for tok in b.split():
                nm, _, d = tok.partition(":")
                d = float(d) if d else 1.0
                if nm != "-":
                    f = p._forca(v, (i + t / 3) / n)
                    m = altura(nm) + 12 * oit
                    dur = d * q * corda[inicio + i]
                    forma = (f - 0.04, f + 0.03, f - 0.06) if dur > 24 and quem != "caixinha" else (f,)
                    p._poe(quem, onde(inicio + i, t), dur, m, forma, ligada=lig and ant is not None, vindo=ant, **k)
                    ant = m
                else:
                    ant = None
                t += d
    tema = CANCAO.split(" | ")
    linha("caixinha", 0, tema, [0.66, 0.60, 0.62, 0.5], oit=1)
    linha("harpa", 0, ["D3 A3 F4", "C#3 A3 F4", "Bb2 F3 D4", "E3 C4 G4", "F2 C3 A3", "G2 D3 Bb3", "Bb2 G3 E3", "D3 A3 F#4"], [0.46, 0.54, 0.44])
    linha("solo", 4, ["C5 Bb4 A4", "G4:2 F4", "E4 F4 D4", "D4:3"], [0.62, 0.66, 0.50], ligada=True)
    linha("violas", 2, ["D4:3", "C4:3", "C4:3", "Bb3:2 D4", "D4:3", "G3:1 F#3:2"], [0.24, 0.40, 0.46, 0.34], ligada=True)
    linha("violinos", 4, ["F4:3", "D4:3", "Bb3:2 A3", "D4:1 A4:2"], [0.26, 0.40, 0.30], ligada=True)
    linha("celos", 2, ["F3:3", "G3:3", "C4:2 A3", "D3:2 G3", "G3:2 E3", "D3:3"], [0.30, 0.46, 0.50, 0.36], ligada=True)
    linha("baixos", 4, ["F2:3", "G2:3", "Bb2:2 A2", "D2:3"], [0.34, 0.44, 0.38], ligada=True)
    fecho = onde(8, 0)
    p._poe("violas", fecho, 60, altura("F#3"), (0.30, 0.10), ligada=True)
    p._poe("celos", fecho, 60, altura("D3"), (0.32, 0.10), ligada=True)
    p._poe("violinos", fecho, 60, altura("A4"), (0.28, 0.08), ligada=True)
    for i, (n, d) in enumerate((("A5", 0), ("F#5", 14), ("D6", 34))):
        p._poe("caixinha", fecho + 8 + d, 20, altura(n), (0.52 - 0.05 * i,))
    p.compassos = fecho + 8 + 34 + 70
    return p


PECAS = {"entrada": entrada, "fase1": fase1, "vinheta_1_2": vinheta12, "fase2": fase2, "vinheta_2_3": vinheta23, "fase3": fase3, "fim": fim}
IAI = ("A4", "G4", "F4", "E4", "D4", "A3")                       # as seis notas do Iai: a canção que para antes de terminar (o som sai de `receitas/champion_iai.notas`)
