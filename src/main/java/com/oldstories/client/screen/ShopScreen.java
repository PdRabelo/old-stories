package com.oldstories.client.screen;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

import com.oldstories.client.ClientStatsCache;
import com.oldstories.client.CoinIcon;
import com.oldstories.network.OpenShopPayload;
import com.oldstories.network.ShopCheckoutPayload;
import com.oldstories.player.Places;

import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.components.Button;
import net.minecraft.client.gui.components.EditBox;
import net.minecraft.client.gui.components.Tooltip;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.network.chat.Component;
import net.minecraft.world.item.ItemStack;
import net.neoforged.neoforge.network.PacketDistributor;

/**
 * Loja com carrinho (estilo Ragnarok/MapleStory):
 *
 *   ┌ Nome da loja ─────────────────────────────── (moeda) 342 ┐
 *   │ À venda                   │ Seus itens                    │
 *   │ (lista do mercador)       │ (o que você tem e ele compra) │
 *   │                           │ Também compra: (cinza)        │
 *   ├ Carrinho ─────────── Recebe +12  Paga 30  Saldo 324 ─────┤
 *   │ [ícone] Couro      [-] [ 63 ] [+] [Máx]   +252   [x]     │
 *   ├───────────────────────────────────────────────────────────┤
 *   │ [Limpar] [Adicionar tudo]                   [Confirmar]   │
 *   └───────────────────────────────────────────────────────────┘
 *
 * A coluna da direita mostra seus itens em pacotes, como no inventário (128 carvões = um pacote
 * de 99 e um de 29); cada pacote vira uma linha do carrinho.
 * Clicar num item de qualquer lista põe 1 no carrinho (Shift: 10). O carrinho mistura
 * compras e vendas; o dinheiro das vendas pode pagar as compras. Confirmar manda tudo
 * de uma vez; o servidor confere e faz tudo ou nada, e depois manda a loja de novo
 * (a tela atualiza e o carrinho esvazia).
 */
public class ShopScreen extends Screen {
    private static final int PANEL_WIDTH = 400;
    private static final int PANEL_HEIGHT = 228;
    private static final int PADDING = 10;
    private static final int COLUMN_GAP = 8;
    private static final int COLUMN_WIDTH = (PANEL_WIDTH - PADDING * 2 - COLUMN_GAP) / 2;

    private static final int LIST_TOP = 36;
    private static final int ROW_HEIGHT = 18;
    private static final int VISIBLE_ROWS = 5;

    private static final int CART_HEADER_Y = LIST_TOP + ROW_HEIGHT * VISIBLE_ROWS + 6;
    private static final int CART_TOP = CART_HEADER_Y + 12;
    private static final int CART_ROW_HEIGHT = 20;
    private static final int CART_VISIBLE_ROWS = 3;
    private static final int FOOTER_Y = PANEL_HEIGHT - PADDING - 16;

    private static final int SHIFT_STEP = 10;

    private static final int COLOR_PANEL = 0xE0101418;
    private static final int COLOR_PANEL_BORDER = 0xFF6B5A3A;
    private static final int COLOR_SEPARATOR = 0x606B5A3A;
    private static final int COLOR_TITLE = 0xFFE8D5A3;
    private static final int COLOR_TEXT = 0xFFFFFFFF;
    private static final int COLOR_MUTED = 0xFF8A8A8A;
    private static final int COLOR_COINS = 0xFFF2C14E;
    private static final int COLOR_GAIN = 0xFF7FD13B;
    private static final int COLOR_COST = 0xFFE05A4E;
    private static final int COLOR_ROW = 0x30FFFFFF;
    private static final int COLOR_ROW_HOVER = 0x50FFE8A0;
    private static final int COLOR_DISABLED_OVERLAY = 0xA0101418;

    /** Linha do carrinho: comprar a oferta N, ou vender o pacote do slot S (oferta N), na quantidade Q. */
    private static final class CartLine {
        final boolean buy;
        final int index;
        /** Slot do inventário do pacote vendido; -1 nas compras. */
        final int slot;
        int quantity;

        CartLine(boolean buy, int index, int slot, int quantity) {
            this.buy = buy;
            this.index = index;
            this.slot = slot;
            this.quantity = quantity;
        }
    }

