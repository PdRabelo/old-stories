"""Prévia do Golpe de Sangue. De dentro de art/: `python -m forge.melee.skills.blood_strike [arma]`."""
import sys

import numpy as np

from ...fx.skills import blood_strike as S
from .. import cena as C
from ..golpes import blood
from . import _sangue as X

LEAD, W = C.LEAD, S.CONST["windup"]
FAM = {"espada": "sword", "escudo": "sword", "espadao": "greatsword", "machado": "axe", "maca": "mace", "lanca": "spear",
       "adaga": "dagger", "adagas": "dual_daggers", "katar": "katar"}
#  (x, z, fora da área): nas linhas, x é a fração do alcance
MOBS = {"arc": [(2.5, -0.7, 0), (3.6, 0.9, 0), (2.6, 2.7, 1)], "line": [(0.54, 0.1, 0), (0.9, -0.1, 0), (0.64, 1.9, 1)],
        "circle": [(2.2, -1.1, 0), (3.6, 1.0, 0), (4.6, -0.8, 0), (1.4, 3.4, 1)]}
NOTAS = {
    "espada": "O corte sobe na diagonal; o rastro é o da espada, preto com a borda roxa.",
    "espadao": "O espadão sobe do chão; a marca é a linha exata do pesado dele.",
    "machado": "Arco curto, um alvo só.",
    "maca": "A volta inteira do braço por trás; a marca é o círculo à frente.",
    "lanca": "Três passos de avanço na linha; a ponta entra subindo.",
    "adaga": "O bote curto por baixo da guarda.",
    "adagas": "Dois cortes que se cruzam, um a cada três ticks.",
    "katar": "Três estocadas alternadas.",
    "escudo": "O mesmo corte da espada; o escudo fica na frente no preparo.",
}
ACERTO = {"greatsword": "crushing_blow_hit_greatsword", "mace": "crushing_blow_hit_mace", "dual_daggers": "melee_heavy_dagger"}


def cena(forma):
    fam = FAM[forma]
    h, (tipo, r, meia, x0) = S.pesado(fam), S.forma(fam)
    passo, bate = h.get("step", 0), LEAD + W
    g = next(g for g in blood.golpes() if g.nome == f"blood_{fam}")

    def anda(t):
        return (passo * float(np.clip((t - bate + 2) / 2, 0, 1)) ** 1.6, 0, 0)
    ticks = [bate + q for q in S.batidas(fam)]
    mobs = []
    for i, (x, z, fora) in enumerate(MOBS[tipo]):
        x = passo + (x * r if tipo == "line" else x)
        fora = bool(fora) or i >= h.get("max_targets", 99)

        def pos(t, x=x, z=z, fora=fora):
            e = 0 if fora else sum(0.35 * (1 - np.exp(-(t - q) / 2.5)) for q in ticks if t > q)
            return (x + e / len(ticks) ** 0.5, 0, z)

        def giro(t, fora=fora):
            k = 0 if fora else max([np.exp(-(t - q) / 4) * min(1, t - q) for q in ticks if t > q] or [0])
            return (180, -16 * k, 0)
        mobs.append(C.Mob(x, z, pos, giro, () if fora else tuple(ticks), 1.0, fora))
    area = C.arco(2 * meia, r) if tipo == "arc" else C.linha(r, 2 * meia) if tipo == "line" else C.circulo(r, x0)
    c = C.Cena("blood_strike", forma, total=66, golpes=[(LEAD, g)], anda=anda, mobs=mobs, area=[(x + passo, z) for x, z in area],
               fases=[(LEAD, "preparo"), (bate, "golpe"), (bate + 5, "recupera"), (LEAD + S.CONST["free"], "livre")],
               picks=[LEAD + q for q in (2, 5, 6, 7, 8, 9, 12, 20)], lento=(LEAD, LEAD + 30),
               centro=(1.6 + passo * 0.6, 0.45, 0.2), ppb=104 if passo < 2 else 76)
    fx = {f.ident[len("blood_strike_"):]: f for f in S.fx()}
    X.liso(c)
    mundo = S.world_textures()
    lados = ("d", "e") if fam in ("dual_daggers", "katar") else ("d",)
    for lado in lados:
        arm = S.arm()
        if lado == "e":
            arm.layers = [l for l in arm.layers if l["type"] != "sound"]
        X.preso(c, arm, LEAD, lambda t, a, b, lado=lado: X.braco(c, t, a, b, lado), mundo, sobe=X.SOBE_BRACO)
        X.preso(c, fx[f"edge_{fam}"], LEAD, lambda t, a, b, lado=lado: X.fio(c, t, a, b, lado, cabo=False), mundo)
    for i, t in enumerate(ticks):
        lado = "e" if i % 2 and len(lados) > 1 else "d"
        rastro = fx["jet" if tipo == "line" else "sheet"]
        X.preso(c, rastro, t, lambda t, a, b, lado=lado: X.fio(c, t, a, b, lado, cabo=True), mundo)
        for m in mobs:
            if not m.fora:
                em = m.onde(t) + (-0.25, 1.15, 0)
                c.efeito(ACERTO.get(fam, f"melee_heavy_{fam}"), t, em)
                c.efeito(fx["hit"], t, em)
    c.efeito(fx[fam], bate, (passo, 0, 0))
    return c


def fazer(forma):
    if forma == "noite":
        c = cena("espadao")
        c.noite, c.arquivo, c.nome = X.NOITE, "noite", "Espadão, de noite"
        return C.render(c, S)
    C.render(cena(forma), S)


def pagina():
    C.pagina("blood_strike", "Golpe de Sangue", "O Guerreiro paga 6% da vida: em 6 ticks um fio escuro desce o braço e vira um risco roxo no fio da "
             "arma. O golpe sai com o rastro preto de borda roxa e deixa no chão uma marca rasa, na área exata, que some em 1 segundo. "
             "Ele está livre no tick 16.", C.NOVE, S, NOTAS,
             [("De noite (espadão)", "noite.mp4", "O preto some no escuro: quem segura a leitura é a borda roxa, que não escurece com o lugar.")])


def main():
    formas = sys.argv[1:] or [*C.NOVE, "noite"]
    C.todas(fazer, formas)
    print(X.folha("blood_strike", [5, 7, 8, 12], [f for f in formas if f != "noite"]))
    if not sys.argv[1:]:
        pagina()


if __name__ == "__main__":
    main()
