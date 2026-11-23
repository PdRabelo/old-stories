package com.oldstories.shop;

import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.item.ItemStack;

/**
 * Contas de inventário usadas pela loja, no servidor e na tela.
 * Só o inventário principal conta (hotbar + mochila): armadura vestida e mão secundária ficam de fora.
 * Itens iguais = mesmo item e mesmos componentes (poção de cura ≠ garrafa d'água).
 */
public final class ShopInventory {
    private ShopInventory() {}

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
}
