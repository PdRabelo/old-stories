package com.oldstories.client.hud;

import com.oldstories.client.ui.InterfaceArt;

import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.util.FastColor;

/**
 * A régua de calor da ferraria: do ferro escuro ao branco, acesa até onde o calor chegou, com a faixa boa do passo entre dois
 * dentes. Dentro da faixa, a moldura dela pulsa em dourado.
 */
final class HeatStrip {
    private HeatStrip() {}

    private static final int[] RAMP = {0xFF33262A, 0xFF5A1C18, 0xFF96260F, 0xFFD0480F, 0xFFF08420, 0xFFFFC24C, 0xFFFFEDB0, 0xFFFFFFFF};
    private static final int CELL = 2;

    /** A cor do metal a {@code heat} (0 a 100). */
    static int color(float heat) {
        float at = Math.clamp(heat / 100F, 0F, 1F) * (RAMP.length - 1);
        int i = Math.min((int) at, RAMP.length - 2);
        return FastColor.ARGB32.lerp(at - i, RAMP[i], RAMP[i + 1]);
    }

    /** {@code to} 0: sem faixa. */
    static void draw(GuiGraphics g, int x, int y, int w, int h, float heat, float from, float to) {
        g.fill(x - 2, y - 2, x + w + 2, y + h + 2, InterfaceArt.NIGHT);
        g.drawManaged(() -> {
            for (int i = 0; i < w; i += CELL) {
                float at = 100F * i / w;
                int c = color(at);
                g.fill(x + i, y, Math.min(x + i + CELL, x + w), y + h, at <= heat ? c : InterfaceArt.dim(c, at >= from && at <= to ? 0.42F : 0.2F));
            }
        });
        if (to > 0F) {
            int a = x + Math.round(w * from / 100F), b = x + Math.round(w * Math.min(100F, to) / 100F);
            boolean in = heat >= from && heat <= to;
            float pulse = 0.5F + 0.5F * (float) Math.sin(System.currentTimeMillis() % 600L / 600.0 * 2 * Math.PI);
            int c = in ? FastColor.ARGB32.lerp(pulse, InterfaceArt.GOLD, InterfaceArt.LIGHT) : InterfaceArt.BRASS;
            g.fill(a - 2, y - 4, a, y + h + 4, c);
            g.fill(b, y - 4, b + 2, y + h + 4, c);
            g.fill(a, y - 4, b, y - 2, c);
            g.fill(a, y + h + 2, b, y + h + 4, c);
        }
        int p = x + Math.round(w * Math.clamp(heat, 0F, 100F) / 100F);
        g.fill(p - 2, y - 3, p + 2, y + h + 3, InterfaceArt.NIGHT);
        g.fill(p - 1, y - 2, p + 1, y + h + 2, InterfaceArt.LIGHT);
    }
}
