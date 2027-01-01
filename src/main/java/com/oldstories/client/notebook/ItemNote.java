package com.oldstories.client.notebook;

import java.util.ArrayList;
import java.util.List;
import java.util.TreeSet;

import com.oldstories.client.ClientStatsCache;
import com.oldstories.client.ItemCard;
import com.oldstories.client.ui.InterfaceArt;
import com.oldstories.equipment.Equipment;
import com.oldstories.equipment.EquipmentDefinition;
import com.oldstories.equipment.EquipmentState;
import com.oldstories.player.RpgAttribute;

import net.minecraft.ChatFormatting;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.client.resources.language.I18n;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.MutableComponent;
import net.minecraft.network.chat.TextColor;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.item.ItemStack;

/** A ficha do item, no bilhete da página: o nome, os números contra o que está no corpo, os requisitos e o que o botão direito faz. */
public final class ItemNote {
    private ItemNote() {}

    private static final int LINE = 16, PIP = 9;
    private static final int TEXT_X = 108;
    private static final int FIRST = 50;
    /** O canto de baixo à direita é do botão direito: as linhas dali são mais curtas. */
    private static final int CORNER = 78;

    /** Um pedaço de uma linha: um símbolo opcional, o texto e, nos números, a diferença. */
    private record Cell(String symbol, Component text, int color, int change, int[] pips) {
        Cell(String symbol, Component text, int color, int change) {
            this(symbol, text, color, change, null);
        }

        int width() {
            return (pips == null ? 0 : pips[1] * PIP + 4) + (symbol == null ? 0 : 16) + InterfaceArt.width(InterfaceArt.body(text)) + (change == 0 ? 0 : 14);
        }
    }

    /**
     * @param worn o que ocupa o lugar para onde o item iria (vazio = nada a comparar)
     * @param action o que o botão direito faz, ou null
     */
    public static void draw(GuiGraphics g, LocalPlayer player, int[] at, ItemStack stack, ItemStack worn, Component action) {
        int x = at[0], y = at[1], w = at[2], h = at[3];
        InterfaceArt.sprite(g, "caderno/lugar", x + 16, y + 18, 76, 76);
        InterfaceArt.icon(g, stack, x + 22, y + 24, 64, false);
        int tx = x + TEXT_X;
        int room = w - TEXT_X - 16;
        EquipmentDefinition def = EquipmentDefinition.of(stack);
        EquipmentState state = EquipmentState.of(stack);
        name(g, stack, def == null ? "" : state.broken() ? "broken" : state.quality(), state.refine(), tx, y + 18, room);

        int line = FIRST;
        if (def != null) {
            InterfaceArt.text(g, kind(def, state), tx, y + 33, InterfaceArt.INK_SOFT);
        } else {
            line -= LINE;
        }
        int bottom = h - 18;
        int cursor = 0;                                            // onde a próxima célula cabe na linha
        for (Cell cell : cells(player, stack, def, state, worn)) {
            int limit = line > h - 40 && action != null ? room - CORNER : room;
            int half = room / 2;
            int start = cursor == 0 ? 0 : cursor <= half ? half : cursor;
            if (cursor > 0 && start + cell.width() > limit) {
                line += LINE;
                start = 0;
            }
            if (line > bottom) {
                break;
            }
            cell(g, cell, tx + start, y + line);
            cursor = start + cell.width() + 12;
        }
        if (cursor > 0) {
            line += LINE;
        }
        for (Component text : words(player, stack, def)) {
            StringBuilder written = new StringBuilder();
            for (String word : text.getString().strip().split("\\s+")) {
                int limit = line > h - 40 && action != null ? room - CORNER : room;
                String longer = written.isEmpty() ? word : written + " " + word;
                if (!written.isEmpty() && InterfaceArt.width(InterfaceArt.body(Component.literal(longer))) > limit) {
                    if (line <= bottom) {
                        InterfaceArt.text(g, written.toString(), tx, y + line, ink(text), InterfaceArt.Align.LEFT);
                    }
                    line += LINE;
                    longer = word;
                }
                written = new StringBuilder(longer);
            }
            if (line <= bottom) {
                InterfaceArt.text(g, written.toString(), tx, y + line, ink(text), InterfaceArt.Align.LEFT);
            }
            line += LINE;
        }
        if (action != null) {
            int aw = InterfaceArt.width(InterfaceArt.body(action));
            InterfaceArt.text(g, action, x + w - 18 - aw, y + h - 26, InterfaceArt.INK_SOFT);
            InterfaceArt.symbol(g, "mouse_direito", x + w - 30 - aw, y + h - 21, InterfaceArt.INK_SOFT);
        }
    }

