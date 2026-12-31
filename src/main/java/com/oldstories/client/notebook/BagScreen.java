package com.oldstories.client.notebook;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;

import javax.annotation.Nullable;

import com.google.gson.JsonObject;
import com.mojang.blaze3d.platform.InputConstants;
import com.oldstories.client.ClientStatsCache;
import com.oldstories.client.CoinIcon;
import com.oldstories.client.FightKeys;
import com.oldstories.client.ui.InterfaceArt;
import com.oldstories.client.ui.InterfaceLayout;
import com.oldstories.combat.CombatMode;
import com.oldstories.equipment.EquipmentDefinition;
import com.oldstories.network.BagActionPayload;
import com.oldstories.player.Places;

import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.components.toasts.RecipeToast;
import net.minecraft.client.gui.components.toasts.TutorialToast;
import net.minecraft.client.gui.screens.inventory.ContainerScreen;
import net.minecraft.client.gui.screens.inventory.InventoryScreen;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.network.chat.Component;
import net.minecraft.network.protocol.game.ServerboundContainerClosePacket;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.inventory.AbstractContainerMenu;
import net.minecraft.world.inventory.ChestMenu;
import net.minecraft.world.inventory.ClickType;
import net.minecraft.world.inventory.Slot;
import net.minecraft.world.item.ItemStack;
import net.neoforged.neoforge.client.event.ScreenEvent;
import net.neoforged.neoforge.client.event.ToastAddEvent;
import net.neoforged.neoforge.network.PacketDistributor;

/**
 * A página do personagem (docs/INTERFACE_COMBATE.md 5): à esquerda o corpo, com o que ele veste; à direita a mochila e o cinto, ou os
 * atributos. Com um baú aberto, a página esquerda é o baú. Toma o lugar do inventário e do baú do Minecraft ({@link #onOpening}) e
 * mexe nos itens pelos mesmos cliques deles, que o servidor já confere.
 *
 * <p>Esquerdo pega e solta (segurando ou em dois cliques), direito faz o que o item pede ({@link Action}), Shift com o esquerdo é o
 * direito. A tecla de um lugar do cinto põe nele o que está debaixo do mouse.
 */
public final class BagScreen extends NotebookScreen {
    /** O corpo 3D ocupa a profundidade do meio: os lugares ficam na frente dele. */
    static final int PLACES_Z = 380;
    private static final int CARRIED_Z = 560;

    private enum Action {
        EQUIP, REMOVE, USE, SPLIT, STORE, TAKE;

        Component label() {
            return Component.translatable("screen.oldstories.notebook.action." + name().toLowerCase(java.util.Locale.ROOT));
        }
    }

    /** Um lugar desenhado neste quadro: o slot do menu do jogo e onde ele está. */
    private record Place(int slot, int x, int y, int size) {}

    private static final List<String> BODY = List.of("cabeca", "peito", "pernas", "pes");
    private static final List<String> TOOL_HINTS = List.of("picareta", "foice", "martelo", "vara");

    private final NotebookPage page;

    private final AbstractContainerMenu menu;
    /** O baú aberto, ou null. */
    @Nullable
    private final ChestMenu chest;
    @Nullable
    private final Component chestName;
    /** Lugar do inventário do jogador → slot do menu, ou -1 (com um baú, o corpo não está no menu). */
    private final int[] slots = new int[Places.OFF_HAND + 1];
    private final List<Place> places = new ArrayList<>();
    private final CharacterFigure figure = new CharacterFigure();
    private final AttributeSide attributes = new AttributeSide();
    @Nullable
    private Places.Kind filter;

    /** O slot debaixo do mouse, ou -1. */
    private int hovered = -1;
    /** O último slot com alguma coisa que passou pelo mouse: o bilhete continua nele. */
    private int noted;
    /** O slot de onde o item saiu com o botão apertado, enquanto ele não solta; -1 = não está arrastando. */
    private int origin = -1;
    private boolean leftOrigin;

    public BagScreen(LocalPlayer player, AbstractContainerMenu menu, @Nullable Component chestName) {
        this(player, menu, chestName, NotebookPage.BAG);
    }

