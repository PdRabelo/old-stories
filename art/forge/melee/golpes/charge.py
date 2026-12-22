"""Investida do Guerreiro: as poses de corrida (laço) e as chegadas (`art/forge/fichas/skill_warrior_charge.md`).

Não são golpes de uma família: os tempos vêm do `CONST` da skill. A corrida começa no arranque e fica em laço até a
freada; a chegada parte da mesma pose e bate no tick `strike_delay` + 0,5.
As lâminas são dadas no mundo (frente = (0, 0, −1)), como na lança: o corpo inclina muito e a arma tem de ficar legível.
"""
from ...fx.skills.warrior_charge import CONST
from .comum import GolpeMundo, espelho_v, junto
from .. import golpe as _golpe

HIT = CONST["strike_delay"] + 0.5
FIM = CONST["strike_delay"] + CONST["recover"] + 1
RETO = (0.0, 0.0, -1.0)
PARADO = dict(quadril=(0, 0, 0), quadril_pos=(0, 0, 0), tronco=(0, 0, 0), perna_d=(0, 0, 0), perna_e=(0, 0, 0))
MAO, LAM, ESQ = (0.06, -0.95, -0.3), (0.0, -0.15, -1.0), (-0.05, -1.0, -0.08)


class G(GolpeMundo):
    """`duas`: as duas mãos no mesmo cabo (a esquerda acha o cabo pela lâmina já no espaço do tronco)."""

    def chave(self, t, ease="easeInOutSine", duas=False, **c):
        super().chave(t, ease, **c)
        if duas:
            k = self.chaves[-1].canais
            k["mao_e"] = junto(k["mao_d"], k["lamina_d"])
        return self


#: a pose de cada corrida: o corpo todo cai para a frente e a arma fica para trás (menos a lança)
CORRIDA = {
    "lean": dict(quadril=(15, 6, 0), quadril_pos=(0, -1.6, -1.5), tronco=(24, 26, 0),
                 mao_d=(0.62, 0.3, 0.72), lamina_d=(0.1, 0.95, 0.4), mao_e=(-0.3, -0.45, -0.85)),
    "spear": dict(quadril=(14, 6, 0), quadril_pos=(0, -1.8, -1.5), tronco=(20, 24, 0),
                  mao_d=(0.36, -0.74, 0.5), lamina_d=(0.0, 0.0, -1.0), mao_e=(-0.05, -0.5, -0.87)),
    "guard": dict(quadril=(15, 10, 0), quadril_pos=(0, -1.8, -1.5), tronco=(20, 30, 0),
                  mao_d=(0.45, -0.5, 0.75), lamina_d=(0.2, 0.35, -0.9), mao_e=(0.62, -0.12, -0.78)),
    "low": dict(quadril=(15, 12, 0), quadril_pos=(0, -2, -1.5), tronco=(24, 38, 0),
                mao_d=(0.35, -0.86, 0.3), lamina_d=(0.4, -0.42, 0.85), duas=True),
    "twin": dict(quadril=(18, 0, 0), quadril_pos=(0, -2.6, -1.5), tronco=(28, 0, 0),
                 mao_d=(0.42, -0.35, 0.84), lamina_d=(0.4, 0.05, 0.9),
                 mao_e=(-0.42, -0.35, 0.84), lamina_e=(-0.4, 0.05, 0.9)),
}
NOTA = {"lean": "Espada, machado, maça, adaga e katar: a arma recolhida atrás do ombro.",
        "spear": "Lança: a ponta em riste a corrida toda.", "guard": "Escudo: o corpo inteiro atrás dele.",
        "low": "Espadão: as duas mãos no cabo, a lâmina arrastando.",
        "twin": "Adagas duplas: bem baixo, as duas lâminas para trás."}


