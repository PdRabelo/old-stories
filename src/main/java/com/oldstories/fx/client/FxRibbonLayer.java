package com.oldstories.fx.client;

import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Iterator;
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
import net.minecraft.world.phys.Vec3;

/**
 * Camada {@code ribbon} (fita, migração do Jato d'Água): uma tira virada para a câmera que segue o caminho que a
 * instância percorreu (projétil, zona que anda). É o que faz algo rápido se ler: a 1,8 bloco/tick nenhuma partícula
 * nem modelo aparece, mas o rastro sim.
 *
 * <pre>
 * {"type": "ribbon", "name": "fita", "from": 0, "to": 1, "essential": true,
 *  "age": 2.0, "max_length": 4.0, "min_step": 0.3,
 *  "width": [[0, 0.1], [0.1, 0.3], [1, 0.04]],
 *  "color": [[0, "#bfeff0"], [1, "#3f9fb5"]], "alpha": [[0, 0.9], [1, 0]],
 *  "texture": "oldstories:water_jet_stream", "uv_length": 1.5, "scroll": 0.4,
 *  "blend": "translucent", "bright": false, "offset": [0, 0, 0]}
 * </pre>
 *
 * <ul>
 *   <li>Enquanto a camada está ativa ({@code from..to}; numa sustentação, o trecho que se repete), cada tick guarda a
 *       posição da instância. A fita vai da posição atual (cabeça, interpolada no quadro) para trás pelos pontos
 *       guardados, até {@code age} ticks atrás e no máximo {@code max_length} blocos (× escala). Quando o projétil
 *       some, a cabeça para e a cauda alcança a cabeça em {@code age} ticks: a fita encolhe para o ponto final.</li>
 *   <li>{@code width} (largura total, blocos × escala), {@code color} e {@code alpha}: curvas ao longo da fita, 0 na
 *       cabeça e 1 na cauda (relativas ao comprimento de agora).</li>
 *   <li>Textura em {@code assets/<ns>/textures/fx/<nome>.png}: {@code u} atravessa a largura, {@code v} corre ao longo
 *       ({@code uv_length} blocos por repetição); {@code scroll} em repetições por tick (positivo: corre da cabeça para
 *       a cauda).</li>
 *   <li>{@code smooth}: a fita passa em curva pelos pontos guardados (um por tick), em vez de reta: na ponta de uma arma
 *       que gira rápido a reta vira quina.</li>
 *   <li>{@code blend}: {@code translucent} (luz do mundo; {@code bright} ignora) ou {@code additive} (soma; textura
 *       preta onde é transparente). Não escreve profundidade (como a malha).</li>
 * </ul>
 * Perto da câmera (menos de ~2 blocos) e vista de ponta, a fita some (a tira degenera num borrão); a luz é lida no ar,
 * logo atrás da cabeça. Espelho em {@code art/forge/fx/v2/sim.py} ({@code RibbonLayer}; o caminho; a prévia não tem câmera
 * perto, então não aplica o sumiço).
 */
final class FxRibbonLayer extends FxLayer {
    private static final int FULL_BRIGHT = LightTexture.FULL_BRIGHT;
    private static final int MAX_POINTS = 64;
    /** Some perto da câmera (blocos) e de ponta (cosseno entre o caminho e a câmera). */
    private static final double NEAR_FROM = 0.6;
    private static final double NEAR_TO = 2.0;
    private static final double END_FROM = 0.86;
    private static final double END_TO = 0.97;

    final float age;
    final float maxLength;
    final float minStep;
    final FxCurve width;
    final FxColorCurve color;
    final FxCurve alpha;
    final ResourceLocation texture;
    final float uvLength;
    final float scroll;
    final boolean additive;
    final boolean bright;
    final boolean smooth;
    final Vec3 offset;

    FxRibbonLayer(JsonObject json, int index) {
        super(json, index);
        this.age = Math.max(0.25F, FxJson.number(json, "age", 2));
        this.maxLength = Math.max(0.05F, FxJson.number(json, "max_length", 6));
        this.minStep = Math.max(0.05F, FxJson.number(json, "min_step", 0.3F));
        this.width = FxCurve.parse(json.get("width"), FxCurve.constant(0.2F));
        this.color = FxColorCurve.parse(json.get("color"), FxColorCurve.WHITE);
        this.alpha = FxCurve.parse(json.get("alpha"), FxCurve.ONE);
        String tex = FxJson.string(json, "texture", "");
        if (tex.isEmpty()) {
            throw new IllegalArgumentException("fita sem \"texture\"");
        }
        this.texture = ResourceLocation.parse(tex).withPath(path -> "textures/fx/" + path + ".png");
        this.uvLength = Math.max(0.05F, FxJson.number(json, "uv_length", 1));
        this.scroll = FxJson.number(json, "scroll", 0);
        String blend = FxJson.string(json, "blend", "translucent");
        if (!blend.equals("additive") && !blend.equals("translucent")) {
            throw new IllegalArgumentException("blend desconhecido: " + blend);
        }
        this.additive = blend.equals("additive");
        this.bright = FxJson.bool(json, "bright", additive);
        this.smooth = FxJson.bool(json, "smooth", false);
        this.offset = FxJson.vec(json, "offset", Vec3.ZERO);
    }

