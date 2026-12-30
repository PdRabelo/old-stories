package com.oldstories.mixin.client;

import com.oldstories.client.ClientQuickUse;

import net.minecraft.client.multiplayer.MultiPlayerGameMode;
import net.minecraft.world.entity.player.Player;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/** O item rápido é bebido com um toque: o jogo o soltaria no tick seguinte, por não ver o botão direito apertado. */
@Mixin(MultiPlayerGameMode.class)
public abstract class MultiPlayerGameModeMixin {
    @Inject(method = "releaseUsingItem", at = @At("HEAD"), cancellable = true)
    private void oldstories$keepQuickItem(Player player, CallbackInfo ci) {
        if (ClientQuickUse.isHolding()) {
            ci.cancel();
        }
    }
}
