package com.oldstories.fx.client;

import java.util.List;

import com.google.gson.JsonObject;
import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import com.oldstories.fx.FxRandom;

import net.minecraft.client.Camera;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.LightTexture;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.Mth;
import net.minecraft.world.phys.Vec3;

import org.joml.Vector3f;

/**
 * Camada {@code light}: clarão (docs/FORJA_EFEITOS_V2.md, 3.2). Sprite aditivo grande virado para a câmera, a mesma
 * técnica do {@code HaloLayer} dos mobs. Várias luzes somadas "superexpõem" a área (não há bloom sem
 * pós-processamento; com shaders, o pacote faz o bloom em cima).
 *
 * <pre>
 * {"type": "light", "name": "clarao", "from": 0, "to": 12,
 *  "texture": "oldstories:light_glow",     textures/fx/&lt;nome&gt;.png, preto onde é transparente (soma)
 *  "size": [[0, 2], [0.2, 14], [1, 6]],     diâmetro em blocos (× escala), no tempo da camada
 *  "color": [[0, "#ffffff"], [1, "#ff9a40"]], "alpha": [[0, 1], [1, 0]],
 *  "flicker": 0.3,                         intensidade sorteada a cada tick (1 - flicker × sorteio)
 *  "offset": [0, 1, 0], "anchor": "origin",   "strikes": uma luz em cada ponto onde um raio tocou neste tick;
 *                                          "roots": uma em cada ponto de onde um raio saiu (base da nuvem)
 *  "depth": true,                          false: sem teste de profundidade (o chão não corta o quadrado)
 *  "spin": 0.5}                           giro no plano da tela, radianos por tick (a runa do Projétil Arcano)
 * </pre>
 *
 * <p>Opção "reduzir clarões" ({@link FxSettings#reduceFlashes}): alfa limitado a 50% e sem piscar.
 */
final class FxLightLayer extends FxLayer {
    final ResourceLocation texture;
    final FxCurve size;
    final FxColorCurve color;
    final FxCurve alpha;
    final float flicker;
    final Vec3 offset;
    final boolean atStrikes;
    final boolean atRoots;
    final boolean depth;
    final float spin;

    FxLightLayer(JsonObject json, int index) {
        super(json, index);
        this.texture = ResourceLocation.parse(FxJson.string(json, "texture", "oldstories:light_glow"))
                .withPath(path -> "textures/fx/" + path + ".png");
        this.size = FxCurve.parse(json.get("size"), FxCurve.constant(4));
        this.color = FxColorCurve.parse(json.get("color"), FxColorCurve.WHITE);
        this.alpha = FxCurve.parse(json.get("alpha"), FxCurve.ONE);
        this.flicker = Mth.clamp(FxJson.number(json, "flicker", 0), 0F, 1F);
        this.offset = FxJson.vec(json, "offset", Vec3.ZERO);
        String anchor = FxJson.string(json, "anchor", "origin");
        if (!List.of("origin", "strikes", "roots").contains(anchor)) {
            throw new IllegalArgumentException("anchor desconhecido: " + anchor);
        }
        this.atStrikes = anchor.equals("strikes");
        this.atRoots = anchor.equals("roots");
        this.depth = FxJson.bool(json, "depth", true);
        this.spin = FxJson.number(json, "spin", 0);
    }

    @Override
    boolean drawn() {
        return true;
    }

    @Override
    void tick(FxInstance instance, int tick, int late) {
        if (active(tick)) {
            float f = (float) (1 - flicker * FxSettings.flickerScale()
                    * FxRandom.of(instance.tickSeed(), hash, tick).nextDouble());
            instance.state.put(this, f);
        }
    }

    /** Intensidade (alfa × piscar × limite de clarão) no tick do quadro; 0 = apagada. */
    float intensity(FxInstance instance, float tick) {
        if (tick < from || tick > to + 1) {
            return 0;
        }
        float t = Mth.clamp(to > from ? (tick - from) / (to - from) : 0F, 0F, 1F);
        Object f = instance.state.get(this);
        float a = Math.max(0, alpha.at(t)) * (f instanceof Float v ? v : 1F);
        return Math.min(a, FxSettings.flashCap());
    }

