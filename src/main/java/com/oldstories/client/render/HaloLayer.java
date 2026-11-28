package com.oldstories.client.render;

import java.io.Reader;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;

import org.jetbrains.annotations.Nullable;
import org.joml.Matrix4f;
import org.joml.Vector3f;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import com.oldstories.OldStories;
import com.oldstories.entity.GeoRpgMob;

import net.minecraft.client.Camera;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.LightTexture;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.Mth;
import net.minecraft.server.packs.resources.Resource;
import software.bernie.geckolib.cache.object.BakedGeoModel;
import software.bernie.geckolib.cache.object.GeoBone;
import software.bernie.geckolib.renderer.GeoRenderer;
import software.bernie.geckolib.renderer.layer.GeoRenderLayer;

/**
 * Brilho de verdade dos mobs GeckoLib: luz suave (sprite aditivo virado para a câmera) em volta de ossos,
 * em cima do que a textura e a máscara de brilho já mostram. Os halos moram num arquivo ao lado da
 * textura, "&lt;textura&gt;_halo.json" (gerado pela forja de arte, {@code Model.halo()}); mob sem o arquivo
 * não ganha nada. Formato:
 *
 * <pre>
 * { "halos": [ { "bone": "core", "offset": [0, 0, 0], "radius": 34, "color": [255, 205, 100],
 *                "alpha": 0.5, "pulse": 0.15, "period": 2.4, "toward_camera": 10 } ] }
 * </pre>
 *
 * <ul>
 * <li>bone: osso do modelo ao qual o halo fica preso (acompanha a animação e a escala do mob);</li>
 * <li>offset e radius: em pixels do ARQUIVO do modelo (o mesmo espaço da geometria), a partir do pivô do
 *     osso; radius é a meia-largura do sprite;</li>
 * <li>color: 0 a 255; alpha: intensidade de pico (aditivo: 0,2 fraco, 0,6 forte), multiplicada na cor;</li>
 * <li>pulse e period: oscilação relativa do alpha e sua duração em segundos;</li>
 * <li>toward_camera: empurra o sprite para o observador, para a geometria na frente do osso não cortar a luz.</li>
 * </ul>
 *
 * Como funciona: a cada osso {@code renderForBone} guarda onde cada halo ficou (a pilha de matrizes já traz a
 * pose animada do osso); no fim do modelo, {@code render} desenha todos de uma vez. Desenhar no fim, e não
 * osso a osso, evita que os ossos desenhados depois pintem por cima da luz (o buffer aditivo não escreve
 * profundidade).
 */
