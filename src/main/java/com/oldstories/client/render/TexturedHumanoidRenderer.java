package com.oldstories.client.render;

import java.util.HashMap;
import java.util.Map;

import com.oldstories.entity.TexturedHumanoid;

import net.minecraft.client.model.HumanoidModel;
import net.minecraft.client.model.PlayerModel;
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
    private final Map<String, ResourceLocation> textureCache = new HashMap<>();

    public TexturedHumanoidRenderer(EntityRendererProvider.Context context) {
        // Modelo de jogador (largo): desenha a camada de fora (chapéu, capa, manga, bolsa) e não espelha o braço esquerdo.
        // Só é seguro porque nenhum NPC aponta mais para textura de zumbi.
        super(context, new PlayerModel<>(context.bakeLayer(ModelLayers.PLAYER), false), 0.5F);
    }

    /** Na mão ou no ar, jogado por um Guerreiro, o corpo vai deitado. */
    @Override
    public void render(T entity, float yaw, float partialTick, com.mojang.blaze3d.vertex.PoseStack pose,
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