    @Override
    int tail() {
        return (int) Math.ceil(age) + 1;
    }

    @Override
    boolean drawn() {
        return true;
    }

    @SuppressWarnings("unchecked")
    private ArrayDeque<double[]> points(FxInstance instance) {
        return (ArrayDeque<double[]>) instance.state.computeIfAbsent(this, k -> new ArrayDeque<double[]>());
    }

    @Override
    void tick(FxInstance instance, int tick, int late) {
        if (!active(tick)) {
            return;
        }
        ArrayDeque<double[]> pts = points(instance);
        Vec3 o = instance.origin().add(instance.toWorldDir(offset.scale(instance.scale)));
        double now = instance.renderClock(0F);
        double[] last = pts.peekFirst();
        if (last != null && last[3] >= now) {
            //  vários ticks tocados no mesmo quadro (atraso): só a posição mais nova vale
            last[0] = o.x;
            last[1] = o.y;
            last[2] = o.z;
        } else {
            pts.addFirst(new double[] {o.x, o.y, o.z, now});
        }
        while (pts.size() > MAX_POINTS) {
            pts.removeLast();
        }
    }

    @Override
    void render(FxInstance instance, FxRender ctx) {
        ArrayDeque<double[]> pts = points(instance);
        if (pts.isEmpty()) {
            return;
        }
        float partial = ctx.partialTick();
        double now = instance.renderClock(partial);
        double cutoff = now - age;
        double limit = maxLength * instance.scale;
        //  cabeça: a posição de agora enquanto a camada grava; depois, o último ponto gravado
        Vec3 head = instance.renderOrigin(partial).add(instance.toWorldDir(offset.scale(instance.scale)));
        double[] first = pts.peekFirst();
        if (instance.attached() == null || instance.renderTick(partial) > to + 1) {
            head = new Vec3(first[0], first[1], first[2]);
        }
        List<Vec3> path = new ArrayList<>();
        path.add(head);
        double length = 0;
        double prevT = now;
        Vec3 prev = head;
        Iterator<double[]> it = pts.iterator();
        while (it.hasNext() && length < limit) {
            double[] p = it.next();
            Vec3 q = new Vec3(p[0], p[1], p[2]);
            double t = Math.min(p[3], prevT);
            boolean cut = t < cutoff;
            if (cut) {
                //  a cauda termina em "age" ticks atrás: interpola no segmento
                double f = prevT > t ? (prevT - cutoff) / (prevT - t) : 0;
                q = prev.add(q.subtract(prev).scale(Math.max(0, Math.min(1, f))));
            }
            double d = q.distanceTo(prev);
            if (length + d > limit) {
                q = prev.add(q.subtract(prev).scale((limit - length) / d));
                d = limit - length;
            }
            if (d > 1.0E-4) {
                path.add(q);
                length += d;
                prev = q;
            }
            prevT = t;
            if (cut) {
                break;
            }
        }
        if (path.size() < 2 || length < 0.02) {
            return;
        }
        //  subdivide para a largura e a cor seguirem a curva
        List<Vec3> dense = new ArrayList<>();
        List<Double> along = new ArrayList<>();
        double step = minStep * instance.scale;
        double s = 0;
        dense.add(path.get(0));
        along.add(0.0);
        for (int i = 1; i < path.size(); i++) {
            Vec3 a = path.get(i - 1);
            Vec3 b = path.get(i);
            double d = a.distanceTo(b);
            int n = Math.max(1, (int) Math.ceil(d / step));
            Vec3 ma = smooth ? tangent(path, i - 1).scale(d) : null;
            Vec3 mb = smooth ? tangent(path, i).scale(d) : null;
            for (int j = 1; j <= n; j++) {
                double f = j / (double) n;
                dense.add(smooth ? hermite(a, ma, b, mb, f) : a.add(b.subtract(a).scale(f)));
                along.add(s + d * j / n);
            }
            s += d;
        }
        Vec3 cam = ctx.camera();
        //  luz lida no ar, um pouco atrás da cabeça: a cabeça de um projétil que acertou fica na face do bloco, e a luz
        //  de dentro do bloco é zero (a fita ficava preta)
        Vec3 lit = head.add(path.get(1).subtract(head).normalize().scale(Math.min(0.4, length)));
        int light = bright ? FULL_BRIGHT
                : LevelRenderer.getLightColor(instance.level, BlockPos.containing(lit.x, lit.y, lit.z));
        RenderType type = additive ? FxRenderTypes.meshAdditive(texture) : FxRenderTypes.meshTranslucent(texture);
        VertexConsumer vc = ctx.buffer(type);
        PoseStack.Pose pose = ctx.pose().last();
        double sv = scroll * now;
        int n = dense.size();
        Vec3[] left = new Vec3[n];
        Vec3[] right = new Vec3[n];
        float[][] rgba = new float[n][4];
        float[] v = new float[n];
        for (int i = 0; i < n; i++) {
            Vec3 p = dense.get(i);
            Vec3 tan = dense.get(Math.max(0, i - 1)).subtract(dense.get(Math.min(n - 1, i + 1)));
            Vec3 toCam = cam.subtract(p);
            Vec3 side = tan.cross(toCam);
            if (side.lengthSqr() < 1.0E-10) {
                side = tan.cross(new Vec3(0, 1, 0));
            }
            if (side.lengthSqr() < 1.0E-10) {
                side = new Vec3(1, 0, 0);
            }
            float u = (float) (along.get(i) / s);
            double half = Math.max(0, width.at(u)) * instance.scale / 2;
            side = side.normalize().scale(half);
            left[i] = p.subtract(side);
            right[i] = p.add(side);
            color.at(u, rgba[i]);
            rgba[i][3] = Math.max(0, Math.min(1, alpha.at(u))) * view(tan, toCam);
            v[i] = (float) (along.get(i) / (uvLength * instance.scale) - sv);
        }
        for (int i = 0; i < n - 1; i++) {
            if (rgba[i][3] + rgba[i + 1][3] <= 0.004F) {
                continue;
            }
            emit(vc, pose, cam, left[i], 0F, v[i], rgba[i], light);
            emit(vc, pose, cam, right[i], 1F, v[i], rgba[i], light);
            emit(vc, pose, cam, right[i + 1], 1F, v[i + 1], rgba[i + 1], light);
            emit(vc, pose, cam, left[i + 1], 0F, v[i + 1], rgba[i + 1], light);
        }
    }

