package com.oldstories.effect;

import com.oldstories.player.CombatRules;

import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.effect.MobEffect;
import net.minecraft.world.effect.MobEffectCategory;
import net.minecraft.world.entity.LivingEntity;

/**
 * Restauração: a poção de cura devolvendo a vida aos poucos (docs/BALANCO_COMBATE.md 8). O nível é a força da poção; quanto
 * ela devolve e em quanto tempo é da regra ({@code combat/default.json}, {@code potion}).
 */
public class MendingEffect extends MobEffect {
    /** De quantos em quantos ticks a vida sobe. */
    private static final int INTERVAL = 5;

    public MendingEffect() {
        super(MobEffectCategory.BENEFICIAL, 0xD8434A);
    }

    @Override
    public boolean shouldApplyEffectTickThisTick(int duration, int amplifier) {
        return duration % INTERVAL == 0;
    }

    @Override
    public boolean applyEffectTick(LivingEntity entity, int amplifier) {
        CombatRules.Potion rules = CombatRules.rules().potion();
        if (entity.level() instanceof ServerLevel && rules.healTicks() > 0) {
            entity.heal(entity.getMaxHealth() * rules.percent(amplifier) / 100F * INTERVAL / rules.healTicks());
        }
        return true;
    }
}
