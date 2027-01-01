package com.oldstories.player;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;
import java.util.function.Predicate;
import java.util.function.ToIntFunction;

import com.oldstories.OldStories;
import com.oldstories.combat.CombatMode;
import com.oldstories.combat.melee.ShieldBlock;
import com.oldstories.combat.melee.WeaponFamilies;
import com.oldstories.combat.melee.WeaponFamily;
import com.oldstories.equipment.Equipment;
import com.oldstories.equipment.EquipmentDefinition;
import com.oldstories.lab.corpo.BotPlayer;
import com.oldstories.registry.ModAttachments;

import net.minecraft.ChatFormatting;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.network.protocol.game.ClientboundSetCarriedItemPacket;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.tags.TagKey;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.inventory.ChestMenu;
import net.minecraft.world.inventory.Slot;
import net.minecraft.world.item.BlockItem;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;

/**
 * O papel fixo de cada lugar do inventário do jogo (docs/INTERFACE_COMBATE.md 5.1). Por baixo continua o inventário do
 * Minecraft, que combate, loja, quests e ferraria já leem:
 *
 * <pre>
 *   0        mão direita, sempre a escolhida
 *   1 a 4    cinto: itens rápidos (Z X 4 5)
 *   5 a 8    cinto: ferramentas, que vão à mão sozinhas
 *   9 a 35   mochila
 *   36 a 39  pés, pernas, peito, cabeça        40  mão esquerda
 * </pre>
 *
 * Vale para quem joga ({@link #managed}). No criativo, na oficina e construindo no próprio lote, os lugares são livres como
 * no Minecraft; ao voltar, {@link #tidy} põe cada coisa no lugar.
 */
public final class Places {
    private Places() {}

    public static final int HAND = 0;
    public static final int QUICK = 1;
    public static final int QUICK_COUNT = 4;
    public static final int TOOL = 5;
    public static final int TOOL_COUNT = 4;
    public static final int BAG = 9;
    public static final int BAG_SIZE = 27;
    public static final int FEET = 36;
    public static final int OFF_HAND = 40;

    /** Ferramentas: o que cabe nos quatro lugares do cinto. */
    public static final TagKey<Item> TOOLS = tag("tools");
    /** O que o clique direito usa de dentro da mochila. */
    public static final TagKey<Item> BAG_USABLE = tag("bag_usable");
    /** Armas de fora do mod que também cabem na mão direita. */
    public static final TagKey<Item> MAIN_HAND = tag("main_hand");

    private static TagKey<Item> tag(String path) {
        return TagKey.create(Registries.ITEM, ResourceLocation.fromNamespaceAndPath(OldStories.MODID, path));
    }

    // --- O que cabe onde ---

    /** Os papéis valem para este jogador agora. */
    public static boolean managed(Player player) {
        return !(player instanceof BotPlayer) && !player.isCreative() && !player.isSpectator()
                && CombatMode.isActive(player);
    }

    public static boolean isWeapon(ItemStack stack) {
        EquipmentDefinition def = EquipmentDefinition.of(stack);
        return def != null ? def.equipmentSlot() == EquipmentSlot.MAINHAND : stack.is(MAIN_HAND);
    }

    public static boolean isTool(ItemStack stack) {
        return stack.is(TOOLS);
    }

    public static boolean isOffHand(ItemStack stack) {
        EquipmentDefinition def = EquipmentDefinition.of(stack);
        return def != null && (def.equipmentSlot() == EquipmentSlot.OFFHAND || ShieldBlock.shieldOf(stack) != null);
    }

    /** A arma ocupa as duas mãos (espadão, katar). */
    public static boolean isTwoHanded(ItemStack stack) {
        WeaponFamily family = WeaponFamilies.get(WeaponFamilies.familyOf(stack));
        return family != null && (family.hands() > 1 || family.paired());
    }

    /** A segunda arma de um par (adaga e adaga). */
    private static boolean pairsWith(ItemStack stack, ItemStack hand) {
        ResourceLocation family = WeaponFamilies.familyOf(stack);
        return family != null && family.equals(WeaponFamilies.familyOf(hand)) && WeaponFamilies.get(family).dual().isPresent();
    }

