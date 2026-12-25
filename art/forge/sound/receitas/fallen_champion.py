"""Receita `fallen_champion`: a voz, a armadura e os gestos do Campeão Caído (`mob_fallen_champion_*`).

Identidade: um homem nobre e treinado. Voz contida (gemido curto de boca quase fechada, nunca urro), cota e pano que respondem ao
corpo, aço de verdade, pedra quando a espada a toca. O Eco entra depois: sussurro ao contrário e vidro, só na possessão, no vazio e
no fim, quando o corpo passa a ser dos dois. Nada de tom que desliza nem de sino."""
from __future__ import annotations

from .. import material as m
from ..recipes import recipe
from .campeao import WHISPER, peaked, rev, rising, seg, steady, take

_K = {"hurt": 0.4, "death": 2.2, "wake": 1.0, "draw": 0.8, "salute": 0.5, "guard": 0.4, "guard_break": 1.0,
      "wind_warn": 0.58, "fissure_warn": 0.63, "leap": 0.45, "hop": 0.35, "possession": 2.4, "possess_snap": 1.6,
      "void_fall": 1.8, "void_cry": 1.4, "shade_torn": 1.3, "kneel": 2.8}

GRUNT = ("criatura_0056", "criatura_0057", "criatura_0063", "criatura_0055")
ARMOR = ("metal_0093", "metal_0094", "metal_0092", "metal_0093")
CLOTH = ("objeto_0033", "objeto_0034", "objeto_0033", "objeto_0034")


def _voice(ctx, name, semis, seconds):
    return m.fade(m.shift(take(name), semis, ctx.rng)[:int(seconds * 44100)], seconds * 0.35)


