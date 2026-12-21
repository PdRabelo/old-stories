package com.oldstories.effect;

import com.oldstories.OldStories;

import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.effect.MobEffect;
import net.minecraft.world.effect.MobEffectCategory;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.Attributes;

/**
 * Atordoado (docs/COMBATE_CORPO_A_CORPO.md 6 e 7.2): parado, sem atacar. Vem da maça (e do pesado dela), da queda do
 * espadão em mob pequeno e da guarda quebrada do escudo. O andar some pelo atributo; o mob do mod não começa golpe e
 * larga o preparo ({@code GeoRpgMob}); o jogador não golpeia nem esquiva ({@code MeleeServer}, {@code DodgeImpulse}).
 * É controle: a {@code cc_reduction} do jogador encurta (tag {@code oldstories:crowd_control}).
 */
public class StunnedEffect extends MobEffect {
    public StunnedEffect() {
        super(MobEffectCategory.HARMFUL, 0xD8C25A);
        addAttributeModifier(Attributes.MOVEMENT_SPEED,
                ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "effect.stunned"), -1.0,
                AttributeModifier.Operation.ADD_MULTIPLIED_TOTAL);
        addAttributeModifier(Attributes.JUMP_STRENGTH,
                ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "effect.stunned_jump"), -1.0,
                AttributeModifier.Operation.ADD_MULTIPLIED_TOTAL);
    }
}
