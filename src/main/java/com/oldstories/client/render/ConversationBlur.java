package com.oldstories.client.render;

import javax.annotation.Nullable;

import org.joml.Matrix4f;

import com.mojang.blaze3d.pipeline.RenderTarget;
import com.mojang.blaze3d.systems.RenderSystem;
import com.oldstories.OldStories;
import com.oldstories.client.camera.CameraConfig;
import com.oldstories.client.camera.ConversationCamera;

import net.minecraft.client.DeltaTracker;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.PostChain;
import net.minecraft.client.renderer.PostPass;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.packs.resources.ResourceManager;

/**
 * O fundo fora de foco da conversa (docs/CONVERSA.md): uma lente, não um borrão por igual. Cada ponto desfoca pela distância dele até
 * quem fala, lida da profundidade do mundo: quem está ao lado do NPC fica quase nítido, a rua no fundo derrete.
 *
 * <p>Roda no fim do mundo desenhado, antes da interface ({@code GameRendererMixin}), na metade da resolução. A profundidade ainda está
 * lá porque a {@link ConversationCamera} não deixa a mão ser desenhada. Falhou: uma linha no log e a conversa segue sem desfoque.
 */
public final class ConversationBlur {
    private ConversationBlur() {}

    private static final ResourceLocation CHAIN = ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "shaders/post/conversation.json");
    private static final float NEAR = 0.05F;

    @Nullable private static PostChain chain;
    @Nullable private static RenderTarget target;
    private static int width, height;
    private static boolean failed;

    public static void afterLevel(DeltaTracker delta) {
        float strength = ConversationCamera.isActive() ? ConversationCamera.strength() * CameraConfig.talkBlur : 0F;
        if (failed || strength <= 0.01F) {
            return;
        }
        Minecraft mc = Minecraft.getInstance();
        RenderTarget main = mc.getMainRenderTarget();
        if (main.width < 8 || main.height < 8) {
            return;
        }
        try {
            if (chain == null || target != main || width != main.width || height != main.height) {
                build(mc, main);
            }
            chain.setUniform("Strength", strength);
            chain.setUniform("Focus", ConversationCamera.focus());
            chain.setUniform("Near", NEAR);
            chain.setUniform("Far", mc.gameRenderer.getDepthFar());
            RenderSystem.disableBlend();
            RenderSystem.disableDepthTest();
            RenderSystem.resetTextureMatrix();
            chain.process(delta.getGameTimeDeltaTicks());
            main.bindWrite(true);
        } catch (Exception e) {
            OldStories.LOGGER.error("o desfoque da conversa falhou; ela segue sem ele", e);
            failed = true;
            close();
        }
    }

    private static void build(Minecraft mc, RenderTarget main) throws Exception {
        close();
        target = main;
        width = main.width;
        height = main.height;
        chain = new PostChain(mc.getTextureManager(), mc.getResourceManager(), main, CHAIN);   // só o alvo do tamanho da tela
        chain.addTempTarget("near", width / 2, height / 2);
        chain.addTempTarget("wide", width / 2, height / 2);
        RenderTarget full = chain.getTempTarget("full"), near = chain.getTempTarget("near"), wide = chain.getTempTarget("wide");
        depth(pass("oldstories:conversation_lens", main, near), main);
        pass("oldstories:conversation_bokeh", near, wide);
        pass("oldstories:conversation_soft", wide, near);
        PostPass join = pass("oldstories:conversation_join", main, full);
        depth(join, main);
        join.addAuxAsset("BlurSampler", near::getColorTextureId, near.width, near.height);
        pass("minecraft:blit", full, main);
    }

    private static PostPass pass(String program, RenderTarget from, RenderTarget to) throws Exception {
        PostPass pass = chain.addPass(program, from, to, false);
        pass.setOrthoMatrix(new Matrix4f().setOrtho(0F, to.width, 0F, to.height, 0.1F, 1000F));
        return pass;
    }

    private static void depth(PostPass pass, RenderTarget main) {
        pass.addAuxAsset("DepthSampler", main::getDepthTextureId, main.width, main.height);
    }

    /** Recursos relidos: os shaders são compilados de novo no próximo uso. */
    public static void reload(ResourceManager manager) {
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
