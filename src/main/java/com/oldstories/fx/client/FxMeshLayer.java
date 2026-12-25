package com.oldstories.fx.client;

import java.util.List;

import com.google.gson.JsonArray;
import com.google.gson.JsonObject;
import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import com.oldstories.fx.FxRandom;

import net.minecraft.client.renderer.LevelRenderer;
import net.minecraft.client.renderer.LightTexture;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.core.BlockPos;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.Mth;
import net.minecraft.world.phys.Vec3;

/**
 * Camada {@code mesh}: geometria procedural texturizada (docs/FORJA_EFEITOS_V2.md, 3.2). O funil do furacão.
 *
 * <pre>
 * {"type": "mesh", "name": "funil", "from": 0, "to": 79, "essential": true,
 *  "form": "funnel", "segments": 24, "rings": 10,
 *  "radius": [[0, 0.2], [0.25, 1], [1, 1]],   fração do raio da instância, no tempo da camada (escala o perfil)
 *  "height": [[0, 1], [0.25, 7], [1, 7]],     blocos (× escala da instância), no tempo da camada
 *  "profile": [[0, 0.15], [1, 1]],           raio relativo pela altura (0 = base, 1 = topo)
 *  "inner": 0.3,                             disco e anel: raio de dentro (fração do raio)
 *  "offset": [0, 0, 0],
 *  "spin": 0.3, "twist": 0.35,               giro (rad/tick) e torção (rad por bloco de altura: faixas em espiral)
 *  "sway": {"amp": 0.6, "freq": 0.5, "speed": 0.05},     o eixo balança: deslocamento de amp blocos × altura^1,5
 *  "lean": [-0.5, 0],                        tubos e esfera: o topo cai x blocos para a frente e z para a direita (× altura^1,5)
 *  "ripple": {"amp": 0.08, "lobes": 3, "speed": 0.15},  a parede ondula em volta (lóbulos que andam)
 *  "texture": "oldstories:wind_streaks", "repeat": [2, 1], "scroll": [0, -0.03],
 *  "blend": "translucent", "bright": false,
 *  "color": "#d8d0c4", "alpha": [[0, 0], [0.2, 0.6], [1, 0.6]], "fade": [0.1, 0.3], "ground_tint": 0.4}
 * </pre>
 *
 * <ul>
 *   <li>{@code form}: {@code funnel}, {@code cylinder} e {@code cone} são o mesmo tubo de anéis empilhados (o
 *       {@code profile} padrão muda: 1 no cilindro e no funil, de 1 a 0 no cone); {@code disc} e {@code ring} são o
 *       disco deitado ({@code rings} = divisões do raio; {@code ring} tem {@code inner} 0,6 por padrão);
 *       {@code sphere} é a esfera ({@code rings} = paralelos; {@code profile} pela altura também vale).</li>
 *   <li>Textura em {@code assets/<ns>/textures/fx/<nome>.png}, repetida {@code repeat} [em volta, na altura] vezes,
 *       rolando {@code scroll} por tick (relógio contínuo: não pula na volta da sustentação).</li>
 *   <li>{@code blend}: {@code translucent} (luz do mundo, sem escrever profundidade: a parede da frente não esconde o
 *       que está dentro), {@code additive} (soma, brilho cheio) ou {@code emissive} (translúcido que brilha no
 *       escuro). {@code bright: true} ignora a luz do mundo no translúcido.</li>
 *   <li>{@code depth: true} (só no translúcido): escreve profundidade onde a textura não é quase transparente,
 *       como o {@code entityTranslucent} do jogo. A nuvem da Ira de Thor: o raio que nasce dentro dela fica
 *       escondido atrás da parte de baixo. As malhas translúcidas são fechadas antes das aditivas
 *       ({@link FxClient#onRenderLevel}).</li>
 *   <li>{@code fade}: [base, topo] fração da altura em que o alfa sobe de 0 e desce para 0 (pontas macias).</li>
 *   <li>{@code ground_tint} (0..1): a cor multiplica a do chão embaixo do efeito, como nas partículas
 *       ({@link FxInstance#groundColor()}): o funil puxa a cor da terra ou da areia por onde passa.</li>
 *   <li>Balanço e ondulação têm fase pela semente da instância, iguais em todas as malhas dela (as camadas de um
 *       funil continuam encaixadas) e em todos os clientes.</li>
 *   <li>Malha deitada: {@code axis} [x, y, z] é para onde a altura dela aponta, na base do efeito; {@code aim: true} usa a
 *       direção 3D viva dele ({@link FxInstance#aim}). {@code along} (curva, blocos) desliza no próprio eixo e {@code move}
 *       {x, y, z} (curvas, blocos) soma ao {@code offset}.</li>
 *   <li>Qualidade: camada não {@code essential} perde segmentos em volta (até 6).</li>
 * </ul>
 * Espelho da geometria em {@code art/forge/fx/v2/sim.py} ({@code MeshLayer}).
 */
