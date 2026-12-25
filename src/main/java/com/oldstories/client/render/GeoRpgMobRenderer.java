package com.oldstories.client.render;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import com.oldstories.entity.GeoRpgMob;

import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.culling.Frustum;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.core.Direction;
import net.minecraft.world.phys.Vec3;
import org.joml.Matrix3f;
import org.joml.Matrix4f;
import org.joml.Vector3f;
import software.bernie.geckolib.cache.object.GeoBone;
import software.bernie.geckolib.cache.object.GeoCube;
import software.bernie.geckolib.cache.object.GeoQuad;
import software.bernie.geckolib.renderer.GeoEntityRenderer;
import software.bernie.geckolib.util.RenderUtil;

/**
 * Renderiza mobs com modelo GeckoLib. A escala (atributo do JSON) o GeckoLib já aplica;
 * a sombra acompanha a largura da hitbox.
 *
 * Há uma instância só deste renderer para todos os mobs GeckoLib, então o render_scale de cada mob
 * (modelo autorado com k texels por pixel) é posto em scaleWidth/scaleHeight a cada quadro, antes do
 * super. O GeckoLib aplica em scaleModelForRender, em volta do pé (a origem dele já é o pé), e pula
 * quando isReRender — por isso a camada de brilho não escala duas vezes. A hitbox não muda.
 */
public class GeoRpgMobRenderer extends GeoEntityRenderer<GeoRpgMob> {
    /** Ligado pela camada de brilho, que desenha COM culling: lá as duas faces do card são necessárias. */
    boolean drawBothCardFaces = false;

    public GeoRpgMobRenderer(EntityRendererProvider.Context context) {
        super(context, new GeoRpgMobModel());
        this.shadowRadius = 0.5F;
        addRenderLayer(new StoneSkinLayer(this));
        addRenderLayer(new com.oldstories.fx.client.GeoStatusTintLayer(this));   // antes do brilho: o olho segue aceso
        addRenderLayer(new OptionalGlowLayer(this));
        addRenderLayer(new HaloLayer(this));
    }

    @Override
    public void render(GeoRpgMob entity, float entityYaw, float partialTick,
                       com.mojang.blaze3d.vertex.PoseStack poseStack,
                       net.minecraft.client.renderer.MultiBufferSource bufferSource, int packedLight) {
        this.shadowRadius = entity.getBbWidth() * 0.6F;
        float renderScale = entity.getRenderScale();
        this.scaleWidth = renderScale;
        this.scaleHeight = renderScale;
        feetPose.set(poseStack.last().pose());
        skin = BodySkin.begin(entity.getId(), feetPose);
        try {
            poseStack.pushPose();
            com.oldstories.client.melee.ClientGrip.tilt(entity,
                    net.minecraft.util.Mth.rotLerp(partialTick, entity.yBodyRotO, entity.yBodyRot), partialTick, poseStack);
            super.render(entity, entityYaw, partialTick, poseStack, bufferSource, packedLight);
            poseStack.popPose();
        } finally {
            if (skin != null) {
                skin.end();
                skin = null;
            }
        }
        MobBeamRenderer.render(entity, partialTick, poseStack, bufferSource);
    }

    /** A pose no começo do desenho deste mob: origem nos pés, em blocos. */
    private final Matrix4f feetPose = new Matrix4f();

    public Matrix4f feetPose() {
        return feetPose;
    }

    /** Coleta de pontos da pele neste quadro (forma `body` dos efeitos), ou null; só na passada base. */
    private BodySkin.Pool skin;
    private boolean skinPass;

    /** Dentro da subárvore translúcida (kit de chefe): os filhos herdam o tipo e a cor. */
    private boolean inTranslucent = false;

    /**
     * Kit de chefe ("boss.translucent"): o osso cujo nome começa com o prefixo e todos os filhos dele (a sombra do
     * campeão) saem translúcidos, com o alfa do JSON. Só na passada base; as camadas (brilho, auréola) seguem iguais.
     */
    @Override
    public void renderRecursively(PoseStack poseStack, GeoRpgMob animatable, GeoBone bone, RenderType renderType,
                                  MultiBufferSource bufferSource, VertexConsumer buffer, boolean isReRender,
                                  float partialTick, int packedLight, int packedOverlay, int colour) {
        // efeito V2 preso a este osso (R5): liga a conta das matrizes e guarda a desta entidade depois de desenhar
        boolean anchor = !isReRender && BoneAnchors.wants(animatable.getId(), bone.getName());
        if (anchor && !bone.isTrackingMatrices()) {
            bone.setTrackingMatrices(true);
        }
        skinPass = !isReRender;
        try {
            renderBone(poseStack, animatable, bone, renderType, bufferSource, buffer, isReRender, partialTick,
                    packedLight, packedOverlay, colour);
        } finally {
            if (anchor) {
                BoneAnchors.capture(animatable.getId(), bone);
            }
        }
    }

