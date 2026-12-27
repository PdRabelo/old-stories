"""Receita `fallen_champion`: a voz, a armadura e os gestos do Campeão Caído (`mob_fallen_champion_*`).

Identidade: um homem nobre e treinado. Voz contida (gemido curto, nunca urro), cota e pano que respondem ao corpo, aço de verdade. Nada de tom que
desliza nem de sino. O ar que junta na lâmina é de `champion_wind`, o chão que treme é de `champion_quake`, e as viradas de fase e o fim são de
`champion_rites`."""
from __future__ import annotations

from .. import material as m
from ..recipes import recipe
from .campeao import peaked, take

_K = {"hurt": 0.4, "death": 2.2, "wake": 1.0, "draw": 0.8, "salute": 0.5, "guard": 0.4, "guard_break": 1.0,
      "leap": 0.45, "hop": 0.35}

#  as quatro são da mesma pessoa. As de antes (0056, 0057, 0063), graves e filtradas, liam como pigarro
GRUNT = ("criatura_0121", "criatura_0054", "criatura_0122", "criatura_0124")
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
        d.put(0, _voice(ctx, GRUNT[v % 4], (-1, -1.5, -1, -2)[v % 4], 0.4), 0, (110, 6500), 0.08)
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
        d.put(0, peaked(take("ferramenta_0058", 0.3, 0.6), 0.22, 0.42), 0, (250, 4500), 0.15)                       # sem pedra batendo: soava a bloco quebrando
        d.put(0, peaked(take("madeira_0135", 0.2, 0.6), 0.2, 0.4), -4, (120, 1800), 0.1)
        d.put(0.2, take("espada_0025", 0.0, 0.6), -4, (900, 8000), 0.25)
        d.put(0.18, m.decay(take("sopro_0036"), 0.35), -2, (200, 2500))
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
    if kind == "leap":                                      # impulso: a bota empurra o chão, a cota e o ar. Sem voz: curta, ela lia como pigarro
        d.put(0, m.decay(take(("passos_0191", "pancada_0030", "passos_0191")[v % 3]), 0.16), -3, (80, 2500))
        d.put(0, m.decay(take(ARMOR[v % 3]), 0.2), -7, (500, 5000))
        d.put(0, m.decay(take(CLOTH[v % 3]), 0.2), -8, (150, 1800))
        d.put(0, peaked(take(("sopro_0036", "sopro_0106", "sopro_0131")[v % 3]), 0.12, 0.44), 0, (180, 4000), 0.1)
        return d.mix(0.45, 0.6, 80, soften=2)
    #  hop: bota armada na pedra
    d.put(0, m.decay(m.shift(take(("passos_0191", "pancada_0030", "passos_0191", "pancada_0049")[v % 4]), (0.0, -1.0, -3.5, 1.5)[v % 4], ctx.rng), 0.18), 0, (100, 2500), 0.1)
    d.put(0, m.decay(take(("pedra_0004", "pedra_0009", "pedra_0008", "pedra_0016")[v % 4]), 0.14), -5, (300, 4000))
    d.put(0.012, m.decay(armor, 0.16), -9, (900, 5500))
    return d.mix(0.3, 0.6, 85, glue=1.6, soften=3)


#  os gestos dele na ordem da luta: despertar, golpes e guarda, o fim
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
    (545, "mob_fallen_champion_death", 1.5, 1.0, "minecraft:entity.player.death", 1.0, 0.7),
]
