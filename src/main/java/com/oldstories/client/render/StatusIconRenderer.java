package com.oldstories.client.render;

import java.util.ArrayList;
import java.util.List;
import java.util.Optional;

import javax.annotation.Nullable;

import org.joml.Matrix4f;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import com.oldstories.effect.StatusVisuals;
import com.oldstories.fx.client.StatusFxDefinitions;
import com.oldstories.registry.ModAttachments;
import com.oldstories.registry.ModEffects;

import net.minecraft.client.Camera;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.LightTexture;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.texture.MissingTextureAtlasSprite;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.client.renderer.texture.TextureAtlasSprite;
import net.minecraft.core.Holder;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.effect.MobEffect;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.client.event.RenderLevelStageEvent;

/**
 * O ícone solto em cima da cabeça, só para o estado que o corpo não consegue contar (hoje, a Armadura rachada): o desenho do
 * próprio efeito ({@code textures/mob_effect/<id>.png}), sem moldura nem fundo. Quem pede é o visual do estado
 * ({@code "icon": true} em {@code assets/<ns>/status_fx/<id>.json}, {@link StatusFxDefinitions}). Os outros se leem no corpo:
 * o molhado pinga, o enlameado está sujo, o atordoado tem o tornadinho na cabeça (usuário, 2026-12-30: a fileira de quadrados
 * em cima do mob ficou horrível). Não aparece através de parede, nem no próprio jogador em primeira pessoa.
 */
public final class StatusIconRenderer {
    private StatusIconRenderer() {}

    private static final double MAX_DISTANCE = 24;
    private static final float ICON_SIZE = 0.36F;
    private static final float GAP = 0.05F;
    /** Acima da cabeça de quem tem 1,8 de altura (cresce com o corpo); com o tornadinho do Atordoado ali, em cima dele. */
    private static final double ABOVE_HEAD = 0.2;
    private static final double ABOVE_SWIRL = 0.68;
    private static final double PLAYER_HEIGHT = 1.8;

    public static void onRenderLevel(RenderLevelStageEvent event) {
        if (event.getStage() != RenderLevelStageEvent.Stage.AFTER_PARTICLES) {
            return;
        }
        Minecraft mc = Minecraft.getInstance();
        if (mc.level == null || mc.player == null) {
            return;
        }
        Camera camera = event.getCamera();
        Vec3 cameraPos = camera.getPosition();
        float partialTick = event.getPartialTick().getGameTimeDeltaPartialTick(false);
        long now = mc.level.getGameTime();
        MultiBufferSource.BufferSource buffers = mc.renderBuffers().bufferSource();
        PoseStack pose = new PoseStack();
        boolean drew = false;

        for (Entity entity : mc.level.entitiesForRendering()) {
            if (!(entity instanceof LivingEntity living) || !living.isAlive() || living.isInvisible()) {
                continue;
            }
            if (living == camera.getEntity() && !camera.isDetached()) {
                continue;
            }
            if (living.distanceToSqr(cameraPos) > MAX_DISTANCE * MAX_DISTANCE) {
                continue;
            }
            StatusVisuals visuals = living.getExistingData(ModAttachments.STATUS_VISUALS).orElse(null);
            if (visuals == null || visuals.isEmpty()) {
                continue;
            }
            List<TextureAtlasSprite> icons = new ArrayList<>();
            for (StatusVisuals.Entry entry : visuals.entries()) {
                if (!StatusFxDefinitions.showsIcon(entry.id()) || !visuals.has(entry.id(), now)) {
                    continue;
                }
                TextureAtlasSprite icon = icon(mc, entry.id());
                if (icon != null) {
                    icons.add(icon);
                }
            }
            if (icons.isEmpty()) {
                continue;
            }
            Vec3 at = living.getPosition(partialTick).add(BoneAnchors.headShift(living, partialTick));
            double above = (visuals.has(ModEffects.STUNNED.getId(), now) ? ABOVE_SWIRL : ABOVE_HEAD) * living.getBbHeight() / PLAYER_HEIGHT;
            pose.pushPose();
            pose.translate(at.x - cameraPos.x, at.y + living.getBbHeight() + above - cameraPos.y, at.z - cameraPos.z);
            pose.mulPose(camera.rotation());     // como a placa de nome: x para a direita, y para cima
            Matrix4f matrix = pose.last().pose();
            float x = -(icons.size() * ICON_SIZE + (icons.size() - 1) * GAP) / 2F;
            for (TextureAtlasSprite sprite : icons) {
                quad(buffers.getBuffer(RenderType.entityCutoutNoCull(sprite.atlasLocation())), matrix, x, 0, ICON_SIZE, sprite);
                x += ICON_SIZE + GAP;
            }
            pose.popPose();
            drew = true;
        }
        if (drew) {
            buffers.endBatch();
        }
    }

    /** O ícone do estado, ou null se ele não tem. A HUD usa: os estados do próprio jogador e a tecla de skill acesa. */
    @Nullable
    public static TextureAtlasSprite icon(Minecraft mc, ResourceLocation status) {
        Optional<Holder.Reference<MobEffect>> effect = BuiltInRegistries.MOB_EFFECT.getHolder(status);
        TextureAtlasSprite sprite = effect.map(holder -> mc.getMobEffectTextures().get(holder)).orElse(null);
        return sprite == null || sprite.contents().name().equals(MissingTextureAtlasSprite.getLocation()) ? null : sprite;
    }

    private static void quad(VertexConsumer consumer, Matrix4f matrix, float x, float y, float size, TextureAtlasSprite sprite) {
        vertex(consumer, matrix, x, y + size, 0, sprite.getU0(), sprite.getV0());
        vertex(consumer, matrix, x, y, 0, sprite.getU0(), sprite.getV1());
        vertex(consumer, matrix, x + size, y, 0, sprite.getU1(), sprite.getV1());
        vertex(consumer, matrix, x + size, y + size, 0, sprite.getU1(), sprite.getV0());
    }

    private static void vertex(VertexConsumer consumer, Matrix4f matrix, float x, float y, float z, float u, float v) {
        consumer.addVertex(matrix, x, y, z).setColor(255, 255, 255, 255).setUv(u, v)
                .setOverlay(OverlayTexture.NO_OVERLAY).setLight(LightTexture.FULL_BRIGHT).setNormal(0, 0, 1);
    }
}