    BagScreen(LocalPlayer player, AbstractContainerMenu menu, @Nullable Component chestName, NotebookPage page) {
        super(page);
        this.page = page;
        this.menu = menu;
        this.chest = menu instanceof ChestMenu c ? c : null;
        this.chestName = chestName;
        Arrays.fill(slots, -1);
        for (Slot slot : menu.slots) {
            if (slot.container == player.getInventory() && slot.getContainerSlot() < slots.length) {
                slots[slot.getContainerSlot()] = slot.index;
            }
        }
        noted = slots[Places.HAND];
    }

    /** Os avisos do livro de receitas e do tutorial falam do inventário que não existe mais. */
    public static void onToast(ToastAddEvent event) {
        LocalPlayer player = Minecraft.getInstance().player;
        if ((event.getToast() instanceof RecipeToast || event.getToast() instanceof TutorialToast) && player != null
                && !player.isCreative()) {
            event.setCanceled(true);
        }
    }

    /** No lugar do inventário e do baú do jogo. O criativo continua com os dele. */
    public static void onOpening(ScreenEvent.Opening event) {
        Minecraft mc = Minecraft.getInstance();
        if (mc.player == null || mc.gameMode == null || mc.gameMode.hasInfiniteItems()) {
            return;
        }
        if (event.getNewScreen() instanceof InventoryScreen) {
            event.setNewScreen(new BagScreen(mc.player, mc.player.inventoryMenu, null));
        } else if (event.getNewScreen() instanceof ContainerScreen screen) {
            event.setNewScreen(new BagScreen(mc.player, screen.getMenu(), screen.getTitle()));
        }
    }

    private LocalPlayer player() {
        return minecraft.player;
    }

    private Inventory inventory() {
        return minecraft.player.getInventory();
    }

    private boolean showsAttributes() {
        return page == NotebookPage.CHARACTER;
    }

    // --- Desenho ---

    @Override
    protected void renderPage(GuiGraphics g) {
        places.clear();
        int previous = hovered;
        hovered = -1;
        int tried = -1;
        ItemStack tryOn = ItemStack.EMPTY;
        // o que está debaixo do mouse sai do quadro anterior: o corpo é desenhado antes dos lugares
        if (chest == null && previous >= 0 && menu.getCarried().isEmpty()) {
            int index = indexOf(previous);
            ItemStack stack = menu.getSlot(previous).getItem();
            if (index >= Places.BAG && index < Places.FEET && action(previous) == Action.EQUIP) {
                int target = Places.target(player(), inventory(), stack);
                if (target == Places.HAND || target >= Places.FEET) {
                    tried = target;
                    tryOn = stack;
                }
            }
        }
        if (chest != null) {
            chestSide(g);
        } else {
            characterSide(g, tried, tryOn);
        }
        if (showsAttributes()) {
            attributes.render(g, this, hovered < 0 || menu.getSlot(hovered).getItem().isEmpty());
        } else {
            bagSide(g);
        }
        if (!showsAttributes() || !attributes.showingOverview()) {
            note(g);
        }
        carried(g);
    }

    private void characterSide(GuiGraphics g, int tried, ItemStack tryOn) {
        int[] page = InterfaceLayout.ints("caderno.esquerda");
        int left = page[0], right = page[0] + page[2], center = page[0] + page[2] / 2;
        LocalPlayer player = player();
        InterfaceArt.title(g, player.getName(), center, InterfaceLayout.number("caderno.titulo_y"), page[2]);
        ResourceLocation cls = ClientStatsCache.classId();
        Component className = Component.translatable(cls == null ? "class.oldstories.novice"
                : "class." + cls.getNamespace() + "." + cls.getPath());
        InterfaceArt.text(g, Component.translatable("screen.oldstories.notebook.class_level", className, ClientStatsCache.level()),
                center, InterfaceLayout.number("caderno.subtitulo_y"), InterfaceArt.INK_SOFT, InterfaceArt.Align.CENTER);
        InterfaceArt.rule(g, left, right, InterfaceLayout.number("caderno.regua_y"), null);

        figure.render(g, player, tried, tryOn);
        body(g, tried);

        InterfaceArt.rule(g, left, right, InterfaceLayout.number("personagem.regua_y"), null);
        numbers(g);
        experience(g);
        int[] at = InterfaceLayout.ints("personagem.atributos");
        button(g, "vira", at[0], at[1], at[2], at[3], (showsAttributes() ? NotebookPage.BAG : NotebookPage.CHARACTER).title(),
                null, false, true, false, () -> {
            putBack();
            sound(SoundEvents.BOOK_PAGE_TURN, 1.1F);
            (showsAttributes() ? NotebookPage.BAG : NotebookPage.CHARACTER).open();
        });
        if (!showsAttributes() && ClientStatsCache.unspentPoints() > 0) {
            InterfaceArt.sprite(g, "caderno/aviso", at[0] + at[2] - 8, at[1] - 5);
        }
    }

