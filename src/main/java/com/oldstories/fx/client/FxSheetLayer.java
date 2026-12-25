package com.oldstories.fx.client;

import java.util.List;

import com.google.gson.JsonObject;
import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;

import net.minecraft.client.renderer.LevelRenderer;
import net.minecraft.client.renderer.LightTexture;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.core.BlockPos;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.Mth;
import net.minecraft.world.phys.Vec3;

/**
 * Camada {@code sheet}: uma folha fina ao longo de um caminho, girada em volta dele para olhar a câmera (a Linha de Ley).
 *
 * <pre>
 * {"type": "sheet", "from": 0, "to": 8, "plane": "face", "texture": "oldstories:ley_edge", "blend": "additive",
 *  "width": 0.4, "taper": [[0, 0], [0.5, 1], [1, 0]], "span": {"from": 0, "to": [[0, 0], [0.2, 1]], "soft": 0.1},
 *  "tile": 4, "scroll": [0, 0], "off": 0, "along": 0, "lift": 0, "color": "#ffffff", "alpha": 1}
 * </pre>
 * <ul>
 *   <li><b>Caminho</b>: o que o cliente dá quadro a quadro ({@link FxInstance#setPath}, o risco enquanto é feito) ou os pontos
 *       ({@code sources}) do pacote. Sem nenhum dos dois, a reta pela frente do efeito, com a origem no meio e meio raio para
 *       cada lado.</li>
 *   <li>Largura = {@code width} (curva no tempo, blocos) × {@code taper} (curva ao longo da linha, em volta de {@code pivot});
 *       {@code off} afasta a folha para o lado, como a câmera a vê, {@code along} a escorrega pela linha e {@code lift} a ergue.</li>
 *   <li>{@code span}: o trecho aceso, em fração da linha por comprimento andado.</li>
 *   <li>Textura: x ao longo da linha (esticada uma vez, ou a cada {@code tile} blocos), y do alto para a base.</li>
 *   <li>Só {@code "plane": "face"}: os outros planos do {@code sim.py} são só da prévia.</li>
 * </ul>
 * Espelho da conta em {@code art/forge/fx/v2/sim.py} ({@code SheetLayer._follow} e {@code _skin}).
 */
final class FxSheetLayer extends FxLayer {
    private static final int SEGMENTS = 48;
    /** Não encosta na borda da textura, que se repete. */
    private static final float EDGE = 1.0E-4F;

    final FxCurve radius;
    final FxCurve width;
    final FxCurve taper;
    final float pivot;
    final FxCurve lift;
    final FxCurve side;
    final FxCurve along;
    final FxCurve off;
    final Vec3 offset;
    final FxCurve spanFrom;
    final FxCurve spanTo;
    final float soft;
    final ResourceLocation texture;
    final float tile;
    final float scrollU;
    final float scrollV;
    final boolean additive;
    final boolean bright;
    final FxColorCurve color;
    final FxCurve alpha;

    FxSheetLayer(JsonObject json, int index) {
        super(json, index);
        String plane = FxJson.string(json, "plane", "stand");
        if (!plane.equals("face")) {
            throw new IllegalArgumentException("folha: o jogo só desenha \"plane\": \"face\", veio \"" + plane + "\"");
        }
        this.radius = FxCurve.parse(json.get("radius"), FxCurve.ONE);
        this.width = FxCurve.parse(json.get("width"), FxCurve.ONE);
        this.taper = FxCurve.parse(json.get("taper"), FxCurve.ONE);
        this.pivot = FxJson.number(json, "pivot", 0.5F);
        this.lift = FxCurve.parse(json.get("lift"), FxCurve.ZERO);
        this.side = FxCurve.parse(json.get("side"), FxCurve.ZERO);
        this.along = FxCurve.parse(json.get("along"), FxCurve.ZERO);
        this.off = FxCurve.parse(json.get("off"), FxCurve.ZERO);
        this.offset = FxJson.vec(json, "offset", Vec3.ZERO);
        JsonObject span = FxJson.object(json, "span");
        this.spanFrom = span == null ? FxCurve.ZERO : FxCurve.parse(span.get("from"), FxCurve.ZERO);
        this.spanTo = span == null ? FxCurve.ONE : FxCurve.parse(span.get("to"), FxCurve.ONE);
        this.soft = Math.max(1.0E-3F, span == null ? 0.02F : FxJson.number(span, "soft", 0.02F));
        String tex = FxJson.string(json, "texture", "");
        if (tex.isEmpty()) {
            throw new IllegalArgumentException("folha sem \"texture\"");
        }
        this.texture = ResourceLocation.parse(tex).withPath(path -> "textures/fx/" + path + ".png");
        this.tile = Math.max(0F, FxJson.number(json, "tile", 0F));
        var sc = json.getAsJsonArray("scroll");
        this.scrollU = sc == null ? 0F : sc.get(0).getAsFloat();
        this.scrollV = sc == null ? 0F : sc.get(1).getAsFloat();
        String blend = FxJson.string(json, "blend", "translucent");
        if (!List.of("translucent", "additive").contains(blend)) {
            throw new IllegalArgumentException("blend desconhecido: " + blend);
        }
        this.additive = blend.equals("additive");
        this.bright = FxJson.bool(json, "bright", additive);
        this.color = FxColorCurve.parse(json.get("color"), FxColorCurve.WHITE);
        this.alpha = FxCurve.parse(json.get("alpha"), FxCurve.ONE);
    }

    @Override
    boolean drawn() {
        return true;
    }

    @Override
    void tick(FxInstance instance, int tick, int late) {
    }

