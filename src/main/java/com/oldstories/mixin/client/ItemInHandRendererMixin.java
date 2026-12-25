package com.oldstories.mixin.client;

import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.Redirect;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

import com.mojang.blaze3d.vertex.PoseStack;
import com.oldstories.client.melee.MeleeHandFrames;
import com.oldstories.client.melee.ShieldPoints;
import com.oldstories.client.melee.WeaponPoints;
import com.oldstories.combat.melee.WeaponFamilies;

import net.minecraft.client.player.LocalPlayer;
import net.minecraft.client.renderer.ItemInHandRenderer;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.item.ItemDisplayContext;
import net.minecraft.world.item.ItemStack;

/**
 * Guarda onde a arma foi desenhada na mão (terceira pessoa), para o rastro do golpe de corpo a corpo
 * ({@link MeleeHandFrames}): aí só lê a matriz.
 *
 * <p>Depois do escudo, desenha as luzes presas aos rebites dele ({@link ShieldPoints}); depois da arma em primeira pessoa,
 * as tiras presas ao gume ({@link WeaponPoints}).
 *
 * <p>Primeira pessoa: com um par num item só (katar), a mão secundária mostra a mesma arma.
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

    @Inject(method = "renderItem(Lnet/minecraft/world/entity/LivingEntity;Lnet/minecraft/world/item/ItemStack;"
            + "Lnet/minecraft/world/item/ItemDisplayContext;ZLcom/mojang/blaze3d/vertex/PoseStack;"
            + "Lnet/minecraft/client/renderer/MultiBufferSource;I)V", at = @At("RETURN"))
    private void oldstories$shieldPoints(LivingEntity entity, ItemStack stack, ItemDisplayContext ctx, boolean leftHand,
                                         PoseStack pose, MultiBufferSource buffer, int light, CallbackInfo ci) {
        ShieldPoints.draw(entity, stack, ctx, leftHand, pose, buffer);
        WeaponPoints.draw(entity, stack, ctx, leftHand, pose, buffer);
    }

    @Redirect(method = "tick()V", at = @At(value = "INVOKE",
            target = "Lnet/minecraft/client/player/LocalPlayer;getOffhandItem()Lnet/minecraft/world/item/ItemStack;"))
    private ItemStack oldstories$pairInOffhand(LocalPlayer player) {
        return WeaponFamilies.holdsPair(player) ? player.getMainHandItem() : player.getOffhandItem();
    }
}
