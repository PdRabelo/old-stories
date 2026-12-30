package com.oldstories.client.render;

import java.util.ArrayList;
import java.util.List;
import java.util.Optional;

import javax.annotation.Nullable;

import org.joml.Matrix4f;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import com.oldstories.OldStories;
import com.oldstories.effect.StatusVisuals;
import com.oldstories.registry.ModAttachments;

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
 * Ícones dos estados em cima dos mobs (docs/CLASSES_MAGO.md seção 8): Molhado, Enlameado, e os que vierem (Queimando,
 * No ar, Rachado). O ícone é o do próprio efeito ({@code textures/mob_effect/<id>.png}). Só os efeitos da tag
 * {@code #oldstories:visual} chegam ao cliente (anexo {@link StatusVisuals}); um estado novo entra na tag para
 * aparecer aqui. Não aparece através de parede, nem no próprio jogador em primeira pessoa.
 */
public final class StatusIconRenderer {
    private StatusIconRenderer() {}

    private static final double MAX_DISTANCE = 24;
    private static final float ICON_SIZE = 0.32F;
    /** A mesma moldurinha da barra de skills: 20 px, com o ícone em 16. */
    private static final float FRAME_SIZE = ICON_SIZE * 20 / 16;
    private static final ResourceLocation FRAME = ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "luta/estado");
    private static final float GAP = 0.03F;
    /** O ícone um fio à frente da moldura, para as duas não disputarem o mesmo ponto. */
    private static final float IN_FRONT = 0.01F;
    /** Acima da cabeça, um pouco acima de onde fica a placa de nome. */
    private static final double ABOVE_HEAD = 0.55;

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
                if (!visuals.has(entry.id(), now)) {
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
            Vec3 at = living.getPosition(partialTick);
            pose.pushPose();
            pose.translate(at.x - cameraPos.x, at.y + living.getBbHeight() + ABOVE_HEAD - cameraPos.y, at.z - cameraPos.z);
            pose.mulPose(camera.rotation());     // como a placa de nome: x para a direita, y para cima
            Matrix4f matrix = pose.last().pose();
            float width = icons.size() * FRAME_SIZE + (icons.size() - 1) * GAP;
            float x = -width / 2F;
            float margin = (FRAME_SIZE - ICON_SIZE) / 2F;
            TextureAtlasSprite frame = mc.getGuiSprites().getSprite(FRAME);
            for (TextureAtlasSprite sprite : icons) {
                quad(buffers.getBuffer(RenderType.entityCutoutNoCull(frame.atlasLocation())), matrix, x, 0, 0, FRAME_SIZE, frame);
                quad(buffers.getBuffer(RenderType.entityCutoutNoCull(sprite.atlasLocation())), matrix, x + margin, margin, IN_FRONT, ICON_SIZE,
                        sprite);
                x += FRAME_SIZE + GAP;
            }
            pose.popPose();
            drew = true;
        }
        if (drew) {
            buffers.endBatch();
        }
    }

    /** O ícone do estado, ou null se ele não tem (o Atordoado chega ao cliente só para a barra de skills acender). */
    @Nullable
    public static TextureAtlasSprite icon(Minecraft mc, ResourceLocation status) {
        Optional<Holder.Reference<MobEffect>> effect = BuiltInRegistries.MOB_EFFECT.getHolder(status);
        TextureAtlasSprite sprite = effect.map(holder -> mc.getMobEffectTextures().get(holder)).orElse(null);
        return sprite == null || sprite.contents().name().equals(MissingTextureAtlasSprite.getLocation()) ? null : sprite;
    }

    private static void quad(VertexConsumer consumer, Matrix4f matrix, float x, float y, float z, float size,
                             TextureAtlasSprite sprite) {
        vertex(consumer, matrix, x, y + size, z, sprite.getU0(), sprite.getV0());
        vertex(consumer, matrix, x, y, z, sprite.getU0(), sprite.getV1());
        vertex(consumer, matrix, x + size, y, z, sprite.getU1(), sprite.getV1());
        vertex(consumer, matrix, x + size, y + size, z, sprite.getU1(), sprite.getV0());
    }

    private static void vertex(VertexConsumer consumer, Matrix4f matrix, float x, float y, float z, float u, float v) {
        consumer.addVertex(matrix, x, y, z).setColor(255, 255, 255, 255).setUv(u, v)
                .setOverlay(OverlayTexture.NO_OVERLAY).setLight(LightTexture.FULL_BRIGHT).setNormal(0, 0, 1);
    }
}
