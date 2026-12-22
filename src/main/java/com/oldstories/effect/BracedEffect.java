package com.oldstories.effect;

import net.minecraft.world.effect.MobEffect;
import net.minecraft.world.effect.MobEffectCategory;

/** Firme (Brado do Guerreiro): toma menos dano. Quanto menos é do {@code spell.Taunts}, na conta do {@code DamagePipeline}. */
public class BracedEffect extends MobEffect {
    public BracedEffect() {
        super(MobEffectCategory.BENEFICIAL, 0xCED4DC);
    }
}
