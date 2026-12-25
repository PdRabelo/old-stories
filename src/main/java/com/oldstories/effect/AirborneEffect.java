package com.oldstories.effect;

import com.oldstories.OldStories;
import com.oldstories.spell.Airborne;

import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.effect.MobEffect;
import net.minecraft.world.effect.MobEffectCategory;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.Attributes;

/**
 * No ar (docs/CLASSES_MAGO.md 6.2): erguido do chão, não anda, não começa golpe e larga o preparo, como o atordoado, mas é
 * estado próprio: terra em quem está No ar faz o Esmagar ({@code reaction/crush.json}). O nível diz a altura
 * ({@link com.oldstories.spell.SpellRules.Airborne}). Quem recusa, os retornos decrescentes, o corpo boiando e a queda sem dano
 * são da {@link Airborne}.
 */
public class AirborneEffect extends MobEffect {
    public AirborneEffect() {
        super(MobEffectCategory.HARMFUL, 0xDCE8E6);
        addAttributeModifier(Attributes.MOVEMENT_SPEED,
                ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "effect.airborne"), -1.0,
                AttributeModifier.Operation.ADD_MULTIPLIED_TOTAL);
        addAttributeModifier(Attributes.JUMP_STRENGTH,
                ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "effect.airborne_jump"), -1.0,
                AttributeModifier.Operation.ADD_MULTIPLIED_TOTAL);
    }

    @Override
    public boolean shouldApplyEffectTickThisTick(int duration, int amplifier) {
        return true;
    }

    @Override
    public boolean applyEffectTick(LivingEntity entity, int amplifier) {
        Airborne.hover(entity, amplifier);
        return true;
    }
}
