package com.oldstories.client.screen;

import java.util.ArrayList;
import java.util.List;

import javax.annotation.Nullable;

import com.oldstories.client.ClientStatsCache;
import com.oldstories.client.CoinIcon;
import com.oldstories.client.notebook.ItemNote;
import com.oldstories.client.ui.InterfaceArt;
import com.oldstories.client.ui.InterfaceArt.Align;
import com.oldstories.client.ui.InterfaceLayout;
import com.oldstories.client.ui.SheetScreen;
import com.oldstories.network.OpenShopPayload;
import com.oldstories.network.ShopCheckoutPayload;
import com.oldstories.player.Places;

import org.lwjgl.glfw.GLFW;

import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.network.chat.Component;
import net.minecraft.util.FormattedCharSequence;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.item.ItemStack;
import net.neoforged.neoforge.network.PacketDistributor;

/**
 * A loja, no livro-caixa do mercador: à esquerda o que ele vende e o que ele compra de você; à direita a conta.
 *
 * <p>Clicar numa linha da esquerda põe 1 na conta (Shift: 10). Os seus itens vêm em pacotes, como na mochila, e cada pacote vira uma
 * linha. A conta mistura compras e vendas, e o dinheiro das vendas pode pagar as compras. Fechar a conta manda tudo de uma vez; o
 * servidor confere, faz tudo ou nada, e manda a loja de novo ({@link #refresh}).
 */
public final class ShopScreen extends SheetScreen {
    private static final int SHIFT_STEP = 10;
    private static final int NOTE_W = 386, NOTE_H = 132, NOTE_Z = 500;

    /** Uma linha da conta: comprar a oferta {@code index}, ou vender o pacote do lugar {@code slot} da mochila (-1 nas compras). */
    private static final class CartLine {
        final boolean buy;
        final int index, slot;
        int quantity;

        CartLine(boolean buy, int index, int slot) {
            this.buy = buy;
            this.index = index;
            this.slot = slot;
        }
    }

    /** O que o mercador compra: um pacote seu ({@code slot} da mochila; -1 = acabou), ou {@code wanted}, que você não tem. */
    private record Pack(boolean wanted, int index, int slot) {}

    private OpenShopPayload shop;
    private final List<CartLine> cart = new ArrayList<>();
    private int buyScroll, sellScroll, cartScroll;
    /** A linha cuja quantidade está sendo digitada, e o que já se digitou. */
    @Nullable
    private CartLine typing;
    private String typed = "";
    /** O item debaixo do mouse, com a ficha dele no fim do quadro. */
    private ItemStack about = ItemStack.EMPTY;

    public ShopScreen(OpenShopPayload shop) {
        super(Component.literal(shop.name()), frame());
        this.shop = shop;
    }

    private static Frame frame() {
        int[] book = InterfaceLayout.ints("caderno.livro");
        return new Frame(book[0] - 2, book[1] - 2, book[2] + 4, book[3] + 4);
    }

    /** O servidor mandou a loja de novo (depois de um negócio): atualiza as listas e zera a conta. */
    public void refresh(OpenShopPayload updated) {
        shop = updated;
        cart.clear();
        typing = null;
    }

    // --- A conta ---

    private LocalPlayer player() {
        return minecraft.player;
    }

    /** Quantos itens o pacote tem (0 se o lugar mudou e já não é esse item). */
    private int packCount(int index, int slot) {
        List<ItemStack> items = player().getInventory().items;
        if (index >= shop.sell().size() || slot < 0 || slot >= items.size() || !Places.spendable(player(), slot)) {
            return 0;
        }
        return ItemStack.isSameItemSameComponents(items.get(slot), shop.sell().get(index).item()) ? items.get(slot).getCount() : 0;
    }

    private OpenShopPayload.Offer offer(CartLine line) {
        return (line.buy ? shop.buy() : shop.sell()).get(line.index);
    }

    private int maxQuantity(CartLine line) {
        return line.buy ? ShopCheckoutPayload.MAX_QUANTITY : packCount(line.index, line.slot);
    }

    /** O "Máx": o pacote inteiro ou, nas compras, o que o dinheiro paga, contando o resto da conta. */
    private int most(CartLine line) {
        int price = offer(line).price();
        if (!line.buy || price <= 0) {
            return maxQuantity(line);
        }
        return (int) Math.max(1, Math.min(ShopCheckoutPayload.MAX_QUANTITY, (balance() + (long) price * line.quantity) / price));
    }

