package com.oldstories.client.screen;

import java.util.ArrayList;
import java.util.List;

import com.oldstories.client.ClientKeys;
import com.oldstories.client.ClientQuestLog;
import com.oldstories.network.SyncQuestLogPayload;

import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.network.chat.Component;
import net.minecraft.util.FormattedCharSequence;

/**
 * Diário de quests (tecla J): as ativas, com descrição e objetivos, e a lista das concluídas.
 * Rola com a roda do mouse.
 */
public class QuestJournalScreen extends Screen {
    private static final int PANEL_WIDTH = 300;
    private static final int PANEL_HEIGHT = 210;
    private static final int PADDING = 10;
    private static final int LINE_HEIGHT = 10;
    private static final int CONTENT_TOP = 24;

    private static final int COLOR_PANEL = 0xE0101418;
    private static final int COLOR_PANEL_BORDER = 0xFF6B5A3A;
    private static final int COLOR_TITLE = 0xFFE8D5A3;
    private static final int COLOR_NAME = 0xFFF2C14E;
    private static final int COLOR_TEXT = 0xFFDDDDDD;
    private static final int COLOR_MUTED = 0xFF8A8A8A;
    private static final int COLOR_DONE = 0xFF7FD13B;
    private static final int COLOR_READY = 0xFFFFE066;

    /** Uma linha pronta para desenhar. */
    private record Line(FormattedCharSequence text, int color, int indent) {}

    private int left;
    private int top;
    private int scroll;

    public QuestJournalScreen() {
        super(Component.translatable("screen.oldstories.journal"));
    }

    @Override
    protected void init() {
        left = (width - PANEL_WIDTH) / 2;
        top = (height - PANEL_HEIGHT) / 2;
    }

    private int visibleLines() {
        return (PANEL_HEIGHT - CONTENT_TOP - PADDING) / LINE_HEIGHT;
    }

    /** Monta todas as linhas do diário (refeito a cada quadro: o registro pode mudar com a tela aberta). */
    private List<Line> buildLines() {
        int textWidth = PANEL_WIDTH - PADDING * 2;
        List<Line> lines = new ArrayList<>();
        List<SyncQuestLogPayload.Entry> active = ClientQuestLog.active();
        if (active.isEmpty()) {
            lines.add(new Line(Component.translatable("screen.oldstories.journal.none").getVisualOrderText(), COLOR_MUTED, 0));
        }
        for (SyncQuestLogPayload.Entry entry : active) {
            lines.add(new Line(Component.literal(entry.name()).getVisualOrderText(), COLOR_NAME, 0));
            if (!entry.description().isEmpty()) {
                for (FormattedCharSequence part : font.split(Component.literal(entry.description()), textWidth - 6)) {
                    lines.add(new Line(part, COLOR_TEXT, 6));
                }
            }
            for (SyncQuestLogPayload.Objective objective : entry.objectives()) {
                Component text = Component.literal("• ").append(objective.label())
                        .append("  " + objective.progress() + "/" + objective.required());
                lines.add(new Line(text.getVisualOrderText(), objective.done() ? COLOR_DONE : COLOR_TEXT, 6));
            }
            if (entry.ready() && !entry.turnIn().isEmpty()) {
                Component text = Component.literal("→ ").append(Component.translatable("quest.oldstories.turn_in", entry.turnIn()));
                lines.add(new Line(text.getVisualOrderText(), COLOR_READY, 6));
            }
            lines.add(new Line(FormattedCharSequence.EMPTY, COLOR_TEXT, 0));
        }
        if (!ClientQuestLog.factions().isEmpty()) {
            lines.add(new Line(Component.translatable("screen.oldstories.journal.factions").getVisualOrderText(), COLOR_TITLE, 0));
            for (String faction : ClientQuestLog.factions()) {
                lines.add(new Line(Component.literal("• " + faction).getVisualOrderText(), COLOR_MUTED, 6));
            }
            lines.add(new Line(FormattedCharSequence.EMPTY, COLOR_TEXT, 0));
        }
        if (!ClientQuestLog.completed().isEmpty()) {
            lines.add(new Line(Component.translatable("screen.oldstories.journal.completed").getVisualOrderText(), COLOR_TITLE, 0));
            List<String> completed = ClientQuestLog.completed();
            for (int i = completed.size() - 1; i >= 0; i--) {
                lines.add(new Line(Component.literal("✔ " + completed.get(i)).getVisualOrderText(), COLOR_MUTED, 6));
            }
        }
        return lines;
    }

    /** A mesma tecla que abre também fecha. */
    @Override
    public boolean keyPressed(int keyCode, int scanCode, int modifiers) {
        if (ClientKeys.QUEST_JOURNAL.matches(keyCode, scanCode)) {
            onClose();
            return true;
        }
        return super.keyPressed(keyCode, scanCode, modifiers);
    }

    @Override
    public boolean mouseScrolled(double mouseX, double mouseY, double scrollX, double scrollY) {
        int max = Math.max(0, buildLines().size() - visibleLines());
        scroll = Math.max(0, Math.min(max, scroll + (scrollY > 0 ? -3 : 3)));
        return true;
    }

    @Override
    public void renderBackground(GuiGraphics graphics, int mouseX, int mouseY, float partialTick) {
        super.renderBackground(graphics, mouseX, mouseY, partialTick);
        graphics.fill(left, top, left + PANEL_WIDTH, top + PANEL_HEIGHT, COLOR_PANEL);
        graphics.renderOutline(left, top, PANEL_WIDTH, PANEL_HEIGHT, COLOR_PANEL_BORDER);
    }

    @Override
    public void render(GuiGraphics graphics, int mouseX, int mouseY, float partialTick) {
        super.render(graphics, mouseX, mouseY, partialTick);
        graphics.drawString(font, title, left + PADDING, top + 8, COLOR_TITLE, false);

        List<Line> lines = buildLines();
        scroll = Math.max(0, Math.min(scroll, Math.max(0, lines.size() - visibleLines())));
        int y = top + CONTENT_TOP;
        for (int i = scroll; i < lines.size() && i < scroll + visibleLines(); i++) {
            Line line = lines.get(i);
            graphics.drawString(font, line.text(), left + PADDING + line.indent(), y, line.color(), false);
            y += LINE_HEIGHT;
        }
        if (lines.size() > visibleLines()) {
            String page = (scroll + 1) + "-" + Math.min(lines.size(), scroll + visibleLines()) + "/" + lines.size();
            graphics.drawString(font, page, left + PANEL_WIDTH - PADDING - font.width(page), top + 8, COLOR_MUTED, false);
        }
    }

    @Override
    public boolean isPauseScreen() {
        return false;
    }
}
