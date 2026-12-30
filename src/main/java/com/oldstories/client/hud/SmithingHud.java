package com.oldstories.client.hud;

import com.oldstories.client.ClientSmithing;
import com.oldstories.client.ui.InterfaceArt;
import com.oldstories.client.ui.InterfaceArt.Align;
import com.oldstories.client.ui.InterfaceLayout;

import net.minecraft.client.DeltaTracker;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;

/** Os mini-jogos da ferraria na tela, no metal da luta: os alvos da passada, a tecla do mergulho e o ângulo do rebolo. */
public final class SmithingHud {
    private SmithingHud() {}

    public static final ResourceLocation ID = ResourceLocation.fromNamespaceAndPath("oldstories", "smithing_minigame");

    private static final int FLAT = 0xFFFFA040, EDGE = 0xFF60C8FF;
    /** O anel encosta quando chega ao tamanho do alvo. */
    private static final float RING = 14F, RING_OPEN = 46F;

    public static void render(GuiGraphics g, DeltaTracker delta) {
        Minecraft mc = Minecraft.getInstance();
        if (!ClientSmithing.isActive() || mc.level == null) {
            return;
        }
        HudSheet.push(g, HudSheet.HALF);
        ClientSmithing.Angle angle = ClientSmithing.angle();
        if (angle != null) {
            sharpen(g, angle);
        } else if (ClientSmithing.isQuenching()) {
            quench(g, mc);
        } else {
            strikes(g, mc, delta.getGameTimeDeltaPartialTick(false));
        }
        g.pose().popPose();
    }

    /** A peça deitada, os alvos com o anel que se fecha e, embaixo de cada um, o botão que o bate. */
    private static void strikes(GuiGraphics g, Minecraft mc, float partial) {
        int[] piece = InterfaceLayout.ints("ferraria.peca");
        InterfaceArt.sprite(g, "luta/barra", piece[0], piece[1], piece[2], piece[3]);
        int cx = piece[0] + piece[2] / 2, cy = piece[1] + piece[3] / 2, half = piece[2] / 2 - 14;
        for (ClientSmithing.Target target : ClientSmithing.targets(partial)) {
            int x = cx + Math.round(target.position() * half);
            InterfaceArt.sprite(g, target.edge() ? "luta/alvo_borda" : "luta/alvo_plano", x - 11, cy - 11);
            ring(g, x, cy, RING + RING_OPEN * target.closing(), target.edge() ? EDGE : FLAT);
            InterfaceArt.symbol(g, target.edge() ? "mouse_direito" : "mouse_esquerdo", x + 1,
                    cy + InterfaceLayout.number("ferraria.mouse_dy"), InterfaceArt.LIGHT);
        }
        for (ClientSmithing.Popup popup : ClientSmithing.popups()) {
            int rise = (int) (mc.level.getGameTime() - popup.at());
            InterfaceArt.outlined(g, InterfaceArt.bold(Component.translatable("hud.oldstories.smithing.judgment." + popup.judgment())),
                    cx + Math.round(popup.position() * half), cy - InterfaceLayout.number("ferraria.palavra_dy") - rise * 2, color(popup.judgment()),
                    Align.CENTER);
        }
    }

    private static int color(int judgment) {
        return switch (judgment) {
            case 0 -> InterfaceArt.GOLD;
            case 1 -> 0xFF9BE07A;
            case 2 -> 0xFFE0A050;
            default -> InterfaceArt.HURT;
        };
    }

    private static void ring(GuiGraphics g, int x, int y, float radius, int color) {
        int dots = Math.round(radius * 5F);
        g.drawManaged(() -> {
            for (int i = 0; i < dots; i++) {
                double a = i * Math.PI * 2 / dots;
                int px = x + (int) Math.round(Math.cos(a) * radius), py = y + (int) Math.round(Math.sin(a) * radius);
                g.fill(px, py, px + 2, py + 2, color);
            }
        });
    }

    /** Quando soltar é o chiado e o vapor que dizem. */
    private static void quench(GuiGraphics g, Minecraft mc) {
        Component text = InterfaceArt.body(Component.translatable("hud.oldstories.smithing.release"));
        int y = InterfaceLayout.number("ferraria.solta_y");
        int x = HudSheet.CENTER - (InterfaceArt.width(text) + 24) / 2;
        InterfaceArt.metalKey(g, mc.options.keyUse, x + 8, y - 3, y - 6);
        InterfaceArt.outlined(g, text, x + 24, y, InterfaceArt.LIGHT, Align.LEFT);
    }

    /** A calha do ângulo com a faixa boa e o ponteiro, quanto já rendeu, e embaixo da mira o tempo que falta. */
    private static void sharpen(GuiGraphics g, ClientSmithing.Angle angle) {
        int[] well = InterfaceLayout.ints("ferraria.calha");
        InterfaceArt.sprite(g, "luta/poco", well[0], well[1], well[2], well[3]);
        int middle = well[1] + well[3] / 2, half = well[3] / 2 - 5;
        int band = Math.round(angle.band() * half);
        InterfaceArt.sprite(g, "luta/faixa", well[0] + 3, middle - band, well[2] - 6, band * 2);
        boolean inside = Math.abs(angle.marker()) <= angle.band();
        int y = middle - Math.round(angle.marker() * half);
        InterfaceArt.sprite(g, "luta/ponteiro", well[0] + well[2] / 2 - 20, y - 6);
        InterfaceArt.outlinedSign(g, Math.round(angle.inside() * 100F) + "%", well[0] + well[2] + 16, middle - 4,
                inside ? InterfaceArt.GOLD : InterfaceArt.HURT, InterfaceArt.NIGHT, 1, Align.LEFT);
        int[] time = InterfaceLayout.ints("ferraria.tempo");
        StatsHud.bar(g, time[0], time[1], time[2], time[3], 1F - angle.done(), "conjuro", false);
    }
}
