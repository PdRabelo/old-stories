package com.oldstories.client.screen;

import java.util.ArrayList;
import java.util.List;

import com.oldstories.client.ClientKeys;
import com.oldstories.client.notebook.NotebookPage;
import com.oldstories.client.ClientProfessions;
import com.oldstories.client.ClientQuestLog;
import com.oldstories.client.ClientSmithKnowledge;
import com.oldstories.client.render.PosterGui;
import com.oldstories.network.PosterActionPayload;
import com.oldstories.network.SyncProfessionsPayload;
import com.oldstories.network.SyncQuestLogPayload;
import com.oldstories.network.SyncSmithKnowledgePayload;
import com.oldstories.quest.QuestManager;

import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.network.chat.Component;
import net.minecraft.util.FormattedCharSequence;
import net.neoforged.neoforge.network.PacketDistributor;

/**
 * Diário de quests (tecla J), em três abas:
 * <ul>
 * <li><b>Quests</b>: as ativas, com descrição e objetivos, as facções e as concluídas (rola com a roda do mouse);</li>
 * <li><b>Contratos</b>: os contratos da Guilda como os cartazes arrancados do quadro, pregados lado a lado numa
 * tábua, com o alvo e a contagem embaixo (HISTORIA_MODELO.md 13.5). Clique num cartaz abre o cartaz ampliado, com
 * Desistir.</li>
 * <li><b>Ofícios</b>: a profissão de coleta e a de ofício, com nível, XP e o que cada nível libera
 * (docs/OFICIOS_FERRARIA.md 4.2).</li>
 * </ul>
 */
public class QuestJournalScreen extends Screen {
    private static final int PANEL_WIDTH = 300;
    private static final int PANEL_HEIGHT = 216;
    private static final int PADDING = 10;
    private static final int LINE_HEIGHT = 10;
    private static final int CONTENT_TOP = 38;
    private static final int TAB_Y = 21;
    private static final int TAB_HEIGHT = 12;
    /** A tábua onde os contratos ficam pregados. */
    private static final int BOARD_TOP = 36;
    private static final int BOARD_HEIGHT = 160;
    private static final int SLOT_STEP = 96;

    private static final int COLOR_PANEL = 0xE0101418;
    private static final int COLOR_PANEL_BORDER = 0xFF6B5A3A;
    private static final int COLOR_TITLE = 0xFFE8D5A3;
    private static final int COLOR_NAME = 0xFFF2C14E;
    private static final int COLOR_TEXT = 0xFFDDDDDD;
    private static final int COLOR_MUTED = 0xFF8A8A8A;
    private static final int COLOR_DONE = 0xFF7FD13B;
    private static final int COLOR_READY = 0xFFFFE066;
    private static final int COLOR_BOARD = 0xFF5C422A;
    private static final int COLOR_BOARD_LINE = 0xFF4E3824;
    private static final int COLOR_CREAM = 0xFFECDAB4;
    private static final int COLOR_STAMP = 0xFF8C2218;

    private enum Tab { QUESTS, CONTRACTS, CRAFTS }

