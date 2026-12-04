package com.oldstories.registry;

import com.oldstories.OldStories;
import com.oldstories.effect.EmberCallEffect;
import com.oldstories.effect.ForgettingEffect;
import com.oldstories.effect.MuddyEffect;
import com.oldstories.effect.WetEffect;

import net.minecraft.core.registries.Registries;
import net.minecraft.world.effect.MobEffect;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;

/** Efeitos de status do mod (aparecem como efeitos normais do jogo). */
public final class ModEffects {
    private ModEffects() {}

    public static final DeferredRegister<MobEffect> EFFECTS = DeferredRegister.create(Registries.MOB_EFFECT, OldStories.MODID);

    /** Molhado: aplicado por skills de água; terra num alvo molhado vira lamaçal. */
    public static final DeferredHolder<MobEffect, MobEffect> WET = EFFECTS.register("wet", WetEffect::new);

    /** Enlameado: pula menos; aplicado pelo Lamaçal (skill mud_pool). */
    public static final DeferredHolder<MobEffect, MobEffect> MUDDY = EFFECTS.register("muddy", MuddyEffect::new);

    /** Brasa chamada: bufe de dano de quem atende o grito de chamada das gárgulas (habilidade rally_cry). */
    public static final DeferredHolder<MobEffect, MobEffect> EMBER_CALL = EFFECTS.register("ember_call", EmberCallEffect::new);

    /** Esquecimento: some com os ícones da barra de skills (golpe "memory_bite" da sombra do Campeão Caído). */
    public static final DeferredHolder<MobEffect, MobEffect> FORGETTING = EFFECTS.register("forgetting", ForgettingEffect::new);
}