    /** Linha da coluna da direita: um pacote seu (oferta + slot), o título "Também compra" ou item que ele quer. */
    private record RightRow(Kind kind, int index, int slot) {
        enum Kind { SELL, WANTED_HEADER, WANTED }
    }

    private OpenShopPayload shop;
    private final List<CartLine> cart = new ArrayList<>();
    private final Map<CartLine, EditBox> quantityBoxes = new HashMap<>();
    private Button confirmButton;
    private int buyScroll;
    private int sellScroll;
    private int cartScroll;
    private int left;
    private int top;

    public ShopScreen(OpenShopPayload shop) {
        super(Component.literal(shop.name()));
        this.shop = shop;
    }

    /** O servidor mandou a loja de novo (depois de um negócio): atualiza as listas e esvazia o carrinho. */
    public void refresh(OpenShopPayload updated) {
        shop = updated;
        cart.clear();
        sellScroll = Math.min(sellScroll, maxScroll(rightRows().size(), VISIBLE_ROWS));
        cartScroll = 0;
        rebuildWidgets();
    }

    // --- Dados ---

    private int coins() {
        return ClientStatsCache.coins();
    }

    private List<ItemStack> inventoryItems() {
        return minecraft != null && minecraft.player != null ? minecraft.player.getInventory().items : List.of();
    }

    /** Quantos itens o pacote do slot tem (0 se o slot mudou e já não é esse item). */
    private int packCount(int sellIndex, int slot) {
        List<ItemStack> items = inventoryItems();
        if (sellIndex >= shop.sell().size() || slot < 0 || slot >= items.size()) {
            return 0;
        }
        ItemStack stack = Places.spendable(minecraft.player, slot) ? items.get(slot) : ItemStack.EMPTY;
        return ItemStack.isSameItemSameComponents(stack, shop.sell().get(sellIndex).item()) ? stack.getCount() : 0;
    }

    private OpenShopPayload.Offer offer(CartLine line) {
        return (line.buy ? shop.buy() : shop.sell()).get(line.index);
    }

    private int maxQuantity(CartLine line) {
        return line.buy ? ShopCheckoutPayload.MAX_QUANTITY : packCount(line.index, line.slot);
    }

    /** "Máx": nas vendas, o pacote inteiro; nas compras, o máximo que o saldo paga (contando o resto do carrinho). */
    private int maxButtonQuantity(CartLine line) {
        if (!line.buy) {
            return maxQuantity(line);
        }
        int price = offer(line).price();
        if (price <= 0) {
            return ShopCheckoutPayload.MAX_QUANTITY;
        }
        long budget = coins() + gain() - cost() + (long) price * line.quantity;
        return (int) Math.max(1, Math.min(ShopCheckoutPayload.MAX_QUANTITY, budget / price));
    }

    private List<RightRow> rightRows() {
        List<RightRow> rows = new ArrayList<>();
        List<ItemStack> items = inventoryItems();
        for (int i = 0; i < shop.sell().size(); i++) {
            ItemStack template = shop.sell().get(i).item();
            boolean any = false;
            for (int slot = 0; slot < items.size(); slot++) {
                if (packCount(i, slot) > 0) {
                    rows.add(new RightRow(RightRow.Kind.SELL, i, slot));
                    any = true;
                }
            }
            if (!any) {
                // Acabou enquanto a tela está aberta: fica em cinza até a próxima atualização.
                rows.add(new RightRow(RightRow.Kind.SELL, i, -1));
            }
        }
        if (!shop.wanted().isEmpty()) {
            rows.add(new RightRow(RightRow.Kind.WANTED_HEADER, -1, -1));
            for (int i = 0; i < shop.wanted().size(); i++) {
                rows.add(new RightRow(RightRow.Kind.WANTED, i, -1));
            }
        }
        return rows;
    }

    private long gain() {
        long total = 0;
        for (CartLine line : cart) {
            if (!line.buy) {
                total += (long) offer(line).price() * line.quantity;
            }
        }
        return total;
    }

