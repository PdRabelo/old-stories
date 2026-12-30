package com.oldstories.mixin.client;

import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;

import com.llamalad7.mixinextras.injector.ModifyExpressionValue;
import com.oldstories.client.camera.ShoulderCamera;
import com.oldstories.combat.CombatMode;

import net.minecraft.client.AttackIndicatorStatus;
import net.minecraft.client.gui.Gui;

/** O jogo só desenha a mira em primeira pessoa; com a câmera de ombro ({@link ShoulderCamera}) ela também vale. */
@Mixin(Gui.class)
public abstract class GuiMixin {
    @ModifyExpressionValue(method = "renderCrosshair", at = @At(value = "INVOKE",
            target = "Lnet/minecraft/client/CameraType;isFirstPerson()Z"))
    private boolean oldstories$shoulderCrosshair(boolean firstPerson) {
        return firstPerson || ShoulderCamera.isSteering();
    }

    /** Lutando, embaixo da mira fica o fôlego ({@code AimHud}): o medidor de golpe do Minecraft não vale para as nossas armas. */
    @ModifyExpressionValue(method = "renderCrosshair", at = @At(value = "INVOKE",
            target = "Lnet/minecraft/client/OptionInstance;get()Ljava/lang/Object;", ordinal = 1))
    private Object oldstories$noAttackMeter(Object indicator) {
        return CombatMode.isLocalActive() ? AttackIndicatorStatus.OFF : indicator;
    }
}