final class FxMeshLayer extends FxLayer {
    private static final int FULL_BRIGHT = LightTexture.FULL_BRIGHT;

    final String form;
    final int segments;
    final int rings;
    final FxCurve radius;
    final FxCurve height;
    final FxCurve profile;
    final float inner;
    final Vec3 offset;
    final float spin;
    final float twist;
    final float leanX;
    final float leanZ;
    final float swayAmp;
    final float swayFreq;
    final float swaySpeed;
    final float rippleAmp;
    final int rippleLobes;
    final float rippleSpeed;
    final ResourceLocation texture;
    final float repeatU;
    final float repeatV;
    final float scrollU;
    final float scrollV;
    final String blend;
    final boolean bright;
    final FxColorCurve color;
    final FxCurve alpha;
    final float fadeBottom;
    final float fadeTop;
    final float groundTint;
    final boolean depth;
    final boolean aim;
    @javax.annotation.Nullable final Vec3 axis;
    @javax.annotation.Nullable final FxCurve along;
    /** x, y, z somados ao "offset", no tempo da camada; null = parada. */
    @javax.annotation.Nullable final FxCurve[] move;

    FxMeshLayer(JsonObject json, int index) {
        super(json, index);
        this.form = FxJson.string(json, "form", "funnel");
        if (!List.of("funnel", "cylinder", "cone", "disc", "ring", "sphere").contains(form)) {
            throw new IllegalArgumentException("form desconhecida: " + form);
        }
        this.segments = Mth.clamp(FxJson.integer(json, "segments", 24), 3, 128);
        this.rings = Mth.clamp(FxJson.integer(json, "rings", 8), 1, 64);
        this.radius = FxCurve.parse(json.get("radius"), FxCurve.ONE);
        this.height = FxCurve.parse(json.get("height"), FxCurve.constant(form.equals("sphere") ? 0 : 2));
        FxCurve defProfile = form.equals("cone") ? FxCurve.parse(lineCurve(1, 0), FxCurve.ONE) : FxCurve.ONE;
        this.profile = FxCurve.parse(json.get("profile"), defProfile);
        this.inner = Mth.clamp(FxJson.number(json, "inner", form.equals("ring") ? 0.6F : 0F), 0F, 0.99F);
        this.offset = FxJson.vec(json, "offset", Vec3.ZERO);
        this.spin = FxJson.number(json, "spin", 0);
        this.twist = FxJson.number(json, "twist", 0);
        float[] lean = pair(json, "lean", 0, 0);
        this.leanX = lean[0];
        this.leanZ = lean[1];
        JsonObject sway = FxJson.object(json, "sway");
        this.swayAmp = sway == null ? 0 : FxJson.number(sway, "amp", 0);
        this.swayFreq = sway == null ? 0.5F : FxJson.number(sway, "freq", 0.5F);
        this.swaySpeed = sway == null ? 0.05F : FxJson.number(sway, "speed", 0.05F);
        JsonObject ripple = FxJson.object(json, "ripple");
        this.rippleAmp = ripple == null ? 0 : FxJson.number(ripple, "amp", 0);
        this.rippleLobes = ripple == null ? 3 : Math.max(1, FxJson.integer(ripple, "lobes", 3));
        this.rippleSpeed = ripple == null ? 0.1F : FxJson.number(ripple, "speed", 0.1F);
        String tex = FxJson.string(json, "texture", "");
        if (tex.isEmpty()) {
            throw new IllegalArgumentException("malha sem \"texture\"");
        }
        this.texture = ResourceLocation.parse(tex).withPath(path -> "textures/fx/" + path + ".png");
        float[] rep = pair(json, "repeat", 1, 1);
        this.repeatU = rep[0];
        this.repeatV = rep[1];
        float[] sc = pair(json, "scroll", 0, 0);
        this.scrollU = sc[0];
        this.scrollV = sc[1];
        this.blend = FxJson.string(json, "blend", "translucent");
        if (!List.of("translucent", "additive", "emissive").contains(blend)) {
            throw new IllegalArgumentException("blend desconhecido: " + blend);
        }
        this.bright = FxJson.bool(json, "bright", false);
        this.color = FxColorCurve.parse(json.get("color"), FxColorCurve.WHITE);
        this.alpha = FxCurve.parse(json.get("alpha"), FxCurve.ONE);
        float[] fade = pair(json, "fade", 0, 0);
        this.fadeBottom = Mth.clamp(fade[0], 0F, 1F);
        this.fadeTop = Mth.clamp(fade[1], 0F, 1F);
        this.groundTint = Mth.clamp(FxJson.number(json, "ground_tint", 0), 0F, 1F);
        this.depth = FxJson.bool(json, "depth", false);
        this.aim = FxJson.bool(json, "aim", false);
        this.axis = json.has("axis") ? FxJson.vec(json, "axis", new Vec3(0, 1, 0)).normalize() : null;
        this.along = json.has("along") ? FxCurve.parse(json.get("along"), FxCurve.constant(0)) : null;
        JsonObject mv = FxJson.object(json, "move");
        this.move = mv == null ? null : new FxCurve[] {FxCurve.parse(mv.get("x"), FxCurve.constant(0)),
                FxCurve.parse(mv.get("y"), FxCurve.constant(0)), FxCurve.parse(mv.get("z"), FxCurve.constant(0))};
    }

