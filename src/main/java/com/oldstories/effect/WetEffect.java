package com.oldstories.effect;

import net.minecraft.world.effect.MobEffect;
import net.minecraft.world.effect.MobEffectCategory;
import net.minecraft.world.entity.LivingEntity;

/**
 * Molhado. Sozinho só apaga fogo; serve de "preparação" para reações (terra num alvo molhado vira lamaçal,
 * {@code reaction/mud.json}; no futuro, raio num alvo molhado eletriza). As gotas pingando são do cliente
 * ({@code assets/oldstories/status_fx/wet.json}, visível para todos pelo anexo {@code STATUS_VISUALS}).
 */
public class WetEffect extends MobEffect {
    private static final int FIRE_CHECK_TICKS = 4;

    public WetEffect() {
        super(MobEffectCategory.HARMFUL, 0x3F76E4);
    }

    @Override
    public boolean shouldApplyEffectTickThisTick(int duration, int amplifier) {
        return duration % FIRE_CHECK_TICKS == 0;
    }

    @Override
    public boolean applyEffectTick(LivingEntity entity, int amplifier) {
        entity.clearFire();
        return true;
    }
}