    @Override
    void render(FxInstance instance, FxRender ctx) {
        float tick = instance.renderTick(ctx.partialTick());
        if (tick < from || tick > to + 1) {
            return;
        }
        float t = Mth.clamp(to > from ? (tick - from) / (to - from) : 0F, 0F, 1F);
        float a = Mth.clamp(alpha.at(t), 0F, 1F);
        float w = width.at(t);
        if (a <= 0.003F || w <= 1.0E-4F) {
            return;
        }
        Vec3 cam = ctx.camera();
        List<Vec3> path = instance.path();
        boolean line = path == null;
        if (line) {
            double reach = instance.def.radius * instance.scale * radius.at(t);
            Vec3 o = instance.renderOrigin(ctx.partialTick());
            path = List.of(o.add(instance.toWorldDir(new Vec3(-reach, 0, 0))), o.add(instance.toWorldDir(new Vec3(reach, 0, 0))));
        } else if (path.size() < 2) {
            return;
        }
        double[] run = new double[path.size()];
        for (int i = 1; i < run.length; i++) {
            run[i] = run[i - 1] + path.get(i).distanceTo(path.get(i - 1));
        }
        double length = run[run.length - 1];
        if (length < 1.0E-4) {
            return;
        }
        int n = SEGMENTS + 1;
        Vec3[] c = new Vec3[n];
        double slide = along.at(t);
        int seg = 1;
        for (int i = 0; i < n; i++) {
            double s = Mth.clamp(i / (double) SEGMENTS * length + slide, 0.0, length);
            while (seg < run.length - 1 && run[seg] < s) {
                seg++;
            }
            double d = run[seg] - run[seg - 1];
            c[i] = path.get(seg - 1).lerp(path.get(seg), d < 1.0E-9 ? 1.0 : (s - run[seg - 1]) / d);
        }
        Vec3 shift = instance.toWorldDir(offset.add(0, lift.at(t), side.at(t)));
        float sideways = off.at(t);
        //  tangente alisada: o risco da mão treme
        Vec3[] tan = new Vec3[n];
        for (int i = 0; i < n; i++) {
            int i0 = Math.max(0, i - 1);
            int i1 = Math.min(n - 1, i + 1);
            tan[i] = c[i1].subtract(c[i0]).scale(1.0 / (i1 - i0));
        }
        int smooth = Math.max(1, n / 24);
        Vec3[] low = new Vec3[n];
        Vec3[] high = new Vec3[n];
        float[] rowA = new float[n];
        float from = spanFrom.at(t);
        float to = spanTo.at(t);
        Vec3 last = new Vec3(0, 1, 0);
        for (int i = 0; i < n; i++) {
            Vec3 sum = Vec3.ZERO;
            for (int k = -smooth; k <= smooth; k++) {
                sum = sum.add(tan[Mth.clamp(i + k, 0, n - 1)]);
            }
            Vec3 d = sum.cross(cam.subtract(c[i]));
            d = d.lengthSqr() < 1.0E-12 ? last : d.normalize();
            if (line && d.y < 0) {
                d = d.scale(-1);
            }
            last = d;
            float u = i / (float) SEGMENTS;
            double tap = taper.at(u);
            Vec3 at = c[i].add(shift).add(d.scale(sideways));
            //  "pivot": de onde ela afina (0 = base, 0,5 = meio)
            low[i] = at.add(d.scale(w * (pivot * (1 - tap) - 0.5)));
            high[i] = at.add(d.scale(w * (pivot + (1 - pivot) * tap - 0.5)));
            rowA[i] = a * Mth.clamp((u - from) / soft + 1, 0F, 1F) * Mth.clamp((to - u) / soft + 1, 0F, 1F);
        }
        float[] rgb = new float[3];
        color.at(t, rgb);
        double clock = instance.renderClock(ctx.partialTick());
        float su = (float) (scrollU * clock - Math.floor(scrollU * clock));
        float sv = (float) (scrollV * clock - Math.floor(scrollV * clock));
        float stretch = tile > 0 ? (float) (length / tile) : 1F - 2 * EDGE;
        int light = bright || additive ? LightTexture.FULL_BRIGHT
                : LevelRenderer.getLightColor(instance.level, BlockPos.containing(c[n / 2]));
        RenderType type = additive ? FxRenderTypes.meshAdditive(texture) : FxRenderTypes.meshTranslucent(texture);
        VertexConsumer vc = ctx.buffer(type);
        PoseStack.Pose pose = ctx.pose().last();
        for (int i = 0; i < SEGMENTS; i++) {
            if (rowA[i] + rowA[i + 1] <= 0.002F) {
                continue;
            }
            float u0 = EDGE + i / (float) SEGMENTS * stretch + su;
            float u1 = EDGE + (i + 1) / (float) SEGMENTS * stretch + su;
            emit(vc, pose, cam, low[i], u0, 1F - EDGE + sv, rgb, rowA[i], light);
            emit(vc, pose, cam, low[i + 1], u1, 1F - EDGE + sv, rgb, rowA[i + 1], light);
            emit(vc, pose, cam, high[i + 1], u1, EDGE + sv, rgb, rowA[i + 1], light);
            emit(vc, pose, cam, high[i], u0, EDGE + sv, rgb, rowA[i], light);
        }
    }

    private void emit(VertexConsumer vc, PoseStack.Pose pose, Vec3 cam, Vec3 p, float u, float v, float[] rgb, float a, int light) {
        VertexConsumer c = vc.addVertex(pose, (float) (p.x - cam.x), (float) (p.y - cam.y), (float) (p.z - cam.z));
        if (additive) {
            c.setColor(rgb[0] * a, rgb[1] * a, rgb[2] * a, 1F);
        } else {
            c.setColor(rgb[0], rgb[1], rgb[2], a);
        }
        c.setUv(u, v).setOverlay(OverlayTexture.NO_OVERLAY).setLight(light).setNormal(pose, 0F, 1F, 0F);
    }
}