    /** O item cabe no lugar {@code index} do inventário. */
    public static boolean accepts(Inventory inventory, int index, ItemStack stack) {
        if (stack.isEmpty() || index >= BAG && index < FEET) {
            return true;
        }
        if ((index == HAND || index >= FEET) && !Equipment.canUse(inventory.player, stack)) {
            return false;                                     // sem o requisito não fica nem na mão, nem no corpo
        }
        if (index >= FEET && index < OFF_HAND) {
            return true;                                      // o resto da armadura é a regra do jogo
        }
        if (index == HAND) {
            return isWeapon(stack);
        }
        if (index < TOOL) {
            return CombatMode.isQuickItem(stack);
        }
        if (index < BAG) {
            return isTool(stack);
        }
        ItemStack hand = inventory.getItem(HAND);
        return !isTwoHanded(hand) && (isOffHand(stack) || pairsWith(stack, hand));
    }

    /** O lugar vazio para onde o que se pega do chão vai sozinho, ou -1 (a mochila): a arma na mão vazia, a ferramenta no cinto. */
    public static int homeFor(Inventory inventory, ItemStack stack) {
        if (inventory.getItem(HAND).isEmpty() && isWeapon(stack) && Equipment.canUse(inventory.player, stack)) {
            return HAND;
        }
        if (isTool(stack)) {
            return emptyIn(inventory, TOOL, TOOL_COUNT);
        }
        if (CombatMode.isQuickItem(stack)) {
            for (int i = QUICK; i < TOOL; i++) {
                if (!inventory.getItem(i).isEmpty()) {
                    return -1;                                // o cinto já foi arrumado pelo jogador
                }
            }
            return QUICK;
        }
        return -1;
    }

    private static int emptyIn(Inventory inventory, int first, int count) {
        for (int i = first; i < first + count; i++) {
            if (inventory.getItem(i).isEmpty()) {
                return i;
            }
        }
        return -1;
    }

    public static int freeInBag(Inventory inventory) {
        return emptyIn(inventory, BAG, BAG_SIZE);
    }

    /** O item do lugar pode ser vendido ou entregue: o que está na mão e nas ferramentas não vai embora sem querer. */
    public static boolean spendable(Player player, int index) {
        return !managed(player) || index != HAND && (index < TOOL || index >= BAG);
    }

    /** A mão serve para sentar, puxar, abrir: vazia, ou só com a arma, que agora está sempre nela. */
    public static boolean handFree(Player player) {
        return player.getMainHandItem().isEmpty() || managed(player);
    }

    // --- Arrumar ---

    /**
     * Volta a valer o papel de cada lugar: arruma tudo e a arma vai à mão. Com mais de uma no cinto, vale a que o jogador estava
     * segurando (o cajado pego no criativo não some na mochila porque já havia uma espada na casa 1).
     */
    public static void tidy(ServerPlayer player) {
        Inventory inventory = player.getInventory();
        int held = inventory.selected;
        if (held != HAND && Inventory.isHotbarSlot(held) && isWeapon(inventory.getItem(held))) {
            Swap.make(inventory, HAND, held);
            inventory.setChanged();
        }
        sweep(player);
        select(player, HAND);
    }

    /** O que estiver num lugar que não é dele vai para a mochila; sem espaço, espera na sobra e volta quando couber. */
    public static void sweep(ServerPlayer player) {
        Inventory inventory = player.getInventory();
        for (int i = 0; i < BAG; i++) {
            moveOut(player, inventory, i);
        }
        for (int i = FEET; i <= OFF_HAND; i++) {
            moveOut(player, inventory, i);
        }
        returnSpill(player);
    }

    private static void moveOut(ServerPlayer player, Inventory inventory, int index) {
        ItemStack stack = inventory.getItem(index);
        if (accepts(inventory, index, stack)) {
            return;
        }
        if (index == HAND || index >= FEET) {
            sayMissing(player, stack);                        // quem perdeu o requisito (reset de atributos) sabe por que saiu
        }
        inventory.setChanged();
        inventory.setItem(index, ItemStack.EMPTY);
        int home = homeFor(inventory, stack);
        if (home >= 0) {
            inventory.setItem(home, stack);
        } else {
            stow(player, stack);
        }
    }

