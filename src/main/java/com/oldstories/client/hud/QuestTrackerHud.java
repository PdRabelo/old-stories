package com.oldstories.client.hud;

import com.oldstories.OldStories;
import com.oldstories.client.ClientQuestLog;
import com.oldstories.client.ui.InterfaceArt;
import com.oldstories.client.ui.InterfaceArt.Align;
import com.oldstories.client.ui.InterfaceLayout;
import com.oldstories.network.SyncQuestLogPayload;

import net.minecraft.client.DeltaTracker;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;

/**
 * As missões em curso, no canto direito, na letra do caderno: o nome, os objetivos (com um visto no que já foi) e a quem voltar
 * quando está pronta. Some enquanto há um chefe na tela.
 */
public final class QuestTrackerHud {
    private QuestTrackerHud() {}

    public static final ResourceLocation ID = ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "quest_tracker");

    /** Quantas missões aparecem (o resto fica no diário). */
    private static final int MAX_SHOWN = 3;
    /** Do texto até a borda direita, onde ficam as marcas. */
    private static final int MARK = 16;
    private static final int GAP = 8;

    private static final int COLOR_TEXT = 0xFFE6E1D6;
    private static final int COLOR_DONE = 0xFF9CC47E;

    public static void render(GuiGraphics g, DeltaTracker delta) {
        Minecraft mc = Minecraft.getInstance();
        if (mc.player == null || mc.screen != null || ClientQuestLog.active().isEmpty() || BossBarHud.isShown()) {
            return;
        }
        int[] at = InterfaceLayout.ints("luta.missao");           // margem direita, y, altura da linha
        HudSheet.push(g, HudSheet.TOP);
        int right = HudSheet.right() - at[0];
        int y = at[1];
        int shown = 0;
        for (SyncQuestLogPayload.Entry entry : ClientQuestLog.active()) {
            if (shown++ >= MAX_SHOWN) {
                break;
            }
            InterfaceArt.outlined(g, InterfaceArt.bold(Component.literal(entry.name())), right, y, InterfaceArt.BRASS, Align.RIGHT);
            y += at[2] + 2;
            for (SyncQuestLogPayload.Objective objective : entry.objectives()) {
                Component line = Component.empty().append(objective.label()).append("  " + objective.progress() + "/" + objective.required());
                line(g, line, right, y, objective.done() ? COLOR_DONE : COLOR_TEXT, objective.done() ? "miudo_visto" : null);
                y += at[2];
            }
            if (entry.ready() && !entry.turnIn().isEmpty()) {
                line(g, Component.translatable("quest.oldstories.turn_in", entry.turnIn()), right, y, InterfaceArt.BRASS, "miudo_direita");
                y += at[2];
            }
            y += GAP;
        }
        g.pose().popPose();
    }

    private static void line(GuiGraphics g, Component text, int right, int y, int color, String mark) {
        InterfaceArt.outlined(g, InterfaceArt.body(text), right - MARK, y, color, Align.RIGHT);
        if (mark == null) {
            g.fill(right - 8, y + 2, right - 2, y + 8, InterfaceArt.NIGHT);
            g.fill(right - 7, y + 3, right - 3, y + 7, color);
        } else {
            InterfaceArt.symbol(g, mark, right - 4, y + 6, InterfaceArt.NIGHT);
            InterfaceArt.symbol(g, mark, right - 5, y + 5, color);
        }
    }
}