public class HaloLayer extends GeoRenderLayer<GeoRpgMob> {
    private static final ResourceLocation SPRITE =
            ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "textures/fx/soft_glow.png");

    /** textura do mob -> osso -> halos. Vazio (não nulo) quando o mob não tem arquivo. */
    private static final Map<ResourceLocation, Map<String, List<Halo>>> CACHE = new HashMap<>();

    private record Halo(float ox, float oy, float oz, float radius, int r, int g, int b, float alpha,
                        float pulse, float period, float towardCamera) {}

    /** Um halo já posicionado neste quadro: centro em coordenadas de mundo relativas à câmera. */
    private record Placed(Halo halo, Vector3f center, float scale) {}

    private final List<Placed> placed = new ArrayList<>();

    public HaloLayer(GeoRenderer<GeoRpgMob> renderer) {
        super(renderer);
    }

    /** Chamado quando os recursos recarregam (F3+T), para reler os arquivos de halo. */
    public static void clearCache() {
        CACHE.clear();
    }

    @Override
    public void preRender(PoseStack poseStack, GeoRpgMob animatable, BakedGeoModel bakedModel,
                          @Nullable RenderType renderType, MultiBufferSource bufferSource,
                          @Nullable VertexConsumer buffer, float partialTick, int packedLight, int packedOverlay) {
        placed.clear();
    }

    @Override
    public void renderForBone(PoseStack poseStack, GeoRpgMob animatable, GeoBone bone, RenderType renderType,
                              MultiBufferSource bufferSource, VertexConsumer buffer, float partialTick,
                              int packedLight, int packedOverlay) {
        List<Halo> halos = halosOf(animatable).get(bone.getName());
        if (halos == null) {
            return;
        }
        Matrix4f pose = poseStack.last().pose();
        // Escala do mob no mundo (render_scale x atributo de escala x o que mais estiver na pilha).
        float scale = pose.transformDirection(new Vector3f(1, 0, 0)).length();
        for (Halo h : halos) {
            // Na pilha, a origem é a do modelo e a pose do osso já está aplicada; a posição do pivô vem do osso.
            Vector3f p = new Vector3f((bone.getPivotX() + h.ox) / 16F, (bone.getPivotY() + h.oy) / 16F,
                    (bone.getPivotZ() + h.oz) / 16F);
            pose.transformPosition(p);
            placed.add(new Placed(h, p, scale));
        }
    }

    @Override
    public void render(PoseStack poseStack, GeoRpgMob animatable, BakedGeoModel bakedModel,
                       @Nullable RenderType renderType, MultiBufferSource bufferSource,
                       @Nullable VertexConsumer buffer, float partialTick, int packedLight, int packedOverlay) {
        if (placed.isEmpty() || buffer == null || animatable.deathTime > 0) {
            placed.clear();
            return;
        }
        Camera camera = Minecraft.getInstance().gameRenderer.getMainCamera();
        Vector3f left = camera.getLeftVector();
        Vector3f up = camera.getUpVector();
        Vector3f look = camera.getLookVector();
        float time = animatable.tickCount + partialTick;
        VertexConsumer out = bufferSource.getBuffer(RenderType.eyes(SPRITE));
        for (Placed pl : placed) {
            Halo h = pl.halo();
            float wave = h.period > 0 ? Mth.sin(Mth.TWO_PI * time / (h.period * 20F)) : 0F;
            // Estátua de pedra: a auréola acende junto com a pedra se soltando.
            float alpha = Mth.clamp(h.alpha * (1F + h.pulse * wave) * (1F - animatable.getStoneFactor()), 0F, 1F);
            if (alpha <= 0.002F) {
                continue;
            }
            float half = h.radius / 16F * pl.scale();
            float push = h.towardCamera / 16F * pl.scale();
            float cx = pl.center().x - look.x * push;
            float cy = pl.center().y - look.y * push;
            float cz = pl.center().z - look.z * push;
            // "left" aponta para a esquerda da câmera: o canto esquerdo é centro + left, o direito centro - left.
            // O sprite é um degradê em RGB (preto fora) e o buffer é aditivo: a intensidade vai na COR, e o alfa
            // fica cheio. Assim o resultado não depende de como o tipo de render trata o alfa da textura.
            quad(out, cx, cy, cz, left, up, half, Math.round(h.r * alpha), Math.round(h.g * alpha),
                    Math.round(h.b * alpha), 255);
        }
        placed.clear();
    }

    private static void quad(VertexConsumer out, float cx, float cy, float cz, Vector3f left, Vector3f up,
                             float half, int r, int g, int b, int a) {
        vertex(out, cx + (left.x + up.x) * half, cy + (left.y + up.y) * half, cz + (left.z + up.z) * half, 0F, 0F, r, g, b, a);
        vertex(out, cx + (left.x - up.x) * half, cy + (left.y - up.y) * half, cz + (left.z - up.z) * half, 0F, 1F, r, g, b, a);
        vertex(out, cx + (-left.x - up.x) * half, cy + (-left.y - up.y) * half, cz + (-left.z - up.z) * half, 1F, 1F, r, g, b, a);
        vertex(out, cx + (-left.x + up.x) * half, cy + (-left.y + up.y) * half, cz + (-left.z + up.z) * half, 1F, 0F, r, g, b, a);
    }

    private static void vertex(VertexConsumer out, float x, float y, float z, float u, float v,
                               int r, int g, int b, int a) {
        out.addVertex(x, y, z).setColor(r, g, b, a).setUv(u, v).setOverlay(OverlayTexture.NO_OVERLAY)
                .setLight(LightTexture.FULL_BRIGHT).setNormal(0F, 1F, 0F);
    }

    // ------------------------------------------------------------------ arquivo de halos

    private Map<String, List<Halo>> halosOf(GeoRpgMob mob) {
        return CACHE.computeIfAbsent(getTextureResource(mob), HaloLayer::load);
    }

    private static Map<String, List<Halo>> load(ResourceLocation texture) {
        Map<String, List<Halo>> out = new HashMap<>();
        ResourceLocation file = ResourceLocation.fromNamespaceAndPath(texture.getNamespace(),
                texture.getPath().replace(".png", "_halo.json"));
        Optional<Resource> resource = Minecraft.getInstance().getResourceManager().getResource(file);
        if (resource.isEmpty()) {
            return out;
        }
        try (Reader reader = resource.get().openAsReader()) {
            JsonArray list = JsonParser.parseReader(reader).getAsJsonObject().getAsJsonArray("halos");
            for (JsonElement element : list) {
                JsonObject o = element.getAsJsonObject();
                JsonArray offset = o.has("offset") ? o.getAsJsonArray("offset") : new JsonArray();
                JsonArray color = o.has("color") ? o.getAsJsonArray("color") : new JsonArray();
                Halo halo = new Halo(
                        num(offset, 0, 0F), num(offset, 1, 0F), num(offset, 2, 0F),
                        o.has("radius") ? o.get("radius").getAsFloat() : 8F,
                        (int) num(color, 0, 255F), (int) num(color, 1, 255F), (int) num(color, 2, 255F),
                        o.has("alpha") ? o.get("alpha").getAsFloat() : 0.5F,
                        o.has("pulse") ? o.get("pulse").getAsFloat() : 0F,
                        o.has("period") ? o.get("period").getAsFloat() : 2F,
                        o.has("toward_camera") ? o.get("toward_camera").getAsFloat() : 0F);
                out.computeIfAbsent(o.get("bone").getAsString(), k -> new ArrayList<>()).add(halo);
            }
        } catch (Exception e) {
            OldStories.LOGGER.warn("Arquivo de halo inválido: {} ({})", file, e.toString());
        }
        return out;
    }

    private static float num(JsonArray array, int index, float fallback) {
        return index < array.size() ? array.get(index).getAsFloat() : fallback;
    }
}
