package com.oldstories.effect;

import com.oldstories.OldStories;

import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.effect.MobEffect;
import net.minecraft.world.effect.MobEffectCategory;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.Attributes;

/**
 * Enlameado: lama grudada nas pernas. Pula menos (força de pulo −25% por nível: 1 = −25%, 2 = −50%, 3 = −75%).
 * Quem aplica decide nível e duração no JSON (o Lamaçal, docs/FORJA_EFEITOS_V2.md 10.1); a lentidão vem à parte,
 * do efeito de lentidão do jogo. O visual (pernas sujas, lama pingando) é do cliente:
 * {@code assets/oldstories/status_fx/muddy.json}, pelo anexo {@code STATUS_VISUALS}.
 */
public class MuddyEffect extends MobEffect {
    public MuddyEffect() {
        super(MobEffectCategory.HARMFUL, 0x5A3F28);
        addAttributeModifier(Attributes.JUMP_STRENGTH,
                ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "effect.muddy"), -0.25,
                AttributeModifier.Operation.ADD_MULTIPLIED_TOTAL);
    }
}
