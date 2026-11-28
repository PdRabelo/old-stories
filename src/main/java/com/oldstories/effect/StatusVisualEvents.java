package com.oldstories.effect;

import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.Set;
import java.util.WeakHashMap;

import com.oldstories.OldStories;
import com.oldstories.registry.ModAttachments;

import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.tags.TagKey;
import net.minecraft.world.effect.MobEffect;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.entity.LivingEntity;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.neoforge.event.entity.EntityJoinLevelEvent;
import net.neoforged.neoforge.event.entity.living.MobEffectEvent;
import net.neoforged.neoforge.event.tick.ServerTickEvent;

/**
 * Mantém o anexo {@link StatusVisuals} igual aos efeitos ativos que estão na tag {@code #oldstories:visual}
 * (docs/FORJA_EFEITOS_V2.md, seção 7). Os eventos de efeito (pôs, renovou, tirou, acabou) só marcam a entidade; a
 * lista é refeita no fim do tick, dos efeitos que ela tem de fato (um evento cancelado por outro mod, uma cura
 * de leite, a morte, nada disso desencontra o visual do jogo). O anexo só é regravado (e mandado aos clientes)
 * quando muda.
 */
public final class StatusVisualEvents {
    private StatusVisualEvents() {}

    public static final TagKey<MobEffect> VISUAL =
            TagKey.create(Registries.MOB_EFFECT, ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "visual"));

    private static final Set<LivingEntity> DIRTY = Collections.newSetFromMap(new WeakHashMap<>());

    @SubscribeEvent
    public static void onAdded(MobEffectEvent.Added event) {
        mark(event.getEntity());
    }

    @SubscribeEvent
    public static void onRemove(MobEffectEvent.Remove event) {
        mark(event.getEntity());
    }

    @SubscribeEvent
    public static void onExpired(MobEffectEvent.Expired event) {
        mark(event.getEntity());
    }

    /** Efeitos salvos (jogador que volta, mob carregado do disco): o anexo não é salvo, refaz. */
    @SubscribeEvent
    public static void onJoin(EntityJoinLevelEvent event) {
        if (event.getEntity() instanceof LivingEntity living) {
            mark(living);
        }
    }

    private static void mark(LivingEntity entity) {
        if (!entity.level().isClientSide()) {
            DIRTY.add(entity);
        }
    }

    @SubscribeEvent
    public static void onServerTick(ServerTickEvent.Post event) {
        if (DIRTY.isEmpty()) {
            return;
        }
        List<LivingEntity> batch = new ArrayList<>(DIRTY);
        DIRTY.clear();
        for (LivingEntity entity : batch) {
            if (!entity.isRemoved()) {
                refresh(entity);
            }
        }
    }

    private static void refresh(LivingEntity entity) {
        long now = entity.level().getGameTime();
        List<StatusVisuals.Entry> entries = new ArrayList<>();
        for (MobEffectInstance effect : entity.getActiveEffects()) {
            if (!effect.getEffect().is(VISUAL)) {
                continue;
            }
            ResourceLocation id = effect.getEffect().unwrapKey().map(k -> k.location()).orElse(null);
            if (id != null) {
                entries.add(new StatusVisuals.Entry(id, effect.isInfiniteDuration() ? -1 : now + effect.getDuration()));
            }
        }
        StatusVisuals old = entity.getExistingData(ModAttachments.STATUS_VISUALS).orElse(StatusVisuals.EMPTY);
        if (entries.isEmpty()) {
            if (!old.isEmpty()) {
                entity.removeData(ModAttachments.STATUS_VISUALS);
            }
            return;
        }
        if (!sameIds(old, entries) || endsMoved(old, entries)) {
            entity.setData(ModAttachments.STATUS_VISUALS, new StatusVisuals(entries));
        }
    }

    private static boolean sameIds(StatusVisuals old, List<StatusVisuals.Entry> now) {
        if (old.entries().size() != now.size()) {
            return false;
        }
        for (int i = 0; i < now.size(); i++) {
            if (!old.entries().get(i).id().equals(now.get(i).id())) {
                return false;
            }
        }
        return true;
    }

    /** Renovação que empurrou o fim (o lamaçal renova a cada 5 ticks): manda só se mudou mais de 1 s. */
    private static boolean endsMoved(StatusVisuals old, List<StatusVisuals.Entry> now) {
        for (int i = 0; i < now.size(); i++) {
            long a = old.entries().get(i).end();
            long b = now.get(i).end();
            if ((a < 0) != (b < 0) || Math.abs(a - b) > 20) {
                return true;
            }
        }
        return false;
    }
}
