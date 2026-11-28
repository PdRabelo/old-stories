package com.oldstories.fx.client;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

import com.google.gson.JsonObject;
import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import com.oldstories.fx.FxRandom;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.util.Mth;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.Vec3;

/**
 * Camada {@code bolt}: raio procedural (docs/FORJA_EFEITOS_V2.md, 3.2). A Ira de Thor.
 *
 * <pre>
 * {"type": "bolt", "name": "raios", "from": 20, "to": 59, "essential": true,
 *  "mode": "strike",                 strike: do céu ao chão; arc: arco curto no chão; ring: corre pela borda
 *  "count": [[0, 2], [1, 4]],        raios ao mesmo tempo (curva no tempo da camada; arredondado)
 *  "life": 9, "refresh": 2,          ticks em cada lugar; de quantos em quantos ticks a forma é refeita
 *  "pulse": [[0, 1], [0.5, 0.7], [0.7, 0], [1, 0]],   intensidade pela idade do raio no lugar (0..1 da vida)
 *  "reach": 0.9, "inner": 0,         strike/arc: disco (fração do raio) onde o raio toca; ring: raio do anel
 *  "top": {"height": 9, "spread": 0.4},    strike: altura de onde desce (blocos) e disco de saída (fração do raio)
 *  "length": [1.5, 3],               arc: distância entre as pontas (blocos); ring: graus do anel
 *  "bow": 0.6,                       arc e ring: o meio sobe tantos blocos
 *  "segments": 5, "jitter": 0.28,    subdivisões (cada uma dobra os pontos) e deslocamento (fração do trecho)
 *  "branch": {"count": 1.5, "length": 0.35, "spread": 0.7, "width": 0.6},
 *  "width": [0.06, 0.4],             núcleo e brilho (blocos)
 *  "color": "#8fb8ff", "core": "#ffffff", "alpha": 1, "flicker": 0.4,
 *  "strikes": true, "search": 4, "offset": [0, 0, 0]}
 * </pre>
 *
 * <ul>
 *   <li><b>Lugar e forma</b>: o raio {@code i} fica {@code life} ticks em cada lugar (geração {@code g}, com as
 *       vidas dos raios escalonadas para não trocarem todos juntos). O lugar sai de
 *       {@code FxRandom.of(semente, camada, i, g)}; a forma, de {@code of(semente, camada, i, g, tick / refresh)}:
 *       o raio não some, treme no mesmo lugar e de tempos em tempos pula para outro.</li>
 *   <li><b>Forma</b>: pontos de controle (strike: topo e chão; arc: as duas pontas e o meio erguido; ring: 5 pontos
 *       pelo anel), cada trecho subdividido {@code segments} vezes com deslocamento aleatório perpendicular
 *       proporcional ao tamanho do trecho; ramos saem do meio do raio principal.</li>
 *   <li>As pontas no chão pousam na face de cima sólida mais perto da altura da origem (até {@code search} blocos
 *       acima e abaixo). Com {@code strikes}, o ponto onde cada raio visível toca vai para
 *       {@link FxInstance#localStrikes()} neste tick: partículas com a forma {@code strikes} (fogo, faíscas) e luzes
 *       com {@code "anchor": "strikes"} nascem ali. A camada precisa vir antes delas na lista.</li>
 *   <li><b>Desenho</b>: fitas viradas para a câmera, como o {@code LightningBoltRenderer} do jogo, em duas passadas
 *       (brilho largo e núcleo fino), cada fita com o alfa zero nas bordas e cheio no meio (o brilho fica macio).
 *       Mistura aditiva do raio do jogo, sem escrever profundidade ({@link FxRenderTypes#BOLT}).</li>
 *   <li>Qualidade: camada não {@code essential} perde raios (os mesmos, sempre os últimos).</li>
 * </ul>
 * Espelho dos sorteios em {@code art/forge/fx/v2/sim.py} ({@code BoltLayer}).
 */
