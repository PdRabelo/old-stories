package com.oldstories.effect;

import net.minecraft.world.effect.MobEffect;
import net.minecraft.world.effect.MobEffectCategory;

/**
 * Esquecimento: a Mácula comendo a memória no meio da luta (golpe da sombra do Campeão Caído). Enquanto dura, os
 * ícones da barra de skills somem (cliente, {@code SkillBarHud}); as skills continuam usáveis, só não se vê qual é
 * qual. Não faz nada no servidor.
 */
public class ForgettingEffect extends MobEffect {
    public ForgettingEffect() {
        super(MobEffectCategory.HARMFUL, 0x74305E);
    }
}
