"""Receita `crypt_watcher`: a voz do Vigia do Sepulcro (sons `mob_crypt_watcher_*`).

Identidade: um olho de além do Véu preso em ferro, com a carne crescida por cima. A voz é **garganta de câmara** (vozes sem palavra, sombras e
respiração gravadas, passadas por uma só caixa de ressonância, `_throat`) molhada de boca e de olho (gosma, gorgolejo), presa em **corrente grossa de
cripta** (barril e chapa de aço batendo, raspa de lima, tudo cortado acima de 3 a 4 kHz e abafado) e pedra caindo. Sem nota, sem sino, sem clique na
frente: o assombro é a respiração que muda de forma; magia de olho não tem lâmina.

Cada raio se reconhece sozinho pelo tipo de ar: **Ferir** = o fio de ar que entra afiado e sibila; **Peso** = murmúrio grave que afunda e se apaga;
**Murchar** = chocalho úmido de garganta doente, irregular; **Repelir** = arfar seco com ossinhos soltos. O **travar** é um engolir curto e o **disparo**
é um sopro que sai, sem clique; os dois repetem depressa, por isso são curtos, macios, cinco gravações cada. O aviso cala antes do disparo.

A **fase 2 é a mesma garganta mais aberta e mais ferida**: a caixa de ressonância sobe e alarga, entra uma segunda voz um tom e meio abaixo e o
rasgo de carne; o ferro que arrebenta e a pedra que cai vêm junto no `break_burst`. Fica reservado ao Vigia: o engolir do travamento e o sopro do
disparo; o resto de corrente da cripta aparece também no Ceifador, mas aqui é presa, molhada e grave."""
from __future__ import annotations

import numpy as np

from .. import dsp
from .. import material as m
from ..dsp import SR
from ..recipes import recipe

SHADES = ("criatura_0207", "criatura_0208", "criatura_0215", "criatura_0217", "criatura_0218", "criatura_0205", "criatura_0206", "criatura_0216")
OPEN = ("criatura_0160", "criatura_0164", "criatura_0162", "criatura_0084")      # rugidos de boca aberta, para a fase 2
ROARS = (("criatura_0152", 0.0), ("criatura_0153", 0.0), ("criatura_0150", 0.0), ("criatura_0018", 0.0), ("criatura_0017", 0.0))
GRUNTS = ("criatura_0122", "criatura_0053", "criatura_0121", "criatura_0139", "criatura_0122", "criatura_0053")
HURTS = (("criatura_0062", "criatura_0059"), ("criatura_0002", "criatura_0063"), ("criatura_0003", "criatura_0060"), ("criatura_0062", "criatura_0061"))
BARREL = ("ferramenta_0043", "ferramenta_0044", "ferramenta_0041", "ferramenta_0042")          # chapa e barril de aço batidos
SCRAPE = ("ferramenta_0014", "ferramenta_0067")                                               # lima e arrasto de ferro
WET = ("gosma_0002", "gosma_0007", "gosma_0008", "gosma_0024", "gosma_0023")
SIGHS = ("respiracao_0027", "respiracao_0028", "respiracao_0010", "respiracao_0006")


def _throat(x, wide=0.0, drive=1.2):
    """A caixa de ressonância comum. Fase 1: fechada, mais grave. Fase 2 (`wide`=1): sobe, alarga e abre o médio."""
    x = dsp.peak(dsp.peak(x, 340 + 110 * wide, 0.9, 3.0 + wide), 980 + 330 * wide, 1.0, 2.5 + wide)
    if wide:
        x = dsp.peak(x, 2400, 0.8, 2.0 * wide)
    p = np.abs(x).max() + 1e-9
    return dsp.soft(x / p, drive + 0.4 * wide) * p


def _rise(x, seconds):
    n = min(len(x), int(seconds * SR))
    x = x.copy()
    x[:n] *= np.sin(np.linspace(0, np.pi / 2, n)) ** 2
    return x


def _hit(name, i, gap=0.18, seconds=None):
    """O i-ésimo golpe da gravação, cortado no ataque."""
    h = m.hits(name, gap, seconds)
    return m.onset(h[i % len(h)])


def _iron(x, top=3200, low=140):
    """Ferro de cripta: sem brilho, com corpo."""
    return dsp.highpass(dsp.lowpass(x, top, order=2), low, order=2)


def _rattle(ctx, times, db, seconds=0.5, names=BARREL, top=2600):
    """Elos que batem uns nos outros: golpes de barril e chapa, abafados, a cada instante, cada um com um pouco de sorteio."""
    out = np.zeros(int(seconds * SR))
    for k, t in enumerate(times):
        h = _iron(m.decay(_hit(names[k % len(names)], int(ctx.rng.integers(0, 7))), 0.12 + 0.05 * (k % 3)), top)
        h = m.vari(h, float(ctx.rng.uniform(0.92, 1.04)))
        i = int(t * SR)
        g = h[:max(0, len(out) - i)] * 10 ** ((db - 3.0 * (k % 3)) / 20) / (np.abs(h).max() + 1e-9)
        out[i:i + len(g)] += g
    return out


def _strain(name_i, start, length, rise=0.6):
    """Raspa de lima em ferro que cresce: ferro sob tensão, sem nota."""
    x = m.clip(SCRAPE[name_i % 2], start, length)
    return dsp.lowpass(x, 3000, order=2) * np.linspace(1 - rise, 1, len(x)) ** 2


