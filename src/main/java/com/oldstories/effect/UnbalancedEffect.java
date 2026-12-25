package com.oldstories.effect;

import net.minecraft.world.effect.MobEffect;
import net.minecraft.world.effect.MobEffectCategory;

/**
 * Desequilibrado: fora do eixo. Não prende nem enfraquece; o próximo arremate ({@code combat.melee.Openings}) dói mais e
 * gasta o estado. A marca no corpo é do cliente ({@code status_fx/unbalanced.json}, tag {@code #oldstories:visual}).
 */
public class UnbalancedEffect extends MobEffect {
    public UnbalancedEffect() {
        super(MobEffectCategory.HARMFUL, 0xE8B04A);
    }
}