    /**
     * Deita a malha: a altura dela (y) vira a direção {@code a} (local, unitária); com {@code a} para cima nada muda. Espelho:
     * {@code MeshLayer._tilt} do {@code sim.py}.
     */
    private static Vec3 tilt(Vec3 p, Vec3 a) {
        double flat = Math.hypot(a.x, a.z);
        double hx = flat > 1.0E-4 ? a.x / flat : 1;
        double hz = flat > 1.0E-4 ? a.z / flat : 0;
        return new Vec3(p.x * hx * a.y + p.y * a.x - p.z * hz, -p.x * flat + p.y * a.y,
                p.x * hz * a.y + p.y * a.z + p.z * hx);
    }

    private static JsonArray lineCurve(float a, float b) {
        JsonArray out = new JsonArray();
        JsonArray p0 = new JsonArray();
        p0.add(0);
        p0.add(a);
        JsonArray p1 = new JsonArray();
        p1.add(1);
        p1.add(b);
        out.add(p0);
        out.add(p1);
        return out;
    }

    private static float[] pair(JsonObject json, String key, float a, float b) {
        JsonArray arr = json.getAsJsonArray(key);
        if (arr == null) {
            return new float[] {a, b};
        }
        if (arr.size() != 2) {
            throw new IllegalArgumentException("\"" + key + "\" precisa de [a, b]");
        }
        return new float[] {arr.get(0).getAsFloat(), arr.get(1).getAsFloat()};
    }

    @Override
    boolean drawn() {
        return true;
    }

    @Override
    void tick(FxInstance instance, int tick, int late) {
    }

    private boolean tube() {
        return form.equals("funnel") || form.equals("cylinder") || form.equals("cone");
    }

    /** Fase do balanço e da ondulação: pela semente da instância, igual em todas as camadas dela. */
    static double phase(long seed) {
        return (FxRandom.mix(seed ^ 0x5157A7L) >>> 11) * 0x1.0p-53 * Math.PI * 2;
    }

