"""O Mago na prévia comum (`cena.py`): o jogador parado com o Cajado Chamuscado na mão, sem os gestos de conjurar (eles
estão em `golpes/staff.py`; o jogo os toca pela skill). Importar este módulo registra a forma "cajado".

    from .. import cena as C, mago
    c = mago.cena("water_bubble", total=70, mobs=[C.Mob(4)], area=C.circulo(2, 4), ...)
    c.efeito(fx, C.LEAD + tick, origem)
    C.render(c, modulo)                                   # out/melee/<skill>/<c.forma>.mp4, .png e _lento.gif

`c.forma` e `c.nome` dão o nome do arquivo e o título: troque-os depois de criar a cena para cada variação (rank5, tras...).
"""
from . import cena as C
from .golpe import Golpe

C.ARMAS.setdefault("cajado", ("Cajado", "scorched_staff", None, "mace", False))


def parado(ticks):
    """Pose de descanso com o cajado quase em pé na frente do corpo."""
    g = Golpe("mage_idle", "mage", None, duracao=ticks)
    pose = dict(quadril=(0, 0, 0), quadril_pos=(0, 0, 0), tronco=(0, 0, 0), perna_d=(0, 0, 0), perna_e=(0, 0, 0),
                mao_d=(0.12, -0.72, -0.68), lamina_d=(0.05, 0.86, -0.5), mao_e=(-0.05, -1.0, -0.08))
    g.chave(0, "linear", **pose)
    g.chave(ticks, "linear", **pose)
    return g


def cena(skill, total, nome=None, forma="cajado", **kw):
    c = C.Cena(skill, "cajado", total=total, golpes=[(0, parado(total))], **kw)
    c.nome = nome
    if forma != "cajado":
        c.forma = forma
    return c