final class FxBoltLayer extends FxLayer {
    final String mode;
    final FxCurve count;
    final int slots;
    final int life;
    final int refresh;
    final FxCurve pulse;
    final float reach;
    final float inner;
    final float topHeight;
    final float topSpread;
    final float lengthLo;
    final float lengthHi;
    final float bow;
    final int segments;
    final float jitter;
    final float branchCount;
    final float branchLength;
    final float branchSpread;
    final float branchWidth;
    final float coreWidth;
    final float glowWidth;
    final FxColorCurve color;
    final float[] core;
    final FxCurve alpha;
    final float flicker;
    final boolean strikes;
    final int search;
    final Vec3 offset;

    /** Um raio pronto para desenhar: linhas (a principal e os ramos) em coordenadas locais, largura e intensidade. */
    record Bolt(List<Vec3[]> lines, List<Float> widths, float intensity) {}

    /** Por instância: pontos de controle já pousados no chão (por raio e geração) e os raios do último tick. */
    static final class State {
        final Map<Integer, Object[]> grounded = new HashMap<>();
        List<Bolt> bolts = List.of();
        float t;
    }

    FxBoltLayer(JsonObject json, int index) {
        super(json, index);
        this.mode = FxJson.string(json, "mode", "strike");
        if (!List.of("strike", "arc", "ring").contains(mode)) {
            throw new IllegalArgumentException("mode desconhecido: " + mode);
        }
        this.count = FxCurve.parse(json.get("count"), FxCurve.ONE);
        this.slots = Math.max(1, (int) Math.ceil(count.max()));
        this.life = Math.max(1, FxJson.integer(json, "life", 8));
        this.refresh = Math.max(1, FxJson.integer(json, "refresh", 2));
        this.pulse = FxCurve.parse(json.get("pulse"), FxCurve.ONE);
        this.reach = Math.max(0, FxJson.number(json, "reach", mode.equals("ring") ? 1F : 0.9F));
        this.inner = Mth.clamp(FxJson.number(json, "inner", 0), 0F, reach);
        JsonObject top = FxJson.object(json, "top");
        this.topHeight = top == null ? 9F : FxJson.number(top, "height", 9F);
        this.topSpread = top == null ? 0.4F : Math.max(0, FxJson.number(top, "spread", 0.4F));
        float[] len = FxJson.range(json, "length", mode.equals("ring") ? 45F : 2F);
        this.lengthLo = len[0];
        this.lengthHi = len[1];
        this.bow = FxJson.number(json, "bow", mode.equals("strike") ? 0F : mode.equals("ring") ? 0.15F : 0.6F);
        this.segments = Mth.clamp(FxJson.integer(json, "segments", 5), 1, 7);
        this.jitter = Math.max(0, FxJson.number(json, "jitter", 0.28F));
        JsonObject branch = FxJson.object(json, "branch");
        this.branchCount = branch == null ? 0F : Math.max(0, FxJson.number(branch, "count", 0));
        this.branchLength = branch == null ? 0.35F : Math.max(0, FxJson.number(branch, "length", 0.35F));
        this.branchSpread = branch == null ? 0.7F : Math.max(0, FxJson.number(branch, "spread", 0.7F));
        this.branchWidth = branch == null ? 0.6F : Math.max(0, FxJson.number(branch, "width", 0.6F));
        if (json.has("width") && json.get("width").isJsonArray()) {
            var arr = json.getAsJsonArray("width");
            this.coreWidth = Math.max(0, arr.get(0).getAsFloat());
            this.glowWidth = Math.max(0, arr.size() > 1 ? arr.get(1).getAsFloat() : coreWidth * 6);
        } else {
            this.coreWidth = Math.max(0, FxJson.number(json, "width", 0.06F));
            this.glowWidth = coreWidth * 6;
        }
        this.color = FxColorCurve.parse(json.get("color"), FxColorCurve.constant(0.56F, 0.72F, 1F));
        this.core = FxColorCurve.hex(FxJson.string(json, "core", "#ffffff"));
        this.alpha = FxCurve.parse(json.get("alpha"), FxCurve.ONE);
        this.flicker = Mth.clamp(FxJson.number(json, "flicker", 0.3F), 0F, 1F);
        this.strikes = FxJson.bool(json, "strikes", mode.equals("strike"));
        this.search = Mth.clamp(FxJson.integer(json, "search", 4), 0, 12);
        this.offset = FxJson.vec(json, "offset", Vec3.ZERO);
    }

    @Override
    boolean drawn() {
        return true;
    }

    private State state(FxInstance instance) {
        return (State) instance.state.computeIfAbsent(this, k -> new State());
    }

