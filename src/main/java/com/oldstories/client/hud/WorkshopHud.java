package com.oldstories.client.hud;

import com.oldstories.OldStories;
import com.oldstories.client.ClientKeys;
import com.oldstories.client.ClientWorkshop;
import com.oldstories.client.ui.InterfaceArt;
import com.oldstories.client.ui.InterfaceLayout;
import com.oldstories.network.SyncWorkshopPayload;
import com.oldstories.smithing.Station;
import com.oldstories.smithing.WorkshopStep;

import net.minecraft.client.DeltaTracker;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.player.Player;

/**
 * A placa do modo oficina (docs/OFICIOS_FERRARIA.md 6.3 a 6.5), à direita da barra: a régua do fogo, os carvões que ainda
 * queimam, o fole e a bigorna em vermelho se faltam, e a tecla que sai. O próximo passo fica no mundo ({@link WorkshopMarker}).
 */
public final class WorkshopHud {
    private WorkshopHud() {}

    public static final ResourceLocation ID = ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "workshop");

    private static final int LUMPS = 8, LUMP = 18, COLS = 7, ROWS = 6;

    public static void render(GuiGraphics g, DeltaTracker delta) {
        Minecraft mc = Minecraft.getInstance();
        Player player = mc.player;
        if (player == null || player.isSpectator() || !ClientWorkshop.isActive() || ClientKeys.isCombatMode()) {
            return;
        }
        SyncWorkshopPayload s = ClientWorkshop.state();
        int[] at = InterfaceLayout.ints("luta.oficina");          // vão até a placa, y, largura, altura
        HudSheet.push(g, HudSheet.BOTTOM);
        int left = Math.min(SkillBarHud.plate().right() + at[0], HudSheet.right() - at[2] - 4);
        InterfaceArt.sprite(g, "luta/placa", left, at[1], at[2], at[3]);
        int x = left + 18, y = at[1] + 18, width = at[2] - 36;

        // a faixa só aparece quando é o fogo que tem de chegar lá
        boolean fire = s.step().gesture() == WorkshopStep.Gesture.PUMP;
        HeatStrip.draw(g, x, y, width, 12, s.heat(), fire ? s.step().from() : 0F, fire ? s.step().to() : 0F);

        float coal = s.coal() / Math.max(1F, s.coalMax()) * LUMPS;
        for (int i = 0; i < LUMPS; i++) {
            float part = Math.clamp(coal - i, 0F, 1F);
            lump(g, x + i * LUMP, y + 22, part, s.heat());
        }

        InterfaceArt.metalKey(g, ClientKeys.WORKSHOP, x + 7, y + 42, y + 39);
        InterfaceArt.symbol(g, "miudo_fechar", x + 26, y + 49, InterfaceArt.BRASS);
        int right = x + width - 20;
        for (Station station : new Station[] {Station.ANVIL, Station.BELLOWS}) {
            if ((s.stations() & station.bit()) == 0) {
                InterfaceArt.tinted(g, station.icon(), right, y + 38, 20, 0xFFFF5A46);
                right -= 26;
            }
        }
        g.pose().popPose();
    }

    /** Um carvão, em células de 2 px: na cor do fogo enquanto queima, gasto de cima para baixo, só o buraco quando acaba. */
    private static void lump(GuiGraphics g, int x, int y, float part, float heat) {
        int body = heat <= 0F ? 0xFF6E6A72 : HeatStrip.color(Math.max(34F, heat * 0.8F));
        int spent = Math.round((1F - part) * ROWS);
        for (int row = 0; row < ROWS; row++) {
            int in = row == 0 || row == ROWS - 1 ? 1 : 0;
            int left = x + in * 2, right = x + (COLS - in) * 2, top = y + row * 2;
            if (row < spent) {
                g.fill(left, top, right, top + 2, 0xFF17171D);
                continue;
            }
            g.fill(left, top, right, top + 2, InterfaceArt.dim(body, 0.8F));
            if (row == 1 || row == 2) {
                g.fill(left + 2, top, left + 6 - row, top + 2, body);
            }
            g.fill(right - 2, top, right, top + 2, InterfaceArt.dim(body, 0.45F));
        }
    }
}
