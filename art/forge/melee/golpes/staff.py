"""Os gestos de conjurar com o cajado (docs/CLASSES_MAGO.md, "Gestos"). Seis estilos, em três famílias, pelo que a magia faz:

    projéteis      thrust  estocada curta: a ponta vai ao alvo (Projétil, Jato, Bolha, Lança de Pedra)
                   swing   varre de lado (Lâmina de Vento, Linha de Ley)
                   lob     arremessa por cima (Bola de Fogo)
    conjurações    raise   ergue, roda a ponta no alto e derruba para a frente (Tornado, Redemoinho, Ira de Thor, Enxame)
                   slam    ergue com as duas mãos e bate o pé do cajado no chão (Tremor, Esmagar, Explosão)
    auxiliares     ward    planta o cajado em pé na frente do corpo, a mão livre aberta (Barreira, Piscar)

``staff_<estilo>_cast`` sobe e fica em laço enquanto a magia conjura; ``staff_<estilo>`` é a soltura: a magia sai no tick 0 e o
gesto chega em 2 ticks, segura um instante e volta. Qual skill usa qual: ``cast_style`` no JSON da skill; que animações cada
estilo toca: ``data/oldstories/oldstories/cast_style``. As pernas ficam sem chave: conjurar não prende, e elas andam como no jogo.

1ª pessoa: a câmera está no olho, 5 px acima do ombro. Num gesto que fica parado, a mão vai à frente e abaixo
do olho, o tronco quase reto (inclinado ou torcido, leva a mão para fora da tela) e a haste deitada uns 30 graus para a frente; a
pino, a cabeça sai por cima. Confira os números com `python -m forge.melee.olho` antes de abrir o jogo. Lâminas (a haste, do pé à cabeça) no mundo."""
import math

from .comum import GolpeMundo, junto

ITENS = {"d": ("3d:gnarled_staff", 1.0)}
NOTAS = __doc__.split("\n\n")[0]


class Cajado(GolpeMundo):
    EMPUNHA = {"d": "cajado", "e": "e"}
    PULSO = math.radians(105)           # a haste escorrega na mão: deita mais que uma espada


ZERO = dict(quadril=(0, 0, 0), quadril_pos=(0, 0, 0))
DESCANSO = dict(**ZERO, tronco=(0, 0, 0), mao_d=(0.08, -0.93, -0.36), lamina_d=(0.02, 0.8, -0.6), mao_e=(-0.05, -1.0, -0.08))


def _laco(nome, nota, sobe, a, b, volta=16):
    """Entra em ``sobe`` ticks até ``a`` e respira entre ``a`` e ``b`` (o começo e o fim do laço são a mesma pose)."""
    g = Cajado(f"staff_{nome}_cast", "staff", None, loop_desde=sobe, duracao=sobe + volta, nota=nota)
    g.chave(0, "linear", **DESCANSO)
    g.chave(sobe, "easeOutCubic", **a)
    g.chave(sobe + volta / 2, "easeInOutSine", **{**a, **b})
    g.chave(sobe + volta, "easeInOutSine", **a)
    return g


def _solta(nome, nota, sai, chega, segura, fim=12, bate=2.0, preso=5.0):
    """``sai`` no tick 0 (a emenda vem do laço ou do descanso), ``chega`` em ``bate``, ``segura`` até ``preso`` e volta."""
    g = Cajado(f"staff_{nome}", "staff", None, duracao=fim, nota=nota)
    g.chave(0, "linear", **{**ZERO, **sai})
    g.chave(bate, "easeOutCubic", **{**ZERO, **chega})
    g.chave(preso, "easeOutSine", **{**ZERO, **chega, **segura})
    g.chave(fim, "easeInOutSine", **DESCANSO)
    return g


def _duas(p):
    """A mão esquerda pega a haste abaixo da direita."""
    return {**p, "mao_e": junto(p["mao_d"], p["lamina_d"], 5.0)}