    private List<Pack> packs() {
        List<Pack> packs = new ArrayList<>();
        int slots = player().getInventory().items.size();
        for (int i = 0; i < shop.sell().size(); i++) {
            int before = packs.size();
            for (int slot = 0; slot < slots; slot++) {
                if (packCount(i, slot) > 0) {
                    packs.add(new Pack(false, i, slot));
                }
            }
            if (packs.size() == before) {
                packs.add(new Pack(false, i, -1));                 // acabou com a loja aberta: apagado até ela ser atualizada
            }
        }
        for (int i = 0; i < shop.wanted().size(); i++) {
            packs.add(new Pack(true, i, -1));
        }
        return packs;
    }

    private long total(boolean buy) {
        long total = 0;
        for (CartLine line : cart) {
            if (line.buy == buy) {
                total += (long) offer(line).price() * line.quantity;
            }
        }
        return total;
    }

    /** O dinheiro depois de fechar a conta. */
    private long balance() {
        return ClientStatsCache.coins() + total(false) - total(true);
    }

    private boolean closes() {
        return !cart.isEmpty() && balance() >= 0 && cart.stream().allMatch(line -> line.quantity >= 1 && line.quantity <= maxQuantity(line));
    }

    @Nullable
    private CartLine line(boolean buy, int index, int slot) {
        for (CartLine line : cart) {
            if (line.buy == buy && line.index == index && line.slot == slot) {
                return line;
            }
        }
        return null;
    }

    /** A linha deste item, nova se preciso; null se a conta está cheia ou não há o que vender. */
    @Nullable
    private CartLine lineFor(boolean buy, int index, int slot) {
        CartLine line = line(buy, index, slot);
        if (line == null && cart.size() < ShopCheckoutPayload.MAX_LINES) {
            line = new CartLine(buy, index, slot);
            if (maxQuantity(line) < 1) {
                return null;
            }
            cart.add(line);
            cartScroll = cart.size();
        }
        return line;
    }

    private void add(boolean buy, int index, int slot) {
        CartLine line = lineFor(buy, index, slot);
        if (line != null) {
            set(line, line.quantity + (hasShiftDown() ? SHIFT_STEP : 1));
        }
    }

    private void set(CartLine line, long quantity) {
        line.quantity = (int) Math.max(1, Math.min(maxQuantity(line), quantity));
        typing = null;
    }

    /** Com Shift anda de 10 em 10. Do 1, vai para 10, e não para 11. */
    private void step(CartLine line, int by) {
        int step = hasShiftDown() ? SHIFT_STEP : 1;
        set(line, step > 1 && by > 0 && line.quantity == 1 ? step : line.quantity + by * step);
    }

    /** Todos os pacotes que dá para vender, inteiros; o que se gasta usando (ferramenta, arma, armadura) fica de fora. */
    private void addAll() {
        for (Pack pack : packs()) {
            if (!pack.wanted && !shop.sell().get(pack.index).item().isDamageableItem()) {
                CartLine line = lineFor(false, pack.index, pack.slot);
                if (line != null) {
                    set(line, maxQuantity(line));
                }
            }
        }
    }

    private void checkout() {
        PacketDistributor.sendToServer(new ShopCheckoutPayload(cart.stream()
                .map(line -> new ShopCheckoutPayload.Line(line.buy, line.index, line.quantity)).toList()));
        // a conta zera quando o servidor responder (refresh); se ele recusar, continua aqui
    }

    // --- Desenho ---

    @Override
    protected void renderSheet(GuiGraphics g) {
        about = ItemStack.EMPTY;
        int[] book = InterfaceLayout.ints("caderno.livro");
        InterfaceArt.blend();
        g.blit(InterfaceArt.id("textures/gui/livro_caixa.png"), book[0], book[1], 0, 0, book[2], book[3], book[2], book[3]);
        goods(g);
        bill(g);
        if (!about.isEmpty() && ItemNote.tells(player(), about)) {
            note(g);
        }
    }

