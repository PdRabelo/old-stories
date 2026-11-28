package com.oldstories.client.screen;

import java.util.ArrayList;
import java.util.List;

import org.jetbrains.annotations.Nullable;

import com.oldstories.client.render.PosterGui;
import com.oldstories.network.OpenPosterPayload;
import com.oldstories.network.PosterActionPayload;
import com.oldstories.network.SyncQuestLogPayload;

import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.components.Button;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.network.chat.Component;
import net.minecraft.util.FormattedCharSequence;
import net.neoforged.neoforge.network.PacketDistributor;

/**
 * O cartaz ampliado (HISTORIA_MODELO.md 13.5 e a E3 da ficha do cartaz): o cartaz 1x1 em cima e, embaixo, o texto
 * de verdade da quest (descrição, objetivos com contagem, prêmio, onde entregar, o que falta). Botões fora do papel:
 * Voltar e, conforme o caso, Aceitar (cartaz da parede) ou Desistir (contrato aberto pelo diário).
 */
public class PosterScreen extends Screen {
    private static final int PAPER_WIDTH = 200;
    private static final int PAD = 10;
    private static final int LINE = 10;
    private static final int BUTTON_HEIGHT = 20;

    private static final int PAPER = 0xFFD8BC88;
    private static final int PAPER_EDGE = 0xFF6E5236;
    private static final int INK = 0xFF2B1C14;
    private static final int RED = 0xFF8C2218;
    private static final int GREEN = 0xFF2E6E2A;
    private static final int MUTED = 0xFF6E5A44;

    private record Line(FormattedCharSequence text, int color, int right) {}

    private final OpenPosterPayload view;
    @Nullable
    private final Screen parent;
    private final List<Line> lines = new ArrayList<>();
    private int left;
    private int top;
    private int paperHeight;
    private int textTop;
    private int visible;
    private int scroll;

    public PosterScreen(OpenPosterPayload view, @Nullable Screen parent) {
        super(Component.literal(view.title()));
        this.view = view;
        this.parent = parent;
    }

    @Override
    protected void init() {
        buildLines();
        int full = PAD + PosterGui.HEIGHT + 6 + lines.size() * LINE + PAD;
        paperHeight = Math.min(full, height - BUTTON_HEIGHT - 24);
        left = (width - PAPER_WIDTH) / 2;
        top = Math.max(6, (height - paperHeight - BUTTON_HEIGHT - 8) / 2);
        textTop = top + PAD + PosterGui.HEIGHT + 6;
        visible = Math.max(1, (top + paperHeight - PAD - textTop) / LINE);
        scroll = 0;

        int buttonY = top + paperHeight + 6;
        boolean second = view.button() != OpenPosterPayload.Button.NONE;
        int buttonWidth = second ? PAPER_WIDTH / 2 - 2 : PAPER_WIDTH;
        addRenderableWidget(Button.builder(Component.translatable("poster.oldstories.view.back"), b -> onClose())
                .bounds(left, buttonY, buttonWidth, BUTTON_HEIGHT).build());
        if (view.button() == OpenPosterPayload.Button.ACCEPT && view.pos().isPresent()) {
            addRenderableWidget(Button.builder(Component.translatable("poster.oldstories.view.accept"), b ->
                            PacketDistributor.sendToServer(PosterActionPayload.accept(view.pos().get())))
                    .bounds(left + PAPER_WIDTH / 2 + 2, buttonY, buttonWidth, BUTTON_HEIGHT).build());
        } else if (view.button() == OpenPosterPayload.Button.ABANDON) {
            addRenderableWidget(Button.builder(Component.translatable("poster.oldstories.view.abandon"), b -> {
                        PacketDistributor.sendToServer(
                                PosterActionPayload.onQuest(PosterActionPayload.Action.ABANDON, view.quest()));
                        onClose();
                    })
                    .bounds(left + PAPER_WIDTH / 2 + 2, buttonY, buttonWidth, BUTTON_HEIGHT).build());
        }
    }