    /** A última aba aberta (o diário volta nela). */
    private static Tab tab = Tab.QUESTS;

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
        top = (height - PANEL_HEIGHT) / 2 + 9;     // espaço para as abas em cima
        CharacterTabs.addButtons(NotebookPage.DIARY, left, top, PANEL_WIDTH, this::addRenderableWidget);
    }

    private int visibleLines() {
        return (PANEL_HEIGHT - CONTENT_TOP - PADDING) / LINE_HEIGHT;
    }

    private static List<SyncQuestLogPayload.Entry> contracts() {
        return ClientQuestLog.active().stream().filter(SyncQuestLogPayload.Entry::contract).toList();
    }

    /** Monta todas as linhas da aba Quests (refeito a cada quadro: o registro pode mudar com a tela aberta). */
    private List<Line> buildLines() {
        int textWidth = PANEL_WIDTH - PADDING * 2;
        List<Line> lines = new ArrayList<>();
        List<SyncQuestLogPayload.Entry> active = ClientQuestLog.active();
        if (active.stream().allMatch(SyncQuestLogPayload.Entry::contract)) {
            lines.add(new Line(Component.translatable("screen.oldstories.journal.none").getVisualOrderText(), COLOR_MUTED, 0));
        }
        for (SyncQuestLogPayload.Entry entry : active) {
            if (entry.contract()) {
                continue;                                 // os contratos ficam na aba deles
            }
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

    /** As linhas da aba Ofícios: um bloco por slot (coleta, ofício). */
    private List<Line> buildCraftLines() {
        int textWidth = PANEL_WIDTH - PADDING * 2;
        List<Line> lines = new ArrayList<>();
        for (boolean gathering : new boolean[] {true, false}) {
            Component slot = Component.translatable(gathering ? "screen.oldstories.journal.crafts.gathering"
                    : "screen.oldstories.journal.crafts.craft");
            SyncProfessionsPayload.Entry e = ClientProfessions.slot(gathering);
            lines.add(new Line(slot.getVisualOrderText(), COLOR_TITLE, 0));
            if (e == null) {
                for (FormattedCharSequence part : font.split(Component.translatable(
                        "screen.oldstories.journal.crafts.empty"), textWidth - 6)) {
                    lines.add(new Line(part, COLOR_MUTED, 6));
                }
                lines.add(new Line(FormattedCharSequence.EMPTY, COLOR_TEXT, 0));
                continue;
            }
            Component head = Component.literal(e.name() + "  ").append(Component.translatable(
                    "screen.oldstories.journal.crafts.level", e.level(), e.maxLevel()));
            lines.add(new Line(head.getVisualOrderText(), COLOR_NAME, 6));
            Component xp = e.xpToNext() > 0
                    ? Component.translatable("screen.oldstories.journal.crafts.xp", e.xp(), e.xpToNext())
                    : Component.translatable("screen.oldstories.journal.crafts.max");
            lines.add(new Line(xp.getVisualOrderText(), COLOR_TEXT, 6));
            if (!e.description().isEmpty()) {
                for (FormattedCharSequence part : font.split(Component.literal(e.description()), textWidth - 6)) {
                    lines.add(new Line(part, COLOR_MUTED, 6));
                }
            }
            for (SyncProfessionsPayload.Unlock u : e.unlocks()) {
                boolean open = e.level() >= u.level();
                Component text = Component.literal((open ? "✔ " : "• ") + u.level() + "  " + u.text());
                lines.add(new Line(text.getVisualOrderText(), open ? COLOR_DONE : COLOR_MUTED, 6));
            }
            if (e.id().equals(ClientSmithKnowledge.profession())) {
                notebookLines(lines, e.level(), textWidth);
            }
            lines.add(new Line(FormattedCharSequence.EMPTY, COLOR_TEXT, 0));
        }
        return lines;
    }

    /**
     * O que o ferreiro sabe (O8-5, docs/OFICIOS_FERRARIA.md 4.2 e 12): as receitas conhecidas e o caderno de ligas, com
     * os ingredientes de cada uma. Só o que se sabe (de saída ou lido no esboço); o que pede nível acima do atual fica
     * apagado, com o nível.
     */
    private void notebookLines(List<Line> lines, int level, int textWidth) {
        for (boolean alloys : new boolean[] {false, true}) {
            List<SyncSmithKnowledgePayload.Entry> known = ClientSmithKnowledge.entries().stream()
                    .filter(k -> k.alloy() == alloys && k.known()).toList();
            lines.add(new Line(FormattedCharSequence.EMPTY, COLOR_TEXT, 0));
            lines.add(new Line(Component.translatable(alloys ? "screen.oldstories.journal.crafts.alloys"
                    : "screen.oldstories.journal.crafts.recipes").getVisualOrderText(), COLOR_TITLE, 6));
            if (known.isEmpty()) {
                for (FormattedCharSequence part : font.split(Component.translatable(alloys
                        ? "screen.oldstories.journal.crafts.alloys.none"
                        : "screen.oldstories.journal.crafts.recipes.none"), textWidth - 12)) {
                    lines.add(new Line(part, COLOR_MUTED, 12));
                }
                continue;
            }
            for (SyncSmithKnowledgePayload.Entry k : known) {
                boolean open = level >= k.level();
                Component text = Component.literal("• ").append(k.name()).append("  ").append(Component.translatable(
                        "screen.oldstories.journal.crafts.needs", k.level()));
                lines.add(new Line(text.getVisualOrderText(), open ? COLOR_NAME : COLOR_MUTED, 12));
                if (alloys && !k.detail().getString().isEmpty()) {
                    for (FormattedCharSequence part : font.split(k.detail(), textWidth - 20)) {
                        lines.add(new Line(part, open ? COLOR_TEXT : COLOR_MUTED, 20));
                    }
                }
            }
        }
    }

    /** As linhas da aba aberta que rola (Quests ou Ofícios). */
    private List<Line> currentLines() {
        return tab == Tab.CRAFTS ? buildCraftLines() : buildLines();
    }

    // --- abas

    private Component tabLabel(Tab which) {
        return switch (which) {
            case QUESTS -> Component.translatable("screen.oldstories.journal.tab.quests");
            case CONTRACTS -> Component.translatable("screen.oldstories.journal.tab.contracts", contracts().size(),
                    QuestManager.MAX_ACTIVE_CONTRACTS);
            case CRAFTS -> Component.translatable("screen.oldstories.journal.tab.crafts");
        };
    }

    /** {x início, x fim} de cada aba. */
    private int[][] tabBounds() {
        int x = left + PADDING;
        int[][] out = new int[Tab.values().length][];
        for (int i = 0; i < out.length; i++) {
            int w = font.width(tabLabel(Tab.values()[i])) + 10;
            out[i] = new int[] {x, x + w};
            x += w + 4;
        }
        return out;
    }

    private int slotX(int index) {
        return left + PADDING + 4 + index * SLOT_STEP;
    }

    private int slotY() {
        return top + BOARD_TOP + 6;
    }

    // --- entrada

    /** A mesma tecla que abre também fecha. */
    @Override
    public boolean keyPressed(int keyCode, int scanCode, int modifiers) {
        if (ClientKeys.QUEST_JOURNAL.matches(keyCode, scanCode) || ClientKeys.NOTEBOOK.matches(keyCode, scanCode)) {
            onClose();
            return true;
        }
        return super.keyPressed(keyCode, scanCode, modifiers);
    }

    @Override
    public boolean mouseClicked(double mouseX, double mouseY, int button) {
        if (button == 0) {
            int[][] bounds = tabBounds();
            for (int i = 0; i < bounds.length; i++) {
                if (mouseX >= bounds[i][0] && mouseX < bounds[i][1]
                        && mouseY >= top + TAB_Y && mouseY < top + TAB_Y + TAB_HEIGHT) {
                    tab = Tab.values()[i];
                    scroll = 0;
                    return true;
                }
            }
            if (tab == Tab.CONTRACTS) {
                List<SyncQuestLogPayload.Entry> list = contracts();
                for (int i = 0; i < list.size() && i < QuestManager.MAX_ACTIVE_CONTRACTS; i++) {
                    int x = slotX(i);
                    int y = slotY();
                    if (mouseX >= x && mouseX < x + PosterGui.WIDTH && mouseY >= y && mouseY < y + PosterGui.HEIGHT) {
                        PacketDistributor.sendToServer(PosterActionPayload.onQuest(
                                PosterActionPayload.Action.VIEW_CONTRACT, list.get(i).id()));
                        return true;
                    }
                }
            }
        }
        return super.mouseClicked(mouseX, mouseY, button);
    }

    @Override
    public boolean mouseScrolled(double mouseX, double mouseY, double scrollX, double scrollY) {
        if (tab == Tab.CONTRACTS) {
            return true;
        }
        int max = Math.max(0, currentLines().size() - visibleLines());
        scroll = Math.max(0, Math.min(max, scroll + (scrollY > 0 ? -3 : 3)));
        return true;
    }

    // --- desenho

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
        int[][] bounds = tabBounds();
        for (int i = 0; i < bounds.length; i++) {
            Tab which = Tab.values()[i];
            if (which == tab) {
                graphics.fill(bounds[i][0], top + TAB_Y, bounds[i][1], top + TAB_Y + TAB_HEIGHT, 0xFF3C3020);
                graphics.renderOutline(bounds[i][0], top + TAB_Y, bounds[i][1] - bounds[i][0], TAB_HEIGHT, 0xFFAA8C50);
            }
            graphics.drawString(font, tabLabel(which), bounds[i][0] + 5, top + TAB_Y + 2,
                    which == tab ? COLOR_NAME : COLOR_MUTED, false);
        }
        if (tab == Tab.CONTRACTS) {
            renderContracts(graphics);
            return;
        }

        List<Line> lines = currentLines();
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

    /** Os contratos pregados na tábua, com o alvo e a contagem embaixo de cada um. */
    private void renderContracts(GuiGraphics graphics) {
        int boardLeft = left + PADDING;
        int boardRight = left + PANEL_WIDTH - PADDING;
        int boardTop = top + BOARD_TOP;
        graphics.fill(boardLeft, boardTop, boardRight, boardTop + BOARD_HEIGHT, COLOR_BOARD);
        for (int y = boardTop + 15; y < boardTop + BOARD_HEIGHT; y += 15) {
            graphics.fill(boardLeft, y, boardRight, y + 1, COLOR_BOARD_LINE);
        }
        List<SyncQuestLogPayload.Entry> list = contracts();
        if (list.isEmpty()) {
            int y = boardTop + 60;
            for (FormattedCharSequence part : font.split(Component.translatable("screen.oldstories.journal.no_contracts"),
                    boardRight - boardLeft - 20)) {
                graphics.drawCenteredString(font, part, (boardLeft + boardRight) / 2, y, COLOR_CREAM);
                y += LINE_HEIGHT;
            }
            return;
        }
        for (int i = 0; i < list.size() && i < QuestManager.MAX_ACTIVE_CONTRACTS; i++) {
            SyncQuestLogPayload.Entry entry = list.get(i);
            int x = slotX(i);
            int y = slotY();
            graphics.fill(x + 2, y + 2, x + PosterGui.WIDTH + 2, y + PosterGui.HEIGHT + 2, 0x60000000);
            PosterGui.draw(graphics, font, entry.poster().get(), x, y);
            int center = x + PosterGui.WIDTH / 2;
            if (entry.ready()) {
                PosterGui.stamp(graphics, font, Component.translatable("poster.oldstories.stamp.ready").getString(),
                        center, y + 46, COLOR_STAMP);
            }
            int ty = y + PosterGui.HEIGHT + 4;
            List<FormattedCharSequence> name = font.split(entry.poster().get().name(), PosterGui.WIDTH);
            for (int j = 0; j < Math.min(2, name.size()); j++) {
                graphics.drawCenteredString(font, name.get(j), center, ty, COLOR_CREAM);
                ty += LINE_HEIGHT;
            }
            if (!entry.objectives().isEmpty()) {
                SyncQuestLogPayload.Objective objective = entry.objectives().get(0);
                graphics.drawCenteredString(font, objective.progress() + "/" + objective.required(), center, ty,
                        entry.ready() ? COLOR_DONE : COLOR_TEXT);
                ty += LINE_HEIGHT;
            }
            if (entry.ready() && !entry.turnIn().isEmpty()) {
                graphics.drawCenteredString(font, "→ " + entry.turnIn(), center, ty, COLOR_READY);
            }
        }
    }

    @Override
    public boolean isPauseScreen() {
        return false;
    }
}
