package com.oldstories.client.screen;

import java.util.List;

import com.oldstories.client.ClientStatsCache;
import com.oldstories.network.OpenShopPayload;
import com.oldstories.network.ShopTransactionPayload;
import com.oldstories.shop.ShopManager;

import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.components.Button;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.network.chat.Component;
import net.minecraft.world.item.ItemStack;
import net.neoforged.neoforge.network.PacketDistributor;

/**
 * Tela da loja: abas Comprar e Vender, com páginas.
 * Clique compra/vende 1; com Shift, 10. Quem decide se pode é o servidor;
 * a tela só mostra preços, suas moedas e quantos itens você tem.
 */
public class ShopScreen extends Screen {
    private static final int PANEL_WIDTH = 270;
    private static final int PANEL_HEIGHT = 228;
    private static final int PADDING = 10;
    private static final int ROW_HEIGHT = 22;
    private static final int ROWS_PER_PAGE = 7;
    private static final int LIST_TOP = 48;
    private static final int SHIFT_QUANTITY = 10;

    private static final int COLOR_PANEL = 0xE0101418;
    private static final int COLOR_PANEL_BORDER = 0xFF6B5A3A;
    private static final int COLOR_TITLE = 0xFFE8D5A3;
    private static final int COLOR_TEXT = 0xFFFFFFFF;
    private static final int COLOR_MUTED = 0xFF8A8A8A;
    private static final int COLOR_COINS = 0xFFF2C14E;
    private static final int COLOR_ROW = 0x40FFFFFF;

    private final OpenShopPayload shop;
    private boolean buyTab = true;
    private int page;
    private int left;
    private int top;

    public ShopScreen(OpenShopPayload shop) {
        super(Component.literal(shop.name()));
        this.shop = shop;
        // Se a loja só compra, abre direto na aba de venda.
        this.buyTab = !shop.buy().isEmpty() || shop.sell().isEmpty();
    }

    private List<OpenShopPayload.Offer> offers() {
        return buyTab ? shop.buy() : shop.sell();
    }

    private int pageCount() {
        return Math.max(1, (offers().size() + ROWS_PER_PAGE - 1) / ROWS_PER_PAGE);
    }

    @Override
    protected void init() {
        left = (width - PANEL_WIDTH) / 2;
        top = (height - PANEL_HEIGHT) / 2;
        page = Math.min(page, pageCount() - 1);

        // Abas
        int tabWidth = (PANEL_WIDTH - PADDING * 2 - 4) / 2;
        Button buyButton = addRenderableWidget(Button.builder(Component.translatable("screen.oldstories.shop.buy_tab"),
                b -> switchTab(true)).bounds(left + PADDING, top + 22, tabWidth, 18).build());
        Button sellButton = addRenderableWidget(Button.builder(Component.translatable("screen.oldstories.shop.sell_tab"),
                b -> switchTab(false)).bounds(left + PADDING + tabWidth + 4, top + 22, tabWidth, 18).build());
        buyButton.active = !buyTab && !shop.buy().isEmpty();
        sellButton.active = buyTab && !shop.sell().isEmpty();

        // Botão de cada linha
        List<OpenShopPayload.Offer> offers = offers();
        int start = page * ROWS_PER_PAGE;
        for (int row = 0; row < ROWS_PER_PAGE && start + row < offers.size(); row++) {
            int index = start + row;
            int y = top + LIST_TOP + row * ROW_HEIGHT;
            Component label = Component.translatable(buyTab ? "screen.oldstories.shop.buy" : "screen.oldstories.shop.sell");
            addRenderableWidget(Button.builder(label, b -> transact(index))
                    .bounds(left + PANEL_WIDTH - PADDING - 56, y + 1, 56, 18).build());
        }

        // Páginas
        if (pageCount() > 1) {
            int y = top + PANEL_HEIGHT - PADDING - 18;
            addRenderableWidget(Button.builder(Component.literal("<"), b -> changePage(-1))
                    .bounds(left + PADDING, y, 20, 18).build()).active = page > 0;
            addRenderableWidget(Button.builder(Component.literal(">"), b -> changePage(1))
                    .bounds(left + PADDING + 24, y, 20, 18).build()).active = page < pageCount() - 1;
        }
    }