    private long cost() {
        long total = 0;
        for (CartLine line : cart) {
            if (line.buy) {
                total += (long) offer(line).price() * line.quantity;
            }
        }
        return total;
    }

    private boolean cartIsValid() {
        if (cart.isEmpty() || coins() + gain() - cost() < 0) {
            return false;
        }
        for (CartLine line : cart) {
            if (line.quantity < 1 || line.quantity > maxQuantity(line)) {
                return false;
            }
        }
        return true;
    }

    // --- Carrinho ---

    private CartLine findLine(boolean buy, int index, int slot) {
        for (CartLine line : cart) {
            if (line.buy == buy && line.index == index && line.slot == slot) {
                return line;
            }
        }
        return null;
    }

    /** Soma ao carrinho (cria a linha se precisar). */
    private void addToCart(boolean buy, int index, int slot, int amount) {
        CartLine line = findLine(buy, index, slot);
        if (line == null) {
            if (cart.size() >= ShopCheckoutPayload.MAX_LINES) {
                return;
            }
            line = new CartLine(buy, index, slot, 0);
            if (maxQuantity(line) < 1) {
                return;
            }
            cart.add(line);
            line.quantity = Math.min(amount, maxQuantity(line));
            cartScroll = maxScroll(cart.size(), CART_VISIBLE_ROWS);
            rebuildWidgets();
            return;
        }
        setQuantity(line, line.quantity + amount);
    }

    private void setQuantity(CartLine line, int quantity) {
        line.quantity = Math.max(1, Math.min(maxQuantity(line), quantity));
        EditBox box = quantityBoxes.get(line);
        if (box != null && !box.getValue().equals(String.valueOf(line.quantity))) {
            box.setValue(String.valueOf(line.quantity));
        }
    }

    /** Com Shift anda de 10 em 10. Do 1, "+10" vai para 10 (e não 11). */
    private void step(CartLine line, int direction) {
        int next;
        if (hasShiftDown()) {
            next = direction > 0
                    ? (line.quantity == 1 ? SHIFT_STEP : line.quantity + SHIFT_STEP)
                    : line.quantity - SHIFT_STEP;
        } else {
            next = line.quantity + direction;
        }
        setQuantity(line, next);
    }

    private void removeLine(CartLine line) {
        cart.remove(line);
        cartScroll = Math.min(cartScroll, maxScroll(cart.size(), CART_VISIBLE_ROWS));
        rebuildWidgets();
    }

    /** Todos os pacotes que dá para vender, inteiros; ferramentas, armas e armaduras ficam de fora. */
    private void addAllSellable() {
        for (RightRow row : rightRows()) {
            if (row.kind() != RightRow.Kind.SELL || shop.sell().get(row.index()).item().isDamageableItem()
                    || packCount(row.index(), row.slot()) < 1) {
                continue;
            }
            CartLine line = findLine(false, row.index(), row.slot());
            if (line == null) {
                if (cart.size() >= ShopCheckoutPayload.MAX_LINES) {
                    break;
                }
                line = new CartLine(false, row.index(), row.slot(), 1);
                cart.add(line);
            }
            line.quantity = maxQuantity(line);
        }
        rebuildWidgets();
    }

    private void confirm() {
        if (!cartIsValid()) {
            return;
        }
        List<ShopCheckoutPayload.Line> lines = cart.stream()
                .map(line -> new ShopCheckoutPayload.Line(line.buy, line.index, line.quantity))
                .toList();
        PacketDistributor.sendToServer(new ShopCheckoutPayload(lines));
        // O carrinho esvazia quando o servidor responder (refresh); se recusar, continua aqui.
    }

    // --- Layout ---

    private int buyColumnX() {
        return left + PADDING;
    }

    private int sellColumnX() {
        return left + PADDING + COLUMN_WIDTH + COLUMN_GAP;
    }

    private int rightEdge() {
        return left + PANEL_WIDTH - PADDING;
    }

    private static int maxScroll(int rows, int visible) {
        return Math.max(0, rows - visible);
    }

