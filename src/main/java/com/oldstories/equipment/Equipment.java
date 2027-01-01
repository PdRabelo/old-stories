package com.oldstories.equipment;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.function.ToIntFunction;

import javax.annotation.Nullable;

import com.oldstories.client.ClientStatsCache;
import com.oldstories.player.PlayerStats;
import com.oldstories.player.PlayerStatsManager;
import com.oldstories.player.RpgAttribute;
import com.oldstories.registry.ModDataComponents;

import net.minecraft.ChatFormatting;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.MutableComponent;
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

    /** Um requisito que falta: o atributo (ou null para classe), o mínimo e o que o jogador tem. {@code or}: os outros que também serviriam. */
    public record Missing(RpgAttribute attribute, int needed, int has, List<ResourceLocation> classes, List<Missing> or) {
        Missing(RpgAttribute attribute, int needed, int has, List<ResourceLocation> classes) {
            this(attribute, needed, has, classes, List.of());
        }
    }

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
        List<Missing> any = new ArrayList<>();
        def.requires().any().forEach((id, min) -> {
            RpgAttribute attribute = RpgAttribute.byId(id);
            if (attribute != null) {
                any.add(new Missing(attribute, min, attributes.applyAsInt(attribute), List.of()));
            }
        });
        if (!any.isEmpty() && any.stream().allMatch(m -> m.has() < m.needed())) {
            Missing first = any.get(0);
            out.add(new Missing(first.attribute(), first.needed(), first.has(), List.of(), any.subList(1, any.size())));
        }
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

    /** O jogador pode vestir ou empunhar o item (docs/EQUIPAMENTO.md 4: sem o requisito, ou quebrado no refino, não usa). */
    public static boolean canUse(Player player, ItemStack stack) {
        return refusal(player, stack) == null;
    }

    /** Por que o jogador não pode usar o item, para a tela; null se pode. */
    @Nullable
    public static Component refusal(Player player, ItemStack stack) {
        if (EquipmentState.of(stack).broken()) {
            return Component.translatable("oldstories.equipment.broken");
        }
        List<Missing> missing = missing(player, stack);
        return missing.isEmpty() ? null : describe(missing.get(0));
    }

    /**
     * Um número da peça como ela está: o do JSON com a qualidade e o refino dela, sem os bônus sorteados. A qualidade multiplica os números
     * principais ({@link RollRules#main}) e o refino, os que a regra dele lista. No bloqueio do escudo os dois diminuem o que passa: 60% com +40% vira 71%, e nunca chega a 100%.
     */
    public static float stat(ItemStack stack, EquipmentDefinition def, String key) {
        float base = def.stats().getOrDefault(key, 0F);
        EquipmentState state = EquipmentState.of(stack);
        RefineRules rules = state.refine() > 0 ? RefineRules.of(def) : null;
        float times = (RollRules.get().main().contains(key) ? state.statBonus() : 1F) * (rules != null && rules.stats().contains(key) ? rules.growth(state.refine()) : 1F);
        return BLOCK.equals(key) ? 100F - (100F - base) / times : base * times;
    }

    private static final String BLOCK = "block";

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
            if (def == null || def.equipmentSlot() != slot || isDamaged(stack, def) || !canUse(player, stack)) {
                continue;
            }
            def.stats().keySet().forEach(k -> out.merge(k, stat(stack, def, k), Float::sum));
            EquipmentState.of(stack).bonuses().forEach(bonus -> out.merge(bonus.stat(), bonus.value(), Float::sum));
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
        MutableComponent names = Component.literal(m.attribute().shortName());
        int needed = m.needed();
        for (Missing other : m.or()) {                       // "AGI 3 ou DES 3"
            names.append(" " + needed).append(Component.translatable("oldstories.equipment.or")).append(other.attribute().shortName());
            needed = other.needed();
        }
        return Component.translatable("oldstories.equipment.need_attribute", names, needed);
    }
}