    /** Quantos raios este tick mostra (antes da qualidade). Mesma conta em {@code sim.py}. */
    int count(int tick) {
        return Math.max(0, Math.min(slots, Math.round(count.at(progress(tick)))));
    }

    @Override
    void tick(FxInstance instance, int tick, int late) {
        State s = state(instance);
        if (!active(tick)) {
            if (!s.bolts.isEmpty() && tick > to) {
                s.bolts = List.of();
            }
            return;
        }
        int n = count(tick);
        if (!essential) {
            n = Math.min(n, (int) Math.ceil(n * instance.quality()));
        }
        float t = progress(tick);
        s.t = t;
        double scale = instance.scale;
        double R = instance.def.radius * scale;
        List<Bolt> out = new ArrayList<>(n);
        for (int i = 0; i < n; i++) {
            int stagger = i * life / slots;
            int g = Math.floorDiv(tick + stagger, life);
            int age = tick + stagger - g * life;
            float intensity = pulse.at(age / (float) life);
            FxRandom shape = FxRandom.of(instance.tickSeed(), hash, i, g, Math.floorDiv(tick, refresh));
            //  "reduzir clarões": o raio não pisca (o sorteio continua, para a forma ser a mesma)
            float flick = (float) (1 - flicker * FxSettings.flickerScale() * shape.nextDouble());
            if (intensity * flick <= 0.003F) {
                continue;
            }
            Vec3[] control = control(instance, s, i, g, R, scale);
            List<Vec3[]> lines = new ArrayList<>();
            List<Float> widths = new ArrayList<>();
            Vec3[] main = displace(control, segments, shape);
            lines.add(main);
            widths.add(1F);
            branches(main, shape, lines, widths);
            out.add(new Bolt(lines, widths, intensity * flick));
            if (strikes) {
                instance.addStrike(main[main.length - 1].add(offset.scale(scale)));
                instance.addRoot(main[0].add(offset.scale(scale)));
            }
        }
        s.bolts = out;
    }

    /** Pontos de controle do raio {@code i} na geração {@code g}, pousados no chão (guardados por geração). */
    private Vec3[] control(FxInstance instance, State s, int i, int g, double R, double scale) {
        Object[] cached = s.grounded.get(i);
        if (cached != null && (int) cached[0] == g) {
            return (Vec3[]) cached[1];
        }
        Vec3[] pts = basePoints(FxRandom.of(instance.tickSeed(), hash, i, g), R, scale, lengthLo, lengthHi);
        for (int k = 0; k < pts.length; k++) {
            boolean grounded = switch (mode) {
                case "strike" -> k == pts.length - 1;
                case "arc" -> k != 1;
                default -> true;
            };
            if (grounded) {
                pts[k] = new Vec3(pts[k].x, ground(instance, pts[k]), pts[k].z);
            }
        }
        if (mode.equals("arc")) {
            pts[1] = new Vec3(pts[1].x, (pts[0].y + pts[2].y) / 2 + bow * scale, pts[1].z);
        } else if (mode.equals("ring")) {
            for (int k = 0; k < pts.length; k++) {
                pts[k] = pts[k].add(0, bow * scale * Math.sin(Math.PI * k / (pts.length - 1)), 0);
            }
        }
        s.grounded.put(i, new Object[] {g, pts});
        return pts;
    }