    private void goods(GuiGraphics g) {
        int[] page = InterfaceLayout.ints("caderno.esquerda");
        int top = InterfaceLayout.number("loja.topo"), step = InterfaceLayout.number("loja.linha"), rows = InterfaceLayout.number("loja.linhas");
        InterfaceArt.title(g, getTitle(), page[0] + page[2] / 2, InterfaceLayout.number("caderno.titulo_y"), page[2]);
        InterfaceArt.rule(g, page[0], page[0] + page[2], InterfaceLayout.number("loja.colunas_y"),
                Component.translatable("screen.oldstories.shop.buy").getString());
        buyScroll = scrolled(buyScroll, shop.buy().size(), rows);
        for (int i = buyScroll * 2; i < Math.min(shop.buy().size(), (buyScroll + rows) * 2); i++) {
            int index = i;
            OpenShopPayload.Offer offer = shop.buy().get(i);
            good(g, "comprar_" + i, i - buyScroll * 2, top, offer, offer.item().getCount(), true,
                    offer.price() > ClientStatsCache.coins() ? InterfaceArt.RED : InterfaceArt.INK, () -> add(true, index, -1));
        }
        scrollbar(g, page[0] + page[2] + 1, top, rows * step, buyScroll, rowsOf(shop.buy().size()) - rows, rows);

        int[] all = InterfaceLayout.ints("loja.todos");
        InterfaceArt.rule(g, page[0], all[0] - 8, InterfaceLayout.number("loja.meio_y"), Component.translatable("screen.oldstories.shop.sell").getString());
        button(g, "vender_tudo", all, Component.translatable("screen.oldstories.shop.add_all"), true, !shop.sell().isEmpty(), this::addAll);
        int second = top + (rows + 1) * step;
        List<Pack> packs = packs();
        sellScroll = scrolled(sellScroll, packs.size(), rows);
        for (int i = sellScroll * 2; i < Math.min(packs.size(), (sellScroll + rows) * 2); i++) {
            Pack pack = packs.get(i);
            int owned = pack.wanted ? 0 : packCount(pack.index, pack.slot);
            good(g, "vender_" + i, i - sellScroll * 2, second, (pack.wanted ? shop.wanted() : shop.sell()).get(pack.index), owned, owned > 0,
                    InterfaceArt.INK, () -> add(false, pack.index, pack.slot));
        }
        scrollbar(g, page[0] + page[2] + 1, second, rows * step, sellScroll, rowsOf(packs.size()) - rows, rows);
    }

    private static int rowsOf(int goods) {
        return (goods + 1) / 2;
    }

    private static int scrolled(int scroll, int goods, int rows) {
        return Math.max(0, Math.min(scroll, rowsOf(goods) - rows));
    }

    /** Uma mercadoria: o item, o nome e o preço de uma unidade. {@code place} conta da esquerda para a direita, linha a linha. */
    private void good(GuiGraphics g, String id, int place, int top, OpenShopPayload.Offer offer, int count, boolean available, int price,
                      Runnable click) {
        int[] column = InterfaceLayout.ints("loja.coluna");        // x, largura, passo
        int step = InterfaceLayout.number("loja.linha");
        int x = column[0] + place % 2 * column[2], y = top + place / 2 * step;
        if (available && hot(id, x, y, column[1], step, click)) {
            InterfaceArt.sprite(g, "caderno/realce", x, y, column[1], step);
        }
        InterfaceArt.item(g, offer.item().copyWithCount(Math.max(1, count)), x + 2, y + 1, 32);
        if (!available) {
            veil(g, x + 2, y + 1);
        }
        if (hovers(x + 2, y + 1, 32, 32)) {
            about = offer.item();
        }
        String written = String.valueOf(offer.price());
        InterfaceArt.sign(g, written, x + column[1] - 8, y + 13, available ? price : InterfaceArt.INK_PALE, 1, Align.RIGHT);
        name(g, offer.item(), x + 40, y, column[1] - 56 - InterfaceArt.signWidth(written), available ? InterfaceArt.INK : InterfaceArt.INK_PALE);
    }

    /** O papel por cima do desenho do que não dá para negociar. */
    private static void veil(GuiGraphics g, int x, int y) {
        g.pose().pushPose();
        g.pose().translate(0, 0, 200);
        g.fill(x, y, x + 32, y + 32, 0xB0E8DAB6);
        g.pose().popPose();
    }

