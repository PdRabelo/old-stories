package com.oldstories.client.screen;

import java.util.Arrays;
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
 * Cada linha tem um seletor de quantidade [-] N [+] (Shift no - ou + anda de 10 em 10)
 * e o botão de comprar/vender. Quem decide se pode é o servidor; a tela só mostra
 * preços, suas moedas e quantos itens você tem.
 */
public class ShopScreen extends Screen {
    private static final int PANEL_WIDTH = 320;
    private static final int PANEL_HEIGHT = 228;
    private static final int PADDING = 10;
    private static final int ROW_HEIGHT = 22;
    private static final int ROWS_PER_PAGE = 7;
    private static final int LIST_TOP = 48;
    private static final int SHIFT_STEP = 10;

    private static final int ACTION_WIDTH = 56;
    private static final int STEP_BUTTON_WIDTH = 14;
    private static final int QUANTITY_WIDTH = 24;

    private static final int COLOR_PANEL = 0xE0101418;
    private static final int COLOR_PANEL_BORDER = 0xFF6B5A3A;
    private static final int COLOR_TITLE = 0xFFE8D5A3;
    private static final int COLOR_TEXT = 0xFFFFFFFF;
    private static final int COLOR_MUTED = 0xFF8A8A8A;
    private static final int COLOR_COINS = 0xFFF2C14E;
    private static final int COLOR_ROW = 0x40FFFFFF;

    private final OpenShopPayload shop;
    /** Quantidade escolhida em cada linha, por aba. Fica guardada ao trocar de aba ou página. */
    private final int[] buyQuantities;
    private final int[] sellQuantities;
    private boolean buyTab;
    private int page;
    private int left;
    private int top;

    public ShopScreen(OpenShopPayload shop) {
        super(Component.literal(shop.name()));
        this.shop = shop;
        this.buyQuantities = ones(shop.buy().size());
        this.sellQuantities = ones(shop.sell().size());
        // Se a loja só compra, abre direto na aba de venda.
        this.buyTab = !shop.buy().isEmpty() || shop.sell().isEmpty();
    }

    private static int[] ones(int size) {
        int[] values = new int[size];
        Arrays.fill(values, 1);
        return values;
    }

    private List<OpenShopPayload.Offer> offers() {
        return buyTab ? shop.buy() : shop.sell();
    }

    private int[] quantities() {
        return buyTab ? buyQuantities : sellQuantities;
    }

    private int pageCount() {
        return Math.max(1, (offers().size() + ROWS_PER_PAGE - 1) / ROWS_PER_PAGE);
    }

    private int rightEdge() {
        return left + PANEL_WIDTH - PADDING;
    }

    private int actionX() {
        return rightEdge() - ACTION_WIDTH;
    }

    private int plusX() {
        return actionX() - 4 - STEP_BUTTON_WIDTH;
    }

    private int quantityX() {
        return plusX() - QUANTITY_WIDTH;
    }

    private int minusX() {
        return quantityX() - STEP_BUTTON_WIDTH;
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

        // Seletor de quantidade e botão de cada linha
        List<OpenShopPayload.Offer> offers = offers();
        int start = page * ROWS_PER_PAGE;
        for (int row = 0; row < ROWS_PER_PAGE && start + row < offers.size(); row++) {
            int index = start + row;
            int y = top + LIST_TOP + row * ROW_HEIGHT + 1;
            addRenderableWidget(Button.builder(Component.literal("-"), b -> changeQuantity(index, -1))
                    .bounds(minusX(), y, STEP_BUTTON_WIDTH, 18).build());
            addRenderableWidget(Button.builder(Component.literal("+"), b -> changeQuantity(index, 1))
                    .bounds(plusX(), y, STEP_BUTTON_WIDTH, 18).build());
            Component label = Component.translatable(buyTab ? "screen.oldstories.shop.buy" : "screen.oldstories.shop.sell");
            addRenderableWidget(Button.builder(label, b -> transact(index))
                    .bounds(actionX(), y, ACTION_WIDTH, 18).build());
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

    /** Com Shift anda de 10 em 10. Do 1, "+10" vai para 10 (e não 11), que é o que se espera. */
    private void changeQuantity(int index, int direction) {
        int[] quantities = quantities();
        int current = quantities[index];
        int next;
        if (hasShiftDown()) {
            next = direction > 0
                    ? (current == 1 ? SHIFT_STEP : current + SHIFT_STEP)
                    : current - SHIFT_STEP;
        } else {
            next = current + direction;
        }
        quantities[index] = Math.max(1, Math.min(ShopTransactionPayload.MAX_QUANTITY, next));
    }

    private void transact(int index) {
        PacketDistributor.sendToServer(new ShopTransactionPayload(buyTab, index, quantities()[index]));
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
        graphics.drawString(font, coins, rightEdge() - font.width(coins), top + 8, COLOR_COINS, false);

        List<OpenShopPayload.Offer> offers = offers();
        int[] quantities = quantities();
        if (offers.isEmpty()) {
            graphics.drawCenteredString(font, Component.translatable("screen.oldstories.shop.empty"),
                    left + PANEL_WIDTH / 2, top + LIST_TOP + 8, COLOR_MUTED);
        }
        ItemStack hovered = ItemStack.EMPTY;
        int start = page * ROWS_PER_PAGE;
        for (int row = 0; row < ROWS_PER_PAGE && start + row < offers.size(); row++) {
            int index = start + row;
            OpenShopPayload.Offer offer = offers.get(index);
            int quantity = quantities[index];
            int y = top + LIST_TOP + row * ROW_HEIGHT;
            int x = left + PADDING;
            if (row % 2 == 0) {
                graphics.fill(x - 2, y, rightEdge() + 2, y + ROW_HEIGHT - 2, COLOR_ROW);
            }
            graphics.renderItem(offer.item(), x, y + 2);
            graphics.renderItemDecorations(font, offer.item(), x, y + 2);
            graphics.drawString(font, offer.item().getHoverName(), x + 22, y + 2, COLOR_TEXT, false);

            // Preço total da quantidade escolhida (e o unitário, quando for mais de 1).
            long total = (long) offer.price() * quantity;
            Component price = quantity > 1
                    ? Component.translatable("screen.oldstories.shop.price_each", total, offer.price())
                    : Component.translatable("screen.oldstories.shop.price", total);
            graphics.drawString(font, price, x + 22, y + 11, COLOR_COINS, false);
            if (!buyTab && minecraft != null && minecraft.player != null) {
                int owned = ShopManager.countInMainInventory(minecraft.player.getInventory(), offer.item().getItem());
                Component have = Component.translatable("screen.oldstories.shop.owned", owned);
                graphics.drawString(font, have, x + 22 + font.width(price) + 6, y + 11, COLOR_MUTED, false);
            }

            graphics.drawCenteredString(font, String.valueOf(quantity), quantityX() + QUANTITY_WIDTH / 2, y + 6, COLOR_TEXT);

            if (mouseX >= x && mouseX < x + 16 && mouseY >= y + 2 && mouseY < y + 18) {
                hovered = offer.item();
            }
        }

        graphics.drawString(font, Component.translatable("screen.oldstories.shop.shift_hint", SHIFT_STEP),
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