def projeteis():
    mira = dict(quadril=(0, 4, 0), quadril_pos=(0, -0.4, 0.8), tronco=(-2, 6, 0), mao_d=(0.24, -0.7, -0.68),
                lamina_d=(0.06, 0.4, -0.91), mao_e=(-0.05, -0.3, -0.95))
    ergue = dict(quadril=(-2, 4, 0), quadril_pos=(0, 0, 0.5), tronco=(-3, 0, 0), mao_d=(0.1, -0.5, -0.86),
                 lamina_d=(0.32, 0.78, -0.54), mao_e=(-0.35, -0.7, -0.6))
    arma = dict(quadril=(0, 3, 0), tronco=(-1, 8, 0), mao_d=(0.3, -0.5, -0.81), lamina_d=(0.42, 0.62, -0.66), mao_e=(-0.3, -0.75, -0.55))
    return [
        _laco("thrust", "Recolhe o cajado na altura do quadril, a ponta no alvo; a mão livre mira.", 5, mira,
              dict(tronco=(-3, 8, 0), mao_d=(0.25, -0.74, -0.62), quadril_pos=(0, -0.5, 1.1))),
        _solta("thrust", "O ombro direito vai à frente e a ponta estoca o alvo.",
               dict(tronco=(-2, 12, 0), mao_d=(0.34, -0.7, -0.4), lamina_d=(0.08, 0.5, -0.86), mao_e=(-0.2, -0.6, -0.7)),
               dict(quadril_pos=(0, -0.5, -1.4), tronco=(6, -16, 0), mao_d=(0.3, -0.42, -0.86), lamina_d=(0.0, 0.1, -0.99),
                    mao_e=(-0.5, -0.8, 0.35)),
               dict(tronco=(4, -12, 0), lamina_d=(0.0, 0.16, -0.98))),
        _solta("thrust_2", "A segunda, de dentro para fora: o cajado cruza o corpo e abre para o alvo.",
               dict(tronco=(0, -16, 0), mao_d=(-0.3, -0.55, -0.78), lamina_d=(-0.55, 0.65, -0.52), mao_e=(-0.3, -0.9, 0.1)),
               dict(quadril_pos=(0, -0.4, -1.2), tronco=(5, 12, 0), mao_d=(0.22, -0.42, -0.88), lamina_d=(0.06, 0.12, -0.99),
                    mao_e=(-0.55, -0.75, -0.3)),
               dict(tronco=(3, 9, 0), lamina_d=(0.06, 0.18, -0.98))),
        _laco("swing", "Abre o braço e leva o cajado para trás do ombro direito, o corpo torcido.", 6, arma,
              dict(tronco=(-2, 10, 0), lamina_d=(0.46, 0.62, -0.63))),
        _solta("swing", "Varre da direita para a esquerda na altura do peito, a cabeça do cajado na frente.", arma,
               dict(quadril=(2, -6, 0), quadril_pos=(0, -0.6, -1.0), tronco=(5, -22, 0), mao_d=(-0.25, -0.35, -0.9),
                    lamina_d=(-0.72, 0.28, -0.63), mao_e=(-0.6, -0.75, 0.25)),
               dict(tronco=(5, -26, 0), lamina_d=(-0.86, 0.26, -0.44)), fim=13, bate=2.2),
        _solta("swing_2", "A volta: da esquerda para a direita, de costas da mão.",
               dict(quadril=(0, -6, 0), tronco=(-2, -20, 0), mao_d=(-0.4, -0.4, -0.82), lamina_d=(-0.8, 0.52, -0.3), mao_e=(-0.4, -0.85, 0.2)),
               dict(quadril=(2, 6, 0), quadril_pos=(0, -0.6, -1.0), tronco=(5, 8, 0), mao_d=(0.2, -0.38, -0.9),
                    lamina_d=(0.5, 0.26, -0.82), mao_e=(-0.3, -0.7, -0.6)),
               dict(tronco=(5, 10, 0), lamina_d=(0.62, 0.24, -0.74)), fim=13, bate=2.2),
        _laco("lob", "Ergue o cajado com a carga na ponta e inclina o corpo para trás, pronto para arremessar.", 6, ergue,
              dict(quadril=(-2, 4, 0), tronco=(-6, 2, 0), lamina_d=(0.32, 0.83, -0.46))),
        _solta("lob", "Arremessa por cima: o cajado chicoteia da vertical até apontar o alvo.", ergue,
               dict(quadril=(4, -4, 0), quadril_pos=(0, -0.8, -1.6), tronco=(12, -14, 0), mao_d=(0.26, -0.4, -0.88),
                    lamina_d=(0.0, 0.1, -0.99), mao_e=(-0.55, -0.75, 0.35)),
               dict(tronco=(13, -16, 0), lamina_d=(-0.03, 0.02, -1.0)), fim=13),
    ]


