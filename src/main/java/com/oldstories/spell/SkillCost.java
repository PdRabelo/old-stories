package com.oldstories.spell;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;

/** Custo de uma skill: { "mana": 90, "stamina": 0 }. */
public record SkillCost(float mana, float stamina) {
    public static final SkillCost NONE = new SkillCost(0, 0);

    public static final Codec<SkillCost> CODEC = RecordCodecBuilder.create(instance -> instance.group(
            Codec.floatRange(0, 100_000).optionalFieldOf("mana", 0F).forGetter(SkillCost::mana),
            Codec.floatRange(0, 100_000).optionalFieldOf("stamina", 0F).forGetter(SkillCost::stamina)
    ).apply(instance, SkillCost::new));
}
