package com.oldstories.client.hud;

import com.oldstories.OldStories;
import com.oldstories.client.ClientQuestLog;
import com.oldstories.network.SyncQuestLogPayload;

import net.minecraft.client.DeltaTracker;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.Font;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;

/**
 * Acompanhamento das quests ativas, no canto direito da tela:
 *
 *   Ameaça na estrada
 *    • Derrotar Saqueador  3/4
 *    • Derrotar Arqueiro Saqueador  2/2   (verde quando cumprido)
 *    → Volte a Aldric                      (quando pronta)
 */
public final class QuestTrackerHud {
    private QuestTrackerHud() {}

    public static final ResourceLocation ID = ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "quest_tracker");

    /** Quantas quests aparecem (o resto fica no diário). */
    private static final int MAX_SHOWN = 3;
    private static final int MARGIN = 6;
    private static final int LINE_HEIGHT = 10;
    private static final int TOP = 60;

    private static final int COLOR_BACKGROUND = 0x60000000;
    private static final int COLOR_NAME = 0xFFE8D5A3;
    private static final int COLOR_TEXT = 0xFFDDDDDD;
    private static final int COLOR_DONE = 0xFF7FD13B;
    private static final int COLOR_READY = 0xFFFFE066;

    public static void render(GuiGraphics graphics, DeltaTracker deltaTracker) {
        Minecraft mc = Minecraft.getInstance();
        if (mc.player == null || mc.screen != null || ClientQuestLog.active().isEmpty()) {
            return;
        }
        Font font = mc.font;
        int right = graphics.guiWidth() - MARGIN;
        int y = TOP;
        int shown = 0;
        for (SyncQuestLogPayload.Entry entry : ClientQuestLog.active()) {
            if (shown++ >= MAX_SHOWN) {
                break;
            }
            // Mede a largura do bloco para o fundo.
            int width = font.width(entry.name());
            for (SyncQuestLogPayload.Objective objective : entry.objectives()) {
                width = Math.max(width, font.width(objectiveLine(objective)));
            }
            Component turnIn = turnInLine(entry);
            if (turnIn != null) {
                width = Math.max(width, font.width(turnIn));
            }
            int lines = 1 + entry.objectives().size() + (turnIn != null ? 1 : 0);
            int left = right - width;
            graphics.fill(left - 3, y - 2, right + 3, y + lines * LINE_HEIGHT, COLOR_BACKGROUND);

            graphics.drawString(font, entry.name(), left, y, COLOR_NAME, true);
            y += LINE_HEIGHT;
            for (SyncQuestLogPayload.Objective objective : entry.objectives()) {
                graphics.drawString(font, objectiveLine(objective), left, y,
                        objective.done() ? COLOR_DONE : COLOR_TEXT, true);
                y += LINE_HEIGHT;
            }
            if (turnIn != null) {
                graphics.drawString(font, turnIn, left, y, COLOR_READY, true);
                y += LINE_HEIGHT;
            }
            y += 6;
        }
    }

    private static Component objectiveLine(SyncQuestLogPayload.Objective objective) {
        return Component.literal(" • ").append(objective.label())
                .append("  " + objective.progress() + "/" + objective.required());
    }

    private static Component turnInLine(SyncQuestLogPayload.Entry entry) {
        if (!entry.ready() || entry.turnIn().isEmpty()) {
            return null;
        }
        return Component.literal(" → ").append(Component.translatable("quest.oldstories.turn_in", entry.turnIn()));
    }
}