    private void switchTab(boolean buy) {
        buyTab = buy;
        page = 0;
        rebuildWidgets();
    }

    private void changePage(int delta) {
        page = Math.max(0, Math.min(pageCount() - 1, page + delta));
        rebuildWidgets();
    }

    private void transact(int index) {
        int quantity = hasShiftDown() ? SHIFT_QUANTITY : 1;
        PacketDistributor.sendToServer(new ShopTransactionPayload(buyTab, index, quantity));
    }

    @Override
    public void renderBackground(GuiGraphics graphics, int mouseX, int mouseY, float partialTick) {
        super.renderBackground(graphics, mouseX, mouseY, partialTick);
        graphics.fill(left, top, left + PANEL_WIDTH, top + PANEL_HEIGHT, COLOR_PANEL);
        graphics.renderOutline(left, top, PANEL_WIDTH, PANEL_HEIGHT, COLOR_PANEL_BORDER);
    }

    @Override
    public void render(GuiGraphics graphics, int mouseX, int mouseY, float partialTick) {
        super.render(graphics, mouseX, mouseY, partialTick);

        graphics.drawString(font, title, left + PADDING, top + 8, COLOR_TITLE, false);
        Component coins = Component.translatable("hud.oldstories.coins", ClientStatsCache.coins());
        graphics.drawString(font, coins, left + PANEL_WIDTH - PADDING - font.width(coins), top + 8, COLOR_COINS, false);

        List<OpenShopPayload.Offer> offers = offers();
        if (offers.isEmpty()) {
            graphics.drawCenteredString(font, Component.translatable("screen.oldstories.shop.empty"),
                    left + PANEL_WIDTH / 2, top + LIST_TOP + 8, COLOR_MUTED);
        }
        ItemStack hovered = ItemStack.EMPTY;
        int start = page * ROWS_PER_PAGE;
        for (int row = 0; row < ROWS_PER_PAGE && start + row < offers.size(); row++) {
            OpenShopPayload.Offer offer = offers.get(start + row);
            int y = top + LIST_TOP + row * ROW_HEIGHT;
            int x = left + PADDING;
            if (row % 2 == 0) {
                graphics.fill(x - 2, y, left + PANEL_WIDTH - PADDING + 2, y + ROW_HEIGHT - 2, COLOR_ROW);
            }
            graphics.renderItem(offer.item(), x, y + 2);
            graphics.renderItemDecorations(font, offer.item(), x, y + 2);
            graphics.drawString(font, offer.item().getHoverName(), x + 22, y + 2, COLOR_TEXT, false);

            Component price = Component.translatable("screen.oldstories.shop.price", offer.price());
            graphics.drawString(font, price, x + 22, y + 11, COLOR_COINS, false);
            if (!buyTab && minecraft != null && minecraft.player != null) {
                int owned = ShopManager.countInMainInventory(minecraft.player.getInventory(), offer.item().getItem());
                Component have = Component.translatable("screen.oldstories.shop.owned", owned);
                graphics.drawString(font, have, x + 22 + font.width(price) + 8, y + 11, COLOR_MUTED, false);
            }
            if (mouseX >= x && mouseX < x + 16 && mouseY >= y + 2 && mouseY < y + 18) {
                hovered = offer.item();
            }
        }

        graphics.drawString(font, Component.translatable("screen.oldstories.shop.shift_hint", SHIFT_QUANTITY),
                left + PADDING + (pageCount() > 1 ? 50 : 0), top + PANEL_HEIGHT - PADDING - 13, COLOR_MUTED, false);

        if (!hovered.isEmpty()) {
            graphics.renderTooltip(font, hovered, mouseX, mouseY);
        }
    }

    @Override
    public boolean isPauseScreen() {
        return false;
    }
}
