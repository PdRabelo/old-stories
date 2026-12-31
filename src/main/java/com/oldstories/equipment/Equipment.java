package com.oldstories.equipment;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.function.ToIntFunction;

import com.oldstories.client.ClientStatsCache;
import com.oldstories.player.PlayerStats;
import com.oldstories.player.PlayerStatsManager;
import com.oldstories.player.RpgAttribute;
import com.oldstories.registry.ModDataComponents;

import net.minecraft.ChatFormatting;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;

/**
 * As regras do equipamento (docs/EQUIPAMENTO.md seções 4 e 6): requisito, peça danificada, desgaste e o que o
 * equipamento ativo soma nos números do personagem.
 */
public final class Equipment {
    private Equipment() {}

    /** Os lugares que contam, na ordem em que somam. */
    private static final EquipmentSlot[] SLOTS = {EquipmentSlot.MAINHAND, EquipmentSlot.OFFHAND, EquipmentSlot.HEAD,
            EquipmentSlot.CHEST, EquipmentSlot.LEGS, EquipmentSlot.FEET};

    /** Um requisito que falta: o atributo (ou null para classe), o mínimo e o que o jogador tem. */
    public record Missing(RpgAttribute attribute, int needed, int has, List<ResourceLocation> classes) {}

    /** O que falta para usar o item (vazio = pode usar). Serve ao servidor e à ficha no cliente. */
    public static List<Missing> missing(EquipmentDefinition def, ToIntFunction<RpgAttribute> attributes,
            ResourceLocation classId) {
        List<Missing> out = new ArrayList<>();
        def.requires().attributes().forEach((id, min) -> {
            RpgAttribute attribute = RpgAttribute.byId(id);
            if (attribute != null && attributes.applyAsInt(attribute) < min) {
                out.add(new Missing(attribute, min, attributes.applyAsInt(attribute), List.of()));
            }
        });
        if (!def.requires().classes().isEmpty() && !def.requires().classes().contains(classId)) {
            out.add(new Missing(null, 0, 0, def.requires().classes()));
        }
        return out;
    }

    public static List<Missing> missing(ServerPlayer player, EquipmentDefinition def) {
        PlayerStats stats = PlayerStatsManager.get(player);
        return missing(def, stats::getAttribute, stats.getClassId());
    }

    /**
     * O que falta a este jogador para usar o item, nos dois lados (no cliente vale a cópia que o servidor mandou). Vazio para o que
     * não é equipamento.
     */
    public static List<Missing> missing(Player player, ItemStack stack) {
        EquipmentDefinition def = EquipmentDefinition.of(stack);
        if (def == null) {
            return List.of();
        }
        return player instanceof ServerPlayer server ? missing(server, def)
                : ClientStatsCache.hasData() ? missing(def, ClientStatsCache::attribute, ClientStatsCache.classId()) : List.of();
    }

    /** O jogador pode vestir ou empunhar o item (docs/EQUIPAMENTO.md 4: sem o requisito, não usa). */
    public static boolean canUse(Player player, ItemStack stack) {
        return missing(player, stack).isEmpty();
    }

    public static boolean isDamaged(ItemStack stack, EquipmentDefinition def) {
        return def.durability() > 0 && EquipmentState.of(stack).wear() >= maxDurability(stack, def);
    }

    /** A durabilidade desta peça: a do JSON vezes a da qualidade dela. */
    public static int maxDurability(ItemStack stack, EquipmentDefinition def) {
        return Math.max(1, Math.round(def.durability() * EquipmentState.of(stack).durabilityBonus()));
    }

    /** O que todo equipamento ativo soma (no lugar certo, com requisito e não danificado). */
    public static Map<String, Float> collect(ServerPlayer player) {
        Map<String, Float> out = new HashMap<>();
        boolean pair = com.oldstories.combat.melee.WeaponFamilies.holdsPair(player);
        for (EquipmentSlot slot : SLOTS) {
            if (pair && slot == EquipmentSlot.OFFHAND) {
                continue;                             // a katar ocupa as duas mãos: o escudo de baixo dela não conta
            }
            ItemStack stack = player.getItemBySlot(slot);
            EquipmentDefinition def = EquipmentDefinition.of(stack);
            if (def == null || def.equipmentSlot() != slot || isDamaged(stack, def) || !missing(player, def).isEmpty()) {
                continue;
            }
            EquipmentState state = EquipmentState.of(stack);           // a qualidade multiplica os números
            def.stats().forEach((k, v) -> out.merge(k, state.stat(v), Float::sum));
        }
        return out;
    }

    /** Gasta {@code amount} da durabilidade. Ao chegar no fim, avisa e o personagem é recalculado. */
    public static void wear(ServerPlayer player, ItemStack stack, int amount) {
        EquipmentDefinition def = EquipmentDefinition.of(stack);
        if (def == null || def.durability() <= 0 || player.getAbilities().instabuild || isDamaged(stack, def)) {
            return;
        }
        EquipmentState next = EquipmentState.of(stack).withWear(EquipmentState.of(stack).wear() + amount);
        stack.set(ModDataComponents.EQUIPMENT_STATE.get(), next);
        if (next.wear() >= maxDurability(stack, def)) {
            player.displayClientMessage(Component.translatable("oldstories.equipment.damaged", stack.getHoverName())
                    .withStyle(ChatFormatting.RED), false);
            player.level().playSound(null, player.blockPosition(), SoundEvents.ITEM_BREAK, SoundSource.PLAYERS, 0.7F,
                    0.8F);
            PlayerStatsManager.refresh(player);
        }
    }

    /** A linha de aviso de requisito para a tela (o primeiro que falta). */
    public static Component describe(Missing m) {
        if (m.attribute() == null) {
            return Component.translatable("oldstories.equipment.need_class");
        }
        return Component.translatable("oldstories.equipment.need_attribute", m.attribute().shortName(), m.needed());
    }
}