    @Override
    protected void init() {
        left = (width - PANEL_WIDTH) / 2;
        top = (height - PANEL_HEIGHT) / 2;
        quantityBoxes.clear();

        // Linhas visíveis do carrinho: [-] [quantidade] [+] [Máx] ... [x]
        int removeX = rightEdge() - 14;
        int maxX = removeX - 4 - 54 - 4 - 28;
        int plusX = maxX - 2 - 14;
        int boxX = plusX - 2 - 30;
        int minusX = boxX - 2 - 14;
        for (int row = 0; row < CART_VISIBLE_ROWS && cartScroll + row < cart.size(); row++) {
            CartLine line = cart.get(cartScroll + row);
            int y = top + CART_TOP + row * CART_ROW_HEIGHT + 2;
            addRenderableWidget(Button.builder(Component.literal("-"), b -> step(line, -1))
                    .bounds(minusX, y, 14, 16).build());
            EditBox box = new EditBox(font, boxX + 1, y + 1, 28, 14, Component.translatable("screen.oldstories.shop.quantity"));
            box.setMaxLength(3);
            box.setFilter(text -> text.chars().allMatch(Character::isDigit));
            box.setValue(String.valueOf(line.quantity));
            box.setResponder(text -> {
                if (!text.isEmpty()) {
                    setQuantity(line, Integer.parseInt(text));
                }
            });
            addRenderableWidget(box);
            quantityBoxes.put(line, box);
            addRenderableWidget(Button.builder(Component.literal("+"), b -> step(line, 1))
                    .bounds(plusX, y, 14, 16).build());
            addRenderableWidget(Button.builder(Component.translatable("screen.oldstories.shop.max"),
                    b -> setQuantity(line, maxButtonQuantity(line))).bounds(maxX, y, 28, 16).build());
            addRenderableWidget(Button.builder(Component.literal("x"), b -> removeLine(line))
                    .bounds(removeX, y, 14, 16).build());
        }

        // Rodapé
        addRenderableWidget(Button.builder(Component.translatable("screen.oldstories.shop.clear"), b -> {
            cart.clear();
            cartScroll = 0;
            rebuildWidgets();
        }).bounds(left + PADDING, top + FOOTER_Y, 60, 16).build()).active = !cart.isEmpty();
        Button addAll = addRenderableWidget(Button.builder(Component.translatable("screen.oldstories.shop.add_all"),
                b -> addAllSellable()).bounds(left + PADDING + 64, top + FOOTER_Y, 100, 16).build());
        addAll.setTooltip(Tooltip.create(Component.translatable("screen.oldstories.shop.add_all.tooltip")));
        addAll.active = !shop.sell().isEmpty();
        confirmButton = addRenderableWidget(Button.builder(Component.translatable("screen.oldstories.shop.confirm"),
                b -> confirm()).bounds(rightEdge() - 90, top + FOOTER_Y, 90, 16).build());
    }

    @Override
    public void tick() {
        super.tick();
        if (confirmButton != null) {
            confirmButton.active = cartIsValid();
        }
    }

    // --- Mouse ---

    @Override
    public boolean mouseClicked(double mouseX, double mouseY, int button) {
        if (super.mouseClicked(mouseX, mouseY, button)) {
            return true;
        }
        if (button != 0) {
            return false;
        }
        int amount = hasShiftDown() ? SHIFT_STEP : 1;
        int buyRow = rowAt(mouseX, mouseY, buyColumnX());
        if (buyRow >= 0 && buyScroll + buyRow < shop.buy().size()) {
            addToCart(true, buyScroll + buyRow, -1, amount);
            return true;
        }
        int sellRow = rowAt(mouseX, mouseY, sellColumnX());
        List<RightRow> rows = rightRows();
        if (sellRow >= 0 && sellScroll + sellRow < rows.size()) {
            RightRow row = rows.get(sellScroll + sellRow);
            if (row.kind() == RightRow.Kind.SELL) {
                addToCart(false, row.index(), row.slot(), amount);
            }
            return true;
        }
        return false;
    }

    /** Linha da lista sob o mouse (0..VISIBLE_ROWS-1), ou -1. */
    private int rowAt(double mouseX, double mouseY, int columnX) {
        if (mouseX < columnX || mouseX >= columnX + COLUMN_WIDTH) {
            return -1;
        }
        double relative = mouseY - (top + LIST_TOP);
        if (relative < 0 || relative >= VISIBLE_ROWS * ROW_HEIGHT) {
            return -1;
        }
        return (int) (relative / ROW_HEIGHT);
    }

