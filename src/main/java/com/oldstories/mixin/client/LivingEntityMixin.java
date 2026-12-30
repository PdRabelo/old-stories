package com.oldstories.mixin.client;

import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;

import com.llamalad7.mixinextras.injector.ModifyExpressionValue;
import com.oldstories.client.camera.ShoulderCamera;

import net.minecraft.world.entity.LivingEntity;

/** O impulso do pulo correndo segue a câmera de ombro, como o andar ({@link EntityMixin}). */
@Mixin(LivingEntity.class)
public abstract class LivingEntityMixin {
    @ModifyExpressionValue(method = "jumpFromGround", at = @At(value = "INVOKE",
            target = "Lnet/minecraft/world/entity/LivingEntity;getYRot()F"))
    private float oldstories$jumpByCamera(float own) {
        return ShoulderCamera.moveYaw((LivingEntity) (Object) this, own);
    }
}
