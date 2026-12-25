package com.oldstories.spell;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;

/**
 * Custo de uma skill: { "mana": 90, "stamina": 0, "health_percent": 6, "refund_on_kill": true }. A vida é % da máxima e sai no
 * começo do preparo ({@link HealthCost}); mana e stamina, quando a skill sai.
 */
public record SkillCost(float mana, float stamina, float healthPercent, boolean refundOnKill) {
    public SkillCost(float mana, float stamina) {
        this(mana, stamina, 0F, false);
    }

    public static final SkillCost NONE = new SkillCost(0, 0);

    public static final Codec<SkillCost> CODEC = RecordCodecBuilder.create(instance -> instance.group(
            Codec.floatRange(0, 100_000).optionalFieldOf("mana", 0F).forGetter(SkillCost::mana),
            Codec.floatRange(0, 100_000).optionalFieldOf("stamina", 0F).forGetter(SkillCost::stamina),
            Codec.floatRange(0, 100).optionalFieldOf("health_percent", 0F).forGetter(SkillCost::healthPercent),
            Codec.BOOL.optionalFieldOf("refund_on_kill", false).forGetter(SkillCost::refundOnKill)
    ).apply(instance, SkillCost::new));
}