    private void body(GuiGraphics g, int tried) {
        int size = InterfaceLayout.number("personagem.lugar");
        int under = InterfaceLayout.number("personagem.rotulo_dy");
        for (String id : new String[] {"cabeca", "peito", "pernas", "pes", "amuleto", "anel_1", "anel_2"}) {
            int[] at = InterfaceLayout.ints("personagem.corpo." + id);
            String kind = id.split("_")[0];
            int row = BODY.indexOf(id);
            if (row >= 0) {
                int index = Places.FEET + 3 - row;
                place(g, slots[index], at[0], at[1], size, kind, index == tried);
            } else {                                               // amuleto e anéis: o jogo ainda não tem
                closed(g, at[0], at[1], size, kind);
            }
            InterfaceArt.text(g, Component.translatable("screen.oldstories.notebook.place." + kind), at[0] + size / 2, at[1] + under,
                    row >= 0 ? InterfaceArt.INK_SOFT : InterfaceArt.INK_PALE, InterfaceArt.Align.CENTER);
        }
        ItemStack hand = inventory().getItem(Places.HAND);
        boolean both = Places.isTwoHanded(hand);
        hand(g, "mao_direita", Places.HAND, tried, null);
        hand(g, "mao_esquerda", Places.OFF_HAND, tried, both ? hand : null);
    }

    /** @param ghost a arma de duas mãos, apagada, no lugar que ela também ocupa */
    private void hand(GuiGraphics g, String id, int index, int tried, @Nullable ItemStack ghost) {
        int[] at = InterfaceLayout.ints("personagem.maos." + id);
        place(g, slots[index], at[0], at[1], at[2], ghost == null ? id : null, index == tried);
        if (ghost != null && inventory().getItem(index).isEmpty()) {
            g.pose().pushPose();
            g.pose().translate(0, 0, PLACES_Z);
            InterfaceArt.item(g, ghost.copyWithCount(1), at[0], at[1], at[2]);
            faded(g, at[0], at[1], at[2], 0xA8);
            g.pose().popPose();
        }
        InterfaceArt.text(g, Component.translatable("screen.oldstories.notebook.place." + (ghost == null ? id : "duas_maos")),
                at[0] + at[2] / 2, at[1] + at[2] + 4, InterfaceArt.INK_SOFT, InterfaceArt.Align.CENTER);
    }

    private void numbers(GuiGraphics g) {
        int[] at = InterfaceLayout.ints("personagem.numeros");
        EquipmentDefinition weapon = EquipmentDefinition.of(inventory().getItem(Places.HAND));
        boolean magic = weapon != null && "focus".equals(weapon.type());
        float attack = magic ? ClientStatsCache.stat("magic_power")
                : ClientStatsCache.stat("physical_max") + ClientStatsCache.stat("physical_attack");
        String[] values = {String.valueOf(Math.round(player().getMaxHealth())), String.valueOf(Math.round(attack)),
                String.valueOf(Math.round(ClientStatsCache.stat("defense"))), Math.round(ClientStatsCache.stat("crit_chance")) + "%"};
        String[] names = {"health", magic ? "magic" : "attack", "defense", "crit"};
        for (int i = 0; i < values.length; i++) {
            InterfaceArt.sign(g, values[i], at[0] + i * at[2], at[1], InterfaceArt.INK, 2, InterfaceArt.Align.CENTER);
            InterfaceArt.text(g, Component.translatable("screen.oldstories.notebook.number." + names[i]), at[0] + i * at[2], at[1] + 22,
                    InterfaceArt.INK_SOFT, InterfaceArt.Align.CENTER);
        }
    }

