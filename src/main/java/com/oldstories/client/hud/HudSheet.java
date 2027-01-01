package com.oldstories.client.hud;

import com.mojang.blaze3d.platform.Window;
import com.oldstories.client.ui.InterfaceArt;

import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphics;

/**
 * A folha da HUD: a mesma de 960x540 do caderno ({@link InterfaceArt#zoom}), presa ao alto, ao meio ou ao pé da janela e sempre
 * centrada na largura. Um px da folha é um número inteiro de px da tela, seja qual for a escala de interface do Minecraft.
 */
final class HudSheet {
    private HudSheet() {}

    static final int WIDTH = 960, HEIGHT = 540, CENTER = WIDTH / 2, MIDDLE = HEIGHT / 2;
    static final double TOP = 0, HALF = 0.5, BOTTOM = 1;
    /** O que tem de caber: a barra de dez casas com o cinto ao lado, espelhada. */
    private static final int NEED_WIDTH = 940, NEED_HEIGHT = 504;

    private static double zoom() {
        return InterfaceArt.zoom(NEED_WIDTH, NEED_HEIGHT);
    }

    private static Window window() {
        return Minecraft.getInstance().getWindow();
    }

    /** Daqui até o {@code popPose}, desenha-se em px da folha. {@code anchor}: {@link #TOP}, {@link #HALF} ou {@link #BOTTOM}. */
    static void push(GuiGraphics g, double anchor) {
        double zoom = zoom();
        double gui = window().getGuiScale();
        g.pose().pushPose();
        g.pose().translate(Math.round((window().getWidth() - WIDTH * zoom) / 2) / gui,
                Math.round((window().getHeight() - HEIGHT * zoom) * anchor) / gui, 0);
        g.pose().scale((float) (zoom / gui), (float) (zoom / gui), 1F);
    }

    /** Um ponto da tela (de -1 a 1, y para cima) em px da folha presa ao meio ({@link #HALF}). */
    static double[] point(float x, float y) {
        double reachX = window().getWidth() / zoom() / 2, reachY = window().getHeight() / zoom() / 2;
        return new double[] {CENTER + x * reachX, MIDDLE - y * reachY};
    }

    /** O px da tela mais perto, em px da folha: o que anda devagar anda de um em um px da tela, sem borrar o desenho. */
    static double snap(double sheet) {
        return Math.round(sheet * zoom()) / zoom();
    }

    /** O x da folha onde a janela começa e onde termina: ela pode ser mais larga que a folha. */
    static int left() {
        return CENTER - right() + CENTER;
    }

    static int right() {
        return CENTER + (int) (window().getWidth() / zoom() / 2);
    }

    /** Uma medida da folha em px da interface do Minecraft, e o contrário. */
    static int toGui(int sheet) {
        return (int) Math.ceil(sheet * zoom() / window().getGuiScale());
    }

    static int fromGui(int gui) {
        return (int) Math.ceil(gui * window().getGuiScale() / zoom());
    }
}
