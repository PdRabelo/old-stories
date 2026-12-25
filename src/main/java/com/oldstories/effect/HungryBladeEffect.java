package com.oldstories.effect;

import net.minecraft.world.effect.MobEffect;
import net.minecraft.world.effect.MobEffectCategory;

/** Lâmina Faminta (Guerreiro): os golpes devolvem vida. A conta é do {@code combat.melee.WarriorStates}; o efeito dá o ícone e o visual do corpo. */
public class HungryBladeEffect extends MobEffect {
    public HungryBladeEffect() {
        super(MobEffectCategory.BENEFICIAL, 0x9E1B1B);
    }
}
