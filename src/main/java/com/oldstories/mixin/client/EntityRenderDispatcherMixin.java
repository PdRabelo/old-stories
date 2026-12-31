package com.oldstories.mixin.client;

import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

import com.oldstories.client.camera.ConversationCamera;
import com.oldstories.client.camera.ShoulderCamera;

import net.minecraft.client.renderer.culling.Frustum;
import net.minecraft.client.renderer.entity.EntityRenderDispatcher;
import net.minecraft.world.entity.Entity;

/** Num canto apertado a câmera de ombro ({@link ShoulderCamera}) entra no corpo do jogador: ele não é desenhado no mundo. */
@Mixin(EntityRenderDispatcher.class)
public abstract class EntityRenderDispatcherMixin {
    @Inject(method = "shouldRender", at = @At("HEAD"), cancellable = true)
    private void oldstories$insideBody(Entity entity, Frustum frustum, double x, double y, double z,
                                       CallbackInfoReturnable<Boolean> cir) {
        if (ShoulderCamera.hidesBody(entity) || ConversationCamera.hides(entity)) {
            cir.setReturnValue(false);
        }
    }
}