    /** Devolve um item do jogador ao lugar {@code index}, se está vazio e ele cabe ali; senão, à mochila. Nunca cai no chão. */
    public static void giveBack(ServerPlayer player, ItemStack stack, int index) {
        Inventory inventory = player.getInventory();
        if (index >= 0 && index <= OFF_HAND && inventory.getItem(index).isEmpty() && (!managed(player) || accepts(inventory, index, stack))) {
            inventory.setItem(index, stack);
        } else {
            stow(player, stack);
        }
        inventory.setChanged();
    }

    /** Na mochila, juntando com os iguais; o que não couber fica guardado, nunca no chão. */
    private static void stow(ServerPlayer player, ItemStack stack) {
        ItemStack left = intoBag(player.getInventory(), stack);
        if (!left.isEmpty()) {
            List<ItemStack> spill = new ArrayList<>(player.getData(ModAttachments.SPILL));
            spill.add(left);
            player.setData(ModAttachments.SPILL, spill);
        }
    }

    private static ItemStack intoBag(Inventory inventory, ItemStack stack) {
        for (int i = BAG; i < BAG + BAG_SIZE && !stack.isEmpty(); i++) {
            ItemStack here = inventory.getItem(i);
            if (ItemStack.isSameItemSameComponents(here, stack)) {
                int moved = Math.min(stack.getCount(), here.getMaxStackSize() - here.getCount());
                if (moved > 0) {
                    here.grow(moved);
                    stack.shrink(moved);
                }
            }
        }
        int free = stack.isEmpty() ? -1 : freeInBag(inventory);
        if (free < 0) {
            return stack;
        }
        inventory.setItem(free, stack);
        return ItemStack.EMPTY;
    }

    private static void returnSpill(ServerPlayer player) {
        List<ItemStack> spill = player.getData(ModAttachments.SPILL);
        if (spill.isEmpty() || freeInBag(player.getInventory()) < 0) {
            return;
        }
        List<ItemStack> left = new ArrayList<>();
        for (ItemStack stack : spill) {
            ItemStack rest = intoBag(player.getInventory(), stack.copy());
            if (!rest.isEmpty()) {
                left.add(rest);
            }
        }
        player.setData(ModAttachments.SPILL, left);
    }

    /** Põe na mão o que está no lugar {@code index} do cinto; o cliente é avisado. */
    public static void select(ServerPlayer player, int index) {
        if (player.getInventory().selected != index) {
            player.getInventory().selected = index;
            player.connection.send(new ClientboundSetCarriedItemPacket(index));
        }
    }

    /**
     * A ferramenta que serve vai à mão sozinha: a de maior {@code tier} entre as do cinto e as da mochila (que ganha um lugar no
     * cinto). Devolve o que ficou na mão.
     */
    public static ItemStack holdTool(ServerPlayer player, Predicate<ItemStack> fits, ToIntFunction<ItemStack> tier) {
        Inventory inventory = player.getInventory();
        int best = -1;
        for (int i = TOOL; i < BAG + BAG_SIZE; i++) {
            ItemStack stack = inventory.getItem(i);
            if (isTool(stack) && fits.test(stack)
                    && (best < 0 || tier.applyAsInt(stack) > tier.applyAsInt(inventory.getItem(best)))) {
                best = i;
            }
        }
        if (best >= BAG) {
            int empty = emptyIn(inventory, TOOL, TOOL_COUNT);
            int place = empty >= 0 ? empty : BAG - 1;
            Swap.make(inventory, place, best);
            best = place;
        }
        if (best >= 0) {
            select(player, best);
        }
        return player.getMainHandItem();
    }

    /** Acabou de usar o que estava no lugar {@code index}: a arma volta à mão (se o jogador já não trocou). */
    public static void putAway(ServerPlayer player, int index) {
        if (managed(player) && player.getInventory().selected == index) {
            select(player, HAND);
        }
    }