    @Override
    public boolean mouseScrolled(double mouseX, double mouseY, double scrollX, double scrollY) {
        int delta = scrollY > 0 ? -1 : 1;
        if (rowAt(mouseX, mouseY, buyColumnX()) >= 0) {
            buyScroll = clamp(buyScroll + delta, maxScroll(shop.buy().size(), VISIBLE_ROWS));
            return true;
        }
        if (rowAt(mouseX, mouseY, sellColumnX()) >= 0) {
            sellScroll = clamp(sellScroll + delta, maxScroll(rightRows().size(), VISIBLE_ROWS));
            return true;
        }
        if (mouseY >= top + CART_TOP && mouseY < top + CART_TOP + CART_VISIBLE_ROWS * CART_ROW_HEIGHT) {
            int next = clamp(cartScroll + delta, maxScroll(cart.size(), CART_VISIBLE_ROWS));
            if (next != cartScroll) {
                cartScroll = next;
                rebuildWidgets();
            }
            return true;
        }
        return super.mouseScrolled(mouseX, mouseY, scrollX, scrollY);
    }

    private static int clamp(int value, int max) {
        return Math.max(0, Math.min(max, value));
    }

    // --- Desenho ---

    @Override
    public void renderBackground(GuiGraphics graphics, int mouseX, int mouseY, float partialTick) {
        super.renderBackground(graphics, mouseX, mouseY, partialTick);
        graphics.fill(left, top, left + PANEL_WIDTH, top + PANEL_HEIGHT, COLOR_PANEL);
        graphics.renderOutline(left, top, PANEL_WIDTH, PANEL_HEIGHT, COLOR_PANEL_BORDER);
        graphics.fill(left + PADDING, top + CART_HEADER_Y - 3, rightEdge(), top + CART_HEADER_Y - 2, COLOR_SEPARATOR);
        int divider = left + PADDING + COLUMN_WIDTH + COLUMN_GAP / 2;
        graphics.fill(divider, top + 24, divider + 1, top + LIST_TOP + VISIBLE_ROWS * ROW_HEIGHT, COLOR_SEPARATOR);
    }

    @Override
    public void render(GuiGraphics graphics, int mouseX, int mouseY, float partialTick) {
        // Caixa de quantidade vazia e sem foco volta a mostrar o valor.
        quantityBoxes.forEach((line, box) -> {
            if (!box.isFocused() && box.getValue().isEmpty()) {
                box.setValue(String.valueOf(line.quantity));
            }
        });

        super.render(graphics, mouseX, mouseY, partialTick);

        // Cabeçalho
        graphics.drawString(font, title, left + PADDING, top + 8, COLOR_TITLE, false);
        drawPrice(graphics, coins(), rightEdge(), top + 8, COLOR_COINS);

        graphics.drawString(font, Component.translatable("screen.oldstories.shop.for_sale"), buyColumnX(), top + 24,
                COLOR_TITLE, false);
        graphics.drawString(font, Component.translatable("screen.oldstories.shop.your_items"), sellColumnX(), top + 24,
                COLOR_TITLE, false);

        ItemStack hovered = ItemStack.EMPTY;
        hovered = renderBuyList(graphics, mouseX, mouseY, hovered);
        hovered = renderSellList(graphics, mouseX, mouseY, hovered);
        hovered = renderCart(graphics, mouseX, mouseY, hovered);

        if (!hovered.isEmpty()) {
            graphics.renderTooltip(font, hovered, mouseX, mouseY);
        }
    }

