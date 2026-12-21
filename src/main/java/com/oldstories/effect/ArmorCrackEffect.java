package com.oldstories.effect;

import net.minecraft.world.effect.MobEffect;
import net.minecraft.world.effect.MobEffectCategory;

/**
 * Armadura rachada (a katar, docs/COMBATE_CORPO_A_CORPO.md 6): cada acúmulo (nível + 1) tira um tanto da defesa do
 * alvo contra golpe físico. A conta é do {@code DamagePipeline} ({@code WeaponEffects.defenseFactor}).
 */
public class ArmorCrackEffect extends MobEffect {
    public ArmorCrackEffect() {
        super(MobEffectCategory.HARMFUL, 0x9A9AA6);
    }
}
