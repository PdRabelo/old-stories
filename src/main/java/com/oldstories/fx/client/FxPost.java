package com.oldstories.fx.client;

import javax.annotation.Nullable;

import com.mojang.blaze3d.pipeline.RenderTarget;
import com.mojang.blaze3d.systems.RenderSystem;
import com.oldstories.OldStories;

import net.minecraft.client.DeltaTracker;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.PostChain;
import net.minecraft.resources.ResourceLocation;

/**
 * O pós-processamento dos efeitos (camada {@link FxHueKeepLayer}): uma {@code PostChain} nossa, à parte da do jogo (a
 * vaga de {@code GameRenderer.postEffect} fica livre para a câmera de creeper e para outros mods).
 *
 * <p>Roda no fim do mundo desenhado, depois da mão, do contorno de entidade e do efeito do jogo
 * ({@code GameRendererMixin}), e lê e escreve no alvo principal: com shaders do Iris, é a imagem já pronta. Sem efeito
 * vivo pedindo, não faz nada, e por isso se desliga sozinho ao morrer, sair ou trocar de dimensão.
 *
 * <p>Falhou ao carregar ou ao desenhar: uma linha no log, e fica desligado até a próxima releitura de recursos (F3+T).
 */
public final class FxPost {
    private FxPost() {}

    private static final ResourceLocation CHAIN = ResourceLocation.fromNamespaceAndPath(OldStories.MODID,
            "shaders/post/hue_keep.json");

    @Nullable private static PostChain chain;
    @Nullable private static RenderTarget target;
    private static int width;
    private static int height;
    private static boolean failed;
    /** O gancho no desenho do jogo já rodou alguma vez. */
    private static boolean hooked;
    private static boolean warned;

    /** Fim do mundo, antes da interface (thread de desenho). */
    public static void afterLevel(DeltaTracker delta) {
        hooked = true;
        if (failed) {
            return;
        }
        FxClient.HueKeep now = FxClient.hueKeep(delta.getGameTimeDeltaPartialTick(false));
        if (now == null) {
            return;
        }
        RenderTarget main = Minecraft.getInstance().getMainRenderTarget();
        if (main.width <= 0 || main.height <= 0) {
            return;
        }
        try {
            if (chain == null || target != main) {
                close();
                Minecraft mc = Minecraft.getInstance();
                chain = new PostChain(mc.getTextureManager(), mc.getResourceManager(), main, CHAIN);
                target = main;
                width = 0;
            }
            if (width != main.width || height != main.height) {
                width = main.width;
                height = main.height;
                chain.resize(width, height);
            }
            FxHueKeepLayer layer = now.layer();
            chain.setUniform("Strength", now.strength());
            chain.setUniform("HueCenter", layer.center);
            chain.setUniform("HueHalf", layer.half);
            chain.setUniform("HueSoft", layer.soft);
            chain.setUniform("MinSat", layer.minSat);
            RenderSystem.disableBlend();
            RenderSystem.disableDepthTest();
            RenderSystem.resetTextureMatrix();
            chain.process(delta.getGameTimeDeltaTicks());
        } catch (Exception e) {
            OldStories.LOGGER.error("pós-processamento {} falhou; a tela fica com as cores normais", CHAIN, e);
            failed = true;
            close();
        }
    }

    /** Chamado na interface: se um efeito pede a tela sem cor e o gancho nunca rodou, outro mod o tirou do lugar. */
    static void check(float partial) {
        if (!hooked && !warned && FxClient.hueKeep(partial) != null) {
            warned = true;
            OldStories.LOGGER.warn("o gancho do pós-processamento não rodou (GameRenderer.render); sem {}", CHAIN);
        }
    }

    /** Recursos relidos: o shader é compilado de novo no próximo uso. */
    static void reload() {
        close();
        failed = false;
    }

    private static void close() {
        if (chain != null) {
            chain.close();
        }
        chain = null;
        target = null;
    }
}
