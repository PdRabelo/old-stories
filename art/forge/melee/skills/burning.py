"""Prévia do estado Queimando no corpo: `python -m forge.melee.skills.burning [uso|primeira|noite|corpos|pagina ...]` (rode antes
`python -m forge.fx.v2 build wildfire`). O efeito é o `burning_body` de `fx/skills/wildfire.py`; sem nome: tudo e a página.
A tinta quente do estado só aparece na folha de corpos: os bonecos da cena não são tingidos."""
from __future__ import annotations

import shutil
import sys
from types import SimpleNamespace

import numpy as np

from .. import cena as C, mago
from ...fx.skills import wildfire as K
from ...fx.v2 import onbody, sim
from . import stone_lance as PL

ID, L = "burning", C.LEAD
DURA = 76                                               # ticks aceso
#  o que a página lista: só o som deste estado
SOM = SimpleNamespace(sounds=lambda: [s for s in K.sounds() if s.name == "burning_loop"])


def _pele(s, n=500, seed=4):
    """A pele de um boneco de porte `s` (a caixa do jogador escalada)."""
    r = np.random.default_rng(seed).random((n, 3))
    #  a caixa tem os ombros em X; os bonecos da cena olham para o Mago, com os ombros em Z
    vira = lambda v: (v[2], v[1], v[0])                                                     # noqa: E731
    return [tuple(vira(v) for v in sim.body_box(0.6 * s, 1.8 * s, *q)) for q in r]


def aceso(c, mob, t0=L, dura=DURA, som=True):
    f = {g.ident: g for g in K.fx()}["burning_body"]
    if not som:
        f.layers = [l for l in f.layers if l["type"] != "sound"]
    f.hold = dura - f.sustain[1]
    s = mob.escala
    c.efeito(f, t0, segue=mob.onde, radius=s, skin=_pele(s), body=sim.body_scale(0.6 * s, 1.8 * s), body_height=1.8 * s)


def _passos(t0, dura):
    return tuple(range(t0 + 20, t0 + dura + 1, 20))     # o dano do Queimando: um por segundo


def uso(nome="uso", noite=None):
    """De perto: um parado, um andando, um pequeno e um grande."""
    leva = _passos(L, DURA)
    anda = lambda t: np.array([3.5 + 0.045 * max(0, t - L), 0.0, 1.3])                      # noqa: E731
    mobs = [C.Mob(2.6, -0.7, leva=leva), C.Mob(3.5, 1.3, pos=anda, leva=leva, giro=lambda t: (0.0, 0.0, 3 * np.sin(t * 0.5))),
            C.Mob(4.6, -0.6, leva=leva, escala=0.55), C.Mob(6.1, -1.1, leva=leva, escala=1.4)]
    c = mago.cena(ID, total=L + DURA + 34, forma=nome, nome="Queimando" + (" (noite)" if noite else ""), mobs=mobs, noite=noite, centro=(4.3, 1.15, 0.0),
                  vista=(14, 10), ppb=138, size=(960, 540), fases=[(0, "antes"), (L, "Queimando"), (L + DURA, "apaga")],
                  picks=[L + 4, L + 12, L + 22, L + 34, L + 46, L + 58, L + DURA + 4, L + DURA + 14], lento=(L, L + 50))
    for i, m in enumerate(mobs):
        aceso(c, m, som=i == 0)
    return c


def primeira():
    """Contra o céu: olhando de baixo para um mob numa beirada e outro no chão, perto."""
    from ._jogador import primeira_pessoa
    leva = _passos(L, DURA)
    mobs = [C.Mob(3.4, -0.75, pos=lambda t: np.array([3.4, 0.9, -0.75]), leva=leva), C.Mob(4.2, 1.1, leva=leva)]
    c = mago.cena(ID, total=L + DURA + 30, forma="primeira", nome="Queimando", mobs=mobs, fases=[(0, "antes"), (L, "Queimando"), (L + DURA, "apaga")],
                  picks=[L + 6, L + 14, L + 24, L + 34, L + 44, L + 56, L + 68, L + DURA + 6])
    for i, m in enumerate(mobs):
        aceso(c, m, som=i == 0)
    primeira_pessoa(c, K, "primeira", arfagem=4, picks=c.picks)


def corpos():
    t = K.status_fx()["burning"]["tint"]
    onbody.run("wildfire", "burning_body", onbody.FORMAS, tint=(t["color"], t["alpha"], t["below"], t["fade"], 0.0), gif=True, name="corpos")
    for ext in ("png", "gif"):
        shutil.copy(onbody.OUT / "wildfire" / "onbody" / f"burning_body_corpos.{ext}", C._saida(SimpleNamespace(skill=ID)) / f"corpos.{ext}")


def _com_sons(faz):
    """A pasta de sons é a do build de `wildfire`, não a de `burning`."""
    from . import _jogador as J
    antes = C._our_sounds, J._our_sounds
    C._our_sounds = J._our_sounds = lambda _: antes[0]("wildfire")
    try:
        return faz()
    finally:
        C._our_sounds, J._our_sounds = antes


FAZ = {"uso": lambda: C.render(uso(), K), "noite": lambda: C.render(uso("noite", PL.NOITE), K), "primeira": primeira, "corpos": corpos}


def fazer(nome):
    _com_sons(FAZ[nome])


def pagina():
    _com_sons(lambda: C.pagina(ID, "Queimando", "O fogo no corpo de quem está Queimando: a labareda da Bola de Fogo, menor, em poucos focos que trocam de lugar. Dura o "
                               "tempo do estado, em laço.", (), SOM,
                               extras=[("De perto", "uso.mp4", "Um parado, um andando, um pequeno e um grande. Com o som em laço."),
                                       ("De perto, 4× mais lento", "uso_lento.gif", ""), ("O que você vê, contra o céu", "primeira.mp4", "Primeira pessoa."),
                                       ("De noite", "noite.mp4", "O fogo tem brilho próprio; a fumaça não."),
                                       ("Nos mobs do jogo", "corpos.gif", "Modelo, tamanho e tinta de verdade."),
                                       ("Nos mobs do jogo, três momentos", "corpos.png", "O terceiro quadro de cada um é por trás.")]))


def main(argv):
    nomes = [a for a in argv if a != "pagina"] or ([] if argv else list(FAZ))
    C.todas(fazer, nomes, 2) if len(nomes) > 1 else [fazer(n) for n in nomes]
    if not argv or "pagina" in argv:
        pagina()


if __name__ == "__main__":
    main(sys.argv[1:])