def _mim(x, mover, amount=1.0):
    """`x` com o volume de `mover`, parando onde `mover` para (sem degrau no fim)."""
    y = m.mimic(x, mover, amount)[:len(mover) + int(0.12 * SR)]
    return m.fade(y, 0.12)


def _roar(name, k, ctx, win=0.09, skip=0.16, length=0.9):
    """Rugido sem a subida lenta da gravação: o golpe cai no tick. Estica `k` vezes."""
    return m.stretch(m.clip(name, skip, length), k, ctx.rng, win)


@recipe("crypt_watcher", {
    "ambient": ("ambient", 2.2, False), "hurt": ("impact", 0.6, False), "death": ("impact", 2.8, False),
    "stir": ("impact", 1.5, False), "wake_eye": ("impact", 0.3, False), "wake_roar": ("impact", 2.6, False),
    "aim_wound": ("impact", 0.4, False), "aim_weight": ("impact", 0.4, False), "aim_wither": ("impact", 0.4, False), "aim_repel": ("impact", 0.4, False),
    "lock": ("impact", 0.2, False), "fire": ("impact", 0.5, False),
    "bite_warn": ("impact", 0.7, False), "bite": ("impact", 0.55, False), "lash_warn": ("impact", 0.95, False), "lash_swing": ("impact", 0.95, False), "lash_hit": ("impact", 0.5, False),
    "fan_warn": ("impact", 0.95, False), "beam_charge": ("impact", 1.7, False), "beam_start": ("impact", 1.1, False),
    "beam_loop": ("sustain", 1.4, False), "beam_end": ("impact", 1.1, False), "break_burst": ("impact", 2.9, False)})