@recipe("fallen_champion", {k: ("impact", s, False) for k, s in _K.items()})
def fallen_champion(ctx, kind="hurt"):
    """Voz, armadura e gestos do Campeão."""
    v, d = ctx.seed % 1000, m.Desk(ctx)
    armor, cloth = take(ARMOR[v % 4]), take(CLOTH[v % 4])
    if kind == "hurt":
        d.put(0, _voice(ctx, GRUNT[v % 4], (-2, -2.5, -1.5, -3)[v % 4], 0.36), 0, (150, 3500), 0.08)
        d.put(0, m.decay(armor, 0.18), -9, (600, 5000))
        d.put(0, m.decay(cloth, 0.14), -10, (120, 900))
        return d.mix(0.4, 0.6, 90, glue=1.4, soften=3)
    if kind == "death":                                     # o gemido, o ar que sai, a armadura que cede
        d.put(0, _voice(ctx, GRUNT[(v + 1) % 4], -3, 0.7), 0, (130, 3500), 0.2)
        d.put(0.55, take(("respiracao_0057", "respiracao_0058")[v % 2], 0.0, 1.2), -5, (150, 4000), 0.2)
        d.put(0.9, m.decay(take("metal_0093"), 0.4), -7, (300, 5000), 0.2)
        d.put(1.0, m.decay(take("pancada_0014"), 0.3), -5, (60, 700), 0.15)
        d.put(1.25, m.decay(take("metal_0094"), 0.35), -12, (500, 6000), 0.25)
        return d.mix(1.0, 0.7, 70, soften=3)
    if kind == "wake":                                      # couro e cota se mexendo, o primeiro fôlego
        d.put(0, m.decay(take("objeto_0034"), 0.35), 0, (100, 1600), 0.15)
        d.put(0.1, m.decay(take("metal_0094"), 0.3), -12, (400, 2800), 0.2)
        d.put(0.2, take("respiracao_0039", 0.0, 0.7), -4, (150, 1800), 0.15)
        d.put(0.5, m.decay(take("objeto_0033"), 0.25), -7, (150, 3000), 0.15)
        return d.mix(0.9, 0.6, 80, soften=6)
    if kind == "draw":                                      # a espada sai da pedra: raspa e canta curto
        d.put(0, m.decay(take("talher_0093"), 0.4), -5, (700, 6000), 0.15)
        d.put(0, m.decay(take("pedra_0012"), 0.25), -5, (150, 2000), 0.1)
        d.put(0.12, take("espada_0025", 0.0, 0.6), 0, (900, 9000), 0.2)
        d.put(0.12, m.decay(take("sopro_0036"), 0.3), -9, (300, 2500))
        return d.mix(1.0, 0.7, 110, soften=6)
    if kind == "salute":                                    # a lâmina sobe num golpe de ar limpo
        d.put(0, peaked(take("espada_0004"), 0.09, 0.45), 0, (1500, 8000), 0.2)
        d.put(0, peaked(take("sopro_0029"), 0.09, 0.4), -4, (250, 1800), 0.1)
        d.put(0.02, m.decay(take("metal_0097"), 0.25), -11, (1500, 6000), 0.25)
        return d.mix(0.7, 0.6, 150, soften=3)
    if kind == "guard":                                     # a lâmina se põe na frente: raspar curto e assentar
        d.put(0, take(("espada_0026", "espada_0028")[v % 2], 0.0, 0.3), -2, (900, 6500), 0.1)
        d.put(0.04, m.decay(take(ARMOR[v % 4]), 0.16), -3, (300, 3500))
        d.put(0.05, m.decay(take(CLOTH[v % 4]), 0.14), -5, (100, 900))
        return d.mix(0.3, 0.5, 120, glue=1.6, soften=4)
    if kind == "guard_break":                               # a guarda se abre: choque, bigorna, o homem, a cota
        d.put(0, m.punch(m.decay(take("espada_0011"), 0.6), -3), 0, (600, 7000), 0.25)
        d.put(0, m.decay(take("bigorna_0004"), 0.2), -6, (400, 3000), 0.15)
        d.put(0, m.decay(take(("pancada_0013", "pancada_0006")[v % 2]), 0.25), -2, (80, 900))
        d.put(0.07, _voice(ctx, GRUNT[(v + 2) % 4], -2, 0.45), -3, (150, 3500), 0.15)
        d.put(0.16, m.decay(take("metal_0093"), 0.4), -8, (500, 5000), 0.2)
        return d.mix(1.0, 0.7, 70, glue=2.0, soften=4)
    if kind == "wind_warn":                                 # o ar juntando na lâmina; corta seco antes do leque
        d.put(0, rising(rev(take(("sopro_0032", "sopro_0038", "sopro_0028")[v % 3]), 0.58), 0.58, 1.6), 0, (200, 2500), 0.1)
        air = steady(("vento_0066", "vento_0075", "vento_0069")[v % 3], 0.58) if v % 3 < 2 else seg("vento_0069", 0.3, 0.58)
        d.put(0, rising(rev(air), 0.58, 2.0), -3, (500, 4500))
        d.put(0, rising(rev(take("espada_0027"), 0.4), 0.58, 3.0), -10, (2000, 8000))
        d.put(0, m.decay(take(CLOTH[v % 3]), 0.2), -13, (120, 1200))
        return d.mix(0.58, 0.6, 100, soften=3)
    if kind == "fissure_warn":                              # a ponta arranca na pedra e o braço carrega
        d.put(0, m.decay(take(("talher_0093", "talher_0094")[v % 2]), 0.3), -3, (700, 5000), 0.1)
        d.put(0, m.decay(take(("pedra_0012", "pedra_0009")[v % 2]), 0.25), -3, (120, 2000), 0.1)
        d.put(0.08, rising(take(("ferramenta_0058", "ferramenta_0059")[v % 2], 0.0, 0.7), 0.55, 1.6), 0, (400, 4500))
        d.put(0.08, rising(rev(take("sopro_0021"), 0.55), 0.55, 2.0), -4, (150, 1500))
        return d.mix(0.63, 0.6, 90, soften=4)
    if kind == "leap":                                      # impulso: grunhido curto, cota, o ar
        d.put(0, _voice(ctx, GRUNT[(v + 3) % 4], -2, 0.25), -4, (200, 3000))
        d.put(0, m.decay(take(ARMOR[v % 3]), 0.18), -6, (500, 5000))
        d.put(0, peaked(take(("sopro_0027", "sopro_0036", "sopro_0032")[v % 3]), 0.14, 0.42), 0, (200, 2200), 0.1)
        return d.mix(0.45, 0.6, 100, soften=3)
    if kind == "hop":                                       # bota armada na pedra
        d.put(0, m.decay(m.shift(take(("passos_0191", "pancada_0030", "passos_0191", "pancada_0049")[v % 4]), (0.0, -1.0, -3.5, 1.5)[v % 4], ctx.rng), 0.18), 0, (100, 2500), 0.1)
        d.put(0, m.decay(take(("pedra_0004", "pedra_0009", "pedra_0008", "pedra_0016")[v % 4]), 0.14), -5, (300, 4000))
        d.put(0.012, m.decay(armor, 0.16), -9, (900, 5500))
        return d.mix(0.3, 0.6, 85, glue=1.6, soften=3)
    if kind == "possession":                                # as bocas entram no peito dele; para seco antes do estalo
        for i, (name, at, db, band) in enumerate((("sussurro_0009", 0.8, -3, (400, 3200)), ("sussurro_0018", 1.4, -5, (600, 3600)),
                                                 ("sussurro_0010", 1.2, -3, (200, 2500)))):
            d.put(0.15 * i, rising(m.reverse(seg(name, at, 2.3, 0.1)), 2.3 - 0.15 * i, 1.4, 0.02), db, band, 0.15)
        d.put(0, m.decay(take("objeto_0034"), 0.3), -6, (120, 1400))
        d.put(0.2, _voice(ctx, "criatura_0063", -4, 0.8), -3, (120, 2500), 0.3)
        d.put(0.9, rising(take("respiracao_0039", 0.0, 1.4), 1.3, 1.2, 0.02), -4, (200, 3500))
        d.put(1.2, rising(rev(take("vidro_0044"), 1.1), 1.1, 2.2, 0.01), -9, (2500, 8000))
        for i, t in enumerate((1.1, 1.55, 1.85, 2.05)):
            d.put(t, m.decay(take(("metal_0093", "metal_0094")[i % 2]), 0.14), -13 + 2 * i, (600, 5000))
        return d.mix(2.4, 0.6, 90, soften=7)
    if kind == "possess_snap":                              # o corpo é tomado: estalo, o baque, as bocas soltam
        d.put(0, m.punch(m.decay(take("racha_0032"), 0.5), 2), -2, (200, 6000), 0.15)
        d.put(0, m.decay(take("pancada_0014"), 0.45), 0, (50, 600))
        d.put(0, m.decay(take("vidro_0016"), 0.6), -7, (1500, 9000), 0.25)
        d.put(0.02, m.decay(take("rasgo_0039"), 0.6), -4, (300, 4000), 0.2)
        for i, name in enumerate(("sussurro_0011", "sussurro_0012")):
            d.put(0.05 * i, m.decay(m.reverse(seg(name, 0.5 + i, 1.4, 0.3)), 1.1), -6, (500, 6000), 0.4)
        return d.mix(1.6, 0.7, 70, glue=1.8, soften=3)
    if kind == "void_fall":                                 # o ar some, o corpo cai, o vidro por cima
        d.put(0, m.decay(take("pancada_0014"), 0.5), 0, (45, 500))
        d.put(0, m.decay(take("pancada_0006"), 0.3), -3, (150, 1500))
        d.put(0, m.decay(rev(take("vidro_0030"), 0.9), 1.0), -10, (1200, 7000), 0.3)
        d.put(0.05, m.decay(steady("vento_0075", 1.7), 1.3), -5, (150, 1800), 0.3)
        d.put(0.3, m.reverse(seg("sussurro_0015", 1.2, 1.3, 0.5)), -9, (600, 5000), 0.4)
        return d.mix(1.8, 0.8, 60, glue=1.4, soften=3)
    if kind == "void_cry":                                  # o homem, por um instante, sozinho
        d.put(0, m.fade(m.shift(take("grito_0039", 0.0, 1.1), -3, ctx.rng), 0.5), 0, (150, 3000), 0.35)
        d.put(0.1, seg("respiracao_0057", 0.1, 1.0, 0.3), -8, (200, 3000), 0.3)
        d.put(0, rising(rev(take(WHISPER[1]), 0.5), 0.5, 1.5), -13, (1500, 7000), 0.3)
        return d.mix(1.4, 0.7, 90, soften=3)
    if kind == "shade_torn":                                # a sombra é arrancada: grito sem voz, ar rasgando
        d.put(0, m.decay(take("rasgo_0039"), 0.8), 0, (500, 6000), 0.3)
        d.put(0, m.decay(take("sopro_0163"), 0.6), -1, (200, 2500), 0.3)
        d.put(0.05, rising(rev(take(WHISPER[0]), 0.7), 0.7, 1.3), -4, (900, 7000), 0.4)
        d.put(0.7, m.decay(m.reverse(seg("sussurro_0012", 2.1, 0.6, 0.25)), 0.5), -8, (600, 5000), 0.5)
        return d.mix(1.3, 0.8, 100, soften=4)
    #  ajoelha: dois passos, a espada fincada, os joelhos
    d.put(0.1, m.decay(take("passos_0191"), 0.2), -7, (100, 2500), 0.2)
    d.put(0.1, m.decay(take("metal_0094"), 0.2), -13, (900, 5500), 0.2)
    d.put(0.5, m.decay(take("pancada_0030"), 0.2), -7, (100, 2000), 0.2)
    d.put(1.48, m.decay(take("talher_0082"), 0.25), 0, (1200, 6000), 0.25)
    d.put(1.5, m.decay(take("pedra_0012"), 0.35), 1, (150, 2500), 0.25)
    d.put(2.3, m.decay(take("pancada_0014"), 0.25), -2, (60, 600), 0.2)
    d.put(2.32, m.decay(take("metal_0093"), 0.45), -5, (400, 5000), 0.3)
    d.put(1.7, seg("respiracao_0058", 0.0, 0.8, 0.3), -9, (200, 3000), 0.2)
    return d.mix(2.8, 0.7, 70, soften=3)


