package com.oldstories.mixin.client;

import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

import com.llamalad7.mixinextras.injector.ModifyExpressionValue;
import com.oldstories.client.camera.ShoulderCamera;

import net.minecraft.world.entity.Entity;

/** Com a câmera de ombro solta ({@link ShoulderCamera}), o mouse gira a câmera e as teclas andam em relação a ela. */
@Mixin(Entity.class)
public abstract class EntityMixin {
    @Inject(method = "turn", at = @At("HEAD"), cancellable = true)
    private void oldstories$turnCamera(double yaw, double pitch, CallbackInfo ci) {
        if (ShoulderCamera.steers((Entity) (Object) this)) {
            ShoulderCamera.turn(yaw, pitch);
            ci.cancel();
        }
    }

    @ModifyExpressionValue(method = "moveRelative", at = @At(value = "INVOKE",
            target = "Lnet/minecraft/world/entity/Entity;getYRot()F"))
    private float oldstories$moveByCamera(float own) {
        return ShoulderCamera.moveYaw((Entity) (Object) this, own);
    }
}
