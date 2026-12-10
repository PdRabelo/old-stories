package com.oldstories.fx.client;

import java.util.ArrayDeque;
import java.util.Iterator;

import com.google.gson.JsonObject;
import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import com.oldstories.client.render.BoneAnchors;

import net.minecraft.client.renderer.LevelRenderer;
import net.minecraft.client.renderer.LightTexture;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.core.BlockPos;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.phys.Vec3;

/**
 * Camada {@code blade} (rastro de lâmina, R5 da reforma do Campeão Caído): o leque que a lâmina varreu. A cada
 * <b>quadro</b> (não a cada tick: um golpe de 3 ticks fica liso) guarda dois pontos do osso a que a instância está
 * presa ({@link FxInstance#bone()}): o punho e a ponta. A faixa liga os pares guardados, da posição de agora para trás
 * até {@code age} ticks.
 *
 * <pre>
 * {"type": "blade", "name": "aco", "from": 0, "to": 8, "essential": true,
 *  "age": 4.0, "inner": 0.3, "outer": 1.0,
 *  "color": [[0, "#e8e4dc"], [1, "#8a8590"]], "alpha": [[0, 0.85], [1, 0]],
 *  "texture": "oldstories:blade_steel", "blend": "translucent", "bright": false,
 *  "demo": {"height": 1.3, "radius": 1.6, "from_deg": -80, "to_deg": 80}}
 * </pre>
 *
 * <ul>
 *   <li>O ponto do osso ({@code boneOffset} do pacote) é a ponta; {@code inner} e {@code outer} são frações do caminho
 *       do pivô do osso (a mão) até a ponta: a faixa vai de {@code inner} (o fim do punho) a {@code outer}.</li>
 *   <li>Grava enquanto a camada está ativa ({@code from..to}); depois a cabeça para e a cauda a alcança em {@code age}
 *       ticks.</li>
 *   <li>{@code color} e {@code alpha}: curvas na idade (0 = agora, 1 = {@code age} ticks atrás). Textura em
 *       {@code textures/fx/}: {@code u} atravessa do punho (0) à ponta (1), {@code v} corre na idade (0 a 1): o fio
 *       da lâmina e o desfiado da sombra ficam na textura.</li>
 *   <li>{@code blend}: {@code translucent} (luz do mundo, lida no punho) ou {@code additive} (preto = nada).</li>
 *   <li>Sem osso (o {@code /osfx play}, entidade sem modelo): uma varrida de demonstração no plano, em volta da origem,
 *       a {@code demo.height} do chão, do ângulo {@code from_deg} ao {@code to_deg} (0 = a frente, positivo = para a
 *       esquerda) ao longo de {@code from..to}, com a ponta a {@code demo.radius} blocos.</li>
 * </ul>
 * Espelho em {@code art/forge/fx/v2/sim.py} ({@code BladeLayer}; a prévia lê o osso da animação do mob).
 */
final class FxBladeLayer extends FxLayer {
    private static final int FULL_BRIGHT = LightTexture.FULL_BRIGHT;
    private static final int MAX_SAMPLES = 160;

    final float age;
    final float inner;
    final float outer;
    final FxColorCurve color;
    final FxCurve alpha;
    final ResourceLocation texture;
    final boolean additive;
    final boolean bright;
    final float demoHeight;
    final float demoRadius;
    final float demoFrom;
    final float demoTo;

    FxBladeLayer(JsonObject json, int index) {
        super(json, index);
        this.age = Math.max(0.25F, FxJson.number(json, "age", 4));
        this.inner = Math.max(0F, FxJson.number(json, "inner", 0.3F));
        this.outer = Math.max(inner + 0.01F, FxJson.number(json, "outer", 1F));
        this.color = FxColorCurve.parse(json.get("color"), FxColorCurve.WHITE);
        this.alpha = FxCurve.parse(json.get("alpha"), FxCurve.ONE);
        String tex = FxJson.string(json, "texture", "");
        if (tex.isEmpty()) {
            throw new IllegalArgumentException("lâmina sem \"texture\"");
        }
        this.texture = ResourceLocation.parse(tex).withPath(path -> "textures/fx/" + path + ".png");
        String blend = FxJson.string(json, "blend", "translucent");
        if (!blend.equals("additive") && !blend.equals("translucent")) {
            throw new IllegalArgumentException("blend desconhecido: " + blend);
        }
        this.additive = blend.equals("additive");
        this.bright = FxJson.bool(json, "bright", additive);
        JsonObject demo = FxJson.object(json, "demo");
        this.demoHeight = demo == null ? 1.3F : FxJson.number(demo, "height", 1.3F);
        this.demoRadius = demo == null ? 1.6F : FxJson.number(demo, "radius", 1.6F);
        this.demoFrom = demo == null ? -80F : FxJson.number(demo, "from_deg", -80F);
        this.demoTo = demo == null ? 80F : FxJson.number(demo, "to_deg", 80F);
    }

    @Override
    int tail() {
        return (int) Math.ceil(age) + 1;
    }

    @Override
    boolean drawn() {
        return true;
    }

    @Override
    void tick(FxInstance instance, int tick, int late) {
    }

    /** Amostras: {punho x, y, z, ponta x, y, z, relógio}, a mais nova primeiro. */
    @SuppressWarnings("unchecked")
    private ArrayDeque<double[]> samples(FxInstance instance) {
        return (ArrayDeque<double[]>) instance.state.computeIfAbsent(this, k -> new ArrayDeque<double[]>());
    }

