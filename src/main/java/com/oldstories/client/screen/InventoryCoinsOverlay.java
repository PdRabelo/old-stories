package com.oldstories.client.screen;

import com.oldstories.client.ClientStatsCache;

import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.Font;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.screens.inventory.InventoryScreen;
import net.minecraft.network.chat.Component;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.neoforged.neoforge.client.event.ScreenEvent;

/**
 * Mostra as moedas dentro do inventário do jogador (tecla E): ícone + valor,
 * no espaço vazio abaixo da grade de craft, ao lado do botão do livro de receitas.
 * Passando o mouse aparece o valor exato.
 *
 * O ícone por enquanto é a pepita de ouro; vira arte própria quando refizermos o visual.
 */
public final class InventoryCoinsOverlay {
    private InventoryCoinsOverlay() {}

    /** Posição relativa ao canto do inventário (176x166). */
    private static final int ICON_X = 127;
    private static final int ICON_Y = 62;
    private static final int TEXT_X = ICON_X + 18;
    private static final int TEXT_Y = ICON_Y + 4;
    /** Largura disponível até a borda do inventário. */
    private static final int AREA_WIDTH = 170 - ICON_X;
    /** Mesma cor dos rótulos do inventário vanilla ("Craft", "Inventário"). */
    private static final int COLOR_TEXT = 0xFF404040;

    private static final ItemStack ICON = new ItemStack(Items.GOLD_NUGGET);

    public static void onRender(ScreenEvent.Render.Post event) {
        if (!(event.getScreen() instanceof InventoryScreen screen)) {
            return;
        }
        GuiGraphics graphics = event.getGuiGraphics();
        Font font = Minecraft.getInstance().font;
        int x = screen.getGuiLeft() + ICON_X;
        int y = screen.getGuiTop() + ICON_Y;
        int coins = ClientStatsCache.coins();

        graphics.renderItem(ICON, x, y);
        graphics.drawString(font, compact(coins), screen.getGuiLeft() + TEXT_X, screen.getGuiTop() + TEXT_Y,
                COLOR_TEXT, false);

        int mouseX = event.getMouseX();
        int mouseY = event.getMouseY();
        if (mouseX >= x && mouseX < x + AREA_WIDTH && mouseY >= y && mouseY < y + 16) {
            graphics.renderTooltip(font, Component.translatable("screen.oldstories.inventory.coins")
                    .append(": " + coins), mouseX, mouseY);
        }
    }

    /** Cabe no espaço pequeno: 1234, 12k, 1.2M. */
    private static String compact(int value) {
        if (value >= 1_000_000) {
            return String.format(java.util.Locale.ROOT, "%.1fM", value / 1_000_000.0);
        }
        if (value >= 10_000) {
            return (value / 1000) + "k";
        }
        return String.valueOf(value);
    }
}
