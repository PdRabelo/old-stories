package com.oldstories.effect;

import net.minecraft.world.effect.MobEffect;
import net.minecraft.world.effect.MobEffectCategory;

/**
 * Sangrando (docs/COMBATE_CORPO_A_CORPO.md 6): o ícone e a cor. O dano por tick não cabe num efeito do jogo (depende do
 * golpe que abriu o corte), então quem conta é o {@code WeaponEffects}; o nível do efeito mostra os acúmulos.
 */
public class BleedingEffect extends MobEffect {
    public BleedingEffect() {
        super(MobEffectCategory.HARMFUL, 0x8E1B1B);
    }
}
