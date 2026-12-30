package com.oldstories.client.hud;

import com.mojang.blaze3d.platform.InputConstants;

import net.minecraft.client.KeyMapping;
import net.minecraft.client.gui.Font;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.renderer.LightTexture;
import net.minecraft.network.chat.Component;

/**
 * A tecla escrita no canto de um lugar da barra: a letra, um mouse pequeno com o botão aceso, ou M4 e M5 nos laterais. Nome
 * comprido (tecla trocada pelo jogador) sai em letra pequena. Tudo com contorno escuro: a letra fica em cima do ícone da skill.
 */
public final class KeyGlyph {
    private KeyGlyph() {}

    private static final int MAX_WIDTH = 13;
    private static final int COLOR = 0xFFE8D5A3;
    private static final int COLOR_DARK = 0xFF14110D;

    public static void draw(GuiGraphics graphics, Font font, KeyMapping mapping, int x, int y) {
        if (mapping.isUnbound()) {
            return;
        }
        InputConstants.Key key = mapping.getKey();
        boolean mouse = key.getType() == InputConstants.Type.MOUSE;
        if (mouse && key.getValue() <= InputConstants.MOUSE_BUTTON_MIDDLE) {
            drawMouse(graphics, key.getValue(), x, y);
            return;
        }
        String text = mouse ? "M" + (key.getValue() + 1) : mapping.getTranslatedKeyMessage().getString();
        if (font.width(text) <= MAX_WIDTH) {
            drawOutlined(graphics, font, text, x, y);
            return;
        }
        graphics.pose().pushPose();
        graphics.pose().translate(x, y, 0);
        graphics.pose().scale(0.5F, 0.5F, 1F);
        drawOutlined(graphics, font, font.plainSubstrByWidth(text, MAX_WIDTH * 2 + 4), 0, 0);
        graphics.pose().popPose();
    }

    private static void drawOutlined(GuiGraphics graphics, Font font, String text, int x, int y) {
        font.drawInBatch8xOutline(Component.literal(text).getVisualOrderText(), x, y, COLOR, COLOR_DARK,
                graphics.pose().last().pose(), graphics.bufferSource(), LightTexture.FULL_BRIGHT);
        graphics.flush();
    }

    /** Sete por nove: o corpo claro, o risco dos botões e o botão desta tecla cheio. */
    private static void drawMouse(GuiGraphics graphics, int button, int x, int y) {
        graphics.fill(x, y - 1, x + 7, y + 10, COLOR_DARK);
        graphics.fill(x - 1, y, x + 8, y + 9, COLOR_DARK);
        graphics.fill(x + 1, y, x + 6, y + 9, COLOR);
        graphics.fill(x, y + 1, x + 7, y + 8, COLOR);
        graphics.fill(x + 1, y + 1, x + 6, y + 8, COLOR_DARK);
        graphics.fill(x + 1, y + 4, x + 6, y + 5, COLOR);
        graphics.fill(x + 3, y + 1, x + 4, y + 4, COLOR);
        switch (button) {
            case InputConstants.MOUSE_BUTTON_LEFT -> graphics.fill(x + 1, y + 1, x + 3, y + 4, COLOR);
            case InputConstants.MOUSE_BUTTON_RIGHT -> graphics.fill(x + 4, y + 1, x + 6, y + 4, COLOR);
            default -> graphics.fill(x + 2, y + 1, x + 5, y + 4, COLOR);
        }
    }
}
