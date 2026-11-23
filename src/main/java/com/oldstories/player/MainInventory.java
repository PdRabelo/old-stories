package com.oldstories.player;

import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;

/**
 * Contas no inventário principal do jogador (hotbar + mochila), usadas por lojas e quests.
 * Armadura vestida e mão secundária ficam de fora.
 */
public final class MainInventory {
    private MainInventory() {}

    /** Quantos itens iguais ao modelo (mesmo item e mesmos componentes: poção de cura ≠ garrafa d'água). */
    public static int count(Inventory inventory, ItemStack template) {
        int count = 0;
        for (ItemStack stack : inventory.items) {
            if (ItemStack.isSameItemSameComponents(stack, template)) {
                count += stack.getCount();
            }
        }
        return count;
    }

    public static void remove(Inventory inventory, ItemStack template, int quantity) {
        int remaining = quantity;
        for (ItemStack stack : inventory.items) {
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
        for (ItemStack stack : inventory.items) {
            if (stack.is(item)) {
                count += stack.getCount();
            }
        }
        return count;
    }

    public static void remove(Inventory inventory, Item item, int quantity) {
        int remaining = quantity;
        for (ItemStack stack : inventory.items) {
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
