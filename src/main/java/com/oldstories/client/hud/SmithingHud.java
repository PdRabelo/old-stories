package com.oldstories.client.hud;

import com.oldstories.client.ClientSmithing;
import com.oldstories.client.ClientWorkshop;
import com.oldstories.client.ui.InterfaceArt;
import com.oldstories.client.ui.InterfaceArt.Align;
import com.oldstories.client.ui.InterfaceLayout;
import com.oldstories.smithing.WorkshopStep;

import net.minecraft.client.DeltaTracker;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphics;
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
            judged(g, popup, cx + Math.round(popup.position() * half), cy, (mc.level.getGameTime() - popup.at() + partial) / ClientSmithing.POPUP_TICKS);
        }
        WorkshopStep step = ClientWorkshop.state().step();
        if (ClientWorkshop.isActive() && !step.goal().isEmpty()) {     // a espada que vai saindo
            int size = InterfaceLayout.number("ferraria.pronta");
            WorkshopMarker.goal(g, step.goal(), step.form(), piece[0] - size - 12, cy - size / 2, size);
        }
    }

    /** A batida se vê: o clarão abre no ponto, maior e dourado quando é perfeita; errada, um X; no botão trocado, o botão certo treme. */
    private static void judged(GuiGraphics g, ClientSmithing.Popup popup, int x, int cy, float age) {
        if (age >= 1F) {
            return;
        }
        int faded = Math.max(8, Math.round(255 * (1F - age))) << 24 | color(popup.judgment()) & 0xFFFFFF;
        if (popup.judgment() <= 2) {
            float reach = popup.judgment() == 0 ? 40F : popup.judgment() == 1 ? 26F : 12F;
            ring(g, x, cy, RING + reach * age, faded);
            if (popup.judgment() == 0) {
                ring(g, x, cy, RING + reach * age * 0.6F, faded);
                rays(g, x, cy, RING + 4 + reach * age, 10F * (1F - age), faded);
            }
        } else if (popup.judgment() == 3) {
            InterfaceArt.symbol(g, "miudo_fechar", x, cy + Math.round(18 * age * age), faded);
        } else {
            InterfaceArt.symbol(g, popup.edge() ? "mouse_direito" : "mouse_esquerdo", x + 1 + Math.round((float) Math.sin(age * 40F) * 4F * (1F - age)),
                    cy + InterfaceLayout.number("ferraria.mouse_dy"), faded);
        }
    }

    public static void rays(GuiGraphics g, int x, int y, float from, float length, int color) {
        g.drawManaged(() -> {
            for (int i = 0; i < 8; i++) {
                double a = Math.PI * i / 4 + Math.PI / 8;
                InterfaceArt.line(g, x + (int) (Math.cos(a) * from), y + (int) (Math.sin(a) * from),
                        x + (int) (Math.cos(a) * (from + length)), y + (int) (Math.sin(a) * (from + length)), color);
            }
        });
    }

    private static int color(int judgment) {
        return switch (judgment) {
            case 0 -> InterfaceArt.GOLD;
            case 1 -> 0xFF9BE07A;
            case 2 -> 0xFFE0A050;
            default -> InterfaceArt.HURT;
        };
    }

    public static void ring(GuiGraphics g, int x, int y, float radius, int color) {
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
        int y = InterfaceLayout.number("ferraria.solta_y");
        double beat = System.currentTimeMillis() % 1000L / 1000.0;            // a tecla funda, e a seta que sobe dela: nasce e some no ar
        InterfaceArt.metalKey(g, mc.options.keyUse, HudSheet.CENTER, y, y - 3);
        g.pose().pushPose();
        g.pose().translate(0, HudSheet.snap(-9 * beat), 0);
        InterfaceArt.symbol(g, "miudo_cima", HudSheet.CENTER + 1, y - 12, (int) Math.round(255 * Math.sin(Math.PI * beat)) << 24 | InterfaceArt.BRASS & 0xFFFFFF);
        g.pose().popPose();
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