    private void experience(GuiGraphics g) {
        int[] at = InterfaceLayout.ints("personagem.nivel");
        int next = ClientStatsCache.xpToNextLevel();
        InterfaceArt.text(g, next > 0 ? Component.translatable("screen.oldstories.notebook.xp", ClientStatsCache.xp(), next)
                : Component.translatable("screen.oldstories.notebook.max_level"), at[0], at[1] - 2, InterfaceArt.INK_SOFT);
        InterfaceArt.sprite(g, "caderno/medidor", at[0], at[1] + 11, at[2], 9);
        float part = next > 0 ? Math.min(1F, ClientStatsCache.xp() / (float) next) : 1F;
        InterfaceArt.sprite(g, "caderno/medidor_cheio", at[0] + 2, at[1] + 13, Math.round((at[2] - 4) * part), 5);
    }

    private void chestSide(GuiGraphics g) {
        int[] page = InterfaceLayout.ints("caderno.esquerda");
        int[] bag = InterfaceLayout.ints("mochila.lugares");
        int left = page[0] + bag[0] - InterfaceLayout.ints("caderno.direita")[0];
        int size = chest.getContainer().getContainerSize();
        InterfaceArt.title(g, chestName, page[0] + page[2] / 2, InterfaceLayout.number("caderno.titulo_y"), page[2]);
        InterfaceArt.rule(g, page[0], page[0] + page[2], InterfaceLayout.number("caderno.regua_y"), null);
        boolean any = false;
        for (int i = 0; i < size; i++) {
            place(g, i, left + i % 9 * bag[2], bag[1] + i / 9 * bag[2], 40, null, false);
            any |= menu.getSlot(i).hasItem();
        }
        int[] at = InterfaceLayout.ints("personagem.atributos");
        button(g, "pega_tudo", at[0], at[1], at[2], at[3], Component.translatable("screen.oldstories.notebook.take_all"), null, false,
                any, false, () -> PacketDistributor.sendToServer(new BagActionPayload(BagActionPayload.TAKE, BagActionPayload.ALL)));
    }

