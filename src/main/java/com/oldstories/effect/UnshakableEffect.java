package com.oldstories.effect;

import net.minecraft.world.effect.MobEffect;
import net.minecraft.world.effect.MobEffectCategory;

/** Inabalável (Guerreiro): nada atordoa, empurra nem deixa lento. A conta é do {@code combat.melee.WarriorStates}; o efeito dá o ícone e o visual do corpo. */
public class UnshakableEffect extends MobEffect {
    public UnshakableEffect() {
        super(MobEffectCategory.BENEFICIAL, 0xC8703A);
    }
}