    /**
     * Uma troca de lugar com volta: a oficina e a construção põem na hotbar o que usam, e devolvem ao sair.
     *
     * @param displaced o que estava em {@code belt}, para só desfazer se ainda estiver em {@code from}
     */
    public record Swap(int belt, int from, ItemStack displaced) {
        public static Swap make(Inventory inventory, int belt, int from) {
            Swap swap = new Swap(belt, from, inventory.getItem(belt).copy());
            swap.exchange(inventory);
            return swap;
        }

        public void undo(Inventory inventory) {
            ItemStack there = inventory.getItem(from);
            if (displaced.isEmpty() ? there.isEmpty() : ItemStack.isSameItem(there, displaced)) {
                exchange(inventory);
            }
        }

        private void exchange(Inventory inventory) {
            ItemStack first = inventory.getItem(belt);
            inventory.setItem(belt, inventory.getItem(from));
            inventory.setItem(from, first);
        }
    }

    /** Construindo no próprio lote: os blocos da mochila vão para os lugares 2 a 9 da hotbar. */
    public static List<Swap> openBuildBelt(ServerPlayer player) {
        Inventory inventory = player.getInventory();
        List<Swap> swaps = new ArrayList<>();
        int belt = QUICK;
        for (int i = BAG; i < BAG + BAG_SIZE && belt < BAG; i++) {
            if (inventory.getItem(i).getItem() instanceof BlockItem) {
                swaps.add(Swap.make(inventory, belt++, i));
            }
        }
        return swaps;
    }

    // --- Equipar ---

    /**
     * O botão direito num item: da mochila vai para o lugar dele (trocando com o que está lá), do corpo e do cinto volta para a
     * mochila.
     */
    public static void equip(ServerPlayer player, int index) {
        if (!managed(player) || index < 0 || index > OFF_HAND) {
            return;
        }
        Inventory inventory = player.getInventory();
        ItemStack stack = inventory.getItem(index);
        if (stack.isEmpty() || player.isUsingItem()) {
            return;
        }
        if (index < BAG || index >= FEET) {
            int free = freeInBag(inventory);
            if (free < 0) {
                say(player, "message.oldstories.bag.full");
            } else {
                inventory.setItem(index, ItemStack.EMPTY);
                intoBag(inventory, stack);
            }
            inventory.setChanged();
            return;
        }
        int target = target(player, inventory, stack);
        if (target < 0) {
            if (stack.is(BAG_USABLE)) {
                useFromBag(player, inventory, index);
            }
            return;
        }
        if ((target == HAND || target >= FEET) && sayMissing(player, stack)) {
            return;
        }
        ItemStack hand = inventory.getItem(HAND);
        ItemStack off = inventory.getItem(OFF_HAND);
        int freed = -1;                                       // a outra mão que a arma de duas mãos (ou o escudo) desocupa
        if (target == HAND && isTwoHanded(stack) && !off.isEmpty()) {
            freed = OFF_HAND;
        } else if (target == OFF_HAND && isTwoHanded(hand)) {
            freed = HAND;
        }
        boolean opens = inventory.getItem(target).isEmpty();  // o lugar da mochila de onde o item sai fica livre
        if (freed >= 0 && !opens && freeInBag(inventory) < 0) {
            say(player, "message.oldstories.bag.full");
            return;
        }
        inventory.setItem(index, inventory.getItem(target));
        inventory.setItem(target, stack);
        if (freed >= 0) {
            ItemStack other = inventory.getItem(freed);
            inventory.setItem(freed, ItemStack.EMPTY);
            intoBag(inventory, other);
        }
        inventory.setChanged();
    }

    /** O que se usa com o clique direito do jogo e não tem lugar (o esboço de ferreiro): passa pela mão e volta. */
    private static void useFromBag(ServerPlayer player, Inventory inventory, int index) {
        ItemStack hand = inventory.getItem(HAND);
        inventory.setItem(HAND, inventory.getItem(index));
        ItemStack left = inventory.getItem(HAND).use(player.level(), player, InteractionHand.MAIN_HAND).getObject();
        inventory.setItem(HAND, hand);
        inventory.setItem(index, left);
        inventory.setChanged();
    }

