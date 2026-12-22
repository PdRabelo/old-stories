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

    /** Queimando: dano por segundo do Poder Mágico de quem pôs; ar num alvo queimando faz o Incêndio. */
    public static final DeferredHolder<MobEffect, MobEffect> BURNING = EFFECTS.register("burning",
            com.oldstories.effect.BurningEffect::new);

    /** Enlameado: pula menos; aplicado pelo Lamaçal (skill mud_pool). */
    public static final DeferredHolder<MobEffect, MobEffect> MUDDY = EFFECTS.register("muddy", MuddyEffect::new);

    /** Brasa chamada: bufe de dano de quem atende o grito de chamada das gárgulas (habilidade rally_cry). */
    public static final DeferredHolder<MobEffect, MobEffect> EMBER_CALL = EFFECTS.register("ember_call", EmberCallEffect::new);

    /** Esquecimento: some com os ícones da barra de skills (golpe "memory_bite" da sombra do Campeão Caído). */
    public static final DeferredHolder<MobEffect, MobEffect> FORGETTING = EFFECTS.register("forgetting", ForgettingEffect::new);

    // --- Corpo a corpo (docs/COMBATE_CORPO_A_CORPO.md 6) ---

    /** Atordoado: parado, sem atacar (maça, queda do espadão, guarda quebrada). */
    public static final DeferredHolder<MobEffect, MobEffect> STUNNED = EFFECTS.register("stunned",
            com.oldstories.effect.StunnedEffect::new);

    /** Sangrando: o dano por tick é do {@code WeaponEffects}; o nível mostra os acúmulos. */
    public static final DeferredHolder<MobEffect, MobEffect> BLEEDING = EFFECTS.register("bleeding",
            com.oldstories.effect.BleedingEffect::new);

    /** Armadura rachada (katar): cada acúmulo tira defesa física. */
    public static final DeferredHolder<MobEffect, MobEffect> ARMOR_CRACK = EFFECTS.register("armor_crack",
            com.oldstories.effect.ArmorCrackEffect::new);

    /** Provocado: o alvo do mob preso em quem bradou ({@code RpgMob.taunt}). */
    public static final DeferredHolder<MobEffect, MobEffect> TAUNTED = EFFECTS.register("taunted",
            com.oldstories.effect.TauntedEffect::new);

    /** Firme: toma menos dano depois do Brado ({@code spell.Taunts}). */
    public static final DeferredHolder<MobEffect, MobEffect> BRACED = EFFECTS.register("braced",
            com.oldstories.effect.BracedEffect::new);
}
