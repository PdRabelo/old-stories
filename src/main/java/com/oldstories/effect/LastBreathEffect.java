package com.oldstories.effect;

import net.minecraft.world.effect.MobEffect;
import net.minecraft.world.effect.MobEffectCategory;

/** Último Suspiro (Guerreiro): a vida não cai abaixo de 1. A conta é do {@code combat.melee.WarriorStates}; o efeito dá o ícone e o visual do corpo. */
public class LastBreathEffect extends MobEffect {
    public LastBreathEffect() {
        super(MobEffectCategory.BENEFICIAL, 0x3A3338);
    }
}
