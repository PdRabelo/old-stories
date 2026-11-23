package com.oldstories.client.screen;

import java.util.ArrayList;
import java.util.List;

import org.lwjgl.glfw.GLFW;

import com.oldstories.network.ChooseDialogueOptionPayload;
import com.oldstories.network.OpenDialoguePayload;

import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.components.Button;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.network.chat.Component;
import net.minecraft.util.FormattedCharSequence;
import net.neoforged.neoforge.network.PacketDistributor;

/**
 * Caixa de diálogo na parte de baixo da tela: nome do NPC, fala e respostas.
 * Teclas 1 a 9 escolhem a resposta; ESC sai da conversa.
 * A tela só mostra o que o servidor mandou e devolve a posição escolhida.
 */
public class DialogueScreen extends Screen {
    private static final int MAX_PANEL_WIDTH = 380;
    private static final int PADDING = 10;
    private static final int LINE_HEIGHT = 10;
    private static final int BUTTON_HEIGHT = 20;
    private static final int BUTTON_SPACING = 2;

    private static final int COLOR_PANEL = 0xE0101418;
    private static final int COLOR_PANEL_BORDER = 0xFF6B5A3A;
    private static final int COLOR_NAME = 0xFFE8D5A3;
    private static final int COLOR_TEXT = 0xFFFFFFFF;

    private final OpenDialoguePayload dialogue;
    private final List<Button> buttons = new ArrayList<>();
    private List<FormattedCharSequence> lines = List.of();
    private int panelLeft;
    private int panelTop;
    private int panelWidth;
    private int panelHeight;
    /** Já avisou o servidor que saiu (ou o servidor fechou): não avisa de novo. */
    private boolean left;
    /** Escolheu uma opção e está esperando a resposta do servidor. */
    private boolean waiting;

    public DialogueScreen(OpenDialoguePayload dialogue) {
        super(Component.literal(dialogue.npcName()));
        this.dialogue = dialogue;
    }

    @Override
    protected void init() {
        panelWidth = Math.min(MAX_PANEL_WIDTH, width - 32);
        int textWidth = panelWidth - PADDING * 2;
        lines = font.split(Component.literal(dialogue.text()), textWidth);

        int buttonCount = Math.max(1, dialogue.options().size());
        int textHeight = LINE_HEIGHT + 4 + lines.size() * LINE_HEIGHT;
        panelHeight = PADDING + textHeight + 8 + buttonCount * (BUTTON_HEIGHT + BUTTON_SPACING) + PADDING;
        panelLeft = (width - panelWidth) / 2;
        panelTop = height - panelHeight - 24;

        buttons.clear();
        int y = panelTop + PADDING + textHeight + 8;
        if (dialogue.options().isEmpty()) {
            buttons.add(addRenderableWidget(Button.builder(Component.translatable("screen.oldstories.dialogue.leave"),
                    b -> leave()).bounds(panelLeft + PADDING, y, textWidth, BUTTON_HEIGHT).build()));
        } else {
            for (int i = 0; i < dialogue.options().size(); i++) {
                int choice = i;
                Component label = Component.literal((i + 1) + ". " + dialogue.options().get(i));
                buttons.add(addRenderableWidget(Button.builder(label, b -> choose(choice))
                        .bounds(panelLeft + PADDING, y, textWidth, BUTTON_HEIGHT).build()));
                y += BUTTON_HEIGHT + BUTTON_SPACING;
            }
        }
    }

    private void choose(int choice) {
        if (waiting || left || choice < 0 || choice >= dialogue.options().size()) {
            return;
        }
        waiting = true;
        buttons.forEach(button -> button.active = false);
        PacketDistributor.sendToServer(new ChooseDialogueOptionPayload(dialogue.npcEntityId(), choice));
    }

    private void leave() {
        if (!left) {
            left = true;
            PacketDistributor.sendToServer(new ChooseDialogueOptionPayload(dialogue.npcEntityId(),
                    ChooseDialogueOptionPayload.LEAVE));
        }
        if (minecraft != null) {
            minecraft.setScreen(null);
        }
    }

    /** O servidor encerrou a conversa. */
    public void closeFromServer() {
        left = true;
        if (minecraft != null) {
            minecraft.setScreen(null);
        }
    }

    /** ESC */
    @Override
    public void onClose() {
        leave();
    }

    @Override
    public boolean keyPressed(int keyCode, int scanCode, int modifiers) {
        if (keyCode >= GLFW.GLFW_KEY_1 && keyCode <= GLFW.GLFW_KEY_9) {
            int choice = keyCode - GLFW.GLFW_KEY_1;
            if (dialogue.options().isEmpty() && choice == 0) {
                leave();
            } else {
                choose(choice);
            }
            return true;
        }
        return super.keyPressed(keyCode, scanCode, modifiers);
    }

    @Override
    public void renderBackground(GuiGraphics graphics, int mouseX, int mouseY, float partialTick) {
        graphics.fill(panelLeft, panelTop, panelLeft + panelWidth, panelTop + panelHeight, COLOR_PANEL);
        graphics.renderOutline(panelLeft, panelTop, panelWidth, panelHeight, COLOR_PANEL_BORDER);
    }

    @Override
    public void render(GuiGraphics graphics, int mouseX, int mouseY, float partialTick) {
        super.render(graphics, mouseX, mouseY, partialTick);
        int x = panelLeft + PADDING;
        int y = panelTop + PADDING;
        graphics.drawString(font, title, x, y, COLOR_NAME, true);
        y += LINE_HEIGHT + 4;
        for (FormattedCharSequence line : lines) {
            graphics.drawString(font, line, x, y, COLOR_TEXT, false);
            y += LINE_HEIGHT;
        }
    }

    @Override
    public boolean isPauseScreen() {
        return false;
    }
}