    private void bagSide(GuiGraphics g) {
        int[] page = InterfaceLayout.ints("caderno.direita");
        int left = page[0], right = page[0] + page[2], center = page[0] + page[2] / 2;
        InterfaceArt.title(g, Component.translatable("screen.oldstories.notebook.bag"), center,
                InterfaceLayout.number("caderno.titulo_y"), page[2]);
        filters(g);
        InterfaceArt.rule(g, left, right, InterfaceLayout.number("caderno.regua_y"), null);

        int[] at = InterfaceLayout.ints("mochila.lugares");
        int columns = InterfaceLayout.number("mochila.colunas");
        int used = 0;
        for (int i = 0; i < Places.BAG_SIZE; i++) {
            place(g, slots[Places.BAG + i], at[0] + i % columns * at[2], at[1] + i / columns * at[2], 40, null, false);
            used += inventory().getItem(Places.BAG + i).isEmpty() ? 0 : 1;
        }

        InterfaceArt.rule(g, left, right, InterfaceLayout.number("mochila.cinto_y"),
                Component.translatable("screen.oldstories.notebook.belt").getString());
        int under = InterfaceLayout.number("mochila.tecla_dy");
        int target = beltTarget();
        int[] quick = InterfaceLayout.ints("mochila.rapidos");
        for (int i = 0; i < Places.QUICK_COUNT; i++) {
            int x = quick[0] + i * quick[2];
            place(g, slots[Places.QUICK + i], x, quick[1], 40, null, target == Places.QUICK + i);
            InterfaceArt.key(g, FightKeys.QUICK[i], x + 20, quick[1] + under);
        }
        int[] tools = InterfaceLayout.ints("mochila.ferramentas");
        for (int i = 0; i < Places.TOOL_COUNT; i++) {
            place(g, slots[Places.TOOL + i], tools[0] + i * tools[2], tools[1], 40, TOOL_HINTS.get(i), target == Places.TOOL + i);
        }
        InterfaceArt.text(g, Component.translatable("screen.oldstories.notebook.tools"), tools[0] + 2 * tools[2] - 2, tools[1] + under + 2,
                InterfaceArt.INK_SOFT, InterfaceArt.Align.CENTER);

        int[] coins = InterfaceLayout.ints("mochila.moedas");
        CoinIcon.draw(g, coins[0], coins[1], 16);
        InterfaceArt.sign(g, String.valueOf(ClientStatsCache.coins()), coins[0] + 22, coins[1] + 4, InterfaceArt.INK, 1,
                InterfaceArt.Align.LEFT);
        int[] count = InterfaceLayout.ints("mochila.ocupados");
        InterfaceArt.text(g, used + " / " + Places.BAG_SIZE, count[0], count[1], InterfaceArt.INK_SOFT, InterfaceArt.Align.RIGHT);
        int sortX = count[0] - 62;
        boolean over = hot("arruma", sortX, count[1] - 5, 20, 20, () -> {
            putBack();
            PacketDistributor.sendToServer(new BagActionPayload(BagActionPayload.SORT, 0));
        });
        InterfaceArt.symbol(g, "miudo_arrumar", sortX + 10, count[1] + 5, over ? InterfaceArt.RED : InterfaceArt.INK_SOFT);
        if (over) {
            setTip(Component.translatable("screen.oldstories.notebook.sort"));
        }
    }

    private void filters(GuiGraphics g) {
        int[] at = InterfaceLayout.ints("mochila.filtros");
        String[] names = {"all", "gear", "consumable", "material"};
        for (int i = 0; i < names.length; i++) {
            Places.Kind kind = i == 0 ? null : Places.Kind.values()[i - 1];
            boolean chosen = filter == kind;
            int x = at[0] + i * at[4];
            if (chosen) {
                InterfaceArt.sprite(g, "caderno/botao", x, at[1] - 2, at[2], at[3]);
            }
            boolean over = hot("filtro_" + names[i], x, at[1] - 2, at[2], at[3], () -> filter = kind);
            InterfaceArt.text(g, Component.translatable("screen.oldstories.notebook.filter." + names[i]), x + at[2] / 2, at[1] + 4,
                    chosen ? InterfaceArt.CREAM : over ? InterfaceArt.RED : InterfaceArt.INK_SOFT, InterfaceArt.Align.CENTER);
        }
    }

    /** O lugar do cinto para onde o botão direito levaria o que está debaixo do mouse, ou -1. */
    private int beltTarget() {
        for (Place place : places) {
            if (hovers(place.x, place.y, place.size, place.size) && menu.getCarried().isEmpty() && action(place.slot) == Action.EQUIP) {
                return Places.target(player(), inventory(), menu.getSlot(place.slot).getItem());
            }
        }
        return -1;
    }

    /**
     * Um lugar com o que está nele. {@code hint}: a silhueta do que cabe, quando vazio. {@code target}: é para cá que o botão
     * direito leva o item debaixo do mouse.
     */
    private void place(GuiGraphics g, int slot, int x, int y, int size, @Nullable String hint, boolean target) {
        if (slot < 0) {
            closed(g, x, y, size, hint);
            return;
        }
        Slot at = menu.getSlot(slot);
        ItemStack stack = at.getItem();
        ItemStack carried = menu.getCarried();
        boolean over = hovers(x, y, size, size);
        int index = indexOf(slot);
        boolean special = index >= 0 && (index < Places.BAG || index >= Places.FEET);
        boolean fits = carried.isEmpty() || at.mayPlace(carried);
        String state = !carried.isEmpty() && special ? fits ? over ? "_mouse" : "_solta" : "_fechado"
                : over ? "_mouse" : target ? "_combina" : "";
        places.add(new Place(slot, x, y, size));
        if (over) {
            hovered = slot;
        }
        g.pose().pushPose();
        g.pose().translate(0, 0, PLACES_Z);
        InterfaceArt.sprite(g, "caderno/lugar" + state, x, y, size, size);
        if (stack.isEmpty()) {
            if (hint != null) {
                InterfaceArt.symbol(g, "lugar_" + hint, x + size / 2, y + size / 2, InterfaceArt.GHOST);
            }
        } else {
            InterfaceArt.item(g, stack, x, y, size);
            if (filter != null && !special && index >= 0 && Places.kindOf(stack) != filter) {
                faded(g, x, y, size, 0xB4);
            }
        }
        g.pose().popPose();
    }

