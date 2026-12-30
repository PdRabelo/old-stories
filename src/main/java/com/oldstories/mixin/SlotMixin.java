package com.oldstories.mixin;

import com.oldstories.player.Places;

import net.minecraft.world.Container;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.inventory.Slot;
import net.minecraft.world.item.ItemStack;
import org.spongepowered.asm.mixin.Final;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

/** Nas telas, cada lugar do corpo e do cinto só recebe o que é dele ({@link Places}). */
@Mixin(Slot.class)
public abstract class SlotMixin {
    @Shadow
    @Final
    public Container container;

    @Shadow
    public abstract int getContainerSlot();

    @Inject(method = "mayPlace", at = @At("HEAD"), cancellable = true)
    private void oldstories$role(ItemStack stack, CallbackInfoReturnable<Boolean> info) {
        if (container instanceof Inventory inventory && Places.managed(inventory.player)
                && !Places.accepts(inventory, getContainerSlot(), stack)) {
            info.setReturnValue(false);
        }
    }
}
