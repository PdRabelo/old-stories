package com.oldstories.skill;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import com.oldstories.player.PlayerStats;
import com.oldstories.player.RpgAttribute;
import com.oldstories.player.StatFormulas;

/** Valor que cresce com a Inteligência: { "base": 5, "per_int": 1.0 } → 5 + 1 × INT. */
public record Scaling(float base, float perInt) {
    public static final Codec<Scaling> CODEC = RecordCodecBuilder.create(instance -> instance.group(
            Codec.FLOAT.fieldOf("base").forGetter(Scaling::base),
            Codec.FLOAT.optionalFieldOf("per_int", 0F).forGetter(Scaling::perInt)
    ).apply(instance, Scaling::new));

    public float value(PlayerStats stats) {
        return StatFormulas.magicDamage(base, perInt, stats.getAttribute(RpgAttribute.INTELLIGENCE));
    }
}
