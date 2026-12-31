package com.oldstories.client.render;

import java.util.HashMap;
import java.util.Map;

import com.oldstories.client.camera.ConversationCamera;
import com.oldstories.entity.TexturedHumanoid;

import net.minecraft.client.model.HumanoidModel;
import net.minecraft.client.model.geom.ModelLayers;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.client.renderer.entity.HumanoidMobRenderer;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.Mob;

/**
 * Renderiza mobs e NPCs do mod com um modelo humanoide e a textura definida no JSON.
 * Provisório: modelos próprios (GeckoLib) quando houver arte.
 * O tamanho vem do atributo de escala, que o Minecraft já aplica no modelo e na hitbox.
 */
public class TexturedHumanoidRenderer<T extends Mob & TexturedHumanoid>
        extends HumanoidMobRenderer<T, HumanoidModel<T>> {
    private static final ResourceLocation FALLBACK = ResourceLocation.parse(TexturedHumanoid.DEFAULT_TEXTURE);
    private static final float BODY_TURN = 17F, FACE_LIGHT = 10F;
    private final Map<String, ResourceLocation> textureCache = new HashMap<>();

    public TexturedHumanoidRenderer(EntityRendererProvider.Context context) {
        // Modelo de jogador (largo): desenha a camada de fora (chapéu, capa, manga, bolsa) e não espelha o braço esquerdo.
        // Só é seguro porque nenhum NPC aponta mais para textura de zumbi.
        super(context, new ConversationPose.Model<>(context.bakeLayer(ModelLayers.PLAYER)), 0.5F);
    }

    /** Na conversa, na tela de quem fala com ele, o NPC fica virado para a pessoa e sem o nome em cima. */
    @Override
    public void render(T entity, float yaw, float partialTick, com.mojang.blaze3d.vertex.PoseStack pose,
                       net.minecraft.client.renderer.MultiBufferSource buffers, int light) {
        if (!ConversationCamera.isSpeaker(entity)) {
            draw(entity, yaw, partialTick, pose, buffers, light);
            return;
        }
        float body = entity.yBodyRot, bodyO = entity.yBodyRotO, head = entity.yHeadRot, headO = entity.yHeadRotO;
        float xRot = entity.getXRot(), xRotO = entity.xRotO;
        boolean named = entity.isCustomNameVisible();
        float s = ConversationCamera.strength(), to = ConversationCamera.facing(entity);
        entity.yHeadRot = entity.yHeadRotO = net.minecraft.util.Mth.rotLerp(s, net.minecraft.util.Mth.rotLerp(partialTick, headO, head), to);
        // o corpo um pouco de lado, voltado para o texto: de frente e reto ele parece um boneco de vitrine
        entity.yBodyRot = entity.yBodyRotO =
                net.minecraft.util.Mth.rotLerp(s, net.minecraft.util.Mth.rotLerp(partialTick, bodyO, body), to - BODY_TURN);
        entity.setXRot(xRot * (1F - s));
        entity.xRotO = xRotO * (1F - s);
        entity.setCustomNameVisible(false);
        // à noite e no porão ainda se vê o rosto: uma luz fraca de lampião, que de dia não aparece
        int lit = net.minecraft.client.renderer.LightTexture.pack(
                Math.max(net.minecraft.client.renderer.LightTexture.block(light), Math.round(FACE_LIGHT * s)),
                net.minecraft.client.renderer.LightTexture.sky(light));
        try {
            draw(entity, yaw, partialTick, pose, buffers, lit);
        } finally {
            entity.yBodyRot = body;
            entity.yBodyRotO = bodyO;
            entity.yHeadRot = head;
            entity.yHeadRotO = headO;
            entity.setXRot(xRot);
            entity.xRotO = xRotO;
            entity.setCustomNameVisible(named);
        }
    }

    /** Na mão ou no ar, jogado por um Guerreiro, o corpo vai deitado. */
    private void draw(T entity, float yaw, float partialTick, com.mojang.blaze3d.vertex.PoseStack pose,
                       net.minecraft.client.renderer.MultiBufferSource buffers, int light) {
        pose.pushPose();
        com.oldstories.client.melee.ClientGrip.tilt(entity,
                net.minecraft.util.Mth.rotLerp(partialTick, entity.yBodyRotO, entity.yBodyRot), partialTick, pose);
        super.render(entity, yaw, partialTick, pose, buffers, light);
        pose.popPose();
    }

    @Override
    public ResourceLocation getTextureLocation(T entity) {
        return textureCache.computeIfAbsent(entity.getTexture(), texture -> {
            ResourceLocation parsed = ResourceLocation.tryParse(texture);
            return parsed == null ? FALLBACK : parsed;
        });
    }
}
