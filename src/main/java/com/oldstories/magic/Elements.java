package com.oldstories.magic;

import com.oldstories.registry.ModEffects;
import com.oldstories.skill.Element;

import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.entity.LivingEntity;

/**
 * Regras de elemento ao acertar um alvo. Todo dano de skill com elemento passa por aqui.
 *   - Água: aplica Molhado ({@code wetTicks}).
 *   - Terra: se o alvo estiver Molhado, o Molhado é consumido e nasce um lamaçal aos pés dele.
 */
public final class Elements {
    private Elements() {}

    public static void onHit(LivingEntity target, Element element, int wetTicks) {
        if (!(target.level() instanceof ServerLevel level)) {
            return;
        }
        switch (element) {
            case WATER -> {
                if (wetTicks > 0) {
                    target.addEffect(new MobEffectInstance(ModEffects.WET, wetTicks, 0, false, true, true));
                }
            }
            case EARTH -> {
                if (target.hasEffect(ModEffects.WET)) {
                    target.removeEffect(ModEffects.WET);
                    MudPools.create(level, target.position());
                }
            }
            default -> {
            }
        }
    }
}