def conjuracoes():
    alto = dict(quadril=(-2, 0, 0), tronco=(-3, 0, 0), mao_d=(0.14, -0.44, -0.89), lamina_d=(0.2, 0.86, -0.46), mao_e=(-0.7, -0.35, -0.62))
    roda = Cajado("staff_raise_cast", "staff", None, loop_desde=7, duracao=31,
                  nota="Ergue o cajado à direita do rosto e roda a ponta no alto, devagar; a mão livre se abre.")
    roda.chave(0, "linear", **DESCANSO)
    roda.chave(7, "easeOutCubic", **alto)
    for i, (lx, lz) in enumerate(((0.05, -0.6), (-0.1, -0.46), (0.05, -0.34), (0.2, -0.46))):
        roda.chave(13 + 6 * i, "linear", **{**alto, "lamina_d": (lx, 0.86, lz)})
    pilar = _duas(dict(quadril=(-3, 0, 0), quadril_pos=(0, 0.3, 0.4), tronco=(-4, 0, 0), mao_d=(-0.12, -0.44, -0.89), lamina_d=(0.05, 0.9, -0.43)))
    treme = _duas(dict(tronco=(-6, 0, 0), quadril_pos=(0, 0.5, 0.4), mao_d=(-0.12, -0.4, -0.91), lamina_d=(0.05, 0.92, -0.38), quadril=(-3, 0, 0)))
    return [
        roda,
        _solta("raise", "Derruba a ponta do alto até o alvo, o corpo inteiro atrás.", alto,
               dict(quadril=(4, 0, 0), quadril_pos=(0, -1.0, -1.2), tronco=(12, -8, 0), mao_d=(0.28, -0.4, -0.87),
                    lamina_d=(0.0, 0.18, -0.98), mao_e=(-0.65, -0.7, 0.2)),
               dict(tronco=(12, -10, 0), lamina_d=(0.0, 0.2, -0.98)), fim=14, bate=2.4, preso=6.0),
        _laco("slam", "As duas mãos erguem o cajado em pé na frente do rosto, o corpo se estica.", 6, pilar, treme, volta=12),
        _solta("slam", "Crava o pé do cajado no chão; os joelhos descem com ele.", pilar,
               _duas(dict(quadril=(4, 0, 0), quadril_pos=(0, -2.4, -0.6), tronco=(15, 0, 0), mao_d=(-0.08, -0.6, -0.8), lamina_d=(0.04, 0.99, -0.1))),
               {}, fim=14, bate=1.8, preso=6.5),
    ]


def auxiliares():
    firme = dict(quadril_pos=(0, -0.6, 0.3), tronco=(3, 0, 0), mao_d=(-0.05, -0.5, -0.86), lamina_d=(0.04, 0.94, -0.34), mao_e=(-0.42, -0.12, -0.9))
    return [
        _laco("ward", "O cajado em pé na frente do ombro, a mão livre aberta para a frente.", 5, firme, dict(tronco=(1, 1, 0))),
        _solta("ward", "Planta o cajado em pé e abre a mão livre: a magia fecha em volta do corpo.",
               dict(tronco=(8, 0, 0), mao_d=(0.02, -0.7, -0.7), lamina_d=(-0.1, 0.9, -0.42), mao_e=(0.15, -0.75, -0.65)), firme,
               dict(tronco=(1, 1, 0)), fim=14, preso=7.0),
    ]


def golpes():
    return projeteis() + conjuracoes() + auxiliares()
