package com.oldstories.mixin.client;

import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;

import com.llamalad7.mixinextras.injector.ModifyExpressionValue;
import com.oldstories.client.camera.ShoulderCamera;

import net.minecraft.client.gui.Gui;

/** O jogo só desenha a mira em primeira pessoa; com a câmera de ombro ({@link ShoulderCamera}) ela também vale. */
@Mixin(Gui.class)
public abstract class GuiMixin {
    @ModifyExpressionValue(method = "renderCrosshair", at = @At(value = "INVOKE",
            target = "Lnet/minecraft/client/CameraType;isFirstPerson()Z"))
    private boolean oldstories$shoulderCrosshair(boolean firstPerson) {
        return firstPerson || ShoulderCamera.isSteering();
    }
}