    private static void closed(GuiGraphics g, int x, int y, int size, @Nullable String hint) {
        g.pose().pushPose();
        g.pose().translate(0, 0, PLACES_Z);
        InterfaceArt.sprite(g, "caderno/lugar_fechado", x, y, size, size);
        if (hint != null) {
            InterfaceArt.symbol(g, "lugar_" + hint, x + size / 2, y + size / 2, InterfaceArt.dim(InterfaceArt.GHOST, 1.12F));
        }
        g.pose().popPose();
    }

    /** O item apagado: a cor do papel por cima dele. */
    private static void faded(GuiGraphics g, int x, int y, int size, int alpha) {
        g.pose().pushPose();
        g.pose().translate(0, 0, 260);
        g.fill(x + 3, y + 3, x + size - 3, y + size - 3, alpha << 24 | InterfaceArt.PLACE & 0xFFFFFF);
        g.pose().popPose();
    }

    /** O bilhete do que está debaixo do mouse, ou do último que esteve; nos atributos, sem nada debaixo dele, é da teia. */
    private void note(GuiGraphics g) {
        int[] at = InterfaceLayout.ints(showsAttributes() ? "atributos.ficha" : "mochila.ficha");
        if (hovered >= 0 && menu.getSlot(hovered).hasItem()) {
            noted = hovered;
        }
        if (!menu.getSlot(noted).hasItem()) {
            noted = slots[Places.HAND];
        }
        int about = showsAttributes() ? hovered : noted;
        ItemStack stack = !menu.getCarried().isEmpty() ? menu.getCarried() : about < 0 ? ItemStack.EMPTY : menu.getSlot(about).getItem();
        if (stack.isEmpty()) {
            if (!showsAttributes()) {
                InterfaceArt.sprite(g, "caderno/ficha", at[0], at[1], at[2], at[3]);
            }
            return;
        }
        InterfaceArt.sprite(g, "caderno/ficha", at[0], at[1], at[2], at[3]);
        boolean held = !menu.getCarried().isEmpty();
        Action action = held || about != hovered ? null : action(about);
        int index = held ? -1 : indexOf(about);
        boolean worn = index == Places.HAND || index >= Places.FEET;
        int target = worn || Places.kindOf(stack) != Places.Kind.GEAR ? -1 : Places.target(player(), inventory(), stack);
        ItemStack other = target == Places.HAND || target >= Places.FEET ? inventory().getItem(target) : ItemStack.EMPTY;
        ItemNote.draw(g, player(), at, stack, other, action == null ? null : action.label());
    }

    private void carried(GuiGraphics g) {
        ItemStack carried = menu.getCarried();
        if (carried.isEmpty()) {
            return;
        }
        g.pose().pushPose();
        g.pose().translate(0, 0, CARRIED_Z);
        InterfaceArt.item(g, carried, (int) Math.round(mouseX) - 20, (int) Math.round(mouseY) - 20, 40);
        g.pose().popPose();
    }

    // --- O que se faz com o item ---

    /** O lugar do inventário do jogador nesse slot, ou -1 (o baú). */
    private int indexOf(int slot) {
        Slot at = menu.getSlot(slot);
        return at.container == inventory() ? at.getContainerSlot() : -1;
    }