    @Override
    void render(FxInstance instance, FxRender ctx) {
        if (instance.inHand()) {
            return;
        }
        float tick = instance.renderTick(ctx.partialTick());
        float a = intensity(instance, tick);
        if (a <= 0.003F) {
            return;
        }
        float t = Mth.clamp(to > from ? (tick - from) / (to - from) : 0F, 0F, 1F);
        float half = size.at(t) * instance.scale / 2;
        if (half <= 0.01F) {
            return;
        }
        float[] rgb = new float[3];
        color.at(t, rgb);
        Minecraft mc = Minecraft.getInstance();
        Camera camera = mc.gameRenderer.getMainCamera();
        if (!atStrikes && !atRoots && instance.attached() != null && instance.attached() == mc.getCameraEntity()
                && mc.options.getCameraType().isFirstPerson()) {
            //  luz presa a quem é a câmera, em primeira pessoa: o quadrado ficaria colado no olho e lavaria a tela
            //  (como o jogo não desenha o próprio corpo); em terceira pessoa e para os outros, aparece
            return;
        }
        Vector3f left = camera.getLeftVector();
        Vector3f up = camera.getUpVector();
        Vec3 l = new Vec3(left.x(), left.y(), left.z()).scale(half);
        Vec3 u = new Vec3(up.x(), up.y(), up.z()).scale(half);
        if (spin != 0) {
            //  gira o quadrado no plano da tela (o mesmo giro da prévia: spin × tick)
            double angle = spin * tick;
            double c = Math.cos(angle);
            double s = Math.sin(angle);
            Vec3 l2 = l.scale(c).add(u.scale(s));
            u = u.scale(c).subtract(l.scale(s));
            l = l2;
        }
        VertexConsumer vc = ctx.buffer(depth ? FxRenderTypes.meshAdditive(texture) : FxRenderTypes.lightNoDepth(texture));
        PoseStack.Pose pose = ctx.pose().last();
        Vec3 o = instance.renderOrigin(ctx.partialTick());
        Vec3 off = instance.toWorldDir(offset.scale(instance.scale));
        if (atStrikes || atRoots) {
            for (Vec3 strike : atRoots ? instance.localRoots() : instance.localStrikes()) {
                quad(vc, pose, ctx.camera(), o.add(instance.toWorldDir(strike)).add(off), l, u, rgb, a);
            }
        } else {
            quad(vc, pose, ctx.camera(), o.add(off), l, u, rgb, a);
        }
    }

    /** A luz em {@code centers} (já em relação à câmera, nos eixos do mundo): os rebites do escudo na mão. */
    void renderAt(FxInstance instance, float partial, List<Vec3> centers, net.minecraft.client.renderer.MultiBufferSource buffers) {
        float tick = instance.renderTick(partial);
        float a = intensity(instance, tick);
        float t = Mth.clamp(to > from ? (tick - from) / (to - from) : 0F, 0F, 1F);
        float half = size.at(t) * instance.scale / 2;
        if (a <= 0.003F || half <= 0.01F) {
            return;
        }
        float[] rgb = new float[3];
        color.at(t, rgb);
        Camera camera = Minecraft.getInstance().gameRenderer.getMainCamera();
        Vector3f left = camera.getLeftVector();
        Vector3f up = camera.getUpVector();
        Vec3 l = new Vec3(left.x(), left.y(), left.z()).scale(half);
        Vec3 u = new Vec3(up.x(), up.y(), up.z()).scale(half);
        VertexConsumer vc = buffers.getBuffer(depth ? FxRenderTypes.meshAdditive(texture) : FxRenderTypes.lightNoDepth(texture));
        PoseStack.Pose pose = new PoseStack().last();
        for (Vec3 c : centers) {
            quad(vc, pose, Vec3.ZERO, c, l, u, rgb, a);
        }
    }

    private static void quad(VertexConsumer vc, PoseStack.Pose pose, Vec3 cam, Vec3 c, Vec3 l, Vec3 u, float[] rgb,
                             float a) {
        Vec3 p = c.subtract(cam);
        corner(vc, pose, p.add(l).add(u), 0, 0, rgb, a);
        corner(vc, pose, p.add(l).subtract(u), 0, 1, rgb, a);
        corner(vc, pose, p.subtract(l).subtract(u), 1, 1, rgb, a);
        corner(vc, pose, p.subtract(l).add(u), 1, 0, rgb, a);
    }

    private static void corner(VertexConsumer vc, PoseStack.Pose pose, Vec3 p, float uu, float vv, float[] rgb,
                               float a) {
        //  soma ONE, ONE (energySwirl): a cor vai multiplicada pela intensidade
        vc.addVertex(pose, (float) p.x, (float) p.y, (float) p.z)
                .setColor(rgb[0] * a, rgb[1] * a, rgb[2] * a, 1F)
                .setUv(uu, vv)
                .setOverlay(OverlayTexture.NO_OVERLAY)
                .setLight(LightTexture.FULL_BRIGHT)
                .setNormal(pose, 0, 1, 0);
    }
}
