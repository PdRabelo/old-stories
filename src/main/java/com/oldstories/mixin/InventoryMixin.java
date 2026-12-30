package com.oldstories.mixin;

import com.oldstories.player.Places;

import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import org.spongepowered.asm.mixin.Final;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

/** O que se pega vai para a mochila, ou para o lugar vazio que é dele ({@link Places}). */
@Mixin(Inventory.class)
public abstract class InventoryMixin {
    @Shadow
    @Final
    public Player player;

    @Shadow
    public abstract int getSlotWithRemainingSpace(ItemStack stack);

    @Inject(method = "getFreeSlot", at = @At("HEAD"), cancellable = true)
    private void oldstories$bagOnly(CallbackInfoReturnable<Integer> info) {
        if (Places.managed(player)) {
            info.setReturnValue(Places.freeInBag((Inventory) (Object) this));
        }
    }

    @Inject(method = "add(ILnet/minecraft/world/item/ItemStack;)Z", at = @At("HEAD"), cancellable = true)
    private void oldstories$toItsPlace(int slot, ItemStack stack, CallbackInfoReturnable<Boolean> info) {
        if (slot != -1 || stack.isEmpty() || !Places.managed(player) || getSlotWithRemainingSpace(stack) >= 0) {
            return;
        }
        Inventory inventory = (Inventory) (Object) this;
        int home = Places.homeFor(inventory, stack);
        if (home >= 0) {
            ItemStack placed = stack.copyAndClear();
            placed.setPopTime(5);
            inventory.setItem(home, placed);
            info.setReturnValue(true);
        }
    }
}