    /** Há o que dizer do item além do nome. */
    public static boolean tells(LocalPlayer player, ItemStack stack) {
        EquipmentDefinition def = EquipmentDefinition.of(stack);
        return def != null || !words(player, stack, null).isEmpty();
    }

    private static void name(GuiGraphics g, ItemStack stack, String quality, int refine, int x, int y, int room) {
        String name = (refine > 0 ? "+" + refine + " " : "") + stack.getHoverName().getString();
        int color = switch (quality) {
            case "fine" -> InterfaceArt.GREEN;
            case "excellent" -> InterfaceArt.BLUE;
            case "masterwork" -> InterfaceArt.OCHRE;
            case "broken" -> InterfaceArt.RED;
            default -> InterfaceArt.INK;
        };
        if (InterfaceArt.signWidth(name) <= room) {
            InterfaceArt.sign(g, name, x, y, color, 1, InterfaceArt.Align.LEFT);
        } else {
            InterfaceArt.styled(g, InterfaceArt.bold(Component.literal(name)), x, y, color, InterfaceArt.Align.LEFT);
        }
    }

    private static Component kind(EquipmentDefinition def, EquipmentState state) {
        MutableComponent kind = Component.translatable("screen.oldstories.notebook.kind", ItemCard.type(def));
        if (!"common".equals(state.quality())) {
            kind.append(", ").append(Component.translatable("oldstories.card.quality." + state.quality()));
        }
        return kind;
    }

    private static List<Cell> cells(LocalPlayer player, ItemStack stack, EquipmentDefinition def, EquipmentState state, ItemStack worn) {
        List<Cell> cells = new ArrayList<>();
        if (def == null) {
            return cells;
        }
        if (state.broken()) {
            cells.add(new Cell(null, Component.translatable("oldstories.card.broken"), InterfaceArt.RED, 0));
        }
        EquipmentDefinition other = EquipmentDefinition.of(worn);
        TreeSet<String> keys = new TreeSet<>((a, b) -> ItemCard.rank(a) != ItemCard.rank(b)
                ? Integer.compare(ItemCard.rank(a), ItemCard.rank(b)) : a.compareTo(b));
        keys.addAll(def.stats().keySet());
        if (other != null) {
            keys.addAll(other.stats().keySet());
        }
        for (String key : keys) {
            float value = Equipment.stat(stack, def, key);
            float change = other == null ? 0F : value - Equipment.stat(worn, other, key);
            if (value == 0F && change == 0F) {
                continue;
            }
            cells.add(new Cell(null, Component.literal(statName(key) + " " + ItemCard.shown(key, value)),
                    key.equals("dodge_cost") && value > 0F ? InterfaceArt.RED : InterfaceArt.INK,
                    (int) Math.signum(ItemCard.COSTS.contains(key) ? -change : change)));
        }
        for (EquipmentState.Bonus bonus : state.bonuses()) {                 // a sorte desta peça, e quão boa ela foi
            int[] pips = ItemCard.pips(def, bonus);
            cells.add(new Cell(null, Component.literal(statName(bonus.stat()) + " +" + ItemCard.shown(bonus.stat(), bonus.value())),
                    pips[0] == pips[1] ? InterfaceArt.OCHRE : InterfaceArt.GREEN, 0, pips));
        }
        if (def.stats().containsKey("physical_attack")) {
            float[] hit = ItemCard.hit(stack, def);
            cells.add(new Cell(null, Component.translatable("screen.oldstories.notebook.your_hit", Math.round(hit[0]), Math.round(hit[1])),
                    InterfaceArt.INK_SOFT, 0));
        }
        def.requires().attributes().forEach((id, needed) -> {
            RpgAttribute attribute = RpgAttribute.byId(id);
            if (attribute != null) {
                cells.add(requirement(Component.translatable(attribute.translationKey()).append(" " + needed),
                        ClientStatsCache.attribute(attribute) >= needed));
            }
        });
        if (!def.requires().any().isEmpty()) {
            cells.add(requirement(ItemCard.anyOf(def.requires(), false), ItemCard.meetsAny(def.requires())));
        }
        for (ResourceLocation cls : def.requires().classes()) {
            cells.add(requirement(Component.translatable("class." + cls.getNamespace() + "." + cls.getPath()),
                    cls.equals(ClientStatsCache.classId())));
        }
        if (def.runeSlots() > 0) {
            cells.add(new Cell(null, Component.translatable("screen.oldstories.notebook.runes", def.runeSlots()), InterfaceArt.INK_SOFT, 0));
        }
        if (def.durability() > 0) {
            int total = Equipment.maxDurability(stack, def);
            int left = Math.max(0, total - state.wear());
            boolean broken = Equipment.isDamaged(stack, def);
            cells.add(new Cell(null, broken ? Component.translatable("screen.oldstories.notebook.damaged")
                    : Component.translatable("screen.oldstories.notebook.durability", left, total),
                    broken ? InterfaceArt.RED : left * 4 < total ? InterfaceArt.OCHRE : InterfaceArt.INK_SOFT, 0));
        }
        return cells;
    }

