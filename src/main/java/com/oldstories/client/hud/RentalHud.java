package com.oldstories.client.hud;

import com.oldstories.OldStories;
import com.oldstories.client.ClientRental;
import com.oldstories.client.ui.InterfaceArt;
import com.oldstories.client.ui.InterfaceArt.Align;
import com.oldstories.client.ui.InterfaceLayout;
import com.oldstories.smithing.Station;

import net.minecraft.client.DeltaTracker;
import net.minecraft.client.Minecraft;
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

    public static void render(GuiGraphics g, DeltaTracker delta) {
        Minecraft mc = Minecraft.getInstance();
        if (mc.player == null || mc.options.hideGui || !ClientRental.active()) {
            return;
        }
        long seconds = (ClientRental.remainingMs() + 999L) / 1000L;
        Component text = InterfaceArt.body(Component.literal(String.format("%d:%02d", seconds / 60, seconds % 60)));
        boolean blink = (System.currentTimeMillis() / 500L) % 2 == 0;
        int color = seconds <= 30 && blink ? InterfaceArt.HURT : seconds <= 120 ? InterfaceArt.GOLD : InterfaceArt.LIGHT;
        int[] at = InterfaceLayout.ints("luta.aluguel");
        HudSheet.push(g, HudSheet.TOP);
        int x = HudSheet.left() + at[0];
        InterfaceArt.sprite(g, "luta/barra", x, at[1], InterfaceArt.width(text) + 42, 26);
        InterfaceArt.icon(g, Station.ANVIL.icon(), x + 8, at[1] + 4, 18, false);
        InterfaceArt.styled(g, text, x + 32, at[1] + 9, color, Align.LEFT);
        g.pose().popPose();
    }
}
