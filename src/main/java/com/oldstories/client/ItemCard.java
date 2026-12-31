package com.oldstories.client;

import java.util.ArrayList;
import java.util.List;
import java.util.Locale;
import java.util.Set;

import com.oldstories.OldStories;
import com.oldstories.equipment.Equipment;
import com.oldstories.equipment.EquipmentDefinition;
import com.oldstories.equipment.EquipmentState;
import com.oldstories.player.RpgAttribute;

import net.minecraft.ChatFormatting;
import net.minecraft.client.Minecraft;
import net.minecraft.client.resources.language.I18n;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.MutableComponent;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.TooltipFlag;
import net.neoforged.neoforge.client.event.RenderTooltipEvent;
import net.neoforged.neoforge.event.entity.player.ItemTooltipEvent;

/**
 * A ficha do item (docs/EQUIPAMENTO.md 7): a dica de todo item do mod e de todo equipamento vira uma ficha com moldura
 * própria. Nome na cor da qualidade, tipo (o tier é só da lógica: nunca aparece), os números que o item soma, o dano do golpe com o personagem de agora,
 * refino e slots de runa, requisitos (vermelho quando faltam), durabilidade e uma linha do que o item é. As linhas que
 * outros sistemas acrescentam (temperatura, forjada por...) vêm depois.
 *
 * <p>Registrar com prioridade baixa: roda depois das outras dicas e monta a ficha por cima delas.
 */
public final class ItemCard {
    private ItemCard() {}

    /** Ordem dos números na ficha; o que não estiver aqui vem depois, em ordem alfabética. */
    private static final List<String> ORDER = List.of("physical_attack", "magic_power", "attack_speed", "reach",
            "defense", "resistance", "max_health", "max_mana", "max_stamina", "crit_chance", "crit_bonus", "accuracy",
            "cast_speed");
    /** Números que se leem em %. */
    private static final Set<String> PERCENT = Set.of("attack_speed", "crit_chance", "crit_bonus",
            "physical_floor", "cc_reduction", "magic_effect_resistance", "knockback_resistance", "effect_chance",
            "dodge_fatigue_reduction", "dodge_distance", "cast_speed", "cast_interrupt_threshold", "mana_calm_bonus",
            "max_health_percent", "combat_health_regen", "damage_below_half", "damage_below_quarter",
            "attack_speed_below_quarter", "block_cost_reduction", "guard_break_reduction");

    private static boolean plain;

    private static boolean isOurs(ItemStack stack) {
        return OldStories.MODID.equals(BuiltInRegistries.ITEM.getKey(stack.getItem()).getNamespace())
                || EquipmentDefinition.of(stack) != null;
    }

    /** As linhas da dica sem a ficha por cima (o que os outros sistemas e o jogo escrevem), sem o nome. */
    public static List<Component> plainLines(ItemStack stack, Player player) {
        plain = true;
        try {
            List<Component> lines = stack.getTooltipLines(Item.TooltipContext.of(player.level()), player, TooltipFlag.NORMAL);
            return lines.isEmpty() ? List.of() : lines.subList(1, lines.size());
        } finally {
            plain = false;
        }
    }

    public static void onTooltip(ItemTooltipEvent event) {
        ItemStack stack = event.getItemStack();
        if (plain || stack.isEmpty() || !isOurs(stack) || event.getToolTip().isEmpty()) {
            return;
        }
        List<Component> lines = event.getToolTip();
        EquipmentDefinition def = EquipmentDefinition.of(stack);
        EquipmentState state = EquipmentState.of(stack);
        List<Component> card = new ArrayList<>();

        MutableComponent name = lines.get(0).copy().withStyle(state.broken() ? ChatFormatting.RED : qualityColor(def == null ? null : state.quality()));
        if (state.refine() > 0) {
            name = Component.literal("+" + state.refine() + " ").append(name).withStyle(name.getStyle());
        }
        card.add(name);

        if (def != null) {
            card.add(Component.translatable("oldstories.card.kind", type(def), Component.translatable(
                    "oldstories.card.quality." + state.quality())).withStyle(ChatFormatting.DARK_GRAY));
            if (state.broken()) {
                card.add(Component.translatable("oldstories.card.broken").withStyle(ChatFormatting.RED));
            }
            if (state.statBonus() != 1F || state.durabilityBonus() != 1F) {   // o que a qualidade soma (O6)
                card.add(Component.translatable("oldstories.card.quality_bonus",
                        Math.round((state.statBonus() - 1F) * 100), Math.round((state.durabilityBonus() - 1F) * 100))
                        .withStyle(qualityColor(state.quality())));
            }
            card.add(Component.empty());
            def.stats().keySet().stream()
                    .sorted((a, b) -> Integer.compare(rank(a), rank(b)) != 0 ? Integer.compare(rank(a), rank(b))
                            : a.compareTo(b))
                    .forEach(key -> card.add(stat(key, Equipment.stat(stack, def, key))));
            if (def.stats().containsKey("physical_attack")) {
                float max = Math.max(1F, ClientStatsCache.stat("physical_max")
                        + Equipment.stat(stack, def, "physical_attack"));
                float min = max * Math.min(100F, ClientStatsCache.stat("physical_floor")) / 100F;
                card.add(Component.translatable("oldstories.card.your_hit", Math.round(min), Math.round(max),
                        number(ClientStatsCache.stat("crit_chance"))).withStyle(ChatFormatting.GRAY));
            }
            if ("weapon".equals(def.type())) {                    // o golpe carregado abre a guarda (BALANCO_COMBATE.md 8)
                card.add(Component.translatable("oldstories.card.heavy").withStyle(ChatFormatting.GOLD));
            }
            if (def.runeSlots() > 0) {
                card.add(Component.translatable("oldstories.card.runes", "◇".repeat(def.runeSlots()))
                        .withStyle(ChatFormatting.DARK_AQUA));
            }
            requirements(card, def);
            if (def.durability() > 0) {
                int total = Equipment.maxDurability(stack, def);
                int left = Math.max(0, total - state.wear());
                card.add(Equipment.isDamaged(stack, def)
                        ? Component.translatable("oldstories.card.damaged").withStyle(ChatFormatting.RED)
                        : Component.translatable("oldstories.card.durability", left, total)
                                .withStyle(left * 4 < total ? ChatFormatting.GOLD : ChatFormatting.GRAY));
            }
        }

        List<Component> rest = new ArrayList<>(lines.subList(1, lines.size()));
        if (!rest.isEmpty()) {
            card.add(Component.empty());
            card.addAll(rest);
        }
        ResourceLocation id = BuiltInRegistries.ITEM.getKey(stack.getItem());
        String descKey = "item." + id.getNamespace() + "." + id.getPath() + ".desc";
        if (I18n.exists(descKey)) {
            card.add(Component.empty());
            card.add(Component.translatable(descKey).withStyle(ChatFormatting.DARK_GRAY, ChatFormatting.ITALIC));
        }
        lines.clear();
        lines.addAll(card);
    }