def corrida(tipo):
    pose = CORRIDA[tipo]
    p0 = pose["quadril"][0]
    g = G(f"charge_{tipo}", "charge", None, loop_desde=2, duracao=8, nota=NOTA[tipo])

    def pernas(a):                                      # o quadril já deita as pernas: o passo é em volta do prumo
        return dict(perna_d=(-p0 * 0.6 - a, 0, 1), perna_e=(-p0 * 0.6 + a, 0, -1))

    duas = pose.get("duas", False)
    base = {k: v for k, v in pose.items() if k != "duas"}
    solto = dict(PARADO, mao_d=MAO, lamina_d=LAM, mao_e=ESQ)
    if tipo == "twin":
        solto.update(mao_e=espelho_v(MAO), lamina_e=LAM)
    g.chave(0, **solto)
    g.chave(2, "easeOutCubic", duas=duas, **base, **pernas(48))
    x, y, z = base["quadril_pos"]
    g.chave(3.5, "easeOutSine", quadril_pos=(x, y + 1.2, z))
    g.chave(5, "easeInOutSine", quadril_pos=(x, y, z), **pernas(-48))
    g.chave(6.5, "easeOutSine", quadril_pos=(x, y + 1.2, z))
    g.chave(8, "easeInOutSine", duas=duas, **base, **pernas(48))
    return g


def _chegada(nome, tipo, nota):
    g = G(f"charge_{nome}", "charge", None, duracao=FIM, nota=nota)
    pose = dict(CORRIDA[tipo])
    duas = pose.pop("duas", False)
    g.chave(0, duas=duas, **pose, perna_d=(-14, 0, 1), perna_e=(4, 0, -1))
    return g


def _fim(g, **extra):
    c = dict(PARADO, mao_d=MAO, lamina_d=LAM, mao_e=ESQ)
    c.update(extra)
    return g.chave(FIM, "easeInOutSine", **c)


FREIA = dict(perna_d=(-46, 0, 3), perna_e=(26, 0, -3))          # o pé da frente crava, o de trás arrasta


def por_cima():
    g = _chegada("strike", "lean", "O pé da frente crava, o quadril para e o ombro passa: a arma vem de trás do ombro "
                                   "e desce na frente.")
    g.chave(HIT * 0.5, "easeInQuad", quadril=(4, 2, 0), quadril_pos=(0, -1, -0.5), tronco=(6, 10, 0),
            mao_d=(0.25, 0.8, -0.5), lamina_d=(0.05, 0.95, 0.3), mao_e=(-0.4, -0.3, -0.85), **FREIA)
    g.chave(HIT, "easeOutQuad", quadril=(12, -4, 0), quadril_pos=(0, -2.8, -3), tronco=(26, -16, 0),
            mao_d=(0.0, -0.45, -0.9), lamina_d=(-0.1, -0.2, -1.0), mao_e=(-0.6, -0.55, 0.55))
    g.chave(HIT + 3, "easeOutSine", quadril=(11, -4, 0), quadril_pos=(0, -2.7, -3), tronco=(24, -18, 0),
            mao_d=(-0.08, -0.62, -0.78), lamina_d=(-0.15, -0.5, -0.9), **FREIA)
    return _fim(g)


def estocada():
    g = _chegada("thrust", "spear", "A lança não muda de linha: o corpo freia e o braço solta o resto.")
    g.chave(HIT, "easeOutBack", quadril=(12, -6, 0), quadril_pos=(0, -2.6, -4), tronco=(16, -28, 0),
            mao_d=(0.06, -0.3, -0.95), lamina_d=RETO, mao_e=(-0.55, -0.55, 0.6), **FREIA)
    g.chave(HIT + 3, "easeInOutSine", quadril=(11, -5, 0), quadril_pos=(0, -2.5, -3.8), tronco=(15, -26, 0),
            mao_d=(0.08, -0.36, -0.93), lamina_d=(0, -0.05, -1), **FREIA)
    return _fim(g, mao_d=(0.25, -0.92, 0.15), lamina_d=(0, 0.04, -1), mao_e=(-0.15, -0.6, -0.78))


def escudada():
    g = _chegada("bash", "guard", "O ombro esquerdo entra e o escudo empurra para a frente e um pouco para cima.")
    g.chave(HIT, "easeOutBack", quadril=(16, 14, 0), quadril_pos=(0, -1.6, -4.5), tronco=(14, 42, -4),
            mao_d=(0.5, -0.6, 0.6), lamina_d=(0.2, 0.85, -0.35), mao_e=(0.25, 0.12, -0.96), **FREIA)
    g.chave(HIT + 3, "easeInOutSine", quadril=(13, 12, 0), quadril_pos=(0, -1.8, -4), tronco=(13, 38, -3),
            mao_e=(0.32, 0.02, -0.94), **FREIA)
    return _fim(g)


