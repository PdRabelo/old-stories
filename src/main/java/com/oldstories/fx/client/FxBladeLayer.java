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
 *   <li>{@code line} (largura em blocos): em vez do rastro, uma tira virada para a câmera em cima do osso como ele está
 *       agora, de {@code inner} até {@code inner + (outer - inner) * grow}; {@code grow}, {@code color} e {@code alpha}
 *       na vida da camada (0..1); {@code v} da textura na largura. É o que fica no fio de uma arma parada.</li>
 *   <li>{@code own_scale} (só com {@code line}): na primeira pessoa de quem carrega o efeito, a largura e o que passa da
 *       ponta da arma vezes isto. A arma ali está colada nos olhos, e a tira cheia taparia a mira.</li>
 *   <li>{@code lift} (só com {@code line}, blocos): puxa a tira para a câmera, sem mudar onde ela aparece na tela. Uma tira
 *       mais fina que a peça ficaria escondida dentro dela (0,1 na arma, 0,2 no braço).</li>
 *   <li>{@code smooth: true}: curva entre as amostras. Um giro de 360° em 3 ticks anda uns 40° por quadro, e a borda do leque saía em
 *       quinas; com isto ela passa redonda pelos mesmos pontos.</li>
 *   <li>{@code arc: true}: o {@code v} da textura corre no comprimento do arco (0 na lâmina, 1 no fim da cauda), não na idade. Num corte
 *       rápido o arco inteiro nasce num quadro, todo com a mesma idade; assim a textura desenha a lua do corte já nesse quadro. Cor e alfa
 *       continuam na idade.</li>
 *   <li>{@code edge} (largura em blocos): em vez do leque, só o caminho da ponta, numa fita virada para a câmera. O leque visto de perfil é uma
 *       linha sem largura: um corte que desce reto em cima do jogador sumia.</li>
 * </ul>
 * Espelho em {@code art/forge/fx/v2/sim.py} ({@code BladeLayer}; a prévia lê o osso da animação do mob).
 */