    private void buildLines() {
        lines.clear();
        int textWidth = PAPER_WIDTH - PAD * 2;
        lines.add(new Line(Component.literal(view.title()).withStyle(s -> s.withBold(true)).getVisualOrderText(),
                INK, -1));
        if (!view.description().isEmpty()) {
            for (FormattedCharSequence part : font.split(Component.literal(view.description()), textWidth)) {
                lines.add(new Line(part, INK, -1));
            }
        }
        lines.add(new Line(FormattedCharSequence.EMPTY, INK, -1));
        for (SyncQuestLogPayload.Objective objective : view.objectives()) {
            int right = objective.done() ? GREEN : RED;
            String count = objective.progress() + "/" + objective.required();
            int countWidth = font.width(count) + 4;
            List<FormattedCharSequence> parts = font.split(Component.literal("• ").append(objective.label()),
                    textWidth - countWidth);
            for (int i = 0; i < parts.size(); i++) {      // a contagem vai na primeira linha, à direita
                lines.add(new Line(parts.get(i), objective.done() ? GREEN : INK, i == 0 ? right : -1));
            }
        }
        if (!view.reward().getString().isEmpty()) {
            lines.add(new Line(view.reward().getVisualOrderText(), RED, -1));
        }
        if (!view.turnIn().getString().isEmpty()) {
            lines.add(new Line(view.turnIn().getVisualOrderText(), INK, -1));
        }
        for (Component note : view.notes()) {
            for (FormattedCharSequence part : font.split(note, textWidth)) {
                lines.add(new Line(part, MUTED, -1));
            }
        }
    }

    @Override
    public void renderBackground(GuiGraphics graphics, int mouseX, int mouseY, float partialTick) {
        super.renderBackground(graphics, mouseX, mouseY, partialTick);
        graphics.fill(left + 3, top + 3, left + PAPER_WIDTH + 3, top + paperHeight + 3, 0x70000000);
        graphics.fill(left, top, left + PAPER_WIDTH, top + paperHeight, PAPER);
        graphics.renderOutline(left, top, PAPER_WIDTH, paperHeight, PAPER_EDGE);
    }

    @Override
    public void render(GuiGraphics graphics, int mouseX, int mouseY, float partialTick) {
        super.render(graphics, mouseX, mouseY, partialTick);
        int posterX = left + (PAPER_WIDTH - PosterGui.WIDTH) / 2;
        int posterY = top + PAD;
        PosterGui.draw(graphics, font, view.summary(), posterX, posterY);
        String stamp = switch (view.stamp()) {
            case "accepted" -> Component.translatable("poster.oldstories.stamp.accepted").getString();
            case "ready" -> Component.translatable("poster.oldstories.stamp.ready").getString();
            case "done" -> Component.translatable("poster.oldstories.stamp.done").getString();
            default -> "";
        };
        if (!stamp.isEmpty()) {
            PosterGui.stamp(graphics, font, stamp, posterX + PosterGui.WIDTH / 2, posterY + PosterGui.HEIGHT / 2,
                    view.stamp().equals("accepted") ? 0xFF8C2218 : 0xFF2E6E2A);
        }
        int textWidth = PAPER_WIDTH - PAD * 2;
        for (int i = 0; i < visible && scroll + i < lines.size(); i++) {
            Line line = lines.get(scroll + i);
            int y = textTop + i * LINE;
            graphics.drawString(font, line.text(), left + PAD, y, line.color(), false);
            if (line.right() != -1) {
                SyncQuestLogPayload.Objective objective = objectiveAt(scroll + i);
                if (objective != null) {
                    String count = objective.progress() + "/" + objective.required();
                    graphics.drawString(font, count, left + PAD + textWidth - font.width(count), y, line.right(), false);
                }
            }
        }
        if (lines.size() > visible) {
            String more = (scroll + visible < lines.size()) ? "▼" : "▲";
            graphics.drawString(font, more, left + PAPER_WIDTH - PAD, top + paperHeight - PAD, MUTED, false);
        }
    }

    /** O objetivo cuja primeira linha é a linha {@code index}. */
    @Nullable
    private SyncQuestLogPayload.Objective objectiveAt(int index) {
        int seen = 0;
        for (int i = 0; i < lines.size(); i++) {
            if (lines.get(i).right() != -1) {
                if (i == index) {
                    return seen < view.objectives().size() ? view.objectives().get(seen) : null;
                }
                seen++;
            }
        }
        return null;
    }

    /** Para onde o Voltar leva (o diário, se veio dele). */
    @Nullable
    public Screen parent() {
        return parent;
    }

    @Override
    public boolean mouseScrolled(double mouseX, double mouseY, double scrollX, double scrollY) {
        int max = Math.max(0, lines.size() - visible);
        scroll = Math.max(0, Math.min(max, scroll + (scrollY > 0 ? -1 : 1)));
        return true;
    }

    @Override
    public void onClose() {
        if (minecraft != null) {
            minecraft.setScreen(parent);
        }
    }

    @Override
    public boolean isPauseScreen() {
        return false;
    }
}