def crypt_watcher(ctx, kind="fire"):
    """Ver o docstring do módulo. `stir`: o corpo se mexe preso (despertar e antes da quebra da fase)."""
    v, d = ctx.seed % 1000, m.Desk(ctx)
    if kind == "ambient":                                  # um suspiro fundo e molhado; o ferro mal se mexe
        s = SIGHS[v % 4]
        x = m.shape(m.shift(m.clip(s, 0, 1.2), -3, ctx.rng), [(0, 0), (0.35, 1), (0.8, 0.8), (1.2, 0)])
        d.put(0.1, _throat(x, 0, 0.8), 0, (140, 2600), 0.2)
        d.put(0.1, m.mimic(m.clip(m.pick(ctx, SHADES), 0, 1.2), x, 1.0)[:len(x)], -8, (300, 3000), 0.2)
        d.put(0.55, m.shape(m.clip(WET[v % 5], 0, 0.4), [(0, 0), (0.05, 1), (0.4, 0)]), -12, (200, 2600), 0.2)
        d.put(1.15 + 0.2 * (v % 3), _rattle(ctx, (0, 0.13), -10, 0.5), -9, (150, 1400), 0.3)
        return d.mix(1.0, 0.6, 90, soften=2)
    if kind == "hurt":                                     # o olho aperta: voz curta e ferida, o ferro chacoalha junto
        a, b = HURTS[v % 4]
        x = m.split(m.clip(a, 0, 0.45), m.clip(b, 0, 0.4), 700)
        x = m.shape(m.onset(x), [(0, 0.9), (0.03, 1), (0.22, 0.6), (0.42, 0)])
        d.put(0, _throat(x, 0.3, 1.5), 0, (180, 4200), 0.05)
        d.put(0.02, m.shape(m.clip(m.pick(ctx, SHADES), 0.0, 0.5), [(0, 0), (0.04, 1), (0.3, 0.4), (0.5, 0)]), -8, (300, 3500))
        d.put(0.0, _rattle(ctx, (0, 0.06, 0.16), -9, 0.45), 0, (160, 2400), 0.1)
        d.put(0.0, m.shape(m.clip(WET[v % 5], 0, 0.3), [(0, 1), (0.3, 0)]), -9, (250, 3000))
        return d.mix(0.5, 0.6, 100, glue=0.8, soften=2)
    if kind == "death":                                    # a garganta abre uma última vez, o ar sai, o ferro afrouxa e cai
        name, _ = ROARS[v % 2]
        x = m.shift(m.stretch(m.clip(name, 0, 0.9), 1.4, ctx.rng), -3, ctx.rng)
        x = m.shape(x, [(0, 0), (0.05, 1), (0.6, 0.8), (1.25, 0)])
        d.put(0, _throat(x, 0.6, 1.0), 0, (110, 3800), 0.3)
        d.put(0.1, _mim(m.stretch(m.clip(m.pick(ctx, SHADES), 0, 1.0), 1.4, ctx.rng), x, 0.6), -7, (250, 3000), 0.2)
        d.put(0.9, m.shape(m.stretch(m.clip(SIGHS[(v + 1) % 4], 0, 1.2), 1.5, ctx.rng), [(0, 0), (0.3, 1), (1.0, 0.6), (1.7, 0)]), -8, (100, 2200), 0.3)
        d.put(0.6, _rattle(ctx, (0, 0.13, 0.31, 0.62, 1.1), -6, 1.6), 0, (140, 2600), 0.3)
        d.put(1.35, m.decay(m.clip(("pedra_0017", "pedra_0010")[v % 2]), 0.5, 0.01), -12, (300, 5500), 0.2)
        return d.mix(1.5, 0.6, 85, soften=2)
    if kind == "stir":                                     # dois pares de batidas de carne molhada, ferro sob tensão por baixo
        fruit = ("pancada_0036", "pancada_0037", "pancada_0038")
        for i, (t, db) in enumerate(((0.02, 0), (0.29, -4), (0.72, -2), (0.97, -6))):
            f = m.punch(m.decay(m.onset(m.clip(fruit[(v + i) % 3])), 0.16), -4)
            d.put(t, f, db, (60, 900), 0.1)
            d.put(t, m.decay(m.onset(m.clip(("timpano_0012", "timpano_0005", "timpano_0011")[(v + i) % 3], 0.0, 0.5)), 0.12), db - 9, (90, 500))
            d.put(t + 0.01, m.decay(m.clip(WET[(v + i) % 5], 0, 0.3), 0.12), db - 8, (300, 3500), 0.1)
        d.put(0.0, _strain(v, 0.2 * v, 1.4, 0.8), -9, (200, 2600), 0.1)
        d.put(0.05, _rattle(ctx, (0.05, 0.4, 0.55, 0.9, 1.05, 1.2), -9, 1.45), -2, (150, 2400), 0.2)
        d.put(0.4, m.shape(m.shift(m.clip(SIGHS[v % 4], 0, 0.9), -3, ctx.rng), [(0, 0), (0.4, 1), (0.9, 0)]), -14, (110, 1800))
        return d.mix(0.9, 0.6, 70, soften=2)
    if kind == "wake_eye":                                 # a pálpebra de uma haste estala molhada; sem clique na frente
        lid = m.shape(m.onset(m.clip(WET[v % 5], 0, 0.3)), [(0, 0), (0.006, 1), (0.1, 0.5), (0.22, 0)])
        d.put(0, lid, 0, (220, 4200), 0.1)
        d.put(0.012, m.shape(m.clip(("rangido_0092", "rangido_0093", "rangido_0092", "rangido_0093", "rangido_0092")[v % 5], 0.05 * (v // 2), 0.22), [(0, 0), (0.05, 1), (0.2, 0)]), -14, (500, 3000))
        d.put(0.0, m.shape(_hit("pancada_0039" if v % 2 else "pancada_0040", 0), [(0, 1), (0.16, 0)]), -11, (150, 1500))
        return d.mix(0.3, 0.6, 130, soften=1.5)
    if kind == "wake_roar":                                # fechada, rouca, de quem ainda acorda: a mesma garganta que na fase 2 vai abrir
        name, _ = ROARS[v % 2]
        x = _roar(name, 1.9, ctx, 0.1, 0.0, 0.95)
        x = m.shape(x, [(0, 0), (0.1, 0.7), (0.5, 1), (1.3, 0.8), (1.85, 0)])
        d.put(0, _throat(x, 0.0, 1.3), 0, (90, 3600), 0.35)
        d.put(0, m.shift(x, -3, ctx.rng), -5, (60, 300))
        d.put(0.05, _mim(m.stretch(m.clip(m.pick(ctx, SHADES), 0, 1.2), 1.7, ctx.rng), x, 0.8), -8, (250, 4200), 0.3)
        d.put(0.0, _mim(m.loop_of(m.clip("respiracao_0013", 0.3, 3.0), 1.9, 0.3), x, 0.9), -13, (900, 6500))
        d.put(0.6, _mim(m.loop_of(m.clip("gorgolejo_0057", 0, 1.2), 1.4, 0.2), x, 0.8), -14, (150, 1800), 0.2)
        d.put(0.0, _rattle(ctx, (0, 0.09, 0.2, 0.33, 0.5), -9, 0.9), 0, (150, 2400), 0.2)
        return d.mix(1.6, 0.6, 70, glue=0.7, soften=2)
    if kind == "aim_wound":                                # Ferir: um fio de ar que entra afiado e sibila, e cala aos 0,27 s
        i = v % 3
        inh = m.shape(m.reverse(m.clip(("respiracao_0003", "voz_0001", "respiracao_0031")[i], 0, 0.3)), [(0, 0), (0.016, 0.5), (0.17, 1), (0.25, 0.5), (0.3, 0)])
        d.put(0, inh, 0, (500, 4800), 0.1)
        hiss = m.shape(m.clip(("sopro_0119", "sopro_0091", "sopro_0085")[i], 0.0, 0.3), [(0, 0), (0.02, 0.7), (0.12, 1), (0.27, 0)])
        d.put(0.0, hiss, -4, (1500, 5600), 0.1)
        d.put(0.0, _throat(m.shape(m.clip(m.pick(ctx, SHADES), 0, 0.3), [(0, 0), (0.1, 1), (0.28, 0)]), 0.5, 1.0), -5, (300, 2600), 0.1)
        return d.mix(0.3, 0.6, 200, soften=3)
    if kind == "aim_weight":                               # Peso: respiração grave que afunda e se apaga aos 0,3 s
        i = v % 3
        low = m.shape(m.clip(("respiracao_0014", "respiracao_0030", "respiracao_0035")[i], 0.15 * i, 0.4), [(0, 0), (0.02, 1), (0.14, 0.7), (0.3, 0)])
        d.put(0, low, 0, (110, 1800), 0.25)
        d.put(0.0, m.shape(m.clip(SIGHS[i], 0, 0.35), [(0, 0), (0.03, 1), (0.3, 0)]), -6, (100, 1500))
        d.put(0.0, _throat(m.shape(m.clip(m.pick(ctx, SHADES), 0, 0.4), [(0, 0), (0.03, 1), (0.16, 0.6), (0.3, 0)]), 0.0, 1.0), -3, (300, 2400), 0.2)
        d.put(0.02, m.shape(m.clip("respiracao_0013", 0.4 * i, 0.3), [(0, 0), (0.1, 1), (0.28, 0)]), -9, (800, 4200))
        return d.mix(0.4, 0.5, 80, soften=2)
    if kind == "aim_wither":                               # Murchar: chocalho úmido de garganta doente, irregular; cala aos 0,3 s
        i = v % 3
        for k, (t, db) in enumerate(((0.0, 0), (0.08, -3), (0.14, -2), (0.23, -6))):
            b = m.shape(m.clip(("gorgolejo_0017", "gorgolejo_0073", "gorgolejo_0057")[(i + k) % 3], 0.05 * k, 0.15), [(0, 0), (0.015, 1), (0.13, 0)])
            d.put(t, b, db, (180, 2600), 0.1)
        d.put(0, m.shape(m.clip(("voz_0026", "criatura_0053", "criatura_0122")[i], 0, 0.32), [(0, 0), (0.03, 1), (0.18, 0.6), (0.3, 0)]), -4, (140, 1800))
        d.put(0.05, m.shape(m.clip("chocalho_0013", 0.4 * i, 0.25), [(0, 0), (0.04, 1), (0.18, 0.5), (0.25, 0)]), -10, (900, 5200))
        return d.mix(0.3, 0.6, 110, glue=0.6, soften=2)
    if kind == "aim_repel":                                # Repelir: arfar seco e ossinhos soltos; cala aos 0,3 s
        i = v % 3
        g = m.clip(("respiracao_0045", "voz_0027", "respiracao_0031")[i], 0.0 if i != 1 else 0.3, 0.3)
        d.put(0, m.shape(g, [(0, 0), (0.02, 1), (0.14, 0.7), (0.3, 0)]), 0, (500, 6500), 0.1)
        for k, t in enumerate((0.06, 0.12, 0.2)):
            b = m.decay(m.onset(m.clip(("chocalho_0019", "racha_0016", "racha_0037")[(i + k) % 3], 0, 0.3)), 0.06)
            d.put(t, dsp.lowpass(b, 6500, order=2), -11 - 2 * k, (1200, 6500))
        d.put(0.0, _throat(m.shape(m.clip(m.pick(ctx, SHADES), 0, 0.3), [(0, 0), (0.08, 1), (0.27, 0)]), 0.8, 1.0), -10, (500, 3500))
        return d.mix(0.3, 0.8, 300, soften=2)
    if kind == "lock":                                     # engolir curto: o olho trava (ar que prende, língua úmida; pouco grave)
        g = ("pancada_0039", "pancada_0040")[v % 2]
        d.put(0, m.shape(_hit(("respiracao_0045", "respiracao_0031", "respiracao_0045", "respiracao_0009", "respiracao_0031")[v % 5], (v + 1) // 2, 0.16), [(0, 0), (0.008, 1), (0.12, 0)]), 0, (350, 5200), 0.05)
        d.put(0.0, m.shape(_hit(g, 0), [(0, 0), (0.008, 1), (0.1, 0.25), (0.14, 0)]), -9 - 2 * (v % 3), (240, 2600), 0.05)
        d.put(0.0, m.decay(m.clip(WET[(v + 1) % 5], 0, 0.14), 0.07), -4 + (v % 2) * 3, (500, 4200))
        d.put(0.0, m.shape(m.clip(SHADES[(v * 3) % 8], 0.1 * v, 0.14), [(0, 0), (0.02, 1), (0.12, 0)]), -8, (400, 3000))
        return d.mix(0.2, 0.7, 180, soften=1.5)
    if kind == "fire":                                     # o ar sai no tick: corta antes do ataque e nasce em ~12 ms, sem virar tapa
        air = ("sopro_0113", "sopro_0115", "sopro_0111", "sopro_0119", "sopro_0112")[v % 5]
        d.put(0, m.shape(m.onset(m.clip(air, 0, 0.5), 0.001, 0.12), [(0, 0), (0.012, 1), (0.12, 0.8), (0.4, 0)]), 0, (160, 4200), 0.15)
        br = ("respiracao_0006", "respiracao_0008", "respiracao_0009", "respiracao_0010", "respiracao_0007")[v % 5]
        d.put(0.0, m.shape(m.onset(m.clip(br, 0, 0.4), 0.001, 0.12), [(0, 0), (0.014, 1), (0.1, 0.7), (0.3, 0)]), -7, (170, 1700))
        d.put(0.0, m.shape(m.onset(m.clip(SHADES[v % 8], 0.05, 0.45), 0.001, 0.12), [(0, 0), (0.02, 1), (0.1, 0.8), (0.36, 0)]), -9, (350, 3200), 0.3)
        return d.mix(0.4, 0.5, 90, soften=2)
    if kind == "bite_warn":                                # boca que se abre molhada, dentes que batem e um rosnar úmido; cala aos 0,6 s
        i = v % 3
        d.put(0, m.shape(m.clip(m.pick(ctx, ("gosma_0017", "gosma_0012", "gosma_0018", "gosma_0004", "gosma_0023")), 0, 0.55), [(0, 0), (0.1, 1), (0.4, 0.8), (0.55, 0)]), -3, (200, 3200), 0.1)
        g = m.shape(m.tremble(m.clip(m.pick(ctx, SHADES), 0.0, 0.62), 26 + 4 * i, 0.55), [(0, 0), (0.15, 0.7), (0.4, 1), (0.52, 0)])
        d.put(0.05, _throat(g, 0.2, 1.3), 0, (180, 3600), 0.15)
        d.put(0.05, m.shape(m.clip(GRUNTS[i], 0.05, 0.5), [(0, 0), (0.2, 0.5), (0.4, 1), (0.5, 0)]), -12, (200, 1400))
        for k, t in enumerate((0.18, 0.26, 0.31, 0.42)):                 # dentes de agulha que se chocam: bem baixos e abafados
            b = dsp.lowpass(m.decay(m.onset(m.clip(("racha_0016", "racha_0037", "racha_0016", "racha_0037")[(i + k) % 4], 0.12 * k, 0.2)), 0.05), 5200, order=2)
            d.put(t, b, -12 - k, (1400, 5200))
        d.put(0.0, _mim(m.loop_of(m.clip("gorgolejo_0058", 0, 1.0), 0.6, 0.2), g, 0.8), -10, (150, 1600))
        return d.mix(0.5, 0.6, 130, glue=0.7, soften=2)
    if kind == "bite":                                     # fecha: dentes e carne, um grunhido seco atrás
        d.put(0, m.punch(m.decay(_hit(("racha_0016", "racha_0037", "racha_0018")[v % 3], 0), 0.14), -5), -2, (900, 6500), 0.05)
        d.put(0.012, m.punch(m.decay(_hit(("racha_0016", "racha_0018", "racha_0037")[v % 3], 1), 0.09), -5), -7, (1200, 6500))
        d.put(0.0, m.punch(m.decay(_hit(("pancada_0038", "pancada_0036", "pancada_0037")[v % 3], 0), 0.2), -4), 0, (120, 1200))
        d.put(0.0, m.shape(m.onset(m.clip("mastiga_0075", 2.0 + 0.02 * v, 0.4)), [(0, 1), (0.25, 0)]), -8, (500, 6000))
        d.put(0.0, m.decay(m.onset(m.clip(WET[v % 5], 0, 0.4)), 0.2), -7, (200, 3500))
        g = m.shape(m.onset(m.clip(SHADES[(v * 2 + 1) % 8], 0.05, 0.3)), [(0, 0.5), (0.03, 1), (0.24, 0)])
        d.put(0.02, _throat(g, 0.2, 1.4), -4, (200, 3400))
        d.put(0.02, m.shape(m.clip(GRUNTS[(v + 2) % 6], 0.1, 0.25), [(0, 0.3), (0.04, 1), (0.22, 0)]), -14, (200, 1200))
        return d.mix(0.4, 0.7, 130, glue=1.0, soften=2)
    if kind == "lash_warn":                                # as correntes se enrolam: ferro que roça e estala em ritmo crescente; cala aos 0,75 s
        n = 5 + v % 3
        times = [0.0, 0.1, 0.19, 0.27, 0.34, 0.4, 0.45, 0.5][:n + 2]
        d.put(0, _rattle(ctx, times, -4, 0.9), 0, (140, 2800), 0.25)
        st = m.shape(_strain(v, 0.3 * v, 0.8, 0.7), [(0, 0), (0.3, 0.6), (0.6, 1), (0.74, 0)])
        d.put(0, st, -3, (200, 2800))
        d.put(0.0, m.shape(m.clip(("pedra_0017", "pedra_0010", "pedra_0009")[v % 3], 0.0, 0.7), [(0, 0), (0.3, 0.6), (0.6, 1), (0.74, 0)]), -14, (300, 4200))
        d.put(0.05, m.shape(m.clip(SIGHS[v % 4], 0, 0.7), [(0, 0), (0.2, 1), (0.6, 0.7), (0.74, 0)]), -10, (100, 1600))
        return d.mix(0.6, 0.5, 85, soften=2)
    if kind == "lash_swing":                               # correntes abertas na horizontal (toca sempre, acertando ou não): o ar corta, o ferro estala em volta
        d.put(0, m.shape(m.clip(("sopro_0090", "sopro_0110", "sopro_0062")[v % 3], 0, 0.6), [(0, 0.2), (0.03, 1), (0.22, 0.7), (0.58, 0)]), -2, (120, 3200), 0.2)
        for k, t in enumerate((0.0, 0.05, 0.12, 0.2, 0.31)):
            h = _iron(m.decay(_hit(BARREL[(v + k) % 4], k + v), 0.28), 3400)
            d.put(t, m.punch(h, -3), -2 - 2.5 * k, (130, 3400), 0.25)
        d.put(0.04, m.decay(m.clip(("pedra_0015", "pedra_0013", "pedra_0017")[v % 3]), 0.35, 0.01), -12, (300, 5000), 0.2)
        d.put(0.0, _throat(m.shape(m.clip(GRUNTS[v % 6], 0.1, 0.5), [(0, 0.5), (0.04, 1), (0.4, 0)]), 0.2, 1.3), -10, (110, 3000))
        return d.mix(0.7, 0.6, 100, glue=0.9, soften=2)
    if kind == "lash_hit":                                 # só quando bate em alguém: o ferro na carne, o corpo que cede, o fôlego que sai
        d.put(0, m.punch(m.decay(_hit(("pancada_0099", "pancada_0035", "pancada_0096")[v % 3], 0), 0.3), -4), 0, (90, 1000))
        d.put(0.0, m.punch(m.decay(_hit(("pancada_0038", "pancada_0036", "pancada_0037")[v % 3], 0), 0.2), -4), -2, (120, 1400))
        h = _iron(m.decay(_hit(BARREL[v % 4], v + 2), 0.2), 3000)
        d.put(0.0, m.punch(h, -3), -5, (200, 3000), 0.1)
        d.put(0.01, m.shape(m.onset(m.clip(("pancada_0039", "pancada_0040", "pancada_0039")[v % 3], 0, 0.25)), [(0, 1), (0.2, 0)]), -8, (200, 2000))
        d.put(0.04, m.shape(m.clip(SIGHS[v % 4], 0, 0.4), [(0, 0), (0.04, 1), (0.35, 0)]), -9, (150, 2200))
        return d.mix(0.4, 0.6, 100, glue=1.0, soften=2)
    if kind == "fan_warn":                                 # seis hastes abrem em leque: seis rangidos úmidos, um atrás do outro, e o ar que entra
        order = [0.0, 0.07, 0.15, 0.22, 0.31, 0.4]
        for k, t in enumerate(order):
            r = m.shape(m.clip(("rangido_0092", "rangido_0093", "rangido_0077")[(v + k) % 3], 0.04 * k, 0.26), [(0, 0), (0.05, 1), (0.24, 0)])
            d.put(t, r, -3 - 0.6 * k, (400, 3800), 0.15)
            d.put(t, m.shape(m.clip(WET[(v + k) % 5], 0, 0.25), [(0, 0), (0.01, 1), (0.2, 0)]), -6, (200, 3400))
        d.put(0, m.shape(m.clip("respiracao_0026", 0.0, 1.0), [(0, 0), (0.55, 1), (0.8, 0.5), (0.88, 0)]), -3, (160, 3500), 0.1)
        d.put(0.0, _rattle(ctx, (0.02, 0.2, 0.33), -12, 0.6), 0, (150, 2200))
        return d.mix(0.5, 0.5, 100, soften=2)
    if kind == "beam_charge":                              # o olho enche: respiração e vozes que crescem, ferro sob tensão; cala aos 1,55 s
        ls = [(0, 0), (0.4, 0.08), (0.85, 0.3), (1.15, 0.7), (1.36, 1), (1.52, 0)]
        voice = m.clip("canto_0029", 0.6 + 0.3 * v, 1.7)
        d.put(0, m.shape(voice, ls), -13, (90, 1500), 0.3)
        sh = m.stretch(m.clip(m.pick(ctx, SHADES), 0, 1.1), 1.5, ctx.rng, 0.1)
        d.put(0.0, _throat(m.shape(sh, ls), 0.3, 1.2), -3, (250, 4200), 0.3)
        sh3 = m.stretch(m.clip(SHADES[(v + 4) % 8], 0, 1.1), 1.5, ctx.rng, 0.1)
        d.put(0.0, m.shape(sh3, ls), -6, (400, 4800), 0.3)
        d.put(0.0, m.shape(m.stretch(m.clip("respiracao_0026", 0, 1.4), 1.15, ctx.rng), ls), -6, (200, 5200))
        d.put(0.0, m.shape(_strain(v, 0.5 * v, 1.6, 0.9), ls), -6, (250, 3000))
        r = _rattle(ctx, (0.3, 0.6, 0.8, 0.95, 1.07, 1.17, 1.27, 1.34), -9, 1.6)
        t = np.arange(len(r)) / SR
        d.put(0.0, r * np.clip(t / 1.34, 0, 1) ** 1.6 * (t < 1.5), 0, (150, 2400), 0.2)
        d.put(1.22, m.shape(m.clip(("sopro_0091", "sopro_0119")[v % 2], 0, 0.28), [(0, 0), (0.06, 1), (0.28, 0)]), -12, (1500, 6500), 0.1)      # a mira trava
        return d.mix(1.0, 0.6, 80, glue=0.6, soften=2)
    if kind == "beam_start":                               # o olho abre inteiro: voz larga de peito aberto, ar de golpe, sombras ao fundo
        name, _ = ROARS[(v + 2) % 5]
        x = _roar(name, 1.3, ctx, 0.08, 0.17, 0.85)
        x = m.shape(m.onset(x), [(0, 0.5), (0.012, 1), (0.3, 0.9), (0.8, 0.45), (1.1, 0)])
        d.put(0, _throat(x, 0.6, 1.5), 0, (120, 4200), 0.3)
        d.put(0, m.shape(m.clip(("sopro_0090", "sopro_0110")[v % 2], 0, 0.6), [(0, 0.3), (0.02, 1), (0.5, 0)]), -3, (140, 4800), 0.2)
        d.put(0.0, m.shape(m.onset(m.clip(("criatura_0208", "criatura_0204")[v % 2], 0, 0.7)), [(0, 1), (0.3, 0.6), (0.7, 0)]), -4, (300, 4600), 0.3)
        d.put(0.02, _mim(m.stretch(m.clip(m.pick(ctx, SHADES), 0, 1.0), 1.1, ctx.rng), x, 0.7), -7, (300, 4500), 0.4)
        d.put(0.0, m.shift(x, -3, ctx.rng), -8, (70, 320))
        d.put(0.0, _mim(m.loop_of(m.clip("respiracao_0013", 0.3, 3.0), 1.1, 0.3), x, 0.9), -12, (1000, 6500))
        return d.mix(1.2, 0.5, 90, glue=0.8, soften=2)
    if kind == "beam_loop":                                # olhar contínuo: textura de vozes e ar, sem nota; entra e sai macio para o seguinte sobrepor
        L = [(0, 0), (0.3, 1), (1.0, 1), (1.4, 0)]
        sh = m.loop_of(m.clip(SHADES[v % 8], 0, 1.0), 1.4, 0.3)
        sh2 = m.loop_of(m.clip(SHADES[(v + 3) % 8], 0, 1.0), 1.4, 0.3)
        d.put(0, m.shape(_throat(sh, 0.3, 1.0), L), 0, (180, 3600), 0.2)
        d.put(0, m.shape(sh2, L), -3, (300, 4800), 0.2)
        d.put(0, m.shape(m.loop_of(m.clip("respiracao_0013", 0.3 + v, 3.0), 1.4, 0.3), L), -9, (900, 6500))
        d.put(0.0, m.shape(_strain(v, 0.7 * v, 1.4, 0.0), L), -10, (300, 2800))
        return d.mix(0.8, 0.5, 100, soften=2)
    if kind == "beam_end":                                 # o ar sai e a pálpebra desce
        x = m.shape(m.clip(SIGHS[v % 4], 0, 1.2), [(0, 0), (0.05, 1), (0.5, 0.7), (1.0, 0)])
        d.put(0, m.shift(x, -3, ctx.rng), 0, (90, 2600), 0.3)
        d.put(0.0, _throat(m.shape(m.clip(m.pick(ctx, SHADES), 0.0, 0.8), [(0, 0), (0.06, 1), (0.5, 0.5), (0.8, 0)]), 0.0, 1.0), -7, (250, 3500), 0.2)
        d.put(0.35, _rattle(ctx, (0, 0.1, 0.24), -9, 0.6), 0, (140, 2200), 0.2)
        d.put(0.6, m.shape(m.clip(WET[v % 5], 0, 0.3), [(0, 0), (0.02, 1), (0.25, 0)]), -9, (200, 3000))
        return d.mix(0.9, 0.5, 70, soften=2)
    #  break_burst: o aro de ferro arrebenta, a carne rasga, a garganta se abre e fala ferida. Outra gravação que a do despertar:
    #  rugidos de boca aberta (médio cheio, 1,7 a 2,7 kHz), enquanto o despertar usa os de boca fechada (250 a 300 Hz)
    name = OPEN[(v + 1) % 4]
    x = _roar(name, 1.8, ctx, 0.07, 0.0, 0.8)
    x = m.shape(m.onset(x), [(0, 0.5), (0.01, 1), (0.45, 0.95), (1.2, 0.6), (1.9, 0)])
    d.put(0, _throat(x, 1.0, 1.7), 0, (150, 6500), 0.35)
    x2 = m.shift(_roar(ROARS[(v + 1) % 5][0], 1.7, ctx, 0.09, 0.15, 0.85), -3, ctx.rng)           # segunda voz, mais baixa: a garganta dobrada, mais ferida
    d.put(0.02, _throat(m.shape(x2, [(0, 0), (0.05, 1), (1.0, 0.7), (1.8, 0)]), 0.7, 1.5), -6, (80, 2600), 0.3)
    d.put(0.0, _mim(m.stretch(m.clip(m.pick(ctx, SHADES), 0, 1.2), 1.6, ctx.rng), x, 0.8), -6, (300, 5400), 0.4)
    d.put(0.0, m.shape(m.onset(m.clip("rasgo_0039", 0, 1.3)), [(0, 1), (0.5, 0.6), (1.2, 0)]), -5, (120, 4200), 0.2)     # carne que rasga
    for k, t in enumerate((0.0, 0.04, 0.09, 0.15, 0.22, 0.3, 0.42)):                                   # os arcos do aro: ferro que arrebenta, um atrás do outro
        h = _iron(m.decay(_hit(BARREL[(v + k) % 4], 2 * k + v), 0.3), 3600)
        d.put(t, m.punch(h, -3), -3 - 1.5 * k, (130, 3600), 0.3)
    d.put(0.05, m.decay(m.clip(("pedra_0017", "pedra_0013")[v % 2]), 0.5, 0.01), -9, (250, 5200), 0.3)
    d.put(0.5, m.decay(m.clip(("pedra_0010", "pedra_0009")[v % 2], 0.0, 0.7), 0.5, 0.02), -14, (250, 5000), 0.3)
    d.put(0.0, m.punch(m.decay(_hit("pancada_0099", 0), 0.4), -4), -9, (90, 800))
    d.put(0.0, _mim(m.loop_of(m.clip("respiracao_0013", 0.3, 3.0), 1.9, 0.3), x, 0.9), -12, (900, 6800))
    return d.mix(1.8, 0.6, 65, glue=0.9, soften=2)


#  para `lote conjunto`: despertar, raios, mordida, correntes, leque, feixe, quebra, dor, morte
_LUTA = [
    (0, "mob_crypt_watcher_stir", 1.6, 1.0, "minecraft:block.chain.break", 2.0, 0.5),
    (13, "mob_crypt_watcher_wake_eye", 1.6, 0.9, "minecraft:block.sculk_sensor.clicking", 1.6, 0.7),
    (17, "mob_crypt_watcher_wake_eye", 1.6, 0.95, "minecraft:block.sculk_sensor.clicking", 1.6, 0.79),
    (22, "mob_crypt_watcher_wake_eye", 1.6, 1.0, "minecraft:block.sculk_sensor.clicking", 1.6, 0.88),
    (27, "mob_crypt_watcher_wake_eye", 1.6, 1.0, "minecraft:block.sculk_sensor.clicking", 1.6, 0.97),
    (31, "mob_crypt_watcher_wake_eye", 1.6, 1.05, "minecraft:block.sculk_sensor.clicking", 1.6, 1.06),
    (36, "mob_crypt_watcher_wake_eye", 1.6, 1.1, "minecraft:block.sculk_sensor.clicking", 1.6, 1.15),
    (53, "mob_crypt_watcher_wake_roar", 2.5, 1.0, "minecraft:entity.warden.roar", 4.0, 1.15),
    #  raio Ferir: aviso, travar, disparo
    (120, "mob_crypt_watcher_aim_wound", 1.4, 1.0, "minecraft:block.respawn_anchor.charge", 1.4, 1.35),
    (129, "mob_crypt_watcher_lock", 1.4, 1.0, "minecraft:block.note_block.hat", 1.4, 0.7),
    (135, "mob_crypt_watcher_fire", 1.2, 1.0, "minecraft:entity.shulker.shoot", 1.2, 1.5),
    #  Peso, Murchar, Repelir
    (180, "mob_crypt_watcher_aim_weight", 1.6, 1.0, "minecraft:block.beacon.deactivate", 1.6, 0.6),
    (189, "mob_crypt_watcher_lock", 1.4, 1.0, "minecraft:block.note_block.hat", 1.4, 0.7),
    (195, "mob_crypt_watcher_fire", 1.2, 1.0, "minecraft:entity.shulker.shoot", 1.2, 0.7),
    (240, "mob_crypt_watcher_aim_wither", 1.4, 1.0, "minecraft:entity.evoker.prepare_attack", 1.4, 0.65),
    (249, "mob_crypt_watcher_lock", 1.4, 1.0, "minecraft:block.note_block.hat", 1.4, 0.7),
    (255, "mob_crypt_watcher_fire", 1.2, 1.0, "minecraft:entity.shulker.shoot", 1.2, 0.9),
    (300, "mob_crypt_watcher_aim_repel", 1.8, 1.0, "minecraft:block.amethyst_block.resonate", 1.8, 1.7),
    (309, "mob_crypt_watcher_lock", 1.4, 1.0, "minecraft:block.note_block.hat", 1.4, 0.7),
    (315, "mob_crypt_watcher_fire", 1.2, 1.0, "minecraft:entity.shulker.shoot", 1.2, 1.9),
    #  mordida e correntes
    (360, "mob_crypt_watcher_bite_warn", 1.4, 1.0, "minecraft:entity.hoglin.angry", 1.4, 0.65),
    (376, "mob_crypt_watcher_bite", 1.4, 1.0, "minecraft:entity.evoker_fangs.attack", 1.4, 0.8),
    (430, "mob_crypt_watcher_lash_warn", 1.8, 1.0, "minecraft:block.chain.place", 1.8, 0.55),
    (448, "mob_crypt_watcher_lash_swing", 1.4, 1.0, "minecraft:block.anvil.land", 0.6, 1.5),
    (448, "mob_crypt_watcher_lash_hit", 1.2, 1.0, None, 1.0, 1.0),
    #  leque
    (500, "mob_crypt_watcher_fan_warn", 1.6, 1.0, "minecraft:entity.evoker.prepare_summon", 1.6, 0.7),
    (509, "mob_crypt_watcher_aim_weight", 1.6, 1.0, "minecraft:block.beacon.deactivate", 1.6, 0.6),
    (524, "mob_crypt_watcher_fire", 1.2, 1.0, "minecraft:entity.shulker.shoot", 1.2, 0.7),
    (534, "mob_crypt_watcher_fire", 1.2, 1.0, "minecraft:entity.shulker.shoot", 1.2, 1.5),
    #  feixe
    (600, "mob_crypt_watcher_beam_charge", 3.0, 1.0, "minecraft:entity.warden.sonic_charge", 3.0, 0.75),
    (632, "mob_crypt_watcher_beam_start", 3.0, 1.0, "minecraft:entity.warden.sonic_boom", 3.0, 0.8),
    (632, "mob_crypt_watcher_beam_loop", 3.0, 1.0, "minecraft:block.beacon.ambient", 3.0, 0.5),
    (652, "mob_crypt_watcher_beam_loop", 3.0, 1.0, "minecraft:block.beacon.ambient", 3.0, 0.5),
    (672, "mob_crypt_watcher_beam_loop", 3.0, 1.0, "minecraft:block.beacon.ambient", 3.0, 0.5),
    (692, "mob_crypt_watcher_beam_end", 2.0, 1.0, "minecraft:block.beacon.deactivate", 2.0, 0.8),
    #  dor, quebra de fase, morte
    (760, "mob_crypt_watcher_hurt", 1.2, 1.0, None, 1.0, 1.0),
    (800, "mob_crypt_watcher_stir", 2.0, 1.0, "minecraft:entity.warden.heartbeat", 3.0, 0.6),
    (830, "mob_crypt_watcher_break_burst", 3.0, 1.0, "minecraft:entity.warden.roar", 4.0, 1.25),
    (920, "mob_crypt_watcher_death", 2.0, 1.0, None, 1.0, 1.0),
]
SEQUENCIA = [(0, "mob_crypt_watcher_ambient", 0.5, 1.0, None, 1.0, 1.0)] + [(r[0] + 60, *r[1:]) for r in _LUTA]

