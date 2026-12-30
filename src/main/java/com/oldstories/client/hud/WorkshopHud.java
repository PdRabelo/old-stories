package com.oldstories.client.hud;

import com.oldstories.OldStories;
import com.oldstories.block.ForgeHearthBlockEntity;
import com.oldstories.client.ClientKeys;
import com.oldstories.client.ClientSmithing;
import com.oldstories.client.ClientWorkshop;
import com.oldstories.client.ui.InterfaceArt;
import com.oldstories.client.ui.InterfaceArt.Align;
import com.oldstories.client.ui.InterfaceLayout;
import com.oldstories.network.SyncWorkshopPayload;
import com.oldstories.smithing.Station;
import com.oldstories.smithing.Temperature;
import com.oldstories.smithing.Workshop;

import net.minecraft.client.DeltaTracker;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.core.BlockPos;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;

/**
 * A HUD do modo oficina (docs/OFICIOS_FERRARIA.md 6.3 e 6.4), à direita da barra: o calor do braseiro com as cores do fogo e as
 * marcas de quente e branco, o carvão, a peça no ninho e na tenaz (com a temperatura) e a tecla para sair. Os primeiros lugares da
 * barra são as ferramentas; o que falta fica com um véu vermelho ({@link SkillBarHud}). Acima da barra, o <b>próximo passo</b> da
 * peça (revisão O5b), que o servidor manda pronto; some durante os mini-jogos.
 */
public final class WorkshopHud {
    private WorkshopHud() {}

    public static final ResourceLocation ID = ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "workshop");

    private static final int COLOR_DIM = 0xFF9A948C;
    private static final int COLOR_HOT = 0xFFF0A040;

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
        int x = left + 16, y = at[1] + 14, width = at[2] - 32;

        String heat = s.heat() >= s.whiteFrom() ? "escudo" : s.heat() >= s.hotFrom() ? "folego" : "vida";
        StatsHud.bar(g, x, y, width, 14, s.heat() / 100F, heat, false);
        mark(g, x, y, width, s.hotFrom());
        mark(g, x, y, width, s.whiteFrom());
        g.setColor(0.45F, 0.42F, 0.42F, 1F);
        InterfaceArt.sprite(g, "luta/barra_escudo", x + 3, y + 16, Math.round((width - 6) * Math.min(1F, s.coal() / s.coalMax())), 3);
        g.setColor(1F, 1F, 1F, 1F);

        ItemStack nest = ItemStack.EMPTY;                         // cada bloco tem o seu ninho: o primeiro ocupado
        if (mc.level != null && mc.level.getBlockEntity(s.core()) instanceof ForgeHearthBlockEntity core) {
            for (BlockPos p : core.row()) {
                if (mc.level.getBlockEntity(p) instanceof ForgeHearthBlockEntity block && !block.nest().isEmpty()) {
                    nest = block.nest();
                    break;
                }
            }
        }
        piece(g, x, y + 24, width, "hud.oldstories.workshop.nest", nest, s);
        ItemStack tongs = player.getMainHandItem().is(Workshop.TONGS) ? player.getMainHandItem() : Workshop.anyTongs(player);
        piece(g, x, y + 38, width, "hud.oldstories.workshop.tongs", tongs.is(Workshop.TONGS) ? Workshop.held(tongs) : ItemStack.EMPTY, s);

        int needed = Station.BELLOWS.bit() | Station.ANVIL.bit();
        Component last = (s.stations() & needed) != needed ? Component.translatable("hud.oldstories.workshop.incomplete")
                : Component.translatable("hud.oldstories.workshop.leave", ClientKeys.WORKSHOP.getTranslatedKeyMessage());
        InterfaceArt.text(g, last, x, y + 54, COLOR_DIM);

        // o próximo passo, acima da barra (fora dos mini-jogos)
        if (!s.hint().getString().isEmpty() && !ClientSmithing.isActive()) {
            InterfaceArt.outlined(g, InterfaceArt.body(s.hint()), HudSheet.CENTER, InterfaceLayout.number("luta.passo_y"),
                    InterfaceArt.BRASS, Align.CENTER);
        }
        g.pose().popPose();
    }

    private static void mark(GuiGraphics g, int x, int y, int width, float heat) {
        int at = x + 3 + Math.round((width - 6) * heat / 100F);
        g.fill(at, y - 1, at + 2, y + 15, InterfaceArt.LIGHT);
    }

    private static void piece(GuiGraphics g, int x, int y, int width, String key, ItemStack piece, SyncWorkshopPayload s) {
        if (piece.isEmpty()) {
            InterfaceArt.text(g, Component.translatable(key, Component.translatable("hud.oldstories.workshop.empty")), x, y, COLOR_DIM);
            return;
        }
        float t = Temperature.of(piece, Minecraft.getInstance().level);
        String heat = Math.round(t) + "°";
        int color = t > s.hotAbove() ? COLOR_HOT : InterfaceArt.LIGHT;
        InterfaceArt.text(g, heat, x + width, y, color, Align.RIGHT);
        InterfaceArt.fitted(g, Component.translatable(key, piece.getHoverName()), x, y,
                width - InterfaceArt.width(InterfaceArt.body(Component.literal(heat))) - 6, color);
    }
}
