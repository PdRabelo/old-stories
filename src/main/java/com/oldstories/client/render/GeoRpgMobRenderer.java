package com.oldstories.client.render;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import com.oldstories.entity.GeoRpgMob;

import net.minecraft.client.renderer.culling.Frustum;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.core.Direction;
import net.minecraft.world.phys.Vec3;
import org.joml.Matrix3f;
import org.joml.Matrix4f;
import org.joml.Vector3f;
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
        super.render(entity, entityYaw, partialTick, poseStack, bufferSource, packedLight);
        MobBeamRenderer.render(entity, partialTick, poseStack, bufferSource);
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
