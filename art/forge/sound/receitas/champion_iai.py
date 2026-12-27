"""Receita `champion_iai`: o golpe do Iai do Vão (`champion_iai_inhale/cut/weight/boom/sub`), o momento-assinatura do Campeão.

Pedido do usuário (2026-12-25 e 27): o golpe do único chefe tem de ser marcante; "frio, depois o trovão", com **mais trovão ainda**, as pedras
caindo e "um efeito grave no golpe, quase como um 808". A carga (bainha, notas, coração) é a de 17/12, que ele aprovou: não sai daqui.

O desenho: o ar é puxado e leva tudo embora, 80 ms de nada, a lâmina (tick 62) com o bumbo embaixo, a lâmina se cala e só o grave fica no ar,
e então (tick 68) o céu desaba: estalo de trovão perto, o 808 inteiro, o rolar que se afasta em ondas e o salão caindo em pedras.

O grave tem dois donos: bumbo gravado (o soco) e uma nota de 55 Hz (o apoio que nenhuma gravação da biblioteca segura). 55 Hz é lá, a quinta do ré
da caixinha. Caixa pequena não toca 55 Hz: quem dá o peso nela são os harmônicos (110 a 220 Hz), por isso a camada suja de `_808`."""
from __future__ import annotations

import numpy as np

from .. import dsp
from .. import material as m
from ..recipes import recipe
from .campeao import peaked, rev, rising, seg, steady, take

LA = 55.0


def _choke(x, at, left=0.0, over=0.05):
    """A mão no prato: o som vai a quase nada em `at` s."""
    return m.shape(x, [(0, 1), (at, 1), (at + over, left), (len(x) / m.SR, 0)])


def _808(seconds, hold=0.0, dirt=1.0, hz=LA):
    """Soco que cai em 20 ms na nota e **já nasce no volume cheio**: com a queda lenta o grave de verdade só chegava 0,2 s depois do golpe.
    `dirt`: quanto dos harmônicos (o que a caixa pequena consegue tocar)."""
    t = np.arange(int(seconds * m.SR)) / m.SR
    f = hz * (1 + 1.9 * np.exp(-t / 0.007) + 0.25 * np.exp(-t / 0.03))
    env = np.exp(-5.5 * np.clip(t - hold, 0, None) / max(0.05, seconds - hold)) * np.clip(t / 0.0015, 0, 1)
    x = np.sin(2 * np.pi * np.cumsum(f) / m.SR) * env
    y = np.tanh(3.4 * x + 1.5 * env) - np.tanh(1.5 * env)      # torta: cria o 110 e o 220 junto do 165
    y = dsp.lowpass(dsp.highpass(y, 85, order=2), 520, order=2)
    return m.fade(dsp.lowpass(x, 120, order=2) * 1.25 + dirt * y, min(0.2, seconds * 0.3))


def _kick(seconds, start=0.0):
    """O bumbo gravado, afinado no lá."""
    return m.decay(m.vari(take("tambor_0110", start), LA / 57.0), seconds)


@recipe("champion_iai", {"inhale": ("impact", 0.36, False), "cut": ("impact", 1.1, False), "weight": ("impact", 0.42, False),
                         "boom": ("impact", 5.0, False), "sub": ("impact", 2.6, False)})