    private void renderBone(PoseStack poseStack, GeoRpgMob animatable, GeoBone bone, RenderType renderType,
                            MultiBufferSource bufferSource, VertexConsumer buffer, boolean isReRender,
                            float partialTick, int packedLight, int packedOverlay, int colour) {
        if (!isReRender && !inTranslucent) {
            String spec = animatable.getTranslucentSpec();
            int bar = spec.indexOf('|');
            if (bar > 0 && bone.getName().startsWith(spec.substring(0, bar))) {
                float alpha;
                try {
                    alpha = Float.parseFloat(spec.substring(bar + 1));
                } catch (NumberFormatException e) {
                    alpha = 0.55F;
                }
                int a = Math.round(Math.max(0F, Math.min(1F, alpha)) * ((colour >>> 24) & 0xFF));
                RenderType translucent = RenderType.entityTranslucent(getTextureLocation(animatable));
                inTranslucent = true;
                try {
                    super.renderRecursively(poseStack, animatable, bone, translucent, bufferSource,
                            bufferSource.getBuffer(translucent), false, partialTick, packedLight, packedOverlay,
                            (a << 24) | (colour & 0xFFFFFF));
                } finally {
                    inTranslucent = false;
                }
                // o resto do modelo volta para o buffer de antes (getBuffer trocou o lote ativo)
                bufferSource.getBuffer(renderType);
                return;
            }
        }
        super.renderRecursively(poseStack, animatable, bone, renderType, bufferSource, buffer, isReRender,
                partialTick, packedLight, packedOverlay, colour);
    }

    /** Com um raio na tela o mob é desenhado mesmo fora da visão: a ponta pode estar na frente da câmera. */
    @Override
    public boolean shouldRender(GeoRpgMob entity, Frustum frustum, double cameraX, double cameraY, double cameraZ) {
        return super.shouldRender(entity, frustum, cameraX, cameraY, cameraZ) || MobBeamRenderer.hasBeams(entity);
    }

    /**
     * Igual ao do GeckoLib, menos uma coisa: num card (cubo de espessura zero, usado em pétala, pelo, membrana)
     * o UV de caixa gera as duas faces opostas no MESMO plano, e como o mob é desenhado sem culling as duas
     * disputam cada pixel (z-fighting: o plano pisca e fica listrado ao mexer a câmera, pior ainda com a
     * camada de brilho por cima). Aqui só uma das duas é desenhada; sem culling ela já aparece dos dois lados,
     * e o GeckoLib (fixInvertedFlatCube) dá a ela a mesma normal vista de qualquer lado. A camada de brilho
     * (OptionalGlowLayer) desenha com culling, então lá as duas faces voltam (drawBothCardFaces).
     */
    @Override
    public void renderCube(PoseStack poseStack, GeoCube cube, VertexConsumer buffer, int packedLight,
                           int packedOverlay, int colour) {
        RenderUtil.translateToPivotPoint(poseStack, cube);
        RenderUtil.rotateMatrixAroundCube(poseStack, cube);
        RenderUtil.translateAwayFromPivotPoint(poseStack, cube);

        Matrix3f normalisedPoseState = poseStack.last().normal();
        Matrix4f poseState = new Matrix4f(poseStack.last().pose());
        Direction twin = drawBothCardFaces ? null : flatTwin(cube.size());

        for (GeoQuad quad : cube.quads()) {
            if (quad == null || quad.direction() == twin)
                continue;

            Vector3f normal = normalisedPoseState.transform(new Vector3f(quad.normal()));

            if (skin != null && skinPass) {
                skin.quad(quad, poseState);
            }
            RenderUtil.fixInvertedFlatCube(cube, normal);
            createVerticesOfQuad(quad, poseState, normal, buffer, packedLight, packedOverlay, colour);
        }
    }

    /** A face que sobra num card (coincide com a oposta), ou null num cubo com volume. */
    private static Direction flatTwin(Vec3 size) {
        if (size.z == 0) return Direction.SOUTH;
        if (size.x == 0) return Direction.WEST;
        if (size.y == 0) return Direction.DOWN;
        return null;
    }
}
