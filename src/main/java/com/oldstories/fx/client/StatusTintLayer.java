package com.oldstories.fx.client;

import org.joml.Matrix4f;
import org.joml.Vector3f;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import com.oldstories.effect.StatusVisuals;
import com.oldstories.registry.ModAttachments;

import net.minecraft.client.model.EntityModel;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.entity.EntityRenderer;
import net.minecraft.client.renderer.entity.LivingEntityRenderer;
import net.minecraft.client.renderer.entity.RenderLayerParent;
import net.minecraft.client.renderer.entity.layers.RenderLayer;
import net.minecraft.client.resources.PlayerSkin;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.neoforged.neoforge.client.event.EntityRenderersEvent;

/**
 * Tinta de status no corpo (docs/FORJA_EFEITOS_V2.md, seção 7; {@link StatusFxDefinitions}): o modelo da entidade
 * desenhado de novo com a textura dela, multiplicada pela cor do status, em {@code entityTranslucent} e com o alfa
 * por altura (pernas sujas de lama). Entra em todo renderizador de criatura e de jogador
 * ({@code EntityRenderersEvent.AddLayers}).
 *
 * <p><b>Altura sem a câmera</b>: os vértices chegam já transformados; a altura de cada um sai da inversa da pose da
 * raiz do modelo (o {@code LivingEntityRenderer} vira o eixo y e põe os pés em y = 1,501), então vale também no
 * inventário e com o corpo deitado (as pernas continuam sendo as pernas). A escala própria de alguns
 * renderizadores (limo, zumbi gigante) não entra: a faixa sai um pouco fora nesses.
 *
 * <p><b>Custo</b> (o "verificar" da seção 7): um modelo a mais por status com tinta, só em quem tem o status; o
 * mesmo de uma camada de armadura.
 */
public final class StatusTintLayer<T extends LivingEntity, M extends EntityModel<T>> extends RenderLayer<T, M> {
    /** Status que terminou há pouco: a renovação do servidor pode chegar até 1 s depois (StatusVisualEvents). */
    static final int GRACE_TICKS = 40;

    public StatusTintLayer(RenderLayerParent<T, M> parent) {
        super(parent);
    }

    @SuppressWarnings({"unchecked", "rawtypes"})
    public static void register(EntityRenderersEvent.AddLayers event) {
        for (EntityType<?> type : event.getEntityTypes()) {
            EntityRenderer<?> renderer = event.getRenderer((EntityType) type);
            if (renderer instanceof LivingEntityRenderer living) {
                living.addLayer(new StatusTintLayer(living));
            }
        }
        for (PlayerSkin.Model skin : event.getSkins()) {
            EntityRenderer<?> renderer = event.getSkin(skin);
            if (renderer instanceof LivingEntityRenderer living) {
                living.addLayer(new StatusTintLayer(living));
            }
        }
    }

    @Override
    public void render(PoseStack poseStack, MultiBufferSource buffer, int packedLight, T entity, float limbSwing,
                       float limbSwingAmount, float partialTick, float ageInTicks, float netHeadYaw, float headPitch) {
        if (entity.isInvisible()) {
            return;
        }
        StatusVisuals visuals = entity.getExistingData(ModAttachments.STATUS_VISUALS).orElse(null);
        if (visuals == null || visuals.isEmpty()) {
            return;
        }
        long now = entity.level().getGameTime() - GRACE_TICKS;
        int overlay = LivingEntityRenderer.getOverlayCoords(entity, 0F);
        float height = entity.getBbHeight() / Math.max(0.05F, entity.getScale());
        for (StatusVisuals.Entry entry : visuals.entries()) {
            StatusFxDefinitions.StatusFx def = StatusFxDefinitions.get(entry.id());
            if (def == null || def.tint() == null || !visuals.has(entry.id(), now)) {
                continue;
            }
            VertexConsumer base = buffer.getBuffer(RenderType.entityTranslucent(getTextureLocation(entity)));
            Matrix4f inverse = new Matrix4f(poseStack.last().pose()).invert();
            getParentModel().renderToBuffer(poseStack, new Tinted(base, inverse, height, def.tint()), packedLight,
                    overlay, -1);
        }
    }

    /**
     * Repassa os vértices trocando a cor pela do status, com o alfa pela altura do vértice no modelo. O modelo
     * manda cada vértice pelo caminho padrão do {@link VertexConsumer} (posição, depois cor...), então guardar a
     * altura no {@code addVertex} e usá-la no {@code setColor} seguinte basta.
     */
    private static final class Tinted implements VertexConsumer {
        private final VertexConsumer out;
        private final Matrix4f inverse;
        private final float height;
        private final StatusFxDefinitions.Tint tint;
        private final Vector3f tmp = new Vector3f();
        private float weight = 1F;

        Tinted(VertexConsumer out, Matrix4f inverse, float height, StatusFxDefinitions.Tint tint) {
            this.out = out;
            this.inverse = inverse;
            this.height = height;
            this.tint = tint;
        }

        @Override
        public VertexConsumer addVertex(float x, float y, float z) {
            inverse.transformPosition(x, y, z, tmp);
            //  espaço do modelo: y para baixo, pés em 1,501
            float h = (1.501F - tmp.y) / height;
            float f = Math.max(0F, Math.min(1F, (h - tint.below()) / tint.fade()));
            weight = 1F - f * f * (3 - 2 * f);
            out.addVertex(x, y, z);
            return this;
        }

        @Override
        public VertexConsumer setColor(int red, int green, int blue, int alpha) {
            out.setColor((int) (red * tint.r()), (int) (green * tint.g()), (int) (blue * tint.b()),
                    (int) (alpha * tint.alpha() * weight));
            return this;
        }

        @Override
        public VertexConsumer setUv(float u, float v) {
            out.setUv(u, v);
            return this;
        }

        @Override
        public VertexConsumer setUv1(int u, int v) {
            out.setUv1(u, v);
            return this;
        }

        @Override
        public VertexConsumer setUv2(int u, int v) {
            out.setUv2(u, v);
            return this;
        }

        @Override
        public VertexConsumer setNormal(float normalX, float normalY, float normalZ) {
            out.setNormal(normalX, normalY, normalZ);
            return this;
        }
    }
}