def arco():
    g = _chegada("sweep", "low", "A lâmina sai do chão atrás e sobe num arco largo da direita para a esquerda.")
    g.chave(HIT * 0.6, "easeInSine", duas=True, quadril=(10, 8, 0), quadril_pos=(0, -1.9, -1), tronco=(16, 26, 0),
            mao_d=(0.4, -0.6, -0.6), lamina_d=(0.95, -0.25, 0.1), **FREIA)
    g.chave(HIT, "linear", duas=True, quadril=(6, 2, 0), quadril_pos=(0, -1.6, -1), tronco=(10, 6, 0),
            mao_d=(0.35, -0.35, -0.88), lamina_d=(0.55, -0.1, -0.85), **FREIA)
    g.chave(HIT + 2, "easeOutSine", duas=True, quadril=(6, -10, 0), quadril_pos=(0, -1.6, -2.8), tronco=(4, -44, 3),
            mao_d=(-0.2, 0.0, -0.98), lamina_d=(-0.9, 0.3, -0.25))
    g.chave(HIT + 4.5, "easeOutCubic", duas=True, quadril=(5, -12, 0), quadril_pos=(0, -1.6, -2.8), tronco=(2, -56, 3),
            mao_d=(-0.3, 0.1, -0.95), lamina_d=(-0.7, 0.45, 0.5), **FREIA)
    return _fim(g, mao_d=(0.12, -0.85, -0.5), lamina_d=(0, 0.35, -1), duas=True)


def cruzado():
    g = _chegada("cross", "twin", "Já do outro lado do alvo: as duas adagas abrem do corte cruzado enquanto o corpo "
                                  "desliza baixo, gira para encarar o alvo e completa a volta. A câmera não gira.")

    def vira(t, graus, ease, pitch, lam_d, lam_e, **c):
        """O corpo girado `graus` em volta do prumo; as lâminas são dadas como se ele olhasse para a frente."""
        R = _golpe.rot_a(0, graus, 0)
        g.chave(t, ease, quadril=(pitch, graus, 0), lamina_d=tuple(R @ lam_d), lamina_e=tuple(R @ lam_e), **c)

    vira(HIT * 0.5, 0, "easeOutQuad", 14, (-0.75, 0.2, -0.6), (0.75, 0.2, -0.6), quadril_pos=(0, -3, -1),
         tronco=(16, 0, 0), mao_d=(-0.35, -0.3, -0.88), mao_e=(0.35, -0.3, -0.88), **FREIA)
    aberto = dict(tronco=(18, 0, 0), mao_d=(0.85, -0.35, -0.25), mao_e=(-0.85, -0.35, -0.25))
    fora = ((0.85, -0.1, 0.5), (-0.85, -0.1, 0.5))
    vira(HIT + 1.2, 90, "easeInSine", 12, *fora, quadril_pos=(0, -3.6, -2), **aberto)
    vira(HIT + 2.6, 180, "easeOutSine", 12, *fora, quadril_pos=(0, -3.6, -1), **aberto)
    baixo = dict(tronco=(16, 0, 0), mao_d=(0.8, -0.5, -0.1), mao_e=(-0.8, -0.5, -0.1))
    vira(HIT + 4.6, 180, "easeInOutSine", 11, *fora, quadril_pos=(0, -3.4, 0), **baixo, **FREIA)
    vira(HIT + 6.6, 270, "easeInSine", 6, *fora, quadril_pos=(0, -1.8, 0), **baixo)
    return _fim(g, mao_e=espelho_v(MAO), lamina_e=LAM, quadril=(0, 360, 0))


def golpes():
    return [corrida(t) for t in CORRIDA] + [por_cima(), estocada(), escudada(), arco(), cruzado()]


NOTAS = "Investida do Guerreiro: cinco corridas em laço e cinco chegadas."