    /** Punho e ponta agora (null se o osso ainda não foi desenhado). */
    private Vec3[] ends(FxInstance instance, float partial, double clock) {
        Entity e = instance.attached();
        String bone = instance.bone();
        if (e != null && bone != null) {
            Vec3 tip = instance.boneOffset();
            Vec3 a = BoneAnchors.world(e, bone, tip.scale(inner), partial);
            Vec3 b = BoneAnchors.world(e, bone, tip.scale(outer), partial);
            return a == null || b == null ? null : new Vec3[] {a, b};
        }
        //  varrida de demonstração (sem osso)
        float u = to > from ? (float) Mth.clamp((clock - from) / (to - from), 0, 1) : 1F;
        double ang = Math.toRadians(demoFrom + (demoTo - demoFrom) * u);
        Vec3 dir = instance.toWorldDir(new Vec3(Math.cos(ang), 0, -Math.sin(ang)));
        Vec3 pivot = instance.renderOrigin(partial).add(0, demoHeight * instance.scale, 0);
        double r = demoRadius * instance.scale;
        return new Vec3[] {pivot.add(dir.scale(r * inner)), pivot.add(dir.scale(r * outer))};
    }

    @Override
    void render(FxInstance instance, FxRender ctx) {
        float partial = ctx.partialTick();
        double now = instance.renderClock(partial);
        ArrayDeque<double[]> pts = samples(instance);
        double tick = instance.renderTick(partial);
        if (tick >= from && tick <= to + 1) {
            Vec3[] ends = ends(instance, partial, tick);
            if (ends != null) {
                double[] first = pts.peekFirst();
                if (first == null || now > first[6] + 1.0E-4) {
                    pts.addFirst(new double[] {ends[0].x, ends[0].y, ends[0].z, ends[1].x, ends[1].y, ends[1].z, now});
                } else {
                    //  o mesmo instante (dois quadros no mesmo relógio): a posição mais nova vale
                    first[0] = ends[0].x;
                    first[1] = ends[0].y;
                    first[2] = ends[0].z;
                    first[3] = ends[1].x;
                    first[4] = ends[1].y;
                    first[5] = ends[1].z;
                }
            }
        }
        while (pts.size() > MAX_SAMPLES) {
            pts.removeLast();
        }
        double cutoff = now - age;
        while (!pts.isEmpty() && pts.peekLast()[6] < cutoff - age) {
            pts.removeLast();
        }
        if (pts.size() < 2) {
            return;
        }
        Vec3 cam = ctx.camera();
        double[] head = pts.peekFirst();
        int light = bright ? FULL_BRIGHT
                : LevelRenderer.getLightColor(instance.level, BlockPos.containing(head[0], head[1], head[2]));
        RenderType type = additive ? FxRenderTypes.meshAdditive(texture) : FxRenderTypes.meshTranslucent(texture);
        VertexConsumer vc = ctx.buffer(type);
        PoseStack.Pose pose = ctx.pose().last();
        float[] ca = new float[4];
        float[] cb = new float[4];
        Iterator<double[]> it = pts.iterator();
        double[] a = it.next();
        float ua = shade(now, a, ca);
        while (it.hasNext()) {
            double[] b = it.next();
            boolean last = b[6] < cutoff;
            double[] bb = b;
            if (last) {
                //  a cauda termina em "age" ticks atrás: corta o último trecho no meio
                double f = a[6] > b[6] ? (a[6] - cutoff) / (a[6] - b[6]) : 0;
                bb = lerp(a, b, Mth.clamp(f, 0, 1));
            }
            float ub = shade(now, bb, cb);
            if (ca[3] + cb[3] > 0.004F) {
                emit(vc, pose, cam, a[0], a[1], a[2], 0F, ua, ca, light);
                emit(vc, pose, cam, a[3], a[4], a[5], 1F, ua, ca, light);
                emit(vc, pose, cam, bb[3], bb[4], bb[5], 1F, ub, cb, light);
                emit(vc, pose, cam, bb[0], bb[1], bb[2], 0F, ub, cb, light);
            }
            if (last) {
                break;
            }
            a = b;
            ua = ub;
            System.arraycopy(cb, 0, ca, 0, 4);
        }
    }

    /** Cor e alfa na idade da amostra; devolve a idade normalizada (o v da textura). */
    private float shade(double now, double[] s, float[] out) {
        float u = (float) Mth.clamp((now - s[6]) / age, 0, 1);
        color.at(u, out);
        out[3] = Math.max(0, Math.min(1, alpha.at(u)));
        return u;
    }

    private static double[] lerp(double[] a, double[] b, double f) {
        double[] o = new double[7];
        for (int i = 0; i < 7; i++) {
            o[i] = a[i] + (b[i] - a[i]) * f;
        }
        return o;
    }

    private void emit(VertexConsumer vc, PoseStack.Pose pose, Vec3 cam, double x, double y, double z, float u, float v,
                      float[] c, int light) {
        VertexConsumer out = vc.addVertex(pose, (float) (x - cam.x), (float) (y - cam.y), (float) (z - cam.z));
        if (additive) {
            out.setColor(c[0] * c[3], c[1] * c[3], c[2] * c[3], 1F);
        } else {
            out.setColor(c[0], c[1], c[2], c[3]);
        }
        out.setUv(u, v).setOverlay(OverlayTexture.NO_OVERLAY).setLight(light).setNormal(pose, 0F, 1F, 0F);
    }
}