    /** O que o botão direito faz com o que está no slot, ou null. */
    @Nullable
    private Action action(int slot) {
        ItemStack stack = menu.getSlot(slot).getItem();
        if (stack.isEmpty()) {
            return null;
        }
        int index = indexOf(slot);
        if (chest != null) {
            return index < 0 ? Action.TAKE : Action.STORE;
        }
        if (!Places.managed(player())) {
            return stack.getCount() > 1 ? Action.SPLIT : null;
        }
        if (index < Places.BAG || index >= Places.FEET) {
            return Action.REMOVE;
        }
        if (Places.target(player(), inventory(), stack) >= 0) {
            return Action.EQUIP;
        }
        return stack.is(Places.BAG_USABLE) ? Action.USE : stack.getCount() > 1 ? Action.SPLIT : null;
    }

    private void act(int slot) {
        Action action = action(slot);
        if (action == null) {
            return;
        }
        switch (action) {
            case EQUIP, REMOVE, USE -> PacketDistributor.sendToServer(new BagActionPayload(BagActionPayload.EQUIP, indexOf(slot)));
            case TAKE -> PacketDistributor.sendToServer(new BagActionPayload(BagActionPayload.TAKE, menu.getSlot(slot).getContainerSlot()));
            case STORE -> click(slot, 0, ClickType.QUICK_MOVE);
            case SPLIT -> click(slot, 1, ClickType.PICKUP);
        }
        sound(SoundEvents.BUNDLE_INSERT, 1F);
    }

    private void click(int slot, int button, ClickType type) {
        minecraft.gameMode.handleInventoryMouseClick(menu.containerId, slot, button, type, player());
    }

    // --- Mouse ---

    private int slotAtMouse() {
        for (Place place : places) {
            if (hovers(place.x, place.y, place.size, place.size)) {
                return place.slot;
            }
        }
        return -1;
    }

    private boolean overFigure() {
        int[] at = InterfaceLayout.ints("personagem.modelo.caixa");
        return chest == null && hovers(at[0], at[1], at[2], at[3]);
    }

    @Override
    protected boolean pageClicked(int button) {
        int slot = slotAtMouse();
        boolean carrying = !menu.getCarried().isEmpty();
        if (button == InputConstants.MOUSE_BUTTON_RIGHT) {
            if (slot >= 0 && carrying) {
                click(slot, 1, ClickType.PICKUP);
            } else if (slot >= 0) {
                act(slot);
            }
            return true;
        }
        if (button != InputConstants.MOUSE_BUTTON_LEFT) {
            return false;
        }
        if (slot < 0) {
            if (carrying && !overBook()) {
                click(AbstractContainerMenu.SLOT_CLICKED_OUTSIDE, 0, ClickType.PICKUP);
            } else if (!carrying && overFigure()) {
                figure.grab();
            }
            return true;
        }
        if (!carrying && hasShiftDown()) {
            act(slot);
            return true;
        }
        if (!carrying && menu.getSlot(slot).hasItem()) {
            origin = slot;
            leftOrigin = false;
            sound(SoundEvents.BUNDLE_REMOVE_ONE, 1F);
        } else if (carrying) {
            sound(SoundEvents.BUNDLE_INSERT, 1F);
        }
        click(slot, 0, ClickType.PICKUP);
        return true;
    }

    @Override
    protected boolean pageDragged(int button, double dx, double dy) {
        if (figure.isHeld()) {
            figure.turn(-dx);
        } else if (origin >= 0 && slotAtMouse() != origin) {
            leftOrigin = true;
        }
        return true;
    }

    @Override
    protected boolean pageScrolled(int by) {
        return showsAttributes() && attributes.scroll(by);
    }