    /** A direção do caminho no ponto {@code i}, por bloco andado: com a distância na conta, pontos desiguais não fazem laço. */
    private static Vec3 tangent(List<Vec3> path, int i) {
        Vec3 a = path.get(Math.max(0, i - 1));
        Vec3 p = path.get(i);
        Vec3 b = path.get(Math.min(path.size() - 1, i + 1));
        return b.subtract(a).scale(1 / Math.max(1.0E-4, p.distanceTo(a) + p.distanceTo(b)));
    }

    private static Vec3 hermite(Vec3 a, Vec3 ma, Vec3 b, Vec3 mb, double f) {
        double f2 = f * f;
        double f3 = f2 * f;
        return a.scale(2 * f3 - 3 * f2 + 1).add(ma.scale(f3 - 2 * f2 + f)).add(b.scale(3 * f2 - 2 * f3)).add(mb.scale(f3 - f2));
    }

    /**
     * Some a fita onde a tira virada para a câmera degenera: colada na câmera (o projétil saindo perto do olho) e vista
     * de ponta (o caminho apontando para a câmera vira um borrão largo na tela).
     */
    private static float view(Vec3 tan, Vec3 toCam) {
        double d = toCam.length();
        double t = tan.length();
        float near = smoothstep(NEAR_FROM, NEAR_TO, d);
        if (t < 1.0E-6 || d < 1.0E-6) {
            return near;
        }
        double end = Math.abs(tan.dot(toCam)) / (t * d);
        return near * (1F - smoothstep(END_FROM, END_TO, end));
    }

    private static float smoothstep(double a, double b, double x) {
        double f = Math.max(0, Math.min(1, (x - a) / (b - a)));
        return (float) (f * f * (3 - 2 * f));
    }

    private void emit(VertexConsumer vc, PoseStack.Pose pose, Vec3 cam, Vec3 p, float u, float v, float[] c,
                      int light) {
        VertexConsumer out = vc.addVertex(pose, (float) (p.x - cam.x), (float) (p.y - cam.y), (float) (p.z - cam.z));
        if (additive) {
            out.setColor(c[0] * c[3], c[1] * c[3], c[2] * c[3], 1F);
        } else {
            out.setColor(c[0], c[1], c[2], c[3]);
        }
        out.setUv(u, v).setOverlay(OverlayTexture.NO_OVERLAY).setLight(light).setNormal(pose, 0F, 1F, 0F);
    }
}
