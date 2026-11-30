package com.oldstories.client.hud;

import com.oldstories.OldStories;
import com.oldstories.client.ClientRental;

import net.minecraft.client.DeltaTracker;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.Font;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;

/**
 * O cronômetro do aluguel de oficina (docs/OFICIOS_FERRARIA.md 10.1), no canto de cima à esquerda, enquanto houver
 * contrato (mesmo longe da oficina: o relógio não para). Dourado nos últimos 2 min, vermelho e piscando nos últimos
 * 30 s.
 */
public final class RentalHud {
    private RentalHud() {}

    public static final ResourceLocation ID = ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "rental");

    private static final int MARGIN = 4;
    private static final int COLOR_BACK = 0xC0101418;
    private static final int COLOR_BORDER = 0xFF6B5A3A;
    private static final int COLOR_TEXT = 0xFFE8D5A3;
    private static final int COLOR_WARN = 0xFFF0A030;
    private static final int COLOR_LAST = 0xFFE04030;

    public static void render(GuiGraphics graphics, DeltaTracker deltaTracker) {
        Minecraft mc = Minecraft.getInstance();
        if (mc.player == null || mc.options.hideGui || !ClientRental.active()) {
            return;
        }
        long ms = ClientRental.remainingMs();
        long seconds = (ms + 999L) / 1000L;
        Component text = Component.translatable("hud.oldstories.rental.timer",
                String.format("%d:%02d", seconds / 60, seconds % 60));
        int color = seconds <= 30 ? ((System.currentTimeMillis() / 500L) % 2 == 0 ? COLOR_LAST : COLOR_TEXT)
                : seconds <= 120 ? COLOR_WARN : COLOR_TEXT;
        Font font = mc.font;
        int width = font.width(text);
        int x = MARGIN + 3;
        int y = MARGIN + 3;
        graphics.fill(x - 3, y - 3, x + width + 3, y + 11, COLOR_BACK);
        graphics.renderOutline(x - 3, y - 3, width + 6, 14, COLOR_BORDER);
        graphics.drawString(font, text, x, y, color, false);
    }
}