    /** Deslocamento lateral do eixo na altura relativa {@code h} (0..1), no relógio {@code clock}. */
    static double[] sway(double amp, double freq, double speed, double phase, double h, double clock) {
        if (amp == 0) {
            return new double[] {0, 0};
        }
        double k = amp * Math.pow(Math.max(0, h), 1.5);
        double a = Math.PI * 2 * freq * h - speed * clock + phase;
        return new double[] {k * Math.sin(a), k * Math.cos(a * 0.83 + 1.7)};
    }

    @Override
    void render(FxInstance instance, FxRender ctx) {
        float tick = instance.renderTick(ctx.partialTick());
        if (tick < from || tick > to + 1) {
            return;
        }
        float t = Mth.clamp(to > from ? (tick - from) / (to - from) : 0F, 0F, 1F);
        float a = Math.max(0, Math.min(1, alpha.at(t)));
        if (a <= 0.003F) {
            return;
        }
        double R = instance.def.radius * instance.scale * radius.at(t);
        double H = height.at(t) * instance.scale;
        if (R <= 1.0E-3) {
            return;
        }
        float[] rgb = new float[3];
        color.at(t, rgb);
        if (groundTint > 0) {
            float[] g = instance.groundColor();
            for (int c = 0; c < 3; c++) {
                rgb[c] *= 1 + (g[c] - 1) * groundTint;
            }
        }
        double clock = instance.renderClock(ctx.partialTick());
        double ph = phase(instance.seed);
        int seg = essential ? segments : Math.max(6, Math.round(segments * Math.min(1F, instance.quality())));
        Vec3 place = move == null ? offset : offset.add(move[0].at(t), move[1].at(t), move[2].at(t));
        Vec3 o = instance.renderOrigin(ctx.partialTick()).add(instance.toWorldDir(place.scale(instance.scale)));
        Vec3 lay = aim ? instance.toLocalDir(instance.aim(ctx.partialTick())) : axis;
        double slide = along == null ? 0 : along.at(t) * instance.scale;
        int light = bright || !blend.equals("translucent") ? FULL_BRIGHT
                : LevelRenderer.getLightColor(instance.level, BlockPos.containing(o.x, o.y + 0.5, o.z));
        RenderType type = switch (blend) {
            case "additive" -> FxRenderTypes.meshAdditive(texture);
            case "emissive" -> RenderType.entityTranslucentEmissive(texture);
            default -> depth ? RenderType.entityTranslucent(texture) : FxRenderTypes.meshTranslucent(texture);
        };
        VertexConsumer vc = ctx.buffer(type);
        PoseStack.Pose pose = ctx.pose().last();
        Vec3 cam = ctx.camera();
        float su = (float) frac(scrollU * clock);
        float sv = (float) frac(scrollV * clock);
        double rot = spin * clock;
        boolean add = blend.equals("additive");
        // grade (rings+1) × (seg+1): posição, normal, uv, alfa
        int nr = rings + 1;
        int ns = seg + 1;
        double[] px = new double[nr * ns];
        double[] py = new double[nr * ns];
        double[] pz = new double[nr * ns];
        float[] nx = new float[nr * ns];
        float[] ny = new float[nr * ns];
        float[] nz = new float[nr * ns];
        float[] va = new float[nr * ns];
        for (int j = 0; j < nr; j++) {
            double h = j / (double) rings;
            double ringR;
            double y;
            float ringA = a * fade(h);
            double[] sw;
            if (tube()) {
                ringR = R * profile.at((float) h);
                y = H * h;
                sw = sway(swayAmp, swayFreq, swaySpeed, ph, h, clock);
            } else if (form.equals("sphere")) {
                double lat = -Math.PI / 2 + Math.PI * h;
                ringR = R * Math.cos(lat) * profile.at((float) h);
                y = R * (Math.sin(lat) + 1) + H * h;
                sw = sway(swayAmp, swayFreq, swaySpeed, ph, h, clock);
            } else {
                ringR = R * (inner + (1 - inner) * h);
                y = 0;
                sw = new double[] {0, 0};
                ringA = a * fade(h);
            }
            if ((leanX != 0 || leanZ != 0) && (tube() || form.equals("sphere"))) {
                double k = Math.pow(h, 1.5) * instance.scale;
                sw = new double[] {sw[0] + leanX * k, sw[1] + leanZ * k};
            }
            for (int i = 0; i < ns; i++) {
                double base = Math.PI * 2 * i / seg;
                double ang = base + rot + twist * y;
                double r = ringR;
                if (rippleAmp != 0) {
                    r *= 1 + rippleAmp * Math.sin(rippleLobes * base + rippleSpeed * clock + ph + h * Math.PI);
                }
                double c = Math.cos(ang);
                double s = Math.sin(ang);
                int k = j * ns + i;
                Vec3 at = new Vec3(c * r + sw[0], y + slide, s * r + sw[1]);
                Vec3 w = instance.toWorldDir(lay == null ? at : tilt(at, lay));
                px[k] = o.x + w.x;
                py[k] = o.y + w.y;
                pz[k] = o.z + w.z;
                if (tube() || form.equals("sphere")) {
                    Vec3 n = instance.toWorldDir(lay == null ? new Vec3(c, 0, s) : tilt(new Vec3(c, 0, s), lay));
                    nx[k] = (float) n.x;
                    ny[k] = lay == null ? 0 : (float) n.y;
                    nz[k] = (float) n.z;
                } else if (lay != null) {
                    Vec3 n = instance.toWorldDir(lay);
                    nx[k] = (float) n.x;
                    ny[k] = (float) n.y;
                    nz[k] = (float) n.z;
                } else {
                    nx[k] = 0;
                    ny[k] = 1;
                    nz[k] = 0;
                }
                va[k] = ringA;
            }
        }
        for (int j = 0; j < rings; j++) {
            for (int i = 0; i < seg; i++) {
                int k00 = j * ns + i;
                int k10 = k00 + 1;
                int k01 = k00 + ns;
                int k11 = k01 + 1;
                if (va[k00] + va[k10] + va[k01] + va[k11] <= 0.002F) {
                    continue;
                }
                float u0 = (float) (i / (double) seg * repeatU) + su;
                float u1 = (float) ((i + 1) / (double) seg * repeatU) + su;
                float v0 = (float) (j / (double) rings * repeatV) + sv;
                float v1 = (float) ((j + 1) / (double) rings * repeatV) + sv;
                //  v cresce para cima na malha, mas a textura tem v = 0 em cima: inverte
                emit(vc, pose, cam, px, py, pz, nx, ny, nz, va, k00, u0, -v0, rgb, add, light);
                emit(vc, pose, cam, px, py, pz, nx, ny, nz, va, k10, u1, -v0, rgb, add, light);
                emit(vc, pose, cam, px, py, pz, nx, ny, nz, va, k11, u1, -v1, rgb, add, light);
                emit(vc, pose, cam, px, py, pz, nx, ny, nz, va, k01, u0, -v1, rgb, add, light);
            }
        }
    }

