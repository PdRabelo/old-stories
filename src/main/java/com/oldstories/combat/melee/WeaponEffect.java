package com.oldstories.combat.melee;

import java.util.List;

import com.mojang.serialization.Codec;
import com.mojang.serialization.DataResult;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import com.oldstories.player.CharacterStats;

/**
 * O efeito ao acertar de uma família de arma (docs/COMBATE_CORPO_A_CORPO.md seção 6). A chance soma a base daqui, o
 * {@code effect_chance} do personagem (SOR) e o {@code effect.bonus} do golpe.
 *
 * <ul>
 * <li>{@code bleed}: {@code percent}% do dano do golpe em {@code ticks}; acumula até {@code max_stacks} (1 = renova).
 * <li>{@code stun}: {@code ticks} parado, sem atacar (retornos decrescentes e porte do mob em cima).
 * <li>{@code knockdown}: empurrão de {@code distance} blocos; mob pequeno cai ({@code ticks} atordoado).
 * <li>{@code pierce}: o golpe ignora {@code percent}% da defesa do alvo (sempre).
 * <li>{@code crit}: {@code percent} de chance de crítico a mais com a arma (sempre; a adaga).
 * <li>{@code armor_crack}: −{@code percent}% de defesa por acúmulo, por {@code ticks}, até {@code max_stacks}.
 * </ul>
 */
public record WeaponEffect(String type, float chance, int ticks, float percent, int maxStacks, float distance) {

    public static final List<String> TYPES = List.of("bleed", "stun", "knockdown", "pierce", "crit", "armor_crack");

    public static final Codec<WeaponEffect> CODEC = RecordCodecBuilder.<WeaponEffect>create(i -> i.group(
            Codec.STRING.fieldOf("type").forGetter(WeaponEffect::type),
            Codec.floatRange(0F, 100F).optionalFieldOf("chance", 0F).forGetter(WeaponEffect::chance),
            Codec.intRange(0, 1200).optionalFieldOf("ticks", 0).forGetter(WeaponEffect::ticks),
            Codec.floatRange(0F, 100F).optionalFieldOf("percent", 0F).forGetter(WeaponEffect::percent),
            Codec.intRange(1, 20).optionalFieldOf("max_stacks", 1).forGetter(WeaponEffect::maxStacks),
            Codec.floatRange(0F, 8F).optionalFieldOf("distance", 0F).forGetter(WeaponEffect::distance)
    ).apply(i, WeaponEffect::new)).validate(e -> TYPES.contains(e.type) ? DataResult.success(e)
            : DataResult.error(() -> "efeito de arma \"" + e.type + "\" (use " + String.join(", ", TYPES) + ")"));

    /**
     * O efeito com o que o personagem soma nele para esta família (o rank 5 das maestrias, docs/CLASSE_GUERREIRO.md 4):
     * {@code effect_chance_<família>} e {@code effect_percent_<família>} em pontos, {@code effect_ticks_<família>},
     * {@code effect_stacks_<família>} (acúmulos a mais no teto) e {@code effect_distance_<família>} (% do empurrão).
     */
    public WeaponEffect boosted(CharacterStats stats, String family) {
        return new WeaponEffect(type, chance + stats.get("effect_chance_" + family),
                ticks + Math.round(stats.get("effect_ticks_" + family)),
                percent + stats.get("effect_percent_" + family),
                maxStacks + Math.round(stats.get("effect_stacks_" + family)),
                distance * (1F + stats.get("effect_distance_" + family) / 100F));
    }

    /** Efeitos que valem em todo golpe, sem sorteio (perfurar, o crítico da adaga). */
    public boolean always() {
        return type.equals("pierce") || type.equals("crit");
    }
}