def champion_iai(ctx, kind="cut"):
    """O ar, a lâmina, o soco dela, o trovão e o grave que o segura."""
    d = m.Desk(ctx)
    if kind == "inhale":                                     # tudo ao contrário: a sala é puxada para a bainha e some
        d.put(0, rising(rev(m.crunch(take("explosao_0190", 0, 1.0), 2.0, 900), 0.36), 0.36, 1.6), 2, (32, 260))      # o chão sobe junto
        d.put(0, rising(rev(take("explosao_0091", 0, 1.0), 0.36), 0.36, 2.2), 0, (90, 1500))
        d.put(0, rising(rev(take("prato_0011", 0, 1.0), 0.36), 0.36, 2.6), -5, (700, 7000))
        d.put(0, rising(rev(seg("respiracao_0039", 0.45, 1.0), 0.36), 0.36, 1.8), -5, (250, 1700))
        d.put(0, rising(rev(take("sopro_0036"), 0.36), 0.36, 2.0), -3, (150, 900))
        return d.mix(0.3, 0.5, 30, glue=1.5)
    if kind == "cut":                                        # só a lâmina, enorme e seca: o ar rasgado na frente e um aço tocado a 0,68 da velocidade
        #  no tom normal o aço são 5 a 12 kHz: fino, o juiz lê Breaking (0,39) e o ouvido, bloco quebrando. Mais devagar, a espada fica **grande**
        d.put(0, m.punch(m.decay(take("sopro_0163"), 0.24), 5), 5, (380, 7000), 0.1)
        d.put(0, peaked(take("sopro_0070"), 0.03, 0.3), 5, (1500, 9000), 0.1)                                       # o chiado do ar no fio
        d.put(0, m.shape(steady("vento_0075", 0.6), [(0, 0.9), (0.05, 1), (0.2, 0.7), (0.42, 0)]), -12, (220, 2200), 0.2)
        d.put(0, m.punch(m.decay(m.onset(m.vari(m.clip("espada_0023"), 0.68), gate=0.5), 0.26), 6), 5, (900, 11000), 0.12)
        d.put(0, m.punch(m.decay(m.vari(take("espada_0009"), 0.68), 0.45), 5), 4, (900, 11000), 0.12)
        d.put(0, m.decay(take("rasgo_0039"), 0.22), -4, (350, 5000))
        d.put(0.10, m.decay(take("espada_0014"), 0.8), -22, (2500, 8000), 0.3)                                       # o fio que fica no vazio
        return d.mix(0.6, 0.5, 120, glue=2.5, soften=2)
    if kind == "weight":                                     # o soco junto da lâmina: some antes do trovão, para ele ter de onde cair
        d.put(0.012, _choke(_808(0.42, 0.14, 1.6), 0.22, 0.0, 0.08), 3)                                              # 12 ms: a ponta da lâmina passa primeiro
        d.put(0.012, m.punch(_choke(_kick(0.4), 0.12, 0.0, 0.08), 3), -5, (35, 2500))
        d.put(0, m.decay(take("explosao_0190", 0, 0.5), 0.14), -9, (70, 1200))
        return d.mix(0.3, 0.4, 30, glue=2.0)
    if kind == "sub":                                        # o 808 inteiro: soco, nota que segura e some devagar
        d.put(0.015, _808(2.6, 0.30, 2.2), 3)
        d.put(0.015, m.punch(_kick(0.5), 4), -5, (30, 2500))
        d.put(0.015, m.decay(take("pancada_0173"), 0.3), -11, (50, 500))
        return d.mix(0.3, 0.4, 28, glue=1.6)
    #  o trovão: a base é **um trovão real inteiro**, com o rolar natural dele (`trovao_0041`, perto), e outro que responde de longe. Canhão, explosão
    #  e pilha de estalos por cima viram "só um estrondo" (queixa de 25/12; o juiz cai de trovão 0,8 para explosão 0,5): aqui o estalo só tempera
    d.put(0, m.punch(m.clip("trovao_0041", 0.60, 3.0), 3), 0, (60, 9000), 0.1)                                          # abaixo de 60 Hz quem manda é o 808
    d.put(0, m.punch(m.decay(m.onset(m.clip("trovao_0021", 0.0, 2.4), gate=0.6), 0.7), 4), -6, (120, 9000), 0.1)
    d.put(0, m.punch(m.decay(m.onset(m.clip("trovao_0050", 1.45, 1.5), gate=0.6), 0.5), 6), 0, (700, 10000), 0.15)     # o rasgo claro: é ele que assusta
    d.put(0.17, m.punch(m.decay(m.onset(m.clip("trovao_0076", 0.6, 2.0), gate=0.6), 0.4), 4), -6, (900, 9000), 0.2)
    d.put(0.85, m.shape(m.clip("trovao_0074", 0.72, 4.1), [(0, 0.1), (0.35, 1), (1.2, 0.8), (2.4, 0.45), (4.0, 0)]), -2, (35, 6000), 0.1)
    #  o salão cede: blocos grandes (a pedra tocada mais devagar fica maior), dentro do rolar e com a sala em volta, nunca pedrisco seco na frente
    for t, n, r, db in ((1.20, "pedra_0017", 0.8, -9), (1.62, "pedra_0013", 0.8, -10), (2.05, "pedra_0015", 0.75, -11), (2.50, "pedra_0009", 0.8, -17),
                        (3.00, "pedra_0010", 0.8, -17), (3.60, "pedra_0004", 0.8, -22)):
        d.put(t, m.vari(take(n), r), db, (200, 5000), 0.4)
    return d.mix(2.4, 0.45, 35, glue=1.6)


def notas():
    """As seis notas: a caixinha que ele aprovou em 17/12 (receita `music_box`, lá a lá grave), arrumada para a hora do corte. As cinco primeiras
    crescem um pouco e **morrem no tick 60**: o rabo delas enchia o instante antes da lâmina, e sem vazio não há golpe. A trilha instala por aqui."""
    from .. import bank
    from ..recipes import IAI_NOTES
    out = []
    for i, (t, deg, db) in enumerate(zip(NOTAS, IAI_NOTES, (-8.5, -8, -7, -6, -5, -9))):
        x = bank.render(bank.Sound(f"champion_iai_{i + 1}", "music_box", kind="note", variants=1, degree=deg)).audio[0]
        if i < 5:
            x = x[:int((60.4 - t) / 20 * m.SR)].copy()
            k = min(len(x), int(0.09 * m.SR))
            x[-k:] *= np.cos(np.linspace(0, np.pi / 2, k)) ** 2
        out.append(x * 10 ** (db / 20))
    return out


NOTAS = (14, 24, 34, 44, 53, 62)
#  o Iai inteiro nos ticks reais (10 a bainha; 53 o ar; 62 a lâmina e o soco; 68 o trovão e o 808), com as notas e o coração
SEQUENCIA = [
    (10, "champion_iai_sheath", 1.4, 1.0, "champion_iai_sheath", 1.4, 1.0),
    *[(t, f"champion_iai_{i + 1}", 2.2, 1.0, f"champion_iai_{i + 1}", 2.2, 1.0) for i, t in enumerate(NOTAS)],
    *[(t, "champion_iai_heart", 1.8, 1.0, "champion_heartbeat", 1.8, 1.0) for t in (19, 29, 39, 49)],
    (53, "champion_iai_inhale", 1.2, 1.0, "champion_iai_inhale", 1.2, 1.0),
    (62, "champion_iai_cut", 4.0, 1.0, "champion_iai_cut", 2.0, 1.0), (62, "champion_iai_weight", 4.0, 1.0, "champion_iai_weight", 2.0, 1.0),
    (62, "champion_hit", 0.5, 0.85, "champion_hit", 0.6, 0.85),
    (68, "champion_iai_boom", 4.0, 1.0, "champion_iai_boom", 2.0, 1.0), (68, "champion_iai_sub", 4.0, 1.0, None, 1.0, 1.0),
]
