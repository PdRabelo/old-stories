package com.oldstories.equipment;

import java.util.List;

import com.oldstories.OldStories;
import com.oldstories.network.SyncAttributeRulesPayload;
import com.oldstories.network.SyncEquipmentPayload;
import com.oldstories.network.SyncRefineRulesPayload;
import com.oldstories.network.SyncRollRulesPayload;
import com.oldstories.player.PlayerStatsManager;
import com.oldstories.player.StatFormulas;

import net.minecraft.ChatFormatting;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.tags.TagKey;
import net.minecraft.world.effect.MobEffect;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.item.ItemStack;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.neoforge.event.OnDatapackSyncEvent;
import net.neoforged.neoforge.event.entity.living.LivingEquipmentChangeEvent;
import net.neoforged.neoforge.event.entity.living.MobEffectEvent;
import net.neoforged.neoforge.network.PacketDistributor;

/**
 * Os eventos do equipamento e dos números do personagem (docs/EQUIPAMENTO.md):
 * <ul>
 * <li>trocou o que veste ou segura: recalcula; armadura sem o requisito volta para o inventário;
 * <li>/reload e login: manda as definições de equipamento ao cliente (a ficha do item precisa delas) e recalcula;
 * <li>status de controle (tag {@code oldstories:crowd_control}) duram menos com {@code cc_reduction} (VIT), e os
 * mágicos (tag {@code oldstories:magic_affliction}) com {@code magic_effect_resistance} (INT).
 * </ul>
 */
public final class EquipmentEvents {
    private EquipmentEvents() {}

    public static final TagKey<MobEffect> CROWD_CONTROL =
            TagKey.create(Registries.MOB_EFFECT, ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "crowd_control"));
    public static final TagKey<MobEffect> MAGIC_AFFLICTION = TagKey.create(Registries.MOB_EFFECT,
            ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "magic_affliction"));

    /** Evita tratar de novo o status que nós mesmos reaplicamos mais curto. */
    private static final ThreadLocal<Boolean> REAPPLYING = ThreadLocal.withInitial(() -> false);

    private static final EquipmentSlot[] ARMOR = {EquipmentSlot.HEAD, EquipmentSlot.CHEST, EquipmentSlot.LEGS,
            EquipmentSlot.FEET};

    @SubscribeEvent
    public static void onEquipmentChange(LivingEquipmentChangeEvent event) {
        if (!(event.getEntity() instanceof ServerPlayer player)) {
            return;
        }
        EquipmentSlot slot = event.getSlot();
        ItemStack to = event.getTo();
        EquipmentDefinition def = EquipmentDefinition.of(to);
        if (def != null && List.of(ARMOR).contains(slot) && def.equipmentSlot() == slot) {
            Component refusal = Equipment.refusal(player, to);
            if (refusal != null) {                        // sem o requisito, ou quebrada, não veste
                ItemStack back = to.copy();
                player.setItemSlot(slot, ItemStack.EMPTY);
                player.getInventory().placeItemBackInInventory(back);
                player.displayClientMessage(refusal.copy().withStyle(ChatFormatting.RED), true);
            }
        }
        PlayerStatsManager.refresh(player);
    }

    @SubscribeEvent
    public static void onDatapackSync(OnDatapackSyncEvent event) {
        StatFormulas.bumpRulesVersion();
        SyncEquipmentPayload payload = new SyncEquipmentPayload(EquipmentDefinition.all());
        SyncRefineRulesPayload refine = new SyncRefineRulesPayload(RefineRules.all());
        SyncRollRulesPayload rolls = new SyncRollRulesPayload(RollRules.get());
        SyncAttributeRulesPayload attributes = SyncAttributeRulesPayload.current();
        event.getRelevantPlayers().forEach(player -> {
            PacketDistributor.sendToPlayer(player, payload);
            PacketDistributor.sendToPlayer(player, refine);
            PacketDistributor.sendToPlayer(player, rolls);
            PacketDistributor.sendToPlayer(player, attributes);
            PlayerStatsManager.refresh(player);
        });
    }

    @SubscribeEvent
    public static void onEffectApplicable(MobEffectEvent.Applicable event) {
        if (REAPPLYING.get() || !(event.getEntity() instanceof ServerPlayer player)) {
            return;
        }
        MobEffectInstance effect = event.getEffectInstance();
        String key = effect.getEffect().is(CROWD_CONTROL) ? "cc_reduction"
                : effect.getEffect().is(MAGIC_AFFLICTION) ? "magic_effect_resistance" : null;
        if (key == null || effect.isInfiniteDuration()) {
            return;
        }
        float reduction = Math.min(0.95F, PlayerStatsManager.get(player).stats().get(key) / 100F);
        if (reduction <= 0F) {
            return;
        }
        event.setResult(MobEffectEvent.Applicable.Result.DO_NOT_APPLY);
        int ticks = Math.max(1, Math.round(effect.getDuration() * (1F - reduction)));
        REAPPLYING.set(true);
        try {
            player.addEffect(new MobEffectInstance(effect.getEffect(), ticks, effect.getAmplifier(), effect.isAmbient(),
                    effect.isVisible(), effect.showIcon()), event.getEffectSource());
        } finally {
            REAPPLYING.set(false);
        }
    }
}