    /**
     * Pontos de controle locais (y 0 = chão plano; o Java pousa no chão de verdade depois). Os sorteios saem de
     * {@code p} nesta ordem (espelho em {@code sim.py}).
     */
    Vec3[] basePoints(FxRandom p, double R, double scale, float lenLo, float lenHi) {
        switch (mode) {
            case "strike" -> {
                double a = p.nextDouble() * Math.PI * 2;
                double r = R * Math.sqrt(inner * inner + (reach * reach - inner * inner) * p.nextDouble());
                double b = p.nextDouble() * Math.PI * 2;
                double rs = R * topSpread * Math.sqrt(p.nextDouble());
                return new Vec3[] {new Vec3(Math.cos(b) * rs, topHeight * scale, Math.sin(b) * rs),
                        new Vec3(Math.cos(a) * r, 0, Math.sin(a) * r)};
            }
            case "arc" -> {
                double a = p.nextDouble() * Math.PI * 2;
                double r = R * Math.sqrt(inner * inner + (reach * reach - inner * inner) * p.nextDouble());
                double d = p.nextDouble() * Math.PI * 2;
                double len = (lenLo + (lenHi - lenLo) * p.nextDouble()) * scale;
                Vec3 a0 = new Vec3(Math.cos(a) * r, 0, Math.sin(a) * r);
                Vec3 a1 = a0.add(Math.cos(d) * len, 0, Math.sin(d) * len);
                return new Vec3[] {a0, a0.add(a1).scale(0.5), a1};
            }
            default -> {
                double a0 = p.nextDouble() * Math.PI * 2;
                double span = Math.toRadians(lenLo + (lenHi - lenLo) * p.nextDouble());
                double r = R * reach;
                Vec3[] pts = new Vec3[5];
                for (int k = 0; k < 5; k++) {
                    double ang = a0 + span * k / 4;
                    pts[k] = new Vec3(Math.cos(ang) * r, 0, Math.sin(ang) * r);
                }
                return pts;
            }
        }
    }

    /** Subdivide cada trecho {@code depth} vezes com deslocamento perpendicular (espelho em {@code sim.py}). */
    Vec3[] displace(Vec3[] control, int depth, FxRandom rnd) {
        Vec3[] pts = control;
        for (int d = 0; d < depth; d++) {
            Vec3[] next = new Vec3[(pts.length - 1) * 2 + 1];
            next[0] = pts[0];
            for (int k = 0; k < pts.length - 1; k++) {
                Vec3 a = pts[k];
                Vec3 b = pts[k + 1];
                Vec3 seg = b.subtract(a);
                double len2 = seg.lengthSqr();
                double amp = jitter * Math.sqrt(len2);
                Vec3 off = new Vec3((rnd.nextDouble() * 2 - 1) * amp, (rnd.nextDouble() * 2 - 1) * amp,
                        (rnd.nextDouble() * 2 - 1) * amp);
                if (len2 > 1.0E-9) {
                    off = off.subtract(seg.scale(off.dot(seg) / len2));
                }
                next[2 * k + 1] = a.add(b).scale(0.5).add(off);
                next[2 * k + 2] = b;
            }
            pts = next;
        }
        return pts;
    }

    private void branches(Vec3[] main, FxRandom rnd, List<Vec3[]> lines, List<Float> widths) {
        if (branchCount <= 0 || main.length < 3) {
            return;
        }
        int nb = (int) branchCount;
        if (rnd.nextDouble() < branchCount - nb) {
            nb++;
        }
        double total = 0;
        for (int k = 0; k < main.length - 1; k++) {
            total += main[k + 1].distanceTo(main[k]);
        }
        int last = main.length - 1;
        for (int j = 0; j < nb; j++) {
            int k = (int) (last * (0.15 + 0.6 * rnd.nextDouble()));
            Vec3 base = main[k];
            Vec3 dir = main[Math.min(last, k + 2)].subtract(base);
            double dl = dir.length();
            dir = dl < 1.0E-9 ? new Vec3(0, -1, 0) : dir.scale(1 / dl);
            Vec3 bend = dir.add((rnd.nextDouble() * 2 - 1) * branchSpread, (rnd.nextDouble() * 2 - 1) * branchSpread,
                    (rnd.nextDouble() * 2 - 1) * branchSpread);
            double bl = bend.length();
            bend = bl < 1.0E-9 ? dir : bend.scale(1 / bl);
            double len = total * branchLength * (0.5 + 0.5 * rnd.nextDouble());
            Vec3[] line = displace(new Vec3[] {base, base.add(bend.scale(len))}, Math.max(1, segments - 2), rnd);
            lines.add(line);
            widths.add(branchWidth);
        }
    }

