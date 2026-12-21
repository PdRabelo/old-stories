package com.oldstories.mixin.client;

import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

import com.mojang.blaze3d.vertex.PoseStack;
import com.oldstories.client.melee.MeleeHandFrames;

import net.minecraft.client.renderer.ItemInHandRenderer;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.item.ItemDisplayContext;
import net.minecraft.world.item.ItemStack;

/**
 * Guarda onde a arma foi desenhada na mão (terceira pessoa), para o rastro do golpe de corpo a corpo
 * ({@link MeleeHandFrames}). Só lê a matriz; não muda o desenho.
 */
@Mixin(ItemInHandRenderer.class)
public abstract class ItemInHandRendererMixin {
    @Inject(method = "renderItem(Lnet/minecraft/world/entity/LivingEntity;Lnet/minecraft/world/item/ItemStack;"
            + "Lnet/minecraft/world/item/ItemDisplayContext;ZLcom/mojang/blaze3d/vertex/PoseStack;"
            + "Lnet/minecraft/client/renderer/MultiBufferSource;I)V", at = @At("HEAD"))
    private void oldstories$captureHand(LivingEntity entity, ItemStack stack, ItemDisplayContext ctx, boolean leftHand,
                                        PoseStack pose, MultiBufferSource buffer, int light, CallbackInfo ci) {
        MeleeHandFrames.capture(entity, stack, ctx, leftHand, pose);
    }
}
