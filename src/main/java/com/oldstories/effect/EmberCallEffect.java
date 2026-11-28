package com.oldstories.effect;

import com.oldstories.OldStories;

import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.effect.MobEffect;
import net.minecraft.world.effect.MobEffectCategory;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.Attributes;

/**
 * Brasa chamada: o bufe de quem atende o grito de chamada (habilidade {@code rally_cry}, JSON do mob em
 * {@code "effect"}). Dá +35% de dano por nível, como uma Força. O visual (brasas subindo e o corpo aceso) é do cliente:
 * {@code assets/oldstories/status_fx/ember_call.json}, pelo anexo {@code STATUS_VISUALS}.
 */
public class EmberCallEffect extends MobEffect {
    public EmberCallEffect() {
        super(MobEffectCategory.BENEFICIAL, 0xF08032);
        addAttributeModifier(Attributes.ATTACK_DAMAGE,
                ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "effect.ember_call"), 0.35,
                AttributeModifier.Operation.ADD_MULTIPLIED_TOTAL);
    }
}