    private ItemStack renderBuyList(GuiGraphics graphics, int mouseX, int mouseY, ItemStack hovered) {
        int x = buyColumnX();
        if (shop.buy().isEmpty()) {
            graphics.drawString(font, Component.translatable("screen.oldstories.shop.empty"), x, top + LIST_TOP + 4,
                    COLOR_MUTED, false);
        }
        for (int row = 0; row < VISIBLE_ROWS && buyScroll + row < shop.buy().size(); row++) {
            OpenShopPayload.Offer offer = shop.buy().get(buyScroll + row);
            int y = top + LIST_TOP + row * ROW_HEIGHT;
            boolean hover = rowAt(mouseX, mouseY, x) == row;
            drawRowBackground(graphics, x, y, row, hover);
            graphics.renderItem(offer.item(), x + 1, y + 1);
            graphics.renderItemDecorations(font, offer.item(), x + 1, y + 1);
            int priceColor = offer.price() > coins() ? COLOR_COST : COLOR_COINS;
            int priceWidth = drawPrice(graphics, offer.price(), x + COLUMN_WIDTH - 2, y + 5, priceColor);
            drawName(graphics, offer.item(), x + 20, y + 5, COLUMN_WIDTH - 24 - priceWidth - 4, COLOR_TEXT);
            if (isOver(mouseX, mouseY, x + 1, y + 1)) {
                hovered = offer.item();
            }
        }
        return hovered;
    }

    private ItemStack renderSellList(GuiGraphics graphics, int mouseX, int mouseY, ItemStack hovered) {
        int x = sellColumnX();
        List<RightRow> rows = rightRows();
        if (rows.isEmpty()) {
            graphics.drawString(font, Component.translatable("screen.oldstories.shop.nothing_to_sell"), x,
                    top + LIST_TOP + 4, COLOR_MUTED, false);
        }
        for (int row = 0; row < VISIBLE_ROWS && sellScroll + row < rows.size(); row++) {
            RightRow entry = rows.get(sellScroll + row);
            int y = top + LIST_TOP + row * ROW_HEIGHT;
            if (entry.kind() == RightRow.Kind.WANTED_HEADER) {
                graphics.drawString(font, Component.translatable("screen.oldstories.shop.also_buys"), x + 2, y + 5,
                        COLOR_MUTED, false);
                continue;
            }
            boolean wanted = entry.kind() == RightRow.Kind.WANTED;
            OpenShopPayload.Offer offer = wanted ? shop.wanted().get(entry.index()) : shop.sell().get(entry.index());
            int owned = wanted ? 0 : packCount(entry.index(), entry.slot());
            boolean available = owned > 0;
            drawRowBackground(graphics, x, y, row, available && rowAt(mouseX, mouseY, x) == row);
            graphics.renderItem(offer.item(), x + 1, y + 1);
            if (available) {
                // Quantos você tem, no canto do ícone, como no inventário.
                graphics.renderItemDecorations(font, offer.item(), x + 1, y + 1, String.valueOf(owned));
            }
            int priceWidth = drawPrice(graphics, offer.price(), x + COLUMN_WIDTH - 2, y + 5,
                    available ? COLOR_COINS : COLOR_MUTED);
            drawName(graphics, offer.item(), x + 20, y + 5, COLUMN_WIDTH - 24 - priceWidth - 4,
                    available ? COLOR_TEXT : COLOR_MUTED);
            if (!available) {
                graphics.fill(x, y, x + 18, y + ROW_HEIGHT, COLOR_DISABLED_OVERLAY);
            }
            if (isOver(mouseX, mouseY, x + 1, y + 1)) {
                hovered = offer.item();
            }
        }
        return hovered;
    }