#  os gestos dele na ordem da luta: despertar, golpes e guarda, as duas trocas de fase, o fim
SEQUENCIA = [
    (0, "mob_fallen_champion_wake", 1.0, 1.0, "minecraft:block.grindstone.use", 1.2, 0.6),
    (22, "mob_fallen_champion_draw", 1.0, 1.0, "minecraft:item.armor.equip_iron", 1.5, 0.8),
    (32, "mob_fallen_champion_salute", 1.0, 1.0, "minecraft:entity.player.attack.strong", 1.0, 1.6),
    (60, "mob_fallen_champion_guard", 1.0, 1.0, "minecraft:block.anvil.place", 0.6, 2.0),
    (80, "mob_fallen_champion_guard_break", 1.0, 1.0, "minecraft:item.shield.break", 1.2, 0.7),
    (105, "mob_fallen_champion_hurt", 1.0, 1.0, "minecraft:entity.player.hurt", 1.0, 0.8),
    (125, "mob_fallen_champion_wind_warn", 1.5, 1.0, "minecraft:entity.breeze.charge", 1.6, 0.9),
    (160, "mob_fallen_champion_fissure_warn", 1.5, 1.0, "minecraft:block.deepslate.break", 1.6, 0.5),
    (195, "mob_fallen_champion_leap", 1.5, 1.0, "minecraft:entity.player.attack.sweep", 1.0, 0.6),
    (230, "mob_fallen_champion_hop", 1.5, 1.0, "minecraft:block.stone.step", 1.6, 0.75),
    (245, "mob_fallen_champion_hop", 1.5, 1.0, "minecraft:block.stone.step", 1.6, 0.75),
    (270, "mob_fallen_champion_possession", 2.0, 1.0, "minecraft:ambient.soul_sand_valley.mood", 2.0, 0.8),
    (320, "mob_fallen_champion_possess_snap", 2.0, 1.0, "minecraft:entity.warden.roar", 2.0, 1.4),
    (320, "mob_fallen_champion_possess_snap", 0.0, 1.0, "minecraft:entity.wither.spawn", 0.8, 1.6),
    (370, "mob_fallen_champion_void_fall", 2.0, 1.0, "minecraft:entity.warden.sonic_boom", 1.0, 0.6),
    (404, "mob_fallen_champion_void_cry", 2.0, 1.0, "minecraft:entity.player.hurt", 1.0, 0.6),
    (440, "mob_fallen_champion_shade_torn", 0.7, 1.0, "minecraft:entity.warden.sonic_boom", 0.7, 0.5),
    (480, "mob_fallen_champion_kneel", 1.5, 1.0, None, 1.0, 1.0),
    (545, "mob_fallen_champion_death", 1.5, 1.0, "minecraft:entity.player.death", 1.0, 0.7),
]