    /** A moldura: escura, com a borda na cor da qualidade (vermelha se danificada). */
    public static void onColor(RenderTooltipEvent.Color event) {
        ItemStack stack = event.getItemStack();
        if (stack.isEmpty() || !isOurs(stack)) {
            return;
        }
        EquipmentDefinition def = EquipmentDefinition.of(stack);
        int border = def == null ? 0xFF6B5A3A : Equipment.isDamaged(stack, def) || EquipmentState.of(stack).broken() ? 0xFF8A2A2A
                : switch (EquipmentState.of(stack).quality()) {
                    case "fine" -> 0xFF4C8A3A;
                    case "excellent" -> 0xFF3A6EA8;
                    case "masterwork" -> 0xFFD9A33A;
                    default -> 0xFF6B5A3A;
                };
        event.setBackground(0xF0141110);
        event.setBorderStart(border);
        event.setBorderEnd((border & 0x00FFFFFF) | 0x70000000);
    }

    private static ChatFormatting qualityColor(String quality) {
        if (quality == null) {
            return ChatFormatting.WHITE;
        }
        return switch (quality) {
            case "fine" -> ChatFormatting.GREEN;
            case "excellent" -> ChatFormatting.AQUA;
            case "masterwork" -> ChatFormatting.GOLD;
            default -> ChatFormatting.WHITE;
        };
    }

    public static Component type(EquipmentDefinition def) {
        String family = "oldstories.card.family." + def.family();
        return I18n.exists(family) ? Component.translatable(family)
                : Component.translatable("oldstories.card.type." + def.type());
    }

    public static int rank(String key) {
        int i = ORDER.indexOf(key);
        return i < 0 ? ORDER.size() : i;
    }

    private static Component stat(String key, float value) {
        String shown = (value > 0 ? "+" : "") + number(value) + (PERCENT.contains(key) ? "%" : "");
        return Component.translatable("oldstories.card.stat", shown, Component.translatable("stat.oldstories." + key))
                .withStyle(value >= 0 ? ChatFormatting.WHITE : ChatFormatting.RED);
    }

    /** O número como se lê: uma casa decimal só quando ela existe, e o % de quem é porcentagem. */
    public static String shown(String key, float value) {
        boolean comma = Minecraft.getInstance().getLanguageManager().getSelected().startsWith("pt");
        return number(value).replace('.', comma ? ',' : '.') + (PERCENT.contains(key) ? "%" : "");
    }

    private static String number(float value) {
        return value == Math.round(value) ? String.valueOf(Math.round(value)) : String.format(Locale.ROOT, "%.1f", value);
    }

    private static void requirements(List<Component> card, EquipmentDefinition def) {
        EquipmentDefinition.Requirements req = def.requires();
        if (req.attributes().isEmpty() && req.classes().isEmpty()) {
            return;
        }
        MutableComponent line = Component.translatable("oldstories.card.requires").withStyle(ChatFormatting.GRAY);
        boolean first = true;
        for (var entry : req.attributes().entrySet()) {
            RpgAttribute attribute = RpgAttribute.byId(entry.getKey());
            if (attribute == null) {
                continue;
            }
            boolean ok = ClientStatsCache.attribute(attribute) >= entry.getValue();
            line.append(Component.literal((first ? " " : ", ") + attribute.shortName() + " " + entry.getValue())
                    .withStyle(ok ? ChatFormatting.GRAY : ChatFormatting.RED));
            first = false;
        }
        if (!req.classes().isEmpty()) {
            ResourceLocation mine = ClientStatsCache.classId();
            boolean ok = mine != null && req.classes().contains(mine);
            for (ResourceLocation cls : req.classes()) {
                line.append(Component.literal(first ? " " : ", ").withStyle(ChatFormatting.GRAY))
                        .append(Component.translatable("class." + cls.getNamespace() + "." + cls.getPath())
                                .withStyle(ok ? ChatFormatting.GRAY : ChatFormatting.RED));
                first = false;
            }
        }
        card.add(line);
    }
}
