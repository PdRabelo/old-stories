package com.oldstories.spell;

import java.util.Map;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;

/**
 * Número que cresce com os atributos do conjurador:
 * <pre>{ "power": 60 }</pre>
 * = 60% do Poder Mágico ({@code magic_power}, docs/CLASSES_MAGO.md seção 3): a forma das skills de jogador.
 * <pre>{ "base": 6, "per": { "int": 1.4, "level": 0.5 } }</pre>
 * = 6 + 1,4 × INT + 0,5 × nível. Os nomes são os de {@link Caster#stat}. As formas somam. Aceita também o
 * {@code "per_int"} das skills antigas e um número solto ({@code "amount": 4}).
 */
public record Amount(float base, Map<String, Float> per, float perInt, float power) {

    private static final Codec<Amount> FULL_CODEC = RecordCodecBuilder.create(instance -> instance.group(
            Codec.FLOAT.optionalFieldOf("base", 0F).forGetter(Amount::base),
            Codec.unboundedMap(Codec.STRING, Codec.FLOAT).optionalFieldOf("per", Map.of()).forGetter(Amount::per),
            Codec.FLOAT.optionalFieldOf("per_int", 0F).forGetter(Amount::perInt),
            Codec.FLOAT.optionalFieldOf("power", 0F).forGetter(Amount::power)
    ).apply(instance, Amount::new));

    public static final Codec<Amount> CODEC = Codec.withAlternative(FULL_CODEC,
            Codec.FLOAT.xmap(Amount::fixed, Amount::base));

    public static Amount fixed(float value) {
        return new Amount(value, Map.of(), 0F, 0F);
    }

    public float value(Caster caster) {
        float v = base + perInt * caster.stat("int");
        if (power != 0) {
            v += power / 100F * caster.stat("magic_power");
        }
        for (Map.Entry<String, Float> entry : per.entrySet()) {
            v += entry.getValue() * caster.stat(entry.getKey());
        }
        return v;
    }
}