    /** Altura local do chão sob o ponto local {@code p} (a face de cima sólida mais perto da altura da origem). */
    private double ground(FxInstance instance, Vec3 p) {
        Vec3 o = instance.origin().add(instance.toWorldDir(offset.scale(instance.scale)));
        Vec3 w = o.add(instance.toWorldDir(p));
        int x = Mth.floor(w.x);
        int z = Mth.floor(w.z);
        int y0 = Mth.floor(o.y);
        BlockPos.MutableBlockPos pos = new BlockPos.MutableBlockPos();
        for (int d = 0; d <= search * 2; d++) {
            int dy = (d % 2 == 0 ? 1 : -1) * ((d + 1) / 2);
            int y = y0 + dy - 1;
            pos.set(x, y, z);
            BlockState state = instance.level.getBlockState(pos);
            if (state.isAir() || !state.isFaceSturdy(instance.level, pos, Direction.UP)) {
                continue;
            }
            pos.set(x, y + 1, z);
            BlockState above = instance.level.getBlockState(pos);
            if (!above.getCollisionShape(instance.level, pos).isEmpty()) {
                continue;
            }
            return y + 1 + 0.02 - o.y;
        }
        return 0;
    }

    @Override
    void render(FxInstance instance, FxRender ctx) {
        State s = state(instance);
        float tick = instance.renderTick(ctx.partialTick());
        if (s.bolts.isEmpty() || tick < from || tick > to + 1) {
            return;
        }
        float a = Math.max(0, alpha.at(s.t));
        if (a <= 0.003F) {
            return;
        }
        float[] glow = new float[3];
        color.at(s.t, glow);
        Vec3 o = instance.renderOrigin(ctx.partialTick()).add(instance.toWorldDir(offset.scale(instance.scale)));
        Vec3 cam = ctx.camera();
        VertexConsumer vc = ctx.buffer(FxRenderTypes.BOLT);
        PoseStack.Pose pose = ctx.pose().last();
        float sc = instance.scale;
        for (Bolt bolt : s.bolts) {
            float k = a * Math.min(1F, bolt.intensity());
            for (int l = 0; l < bolt.lines().size(); l++) {
                Vec3[] local = bolt.lines().get(l);
                float wm = bolt.widths().get(l);
                Vec3[] world = new Vec3[local.length];
                for (int p = 0; p < local.length; p++) {
                    world[p] = o.add(instance.toWorldDir(local[p]));
                }
                ribbon(vc, pose, cam, world, glowWidth * sc * wm, glow, k * 0.55F, 0F);
                ribbon(vc, pose, cam, world, coreWidth * sc * Math.max(0.5F, wm), core, k, 0.35F);
            }
        }
    }

    /**
     * Fita virada para a câmera ao longo de {@code pts}: duas tiras (meio para cada borda), alfa {@code a} no meio e
     * {@code a × edge} nas bordas. Mistura aditiva: a cor vai multiplicada pelo alfa pelo shader.
     */
    static void ribbon(VertexConsumer vc, PoseStack.Pose pose, Vec3 cam, Vec3[] pts, float width, float[] rgb,
                       float a, float edge) {
        int n = pts.length;
        if (n < 2 || width <= 0 || a <= 0.002F) {
            return;
        }
        Vec3[] side = new Vec3[n];
        for (int k = 0; k < n; k++) {
            Vec3 dir = pts[Math.min(n - 1, k + 1)].subtract(pts[Math.max(0, k - 1)]);
            Vec3 view = pts[k].subtract(cam);
            Vec3 sd = dir.cross(view);
            double l = sd.length();
            side[k] = l < 1.0E-9 ? new Vec3(width / 2, 0, 0) : sd.scale(width / 2 / l);
        }
        for (int k = 0; k < n - 1; k++) {
            for (int half = -1; half <= 1; half += 2) {
                Vec3 m0 = pts[k];
                Vec3 m1 = pts[k + 1];
                Vec3 e0 = m0.add(side[k].scale(half));
                Vec3 e1 = m1.add(side[k + 1].scale(half));
                vertex(vc, pose, cam, m0, rgb, a);
                vertex(vc, pose, cam, e0, rgb, a * edge);
                vertex(vc, pose, cam, e1, rgb, a * edge);
                vertex(vc, pose, cam, m1, rgb, a);
            }
        }
    }

    private static void vertex(VertexConsumer vc, PoseStack.Pose pose, Vec3 cam, Vec3 p, float[] rgb, float a) {
        vc.addVertex(pose, (float) (p.x - cam.x), (float) (p.y - cam.y), (float) (p.z - cam.z))
                .setColor(rgb[0], rgb[1], rgb[2], Math.min(1F, a));
    }
}