    private static Cell requirement(Component text, boolean met) {
        return new Cell(met ? "miudo_visto" : "miudo_fechar", text, met ? InterfaceArt.GREEN : InterfaceArt.RED, 0);
    }

    private static void cell(GuiGraphics g, Cell cell, int x, int y) {
        if (cell.pips != null) {
            for (int i = 0; i < cell.pips[1]; i++) {
                pip(g, x + 3 + i * PIP, y + 5, i < cell.pips[0], cell.color);
            }
            x += cell.pips[1] * PIP + 4;
        }
        if (cell.symbol != null) {
            InterfaceArt.symbol(g, cell.symbol, x + 5, y + 4, cell.color);
            x += 16;
        }
        InterfaceArt.text(g, cell.text, x, y, cell.color);
        if (cell.change != 0) {
            InterfaceArt.symbol(g, cell.change > 0 ? "miudo_cima" : "miudo_baixo",
                    x + InterfaceArt.width(InterfaceArt.body(cell.text)) + 9, y + 5, cell.change > 0 ? InterfaceArt.GREEN : InterfaceArt.RED);
        }
    }

    /** Um losango de 7 px: cheio ou só o contorno. */
    private static void pip(GuiGraphics g, int cx, int cy, boolean full, int color) {
        for (int r = -3; r <= 3; r++) {
            int half = 3 - Math.abs(r);
            if (full) {
                g.fill(cx - half, cy + r, cx + half + 1, cy + r + 1, color);
            } else {
                g.fill(cx - half, cy + r, cx - half + 1, cy + r + 1, color);
                g.fill(cx + half, cy + r, cx + half + 1, cy + r + 1, color);
            }
        }
    }

    /** O que o jogo e os outros sistemas dizem do item (cura, calor, quem forjou) e a linha do que ele é. */
    private static List<Component> words(LocalPlayer player, ItemStack stack, EquipmentDefinition def) {
        List<Component> words = new ArrayList<>();
        for (Component line : ItemCard.plainLines(stack, player)) {
            if (!line.getString().isBlank()) {
                words.add(line);
            }
        }
        ResourceLocation id = BuiltInRegistries.ITEM.getKey(stack.getItem());
        String description = "item." + id.getNamespace() + "." + id.getPath() + ".desc";
        if (I18n.exists(description)) {
            words.add(Component.translatable(description));
        }
        return words;
    }

    /** A cor do chat vira a tinta do caderno: as claras sumiriam no papel. */
    private static int ink(Component text) {
        TextColor color = text.getStyle().getColor();
        if (color == null) {
            return InterfaceArt.INK_SOFT;
        }
        if (is(color, ChatFormatting.RED) || is(color, ChatFormatting.DARK_RED)) {
            return InterfaceArt.RED;
        }
        if (is(color, ChatFormatting.GOLD) || is(color, ChatFormatting.YELLOW)) {
            return InterfaceArt.OCHRE;
        }
        return is(color, ChatFormatting.GREEN) ? InterfaceArt.GREEN : InterfaceArt.INK_SOFT;
    }

    private static boolean is(TextColor color, ChatFormatting format) {
        return color.equals(TextColor.fromLegacyFormat(format));
    }

    /** O nome do número, com maiúscula. */
    public static String statName(String key) {
        String name = Component.translatableWithFallback(ItemCard.nameKey(key),
                Component.translatable("screen.oldstories.skills.value.generic").getString()).getString();
        return name.isEmpty() ? name : Character.toUpperCase(name.charAt(0)) + name.substring(1);
    }
}
