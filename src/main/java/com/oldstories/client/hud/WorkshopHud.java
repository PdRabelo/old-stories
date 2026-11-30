package com.oldstories.client.hud;

import com.oldstories.OldStories;
import com.oldstories.block.ForgeHearthBlockEntity;
import com.oldstories.client.ClientKeys;
import com.oldstories.client.ClientWorkshop;
import com.oldstories.network.SyncWorkshopPayload;
import com.oldstories.smithing.Station;
import com.oldstories.smithing.Temperature;
import com.oldstories.smithing.Workshop;
import com.oldstories.smithing.WorkshopSessions;

import net.minecraft.client.DeltaTracker;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.Font;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;

/**
 * A HUD do modo oficina (docs/OFICIOS_FERRARIA.md 6.3 e 6.4), à direita da hotbar: o calor do braseiro numa barra
 * com as cores do fogo, o carvão, a peça no ninho e na tenaz (com a temperatura) e a tecla para sair. Os primeiros
 * slots da hotbar são as ferramentas; o que falta fica com um véu vermelho no slot. Acima da hotbar, o <b>próximo
 * passo</b> da peça (revisão O5b), que o servidor manda pronto; some durante os mini-jogos.
 */
public final class WorkshopHud {
    private WorkshopHud() {}

    public static final ResourceLocation ID = ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "workshop");

    private static final int BAR_WIDTH = 70;
    private static final int COLOR_BACK = 0xC0101418;
    private static final int COLOR_BORDER = 0xFF6B5A3A;
    private static final int COLOR_TITLE = 0xFFE8D5A3;
    private static final int COLOR_TEXT = 0xFFDDDDDD;
    private static final int COLOR_DIM = 0xFF888888;
    private static final int COLOR_MISSING = 0x70A02020;
    private static final int COLOR_EMBER = 0xFFB0301A;
    private static final int COLOR_HOT = 0xFFF08A1E;
    private static final int COLOR_WHITE = 0xFFFFF1B0;
    private static final int COLOR_COAL = 0xFF505050;

    public static void render(GuiGraphics graphics, DeltaTracker deltaTracker) {
        Minecraft mc = Minecraft.getInstance();
        Player player = mc.player;
        if (player == null || player.isSpectator() || !ClientWorkshop.isActive() || ClientKeys.isCombatMode()) {
            return;
        }
        SyncWorkshopPayload s = ClientWorkshop.state();
        Font font = mc.font;
        int center = graphics.guiWidth() / 2;
        int bottom = graphics.guiHeight();

        // véu nos slots de ferramenta que faltam
        WorkshopSessions.Role[] roles = WorkshopSessions.Role.values();
        for (int slot = 0; slot < roles.length; slot++) {
            if (!player.getInventory().items.get(slot).is(roles[slot].tag)) {
                int x = center - 91 + 3 + slot * 20;
                graphics.fill(x, bottom - 19, x + 16, bottom - 3, COLOR_MISSING);
            }
        }

        int left = center + 91 + 8;
        int top = bottom - 56;
        graphics.fill(left - 3, top - 3, left + BAR_WIDTH + 3, bottom - 2, COLOR_BACK);
        graphics.renderOutline(left - 3, top - 3, BAR_WIDTH + 6, bottom - top + 1, COLOR_BORDER);

        graphics.drawString(font, Component.translatable("hud.oldstories.workshop.title"), left, top, COLOR_TITLE,
                true);

        // calor
        int barY = top + 11;
        graphics.fill(left, barY, left + BAR_WIDTH, barY + 4, 0xFF222222);
        int fill = Math.round(BAR_WIDTH * Math.min(1F, s.heat() / 100F));
        int color = s.heat() >= s.whiteFrom() ? COLOR_WHITE : s.heat() >= s.hotFrom() ? COLOR_HOT : COLOR_EMBER;
        graphics.fill(left, barY, left + fill, barY + 4, color);
        markAt(graphics, left, barY, s.hotFrom());
        markAt(graphics, left, barY, s.whiteFrom());

        // carvão
        int coalY = barY + 6;
        graphics.fill(left, coalY, left + BAR_WIDTH, coalY + 2, 0xFF222222);
        graphics.fill(left, coalY, left + Math.round(BAR_WIDTH * Math.min(1F, s.coal() / s.coalMax())), coalY + 2,
                COLOR_COAL);

        // a peça no ninho e na tenaz
        int lineY = coalY + 5;
        ItemStack nest = ItemStack.EMPTY;                       // cada bloco tem o seu ninho: o primeiro ocupado
        if (mc.level != null && mc.level.getBlockEntity(s.core()) instanceof ForgeHearthBlockEntity core) {
            for (net.minecraft.core.BlockPos p : core.row()) {
                if (mc.level.getBlockEntity(p) instanceof ForgeHearthBlockEntity block && !block.nest().isEmpty()) {
                    nest = block.nest();
                    break;
                }
            }
        }
        pieceLine(graphics, font, left, lineY, "hud.oldstories.workshop.nest", nest, s);
        ItemStack tongs = player.getMainHandItem().is(Workshop.TONGS) ? player.getMainHandItem()
                : Workshop.anyTongs(player);
        ItemStack held = tongs.is(Workshop.TONGS) ? Workshop.held(tongs) : ItemStack.EMPTY;
        pieceLine(graphics, font, left, lineY + 10, "hud.oldstories.workshop.tongs", held, s);

        boolean missingStation = (s.stations() & (Station.BELLOWS.bit() | Station.ANVIL.bit())) != (Station.BELLOWS.bit()
                | Station.ANVIL.bit());
        Component hint = missingStation ? Component.translatable("hud.oldstories.workshop.incomplete")
                : Component.translatable("hud.oldstories.workshop.leave", ClientKeys.WORKSHOP.getTranslatedKeyMessage());
        graphics.drawString(font, hint, left, lineY + 20, COLOR_DIM, false);

        // o próximo passo, acima da hotbar (fora dos mini-jogos)
        if (!s.hint().getString().isEmpty() && !com.oldstories.client.ClientSmithing.isActive()) {
            int width = font.width(s.hint());
            int y = bottom - 88;                                 // acima das mensagens da barra de ação
            graphics.fill(center - width / 2 - 4, y - 3, center + width / 2 + 4, y + 11, COLOR_BACK);
            graphics.drawCenteredString(font, s.hint(), center, y, COLOR_TITLE);
        }
    }

    private static void markAt(GuiGraphics graphics, int left, int y, float heat) {
        int x = left + Math.round(BAR_WIDTH * heat / 100F);
        graphics.fill(x, y - 1, x + 1, y + 5, 0xFF000000);
    }

    private static void pieceLine(GuiGraphics graphics, Font font, int x, int y, String key, ItemStack piece,
            SyncWorkshopPayload s) {
        Minecraft mc = Minecraft.getInstance();
        if (piece.isEmpty()) {
            graphics.drawString(font, Component.translatable(key, Component.translatable("hud.oldstories.workshop.empty")),
                    x, y, COLOR_DIM, false);
            return;
        }
        float t = Temperature.of(piece, mc.level);
        int color = t > s.hotAbove() ? COLOR_HOT : COLOR_TEXT;
        Component text = Component.translatable(key, piece.getHoverName()).append(" " + Math.round(t) + "°");
        graphics.drawString(font, font.plainSubstrByWidth(text.getString(), BAR_WIDTH + 2), x, y, color, false);
    }
}