    /** O nome numa linha da pauta, em duas se for comprido. */
    private void name(GuiGraphics g, ItemStack item, int x, int y, int room, int color) {
        List<FormattedCharSequence> lines = font.split(InterfaceArt.body(item.getHoverName()), room);
        int count = Math.min(2, lines.size());
        for (int i = 0; i < count; i++) {
            InterfaceArt.sequence(g, lines.get(i), x, count == 1 ? y + 13 : y + 5 + i * 15, color);
        }
    }

    private void bill(GuiGraphics g) {
        int[] page = InterfaceLayout.ints("caderno.direita");
        InterfaceArt.title(g, Component.translatable("screen.oldstories.shop.bill"), page[0] + page[2] / 2,
                InterfaceLayout.number("caderno.titulo_y"), page[2]);
        coins(g, ClientStatsCache.coins(), page[0] + page[2] / 2, InterfaceLayout.number("loja.moedas_y"));

        int top = InterfaceLayout.number("loja.topo"), step = InterfaceLayout.number("loja.linha");
        int left = InterfaceLayout.ints("loja.conta")[0], rows = InterfaceLayout.ints("loja.conta")[1];
        cartScroll = Math.max(0, Math.min(cartScroll, cart.size() - rows));
        for (int i = 0; i < Math.min(rows, cart.size() - cartScroll); i++) {
            billed(g, i, cart.get(cartScroll + i), left, top + i * step);
        }
        scrollbar(g, page[0] + page[2] + 1, top, rows * step, cartScroll, cart.size() - rows, rows);

        int right = left + InterfaceLayout.number("loja.total");
        int y = top + rows * step + 13;
        sum(g, "receive", signed(total(false)), InterfaceArt.GREEN, left, right, y);
        sum(g, "pay", signed(-total(true)), InterfaceArt.RED, left, right, y + step);
        sum(g, "balance", String.valueOf(balance()), balance() < 0 ? InterfaceArt.RED : InterfaceArt.INK, left, right, y + step * 2);
        button(g, "limpar", InterfaceLayout.ints("loja.limpa"), Component.translatable("screen.oldstories.shop.clear"), true, !cart.isEmpty(), () -> {
            cart.clear();
            typing = null;
        });
        button(g, "confirmar", InterfaceLayout.ints("loja.fecha"), Component.translatable("screen.oldstories.shop.confirm"), false, closes(),
                this::checkout);
    }

    private static String signed(long coins) {
        return (coins > 0 ? "+" : "") + coins;
    }

    private static void coins(GuiGraphics g, long coins, int cx, int y) {
        String text = String.valueOf(coins);
        int w = 20 + InterfaceArt.signWidth(text);
        CoinIcon.draw(g, cx - w / 2, y - 3, 16);
        InterfaceArt.sign(g, text, cx - w / 2 + 20, y, InterfaceArt.INK, 1, Align.LEFT);
    }

    private static void sum(GuiGraphics g, String name, String value, int color, int left, int right, int y) {
        InterfaceArt.text(g, Component.translatable("screen.oldstories.shop." + name), left + 40, y, InterfaceArt.INK_SOFT);
        InterfaceArt.sign(g, value, right, y, value.equals("0") ? InterfaceArt.INK_PALE : color, 1, Align.RIGHT);
    }