final class FxBladeLayer extends FxLayer {
    private static final int FULL_BRIGHT = LightTexture.FULL_BRIGHT;
    private static final int MAX_SAMPLES = 160;
    private static final double ROUND_STEP = 0.18;
    private static final int ROUND_MAX = 10;
    private static final double ARC_MIN = 0.8;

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
    final float line;
    final FxCurve grow;
    final float ownScale;
    final float lift;
    final boolean smooth;
    final boolean arc;
    final float edge;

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
        this.line = Math.max(0F, FxJson.number(json, "line", 0F));
        this.grow = FxCurve.parse(json.get("grow"), FxCurve.ONE);
        this.ownScale = Mth.clamp(FxJson.number(json, "own_scale", 1F), 0F, 1F);
        this.lift = Math.max(0F, FxJson.number(json, "lift", 0F));
        this.smooth = FxJson.bool(json, "smooth", false);
        this.arc = FxJson.bool(json, "arc", false);
        this.edge = Math.max(0F, FxJson.number(json, "edge", 0F));
    }

    @Override
    int tail() {
        return line > 0F ? 0 : (int) Math.ceil(age) + 1;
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
    private Vec3[] ends(FxInstance instance, float partial, double clock, double outer) {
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
        if (line > 0F) {
            renderLine(instance, ctx, tick);
            return;
        }
        if (tick >= from && tick <= to + 1) {
            Vec3[] ends = ends(instance, partial, tick, outer);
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
        java.util.Collection<double[]> strip = smooth ? rounded(pts) : pts;
        double total = arc ? Math.max(ARC_MIN, walked(strip, cutoff)) : 0;
        if (edge > 0F) {
            strip = facing(strip, cam, edge * instance.scale / 2.0);
        }
        double done = 0;
        Iterator<double[]> it = strip.iterator();
        double[] a = it.next();
        float ua = shade(now, a, ca);
        if (arc) {
            ua = 0F;
        }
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
            if (arc) {
                done += tipStep(a, bb);
                ub = (float) Math.min(1, done / total);
            }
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

    /** O caminho da ponta como fita virada para a câmera: punho e ponta de cada amostra viram os dois lados dela. */
    private static java.util.List<double[]> facing(java.util.Collection<double[]> strip, Vec3 cam, double half) {
        double[][] p = strip.toArray(double[][]::new);
        java.util.List<double[]> out = new java.util.ArrayList<>(p.length);
        Vec3 side = new Vec3(0, 1, 0);
        for (int i = 0; i < p.length; i++) {
            double[] a = p[Math.max(0, i - 1)];
            double[] b = p[Math.min(p.length - 1, i + 1)];
            Vec3 at = new Vec3(p[i][3], p[i][4], p[i][5]);
            Vec3 wide = new Vec3(b[3] - a[3], b[4] - a[4], b[5] - a[5]).cross(at.subtract(cam));
            if (wide.lengthSqr() > 1.0E-8) {
                side = wide.normalize();                // ponta parada: fica o lado da amostra anterior
            }
            Vec3 w = side.scale(half);
            out.add(new double[] {at.x - w.x, at.y - w.y, at.z - w.z, at.x + w.x, at.y + w.y, at.z + w.z, p[i][6]});
        }
        return out;
    }

    private static double tipStep(double[] a, double[] b) {
        double x = a[3] - b[3];
        double y = a[4] - b[4];
        double z = a[5] - b[5];
        return Math.sqrt(x * x + y * y + z * z);
    }

    /** Quanto a ponta andou da cabeça até a idade limite, em blocos. */
    private static double walked(Iterable<double[]> strip, double cutoff) {
        double sum = 0;
        double[] a = null;
        for (double[] b : strip) {
            if (a != null) {
                double part = b[6] < cutoff && a[6] > b[6] ? Mth.clamp((a[6] - cutoff) / (a[6] - b[6]), 0, 1) : 1;
                sum += tipStep(a, b) * part;
                if (b[6] < cutoff) {
                    break;
                }
            }
            a = b;
        }
        return sum;
    }

    /** As amostras com pontos a mais entre elas (Catmull-Rom), um a cada {@link #ROUND_STEP} blocos de ponta andada. */
    private static java.util.List<double[]> rounded(ArrayDeque<double[]> pts) {
        double[][] p = pts.toArray(double[][]::new);
        java.util.List<double[]> out = new java.util.ArrayList<>(p.length * 4);
        for (int i = 0; i < p.length - 1; i++) {
            double[] a = p[i];
            double[] b = p[i + 1];
            out.add(a);
            double d = Math.sqrt((a[3] - b[3]) * (a[3] - b[3]) + (a[4] - b[4]) * (a[4] - b[4]) + (a[5] - b[5]) * (a[5] - b[5]));
            int n = Math.min(ROUND_MAX, (int) (d / ROUND_STEP));
            double[] before = p[Math.max(0, i - 1)];
            double[] after = p[Math.min(p.length - 1, i + 2)];
            for (int k = 1; k <= n; k++) {
                double u = k / (n + 1.0);
                double[] q = lerp(a, b, u);
                for (int j = 0; j < 6; j++) {
                    q[j] = 0.5 * (2 * a[j] + (b[j] - before[j]) * u + (2 * before[j] - 5 * a[j] + 4 * b[j] - after[j]) * u * u
                            + (3 * a[j] - before[j] - 3 * b[j] + after[j]) * u * u * u);
                }
                out.add(q);
            }
        }
        out.add(p[p.length - 1]);
        return out;
    }

    /** A tira parada em cima do osso, virada para a câmera. */
    private void renderLine(FxInstance instance, FxRender ctx, double tick) {
        if (instance.attached() instanceof net.minecraft.world.entity.player.Player player && instance.bone() != null
                && instance.throughOwnEyes() && com.oldstories.client.melee.MeleeHandFrames.inHandPass(player, instance.bone())) {
            return;                                     // sai junto com a mão (FxClient.renderLinesInHand)
        }
        renderLine(instance, ctx, tick, outer -> ends(instance, ctx.partialTick(), tick, outer));
    }

    /** @param at de onde sai a tira: {começo, fim} para um {@code outer}, no espaço de {@code ctx}, ou null */
    void renderLine(FxInstance instance, FxRender ctx, double tick, java.util.function.DoubleFunction<Vec3[]> at) {
        if (tick < from || tick > to + 1) {
            return;
        }
        float u = (float) Mth.clamp((tick - from) / (to - from + 1), 0, 1);
        float g = Mth.clamp(grow.at(u), 0F, 1F);
        float[] c = new float[4];
        color.at(u, c);
        c[3] = Mth.clamp(alpha.at(u), 0F, 1F);
        float own = ownScale < 1F && instance.throughOwnEyes() ? ownScale : 1F;
        Vec3[] ends = g <= 0.01F || c[3] <= 0.004F ? null
                : at.apply(outer > 1F ? 1F + (outer - 1F) * own : outer);
        if (ends == null) {
            return;
        }
        Vec3 cam = ctx.camera();
        Vec3 a = lifted(ends[0], cam);
        Vec3 b = lifted(ends[0].lerp(ends[1], g), cam);
        Vec3 wide = b.subtract(a).cross(a.add(b).scale(0.5).subtract(cam));
        if (wide.lengthSqr() < 1.0E-8) {
            return;
        }
        wide = wide.normalize().scale(line * own * instance.scale / 2.0);
        int light = bright ? FULL_BRIGHT : LevelRenderer.getLightColor(instance.level, BlockPos.containing(instance.renderOrigin(ctx.partialTick())));
        VertexConsumer vc = ctx.buffer(additive ? FxRenderTypes.meshAdditive(texture) : FxRenderTypes.meshTranslucent(texture));
        PoseStack.Pose pose = ctx.pose().last();
        emit(vc, pose, cam, a.x - wide.x, a.y - wide.y, a.z - wide.z, 0F, 0F, c, light);
        emit(vc, pose, cam, b.x - wide.x, b.y - wide.y, b.z - wide.z, 1F, 0F, c, light);
        emit(vc, pose, cam, b.x + wide.x, b.y + wide.y, b.z + wide.z, 1F, 1F, c, light);
        emit(vc, pose, cam, a.x + wide.x, a.y + wide.y, a.z + wide.z, 0F, 1F, c, light);
    }

    /** O ponto {@code lift} blocos mais perto da câmera, na mesma linha de visão (nunca mais que um terço do caminho). */
    private Vec3 lifted(Vec3 p, Vec3 cam) {
        if (lift <= 0F) {
            return p;
        }
        Vec3 d = cam.subtract(p);
        double length = d.length();
        return length < 1.0E-4 ? p : p.add(d.scale(Math.min(lift, length / 3) / length));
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
