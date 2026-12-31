package com.oldstories.mixin.client;

import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

import com.oldstories.client.camera.ConversationCamera;
import com.oldstories.client.camera.ShoulderCamera;

import net.minecraft.client.Camera;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.phys.Vec3;

/** O lugar da câmera de ombro ({@link ShoulderCamera}), no fim da conta do jogo. O giro entra pelo evento de ângulos. Por cima, a da conversa ({@link ConversationCamera}). */
@Mixin(Camera.class)
public abstract class CameraMixin {
    @Shadow
    private Vec3 position;
    @Shadow
    private float xRot;
    @Shadow
    private float yRot;

    @Shadow
    protected abstract void setPosition(Vec3 pos);

    @Shadow(remap = false)
    protected abstract void setRotation(float yRot, float xRot, float roll);

    @Inject(method = "setup", at = @At("TAIL"))
    private void oldstories$shoulder(BlockGetter level, Entity entity, boolean detached, boolean mirrored, float partial,
                                     CallbackInfo ci) {
        if (ShoulderCamera.isActive()) {
            setPosition(ShoulderCamera.position());
        }
        if (ConversationCamera.isActive()) {
            ConversationCamera.Shot shot = ConversationCamera.apply(position, yRot, xRot, ConversationCamera.ownFov());
            setPosition(shot.position());
            setRotation(shot.yaw(), shot.pitch(), 0F);
            ConversationCamera.shotFov(shot.fov());
        }
    }
}