    /**
     * Soltou o botão. No mesmo lugar, sem ter saído dele, foi um clique: o item continua no mouse. Noutro, ele fica lá, e o que
     * estava lá vai para o lugar de onde ele saiu. Em cima do corpo, veste. Fora do caderno, cai no chão.
     */
    @Override
    protected boolean pageReleased(int button) {
        if (figure.isHeld()) {
            figure.release();
            return true;
        }
        if (button != InputConstants.MOUSE_BUTTON_LEFT || origin < 0) {
            return false;
        }
        int from = origin;
        origin = -1;
        int slot = slotAtMouse();
        if (menu.getCarried().isEmpty() || slot == from && !leftOrigin) {
            return true;
        }
        if (slot < 0 && !overBook()) {
            click(AbstractContainerMenu.SLOT_CLICKED_OUTSIDE, 0, ClickType.PICKUP);
            return true;
        }
        if (slot >= 0) {
            click(slot, 0, ClickType.PICKUP);
        }
        sound(SoundEvents.BUNDLE_INSERT, 1F);
        if (!menu.getCarried().isEmpty() && menu.getSlot(from).mayPlace(menu.getCarried())) {
            click(from, 0, ClickType.PICKUP);
            if (slot < 0 && overFigure() && action(from) == Action.EQUIP) {
                act(from);
            }
        }
        return true;
    }

    /** O que o mouse carrega volta para a mochila antes de a página mudar. */
    private void putBack() {
        origin = -1;
        if (menu.getCarried().isEmpty()) {
            return;
        }
        for (int i = 0; i < Places.BAG_SIZE && !menu.getCarried().isEmpty(); i++) {
            Slot slot = menu.getSlot(slots[Places.BAG + i]);
            if (!slot.hasItem()) {
                click(slot.index, 0, ClickType.PICKUP);
            }
        }
    }

    /** Fecha o menu sem passar pelo jogo: voltar a ele por um instante jogaria o cursor para o meio da janela. */
    @Override
    protected void leave() {
        putBack();
        player().connection.send(new ServerboundContainerClosePacket(menu.containerId));
        player().containerMenu = player().inventoryMenu;
    }

    // --- Teclas ---

    @Override
    public boolean keyPressed(int keyCode, int scanCode, int modifiers) {
        int slot = slotAtMouse();
        if (slot >= 0 && menu.getCarried().isEmpty()) {
            for (int i = 0; i < FightKeys.QUICK.length; i++) {
                if (FightKeys.QUICK[i].matches(keyCode, scanCode)) {
                    int index = Places.QUICK + i;
                    ItemStack stack = menu.getSlot(slot).getItem();
                    if (slots[index] != slot && Places.accepts(inventory(), index, stack)
                            && (!stack.isEmpty() || CombatMode.isQuickItem(inventory().getItem(index)))) {
                        click(slot, index, ClickType.SWAP);
                        sound(SoundEvents.BUNDLE_INSERT, 1F);
                    }
                    return true;
                }
            }
            if (minecraft.options.keyDrop.matches(keyCode, scanCode) && menu.getSlot(slot).hasItem()) {
                click(slot, hasControlDown() ? 1 : 0, ClickType.THROW);
                return true;
            }
        }
        return super.keyPressed(keyCode, scanCode, modifiers);
    }

    // --- Vida da tela ---

    @Override
    public void tick() {
        LocalPlayer player = player();
        if (!player.isAlive() || player.isRemoved()) {
            player.closeContainer();
        } else if (chest == null && minecraft.gameMode.hasInfiniteItems()) {
            minecraft.setScreen(new InventoryScreen(player));     // virou criativo com a página aberta
        }
    }

    /** O servidor devolve o que estava no mouse. */
    @Override
    public void onClose() {
        player().closeContainer();
    }

    @Override
    public void removed() {
        if (minecraft.player != null) {
            menu.removed(minecraft.player);
        }
    }

    @Override
    public JsonObject measure() {
        JsonObject out = super.measure();
        for (Place place : places) {
            int index = indexOf(place.slot);
            out.add(index >= 0 ? "lugar_" + index : "bau_" + menu.getSlot(place.slot).getContainerSlot(),
                    guiPoint(place.x + place.size / 2.0, place.y + place.size / 2.0));
        }
        int[] feet = InterfaceLayout.ints("personagem.modelo.pes");
        out.add("corpo", guiPoint(feet[0], feet[1] - 80));
        out.add("fora", guiPoint(20, 270));
        out.addProperty("no_mouse", menu.getCarried().isEmpty() ? "" : menu.getCarried().getItem().toString());
        return out;
    }
}