    private void billed(GuiGraphics g, int row, CartLine line, int x, int y) {
        OpenShopPayload.Offer offer = offer(line);
        InterfaceArt.icon(g, offer.item(), x + 2, y + 1, 32, false);
        if (hovers(x + 2, y + 1, 32, 32)) {
            about = offer.item();
        }
        int minus = InterfaceLayout.number("loja.menos");
        name(g, offer.item(), x + 40, y, minus - 46, line.quantity <= maxQuantity(line) ? InterfaceArt.INK : InterfaceArt.RED);
        button(g, "menos_" + row, x + minus, y + 8, 18, 18, null, "miudo_menos", true, line.quantity > 1, true, () -> step(line, -1));
        int[] number = InterfaceLayout.ints("loja.numero");
        boolean writing = line == typing;
        boolean over = hot("numero_" + row, x + number[0], y + 6, number[1], 22, () -> {
            typing = line;
            typed = "";
        });
        InterfaceArt.sprite(g, "caderno/lugar" + (writing ? "_escolhido" : over ? "_mouse" : ""), x + number[0], y + 6, number[1], 22);
        InterfaceArt.sign(g, writing && !typed.isEmpty() ? typed : String.valueOf(line.quantity), x + number[0] + number[1] / 2, y + 13,
                writing && typed.isEmpty() ? InterfaceArt.INK_PALE : InterfaceArt.INK, 1, Align.CENTER);
        button(g, "mais_" + row, x + InterfaceLayout.number("loja.mais"), y + 8, 18, 18, null, "miudo_mais", true, line.quantity < maxQuantity(line),
                true, () -> step(line, 1));
        int[] most = InterfaceLayout.ints("loja.maximo");
        button(g, "maximo_" + row, x + most[0], y + 8, most[1], 18, Component.translatable("screen.oldstories.shop.max"), null, true, true, false,
                () -> set(line, most(line)));
        long total = (long) offer.price() * line.quantity;
        InterfaceArt.sign(g, signed(line.buy ? -total : total), x + InterfaceLayout.number("loja.total"), y + 13,
                line.buy ? InterfaceArt.RED : InterfaceArt.GREEN, 1, Align.RIGHT);
        int remove = x + InterfaceLayout.number("loja.tira");
        boolean away = hot("tirar_" + row, remove - 2, y + 7, 20, 20, () -> {
            cart.remove(line);
            typing = null;
        });
        InterfaceArt.symbol(g, "miudo_fechar", remove + 8, y + 17, away ? InterfaceArt.RED : InterfaceArt.INK_PALE);
    }

    /** A ficha do item debaixo do mouse, solta ao lado dele, com a diferença para o que está no corpo. */
    private void note(GuiGraphics g) {
        Inventory inventory = player().getInventory();
        int target = Places.kindOf(about) == Places.Kind.GEAR ? Places.target(player(), inventory, about) : -1;
        ItemStack worn = target == Places.HAND || target >= Places.FEET ? inventory.getItem(target) : ItemStack.EMPTY;
        int[] book = InterfaceLayout.ints("caderno.livro");
        int x = (int) Math.min(mouseX + 24, book[0] + book[2] - NOTE_W - 14);
        int below = (int) mouseY + 20;
        int y = below + NOTE_H > book[1] + book[3] ? (int) mouseY - NOTE_H - 14 : below;
        g.pose().pushPose();
        g.pose().translate(0, 0, NOTE_Z);
        InterfaceArt.sprite(g, "caderno/ficha", x, y, NOTE_W, NOTE_H);
        ItemNote.draw(g, player(), new int[] {x, y, NOTE_W, NOTE_H}, about, worn, null);
        g.pose().popPose();
    }

    // --- Teclado e mouse ---

    @Override
    public boolean charTyped(char letter, int modifiers) {
        if (typing == null || letter < '0' || letter > '9') {
            return super.charTyped(letter, modifiers);
        }
        String longer = typed + letter;
        if (longer.length() <= String.valueOf(ShopCheckoutPayload.MAX_QUANTITY).length()) {
            type(longer);
        }
        return true;
    }

    /** O número vale enquanto se digita; o que passa do que há vira o máximo. */
    private void type(String text) {
        CartLine line = typing;
        if (!text.isEmpty()) {
            set(line, Integer.parseInt(text));
            text = Integer.parseInt(text) > line.quantity ? String.valueOf(line.quantity) : text;
        }
        typing = line;
        typed = text;
    }

    @Override
    public boolean keyPressed(int keyCode, int scanCode, int modifiers) {
        if (typing != null) {
            switch (keyCode) {
                case GLFW.GLFW_KEY_BACKSPACE -> type(typed.isEmpty() ? "" : typed.substring(0, typed.length() - 1));
                case GLFW.GLFW_KEY_ENTER, GLFW.GLFW_KEY_KP_ENTER, GLFW.GLFW_KEY_ESCAPE -> typing = null;
                default -> {
                    return super.keyPressed(keyCode, scanCode, modifiers);
                }
            }
            return true;
        }
        return super.keyPressed(keyCode, scanCode, modifiers);
    }

    @Override
    protected boolean pageClicked(int button) {
        typing = null;
        return false;
    }

    @Override
    protected boolean pageScrolled(int by) {
        if (mouseX >= InterfaceLayout.ints("caderno.direita")[0]) {
            cartScroll += by;
        } else if (mouseY < InterfaceLayout.number("loja.meio_y")) {
            buyScroll += by;
        } else {
            sellScroll += by;
        }
        return true;
    }
}
