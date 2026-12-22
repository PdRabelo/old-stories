package com.oldstories.effect;

import net.minecraft.world.effect.MobEffect;
import net.minecraft.world.effect.MobEffectCategory;

/**
 * Provocado (Brado do Guerreiro): o alvo do mob fica preso em quem o provocou. Quem prende é o {@code RpgMob.taunt}; o
 * efeito é o relógio que se vê: a marca sobre a cabeça ({@code status_fx/taunted.json}, tag {@code #oldstories:visual}).
 */
public class TauntedEffect extends MobEffect {
    public TauntedEffect() {
        super(MobEffectCategory.HARMFUL, 0xC9241D);
    }
}
