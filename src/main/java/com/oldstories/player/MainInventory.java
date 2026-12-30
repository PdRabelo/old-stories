package com.oldstories.player;

import java.util.ArrayList;
import java.util.List;

import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;

/**
 * Contas no inventário principal do jogador (hotbar + mochila), usadas por lojas e quests.
 * Armadura vestida e mão secundária ficam de fora; a arma da mão e as ferramentas do cinto também ({@link Places#spendable}).
 */
public final class MainInventory {
    private MainInventory() {}

    /** O que pode sair, a mochila antes do cinto. */
    private static List<ItemStack> spendable(Inventory inventory) {
        List<ItemStack> stacks = new ArrayList<>(inventory.items.size());
        for (int k = 0; k < inventory.items.size(); k++) {
            int index = (k + Places.BAG) % inventory.items.size();
            if (Places.spendable(inventory.player, index)) {
                stacks.add(inventory.items.get(index));
            }
        }
        return stacks;
    }

    /** Quantos itens iguais ao modelo (mesmo item e mesmos componentes: poção de cura ≠ garrafa d'água). */
    public static int count(Inventory inventory, ItemStack template) {
        int count = 0;
        for (ItemStack stack : spendable(inventory)) {
            if (ItemStack.isSameItemSameComponents(stack, template)) {
                count += stack.getCount();
            }
        }
        return count;
    }

    public static void remove(Inventory inventory, ItemStack template, int quantity) {
        int remaining = quantity;
        for (ItemStack stack : spendable(inventory)) {
            if (remaining <= 0) {
                break;
            }
            if (ItemStack.isSameItemSameComponents(stack, template)) {
                int taken = Math.min(remaining, stack.getCount());
                stack.shrink(taken);
                remaining -= taken;
            }
        }
        inventory.setChanged();
    }

    /** Quantos itens deste tipo, com quaisquer componentes. */
    public static int count(Inventory inventory, Item item) {
        int count = 0;
        for (ItemStack stack : spendable(inventory)) {
            if (stack.is(item)) {
                count += stack.getCount();
            }
        }
        return count;
    }

    public static void remove(Inventory inventory, Item item, int quantity) {
        int remaining = quantity;
        for (ItemStack stack : spendable(inventory)) {
            if (remaining <= 0) {
                break;
            }
            if (stack.is(item)) {
                int taken = Math.min(remaining, stack.getCount());
                stack.shrink(taken);
                remaining -= taken;
            }
        }
        inventory.setChanged();
    }

    /** Dá {@code quantity} vezes o pacote; o que não couber cai no chão aos pés do jogador. */
    public static void give(ServerPlayer player, ItemStack item, int quantity) {
        int remaining = item.getCount() * quantity;
        while (remaining > 0) {
            int amount = Math.min(remaining, item.getMaxStackSize());
            ItemStack stack = item.copyWithCount(amount);
            if (!player.getInventory().add(stack) && !stack.isEmpty()) {
                player.drop(stack, false);
            }
            remaining -= amount;
        }
    }
}
