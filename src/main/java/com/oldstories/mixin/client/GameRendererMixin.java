package com.oldstories.mixin.client;

import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

import com.oldstories.fx.client.FxPost;

import net.minecraft.client.DeltaTracker;
import net.minecraft.client.renderer.GameRenderer;

/**
 * O fim do mundo desenhado (depois da mão, do contorno e do efeito de câmera do jogo), logo antes de o jogo voltar ao
 * alvo principal para a interface: aí roda o pós-processamento dos efeitos ({@link FxPost}). O
 * {@code RenderLevelStageEvent.AFTER_LEVEL} vem antes da mão, que ficaria com a cor.
 *
 * <p>{@code require = 0}: sem o ponto (outro mod mudou o método), o jogo segue, e o {@link FxPost} avisa no log.
 */
@Mixin(GameRenderer.class)
public abstract class GameRendererMixin {
    @Inject(method = "render(Lnet/minecraft/client/DeltaTracker;Z)V", require = 0,
            at = @At(value = "INVOKE", target = "Lcom/mojang/blaze3d/pipeline/RenderTarget;bindWrite(Z)V"))
    private void oldstories$afterLevel(DeltaTracker delta, boolean renderLevel, CallbackInfo ci) {
        FxPost.afterLevel(delta);
    }
}
