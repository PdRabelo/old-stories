package com.oldstories.effect;

import com.oldstories.registry.ModEffects;

import net.minecraft.world.effect.MobEffect;
import net.minecraft.world.effect.MobEffectCategory;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.entity.LivingEntity;

/**
 * Rachado (a Lança de Pedra no rank 5): menos defesa física e menos resistência mágica. O nível n tira n% das duas (o
 * "amplifier" do JSON é n - 1). Não tem a ver com a armadura rachada da katar ({@link ArmorCrackEffect}), que só tira a física.
 * A conta é do {@code DamagePipeline}.
 */
public class CrackedEffect extends MobEffect {
    public CrackedEffect() {
        super(MobEffectCategory.HARMFUL, 0x5B5148);
    }

    /** Multiplica a defesa e a resistência do alvo (1 = inteiras). */
    public static float defenseFactor(LivingEntity target) {
        MobEffectInstance cracked = target.getEffect(ModEffects.CRACKED);
        return cracked == null ? 1F : Math.max(0F, 1F - (cracked.getAmplifier() + 1) / 100F);
    }
}
