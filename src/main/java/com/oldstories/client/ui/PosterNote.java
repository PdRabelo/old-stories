package com.oldstories.client.ui;

import java.util.List;

import com.oldstories.client.CoinIcon;
import com.oldstories.client.render.PosterGui;
import com.oldstories.network.OpenPosterPayload;
import com.oldstories.network.SyncQuestLogPayload;
import com.oldstories.poster.PosterSummary;

import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.network.chat.Component;
import net.minecraft.world.item.ItemStack;

/** O cartaz pregado no papel e o que se escreve ao lado dele: o diário e o cartaz da parede visto de perto. */
public final class PosterNote {
    private PosterNote() {}

    /** Todo cartaz da interface tem este tamanho, vezes a escala. */
    public static final int WIDTH = PosterGui.WIDTH, HEIGHT = PosterGui.HEIGHT;

    /** @param stamp "" | "accepted" | "ready" | "done" */
    public static void poster(GuiGraphics g, PosterSummary summary, String stamp, int x, int y, int scale) {
        g.pose().pushPose();
        g.pose().translate(x, y, 0);
        g.pose().scale(scale, scale, 1F);
        InterfaceArt.blend();
        PosterGui.shadow(g, summary, 2, 2);
        PosterGui.draw(g, Minecraft.getInstance().font, summary, 0, 0);
        if (!stamp.isEmpty()) {
            PosterGui.stamp(g, Minecraft.getInstance().font, Component.translatable("poster.oldstories.stamp." + stamp).getString(),
                    WIDTH / 2, HEIGHT / 2, stamp.equals("accepted") ? InterfaceArt.RED : InterfaceArt.GREEN);
        }
        g.pose().popPose();
        InterfaceArt.sprite(g, "caderno/alfinete", x + WIDTH * scale / 2 - 6, y - 4);
    }

    public static TextColumn objectives(TextColumn column, List<SyncQuestLogPayload.Objective> objectives) {
        for (SyncQuestLogPayload.Objective objective : objectives) {
            column.check(objective.done(), objective.label(), Component.literal(objective.progress() + "/" + objective.required()));
        }
        return column;
    }

    /** Com quem se fala no fim: acende quando já dá para entregar. */
    public static TextColumn turnIn(TextColumn column, String npc, boolean ready) {
        if (!npc.isEmpty()) {
            int color = ready ? InterfaceArt.GREEN : InterfaceArt.INK_SOFT;
            column.item("miudo_direita", color, Component.translatable("poster.oldstories.view.turn_in", npc), color, null, 0);
        }
        return column;
    }

    public static TextColumn reward(TextColumn column, OpenPosterPayload.Reward reward) {
        if (reward.isEmpty()) {
            return column;
        }
        column.rule(Component.translatable("screen.oldstories.notebook.reward"));
        if (reward.coins() > 0 || reward.xp() > 0) {
            column.row(22, (g, x, y, w) -> {
                int at = x;
                if (reward.coins() > 0) {
                    CoinIcon.draw(g, at, y - 1, 16);
                    Component coins = InterfaceArt.body(Component.literal(String.valueOf(reward.coins())));
                    InterfaceArt.styled(g, coins, at + 20, y + 2, InterfaceArt.INK, InterfaceArt.Align.LEFT);
                    at += 20 + InterfaceArt.width(coins) + 16;
                }
                if (reward.xp() > 0) {
                    InterfaceArt.text(g, reward.xp() + " XP", at, y + 2, InterfaceArt.BLUE, InterfaceArt.Align.LEFT);
                }
            });
        }
        for (ItemStack item : reward.items()) {
            column.row(34, (g, x, y, w) -> {
                InterfaceArt.item(g, item, x, y, 32);
                InterfaceArt.fitted(g, item.getHoverName(), x + 40, y + 12, w - 40, InterfaceArt.INK);
            });
        }
        return column;
    }
}