    private ItemStack renderCart(GuiGraphics graphics, int mouseX, int mouseY, ItemStack hovered) {
        int x = left + PADDING;
        graphics.drawString(font, Component.translatable("screen.oldstories.shop.cart"), x, top + CART_HEADER_Y,
                COLOR_TITLE, false);
        renderSummary(graphics);

        if (cart.isEmpty()) {
            graphics.drawString(font, Component.translatable("screen.oldstories.shop.cart_empty"), x,
                    top + CART_TOP + 6, COLOR_MUTED, false);
            return hovered;
        }
        int minusX = rightEdge() - 14 - 4 - 54 - 4 - 28 - 2 - 14 - 2 - 30 - 2 - 14;
        int totalRight = rightEdge() - 14 - 4;
        for (int row = 0; row < CART_VISIBLE_ROWS && cartScroll + row < cart.size(); row++) {
            CartLine line = cart.get(cartScroll + row);
            OpenShopPayload.Offer offer = offer(line);
            int y = top + CART_TOP + row * CART_ROW_HEIGHT;
            if (row % 2 == 0) {
                graphics.fill(x - 2, y, rightEdge() + 2, y + CART_ROW_HEIGHT, COLOR_ROW);
            }
            graphics.renderItem(offer.item(), x, y + 2);
            graphics.renderItemDecorations(font, offer.item(), x, y + 2);
            boolean valid = line.quantity <= maxQuantity(line);
            drawName(graphics, offer.item(), x + 20, y + 6, minusX - 4 - (x + 20), valid ? COLOR_TEXT : COLOR_COST);

            // Total da linha: verde (você recebe) ou vermelho (você paga).
            long total = (long) offer.price() * line.quantity;
            String text = (line.buy ? "-" : "+") + total;
            graphics.drawString(font, text, totalRight - font.width(text), y + 6, line.buy ? COLOR_COST : COLOR_GAIN, false);
            if (isOver(mouseX, mouseY, x, y + 2)) {
                hovered = offer.item();
            }
        }
        if (cart.size() > CART_VISIBLE_ROWS) {
            String more = (cartScroll + 1) + "-" + Math.min(cart.size(), cartScroll + CART_VISIBLE_ROWS) + "/" + cart.size();
            graphics.drawString(font, more, left + PADDING + 168, top + FOOTER_Y + 4, COLOR_MUTED, false);
        }
        return hovered;
    }

    /** "Recebe +12   Paga 30   Saldo (moeda) 324", alinhado à direita. */
    private void renderSummary(GuiGraphics graphics) {
        long after = coins() + gain() - cost();
        Component receive = Component.translatable("screen.oldstories.shop.receive", "+" + gain());
        Component pay = Component.translatable("screen.oldstories.shop.pay", "-" + cost());
        Component balance = Component.translatable("screen.oldstories.shop.balance", after);
        int y = top + CART_HEADER_Y;
        int xRight = rightEdge();
        int balanceWidth = font.width(balance);
        graphics.drawString(font, balance, xRight - balanceWidth, y, after < 0 ? COLOR_COST : COLOR_COINS, false);
        xRight -= balanceWidth + 12;
        int payWidth = font.width(pay);
        graphics.drawString(font, pay, xRight - payWidth, y, COLOR_COST, false);
        xRight -= payWidth + 12;
        graphics.drawString(font, receive, xRight - font.width(receive), y, COLOR_GAIN, false);
    }

    private void drawRowBackground(GuiGraphics graphics, int x, int y, int row, boolean hover) {
        if (hover) {
            graphics.fill(x, y, x + COLUMN_WIDTH, y + ROW_HEIGHT, COLOR_ROW_HOVER);
        } else if (row % 2 == 0) {
            graphics.fill(x, y, x + COLUMN_WIDTH, y + ROW_HEIGHT, COLOR_ROW);
        }
    }

    /** Nome do item, cortado com "..." se não couber. */
    private void drawName(GuiGraphics graphics, ItemStack item, int x, int y, int maxWidth, int color) {
        String name = item.getHoverName().getString();
        if (font.width(name) > maxWidth) {
            name = font.plainSubstrByWidth(name, Math.max(0, maxWidth - font.width("..."))) + "...";
        }
        graphics.drawString(font, name, x, y, color, false);
    }

    /** Valor com o ícone de moeda, alinhado à direita em {@code rightX}. Retorna a largura usada. */
    private int drawPrice(GuiGraphics graphics, long value, int rightX, int y, int color) {
        String text = String.valueOf(value);
        int textWidth = font.width(text);
        int iconSize = 9;
        int width = iconSize + 2 + textWidth;
        int x = rightX - width;
        CoinIcon.draw(graphics, x, y - 1, iconSize);
        graphics.drawString(font, text, x + iconSize + 2, y, color, false);
        return width;
    }

    private static boolean isOver(int mouseX, int mouseY, int x, int y) {
        return mouseX >= x && mouseX < x + 16 && mouseY >= y && mouseY < y + 16;
    }

    @Override
    public boolean isPauseScreen() {
        return false;
    }
}
