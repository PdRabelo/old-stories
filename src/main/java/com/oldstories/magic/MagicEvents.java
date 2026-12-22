package com.oldstories.magic;

import com.oldstories.effect.BurningEffect;
import com.oldstories.registry.ModEffects;
import com.oldstories.spell.SkillRuns;

import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.neoforge.event.entity.EntityJoinLevelEvent;
import net.neoforged.neoforge.event.entity.living.MobEffectEvent;
import net.neoforged.neoforge.event.server.ServerStoppingEvent;
import net.neoforged.neoforge.event.tick.ServerTickEvent;

/** Anima as skills V2 e limpa os blocos falsos antigos que sobrarem em mundos salvos. */
public final class MagicEvents {
    private MagicEvents() {}

    /**
     * Tag dos blocos falsos (block displays) do tremor e do lamaçal antigos, apagados em 2026-11-27 (o chão e a lama
     * hoje são desenhados no cliente pelos efeitos V2: {@code ground_wave} e {@code decal}). Um mundo salvo antes
     * pode ter ficado com algum (servidor caiu no meio do efeito): some ao carregar. Não crie entidades com ela.
     */
    private static final String LEGACY_DISPLAY_TAG = "oldstories_effect";

    @SubscribeEvent
    public static void onServerTick(ServerTickEvent.Post event) {
        SkillRuns.tick();
    }

    @SubscribeEvent
    public static void onServerStopping(ServerStoppingEvent event) {
        SkillRuns.clear();
    }

    /** Queimando: guarda quem pôs o fogo (o dano por segundo e o agro são dele). */
    @SubscribeEvent
    public static void onEffectAdded(MobEffectEvent.Added event) {
        if (!event.getEntity().level().isClientSide() && event.getEffectInstance().is(ModEffects.BURNING)) {
            BurningEffect.setOwner(event.getEntity(), event.getEffectSource());
        }
    }

    /** Bloco falso antigo salvo no mundo: some ao carregar. */
    @SubscribeEvent
    public static void onEntityJoin(EntityJoinLevelEvent event) {
        if (event.loadedFromDisk() && event.getEntity().getTags().contains(LEGACY_DISPLAY_TAG)) {
            event.setCanceled(true);
        }
    }
}