    private float fade(double h) {
        float f = 1F;
        if (fadeBottom > 0 && h < fadeBottom) {
            f *= (float) (h / fadeBottom);
        }
        if (fadeTop > 0 && h > 1 - fadeTop) {
            f *= (float) ((1 - h) / fadeTop);
        }
        return f * f * (3 - 2 * f);
    }

    private static double frac(double v) {
        return v - Math.floor(v);
    }

    private static void emit(VertexConsumer vc, PoseStack.Pose pose, Vec3 cam, double[] px, double[] py, double[] pz,
                             float[] nx, float[] ny, float[] nz, float[] va, int k, float u, float v, float[] rgb,
                             boolean additive, int light) {
        float a = va[k];
        VertexConsumer c = vc.addVertex(pose, (float) (px[k] - cam.x), (float) (py[k] - cam.y), (float) (pz[k] - cam.z));
        if (additive) {
            c.setColor(rgb[0] * a, rgb[1] * a, rgb[2] * a, 1F);
        } else {
            c.setColor(rgb[0], rgb[1], rgb[2], a);
        }
        c.setUv(u, v)
                .setOverlay(OverlayTexture.NO_OVERLAY)
                .setLight(light)
                .setNormal(pose, nx[k], ny[k], nz[k]);
    }
}