    /** Para onde {@link #equip} leva um item da mochila, ou -1. */
    public static int target(Player player, Inventory inventory, ItemStack stack) {
        EquipmentSlot slot = player.getEquipmentSlotForItem(stack);
        if (slot.getType() == EquipmentSlot.Type.HUMANOID_ARMOR) {
            return FEET + slot.getIndex();
        }
        if (isOffHand(stack)) {
            return OFF_HAND;
        }
        if (isWeapon(stack)) {
            boolean second = pairsWith(stack, inventory.getItem(HAND)) && inventory.getItem(OFF_HAND).isEmpty();
            return second ? OFF_HAND : HAND;
        }
        boolean tool = isTool(stack);
        if (!tool && !CombatMode.isQuickItem(stack)) {
            return -1;
        }
        int first = tool ? TOOL : QUICK;
        int empty = emptyIn(inventory, first, 4);
        return empty >= 0 ? empty : first;
    }

    /** Do baú aberto para a mochila, cada coisa onde o que se pega do chão iria. {@code index} do baú, ou -1 para tudo. */
    public static void take(ServerPlayer player, int index) {
        if (!(player.containerMenu instanceof ChestMenu menu) || !menu.stillValid(player)) {
            return;
        }
        boolean full = false;
        for (Slot slot : menu.slots) {
            if (slot.container != menu.getContainer() || index >= 0 && slot.getContainerSlot() != index || !slot.hasItem()
                    || !slot.mayPickup(player)) {
                continue;
            }
            ItemStack stack = slot.getItem().copy();
            int had = stack.getCount();
            player.getInventory().add(stack);                  // tira da pilha o que coube
            if (stack.getCount() < had) {
                slot.onTake(player, slot.remove(had - stack.getCount()));
            }
            full |= !stack.isEmpty();
        }
        if (full) {
            say(player, "message.oldstories.bag.full");
        }
        menu.broadcastChanges();
    }

    /** Diz por que o item não se usa (requisito que falta, peça quebrada); falso se dá para usar. */
    private static boolean sayMissing(ServerPlayer player, ItemStack stack) {
        Component refusal = Equipment.refusal(player, stack);
        if (refusal == null) {
            return false;
        }
        player.displayClientMessage(refusal.copy().withStyle(ChatFormatting.RED), true);
        return true;
    }

    private static void say(ServerPlayer player, String key) {
        player.displayClientMessage(Component.translatable(key).withStyle(ChatFormatting.RED), true);
    }

    // --- Arrumar a mochila ---

    /** Os filtros da mochila. */
    public enum Kind {
        GEAR, CONSUMABLE, MATERIAL
    }

    public static Kind kindOf(ItemStack stack) {
        if (isWeapon(stack) || isOffHand(stack) || isTool(stack)
                || stack.getItem() instanceof net.minecraft.world.item.Equipable) {
            return Kind.GEAR;
        }
        return CombatMode.isQuickItem(stack) ? Kind.CONSUMABLE : Kind.MATERIAL;
    }

    /** Junta os iguais e ordena a mochila: equipamento, consumíveis, materiais. */
    public static void sortBag(ServerPlayer player) {
        if (!managed(player)) {
            return;
        }
        Inventory inventory = player.getInventory();
        List<ItemStack> stacks = new ArrayList<>();
        for (int i = BAG; i < BAG + BAG_SIZE; i++) {
            if (!inventory.getItem(i).isEmpty()) {
                stacks.add(inventory.getItem(i));
                inventory.setItem(i, ItemStack.EMPTY);
            }
        }
        stacks.sort(Comparator.<ItemStack, Kind>comparing(Places::kindOf)
                .thenComparing(s -> isWeapon(s) ? 0 : isOffHand(s) ? 1 : isTool(s) ? 3 : 2)
                .thenComparing(s -> BuiltInRegistries.ITEM.getKey(s.getItem()).toString())
                .thenComparing(s -> -s.getCount()));
        for (ItemStack stack : stacks) {
            intoBag(inventory, stack);                        // só junta e reordena: sempre cabe
        }
        inventory.setChanged();
    }
}
