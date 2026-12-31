package com.oldstories.client.notebook;

import java.util.ArrayList;
import java.util.List;

import com.oldstories.client.ItemCard;
import com.oldstories.client.ui.InterfaceArt;
import com.oldstories.client.ui.TextColumn;
import com.oldstories.network.SyncSkillTreePayload.Milestone;
import com.oldstories.network.SyncSkillTreePayload.NodeView;
import com.oldstories.network.SyncSkillTreePayload.Requirement;
import com.oldstories.network.SyncSkillTreePayload.ValueRow;

import net.minecraft.client.resources.language.I18n;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.MutableComponent;

/** O que a página escreve de uma skill: os números de agora e do próximo rank, o marco, o que ela pede e com o que combina. */
final class SkillNote {
    private SkillNote() {}

    static void write(TextColumn column, NodeView node) {
        if (!node.exists()) {
            column.text(Component.translatable("screen.oldstories.skills.under_construction"), InterfaceArt.INK_PALE);
            return;
        }
        number(column, Component.translatable("screen.oldstories.skills.value.mana"), node.mana(), node, false);
        float[] cooldown = new float[node.cooldown().length];
        for (int i = 0; i < cooldown.length; i++) {
            cooldown[i] = node.cooldown()[i];
        }
        number(column, Component.translatable("screen.oldstories.skills.value.cooldown"), cooldown, node, true);
        for (ValueRow row : node.values()) {
            // o golpe da arma mede a potência pelo dano dela, não pelo Poder Mágico
            String segment = row.path().endsWith("strike.power") ? "strike_power" : row.path().substring(row.path().lastIndexOf('.') + 1);
            // a skill pode ter o próprio nome para um valor ("skill.oldstories.value.<skill>.<campo>"); "-" o esconde
            String own = "skill.oldstories.value." + node.skill().getPath() + "." + segment;
            if (I18n.exists(own) && "-".equals(I18n.get(own))) {
                continue;
            }
            String label = "skill.oldstories.value." + segment;
            String stat = "stat.oldstories." + segment;
            number(column, Component.translatable(I18n.exists(own) ? own : I18n.exists(label) ? label
                    : I18n.exists(stat) ? stat : "screen.oldstories.skills.value.generic"), row.perRank(), node,
                    segment.endsWith("_ticks") || segment.equals("ticks"));
        }
        Milestone milestone = node.nextMilestone();
        if (milestone != null) {
            column.gap(5).item("miudo_cima", InterfaceArt.OCHRE, Component.translatable("screen.oldstories.skills.milestone", milestone.rank(),
                    milestone.text().isEmpty() ? Component.translatable("screen.oldstories.skills.milestone_unnamed")
                            : Component.literal(milestone.text())), InterfaceArt.OCHRE, null, 0);
        }
        requires(column, node);
        if (!node.combos().isEmpty()) {
            column.rule(Component.translatable("screen.oldstories.skills.combos"));
            for (String combo : node.combos()) {
                column.item("miudo_direita", InterfaceArt.INK_SOFT, Component.literal(combo), InterfaceArt.INK, null, 0);
            }
        }
    }

    private static void requires(TextColumn column, NodeView node) {
        if (node.requires().isEmpty() && !node.flagLocked()) {
            return;
        }
        column.gap(5);
        List<String> any = new ArrayList<>();
        for (Requirement need : node.requires()) {
            if (need.any()) {
                any.add(need.name() + " " + need.rank());
            } else {
                need(column, Component.translatable("screen.oldstories.skills.requires", need.name(), need.rank()), need.met());
            }
        }
        if (!any.isEmpty()) {
            need(column, Component.translatable("screen.oldstories.skills.requires_any", String.join(" / ", any)), node.anyMet());
        }
        if (node.flagLocked()) {
            column.item("miudo_cadeado", InterfaceArt.RED, Component.translatable("screen.oldstories.skills.flag_locked"), InterfaceArt.RED, null, 0);
        }
    }

    private static void need(TextColumn column, Component text, boolean met) {
        int color = met ? InterfaceArt.GREEN : InterfaceArt.RED;
        column.item(met ? "miudo_visto" : "miudo_fechar", color, text, color, null, 0);
    }

    /** "Rótulo   atual → próximo". Rank 0: o valor do rank 1. Rank máximo, ou valor igual no próximo: só o atual. */
    private static void number(TextColumn column, Component label, float[] perRank, NodeView node, boolean ticks) {
        boolean any = false;
        for (float value : perRank) {
            any |= value != 0F;
        }
        if (!any) {
            return;
        }
        float now = perRank[Math.min(Math.max(1, node.rank()), perRank.length) - 1];
        MutableComponent shown = Component.literal(format(now, ticks));
        if (node.rank() > 0 && node.rank() < Math.min(node.maxRank(), perRank.length) && perRank[node.rank()] != now) {
            shown.append(Component.literal("  →  ").withColor(InterfaceArt.INK_PALE))
                    .append(Component.literal(format(perRank[node.rank()], ticks)).withColor(InterfaceArt.GREEN));
        }
        column.item(null, 0, label, InterfaceArt.INK_SOFT, shown, InterfaceArt.INK);
    }

    private static String format(float value, boolean ticks) {
        return ItemCard.shown("", ticks ? value / 20F : value) + (ticks ? " s" : "");
    }
}
