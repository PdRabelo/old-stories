package com.oldstories.effect;

import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.effect.MobEffect;
import net.minecraft.world.effect.MobEffectCategory;
import net.minecraft.world.entity.LivingEntity;

/**
 * Molhado. Sozinho não faz nada além de apagar fogo e pingar água; serve de "preparação" para combos
 * (terra num alvo molhado vira lamaçal; no futuro, raio num alvo molhado eletriza).
 */
public class WetEffect extends MobEffect {
    private static final int PARTICLE_INTERVAL_TICKS = 4;

    public WetEffect() {
        super(MobEffectCategory.HARMFUL, 0x3F76E4);
    }

    @Override
    public boolean shouldApplyEffectTickThisTick(int duration, int amplifier) {
        return duration % PARTICLE_INTERVAL_TICKS == 0;
    }

    @Override
    public boolean applyEffectTick(LivingEntity entity, int amplifier) {
        entity.clearFire();
        if (entity.level() instanceof ServerLevel level) {
            level.sendParticles(ParticleTypes.DRIPPING_WATER, entity.getX(), entity.getY() + entity.getBbHeight() * 0.7,
                    entity.getZ(), 2, entity.getBbWidth() * 0.4, entity.getBbHeight() * 0.3, entity.getBbWidth() * 0.4, 0);
        }
        return true;
    }
}
