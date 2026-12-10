package com.oldstories.fx.client;

import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import com.oldstories.fx.FxRandom;

import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.client.renderer.LevelRenderer;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.Mth;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.Vec3;
import net.minecraft.world.phys.shapes.VoxelShape;

/**
 * Camada {@code decal}: mancha no chão que segue o relevo (docs/FORJA_EFEITOS_V2.md, 3.3). O lamaçal de verdade.
 *
 * <pre>
 * {"type": "decal", "name": "lama", "from": 0, "to": 69, "essential": true,
 *  "radius": [[0, 0], [0.15, 1], [1, 1]],          fração do raio da instância, no tempo da camada
 *  "edge": {"noise": 0.22, "scale": 1.3, "soft": 0.35},   borda irregular: amplitude (fração do raio), tamanho
 *                                                  das ondas (blocos) e largura do esmaecer (blocos)
 *  "rim": {"width": 0.5, "color": "#ffffff"},      faixa da borda (blocos) e a cor para onde a cor do passe vai
 *                                                  nela (passes com "rim": "tint"; a lama mais seca e clara)
 *  "search": 3, "lift": 0.015, "subdiv": 4, "drip": true,
 *  "passes": [
 *    {"texture": "oldstories:mud_pool", "tile": 2, "scroll": [0, 0], "color": [[0, "#7a6656"], [1, "#e0d4c4"]],
 *     "alpha": [[0, 1], [1, 1]], "rim": "tint"},
 *    {"texture": "oldstories:mud_shine", "tile": 3, "scroll": [0.004, 0.0015], "alpha": 0.4, "rim": "fade"}],
 *  "prints": {"texture": "oldstories:mud_print", "size": 0.3, "life": 80, "color": "#ffffff",
 *             "alpha": [[0, 0.9], [1, 0]]}}
 * </pre>
 *
 * <p><b>Malha</b> (calculada uma vez, refeita se a instância andar ou mudar de tamanho): para cada coluna (x, z) no
 * alcance, a face de cima sólida mais perto da altura da origem (até {@code search} blocos acima e abaixo, com
 * espaço livre em cima; líquido e bloco mais alto que um cubo ficam sem lama), subdividida em
 * {@code subdiv}×{@code subdiv} quadrados a {@code lift} acima dela. Com {@code drip}, entre colunas de alturas
 * diferentes nasce a face vertical que liga as duas: a lama escorre pelo degrau.
 *
 * <p><b>Borda</b>: a cada quadro, cada vértice tem uma máscara pela distância ao centro contra o raio atual
 * ({@code radius} × raio da instância), deslocado por ruído da semente (duas oitavas do {@link FxNoise}; mesmo
 * cálculo em {@code art/forge/fx/v2/sim.py}). Cresce e encolhe cortando pela máscara. Os vértices da borda ganham
 * a cor de {@code rim} no lugar da do passe ({@code "rim": "tint"}) ou somem antes ({@code "fade"}, o brilho molhado não chega na
 * borda seca).
 *
 * <p><b>Passes</b>: a malha é desenhada uma vez por passe, cada um com a sua textura
 * ({@code assets/<ns>/textures/fx/<nome>.png}, repetindo a cada {@code tile} blocos pelas coordenadas do mundo,
 * então emenda entre colunas e entre lamaçais vizinhos), rolagem em u e v por tick, cor (multiplica a textura) e
 * alfa por curva. Tudo com {@code RenderType.entityTranslucent} e a luz do mundo no ponto (o chão escuro deixa a
 * lama escura; os pacotes de shaders leem como entidade translúcida comum).
 *
 * <p>Passo 7, opções do passe: {@code "blend": "additive"} (soma, brilho cheio: o chão que acende sob a tempestade;
 * textura preta onde é transparente), {@code "map": "forward"} (como "local", com o "u" da textura na frente do
 * efeito: um risco reto segue a direção em que foi tocado), {@code "map": "local"} (a textura fica centrada na origem, cobrindo um círculo
 * de {@code tile} raios da instância, girando {@code spin} rad/tick: o círculo mágico desenhado no chão, seguindo o
 * relevo) e {@code "flicker"} (alfa sorteado a cada tick, 1 - flicker × sorteio; sem piscar com "reduzir clarões").
 *
 * <p><b>Pegadas</b> ({@code prints}): cada passo de quem anda dentro ({@link FxInstance#steps()}) deixa uma marca
 * virada para onde ia, que some em {@code life} ticks (curva {@code alpha} pela idade) e só aparece onde ainda há
 * lama.
 */
final class FxDecalLayer extends FxLayer {
    private static final double UV_WRAP = 64;
    private static final int FULL_BRIGHT = net.minecraft.client.renderer.LightTexture.FULL_BRIGHT;
    private static final int MAX_PRINTS = 48;

    record Pass(ResourceLocation texture, float tile, float scrollU, float scrollV, FxColorCurve color, FxCurve alpha,
                String rim, boolean additive, boolean local, float spin, float flicker, boolean forward) {}

    record Prints(ResourceLocation texture, float size, int life, FxColorCurve color, FxCurve alpha) {}

    final FxCurve radius;
    final float noise;
    final float noiseScale;
    final float soft;
    final float rimWidth;
    final float[] rimColor;
    final int search;
    final float lift;
    final int subdiv;
    final boolean drip;
    final List<Pass> passes;
    final Prints prints;

    FxDecalLayer(JsonObject json, int index) {
        super(json, index);
        this.radius = FxCurve.parse(json.get("radius"), FxCurve.ONE);
        JsonObject edge = FxJson.object(json, "edge");
        this.noise = edge == null ? 0.2F : Math.max(0, FxJson.number(edge, "noise", 0.2F));
        this.noiseScale = edge == null ? 1.3F : Math.max(0.1F, FxJson.number(edge, "scale", 1.3F));
        this.soft = edge == null ? 0.3F : Math.max(0.02F, FxJson.number(edge, "soft", 0.3F));
        JsonObject rim = FxJson.object(json, "rim");
        this.rimWidth = rim == null ? 0.4F : Math.max(0.01F, FxJson.number(rim, "width", 0.4F));
        this.rimColor = rim == null ? new float[] {1, 1, 1}
                : FxColorCurve.hex(FxJson.string(rim, "color", "#ffffff"));
        this.search = Math.max(0, Math.min(8, FxJson.integer(json, "search", 3)));
        this.lift = FxJson.number(json, "lift", 0.015F);
        this.subdiv = Math.max(1, Math.min(8, FxJson.integer(json, "subdiv", 4)));
        this.drip = FxJson.bool(json, "drip", true);
        JsonArray array = json.getAsJsonArray("passes");
        if (array == null || array.isEmpty()) {
            throw new IllegalArgumentException("decalque sem \"passes\"");
        }
        List<Pass> parsed = new ArrayList<>();
        for (JsonElement e : array) {
            JsonObject p = e.getAsJsonObject();
            String r = FxJson.string(p, "rim", "none");
            if (!List.of("none", "tint", "fade").contains(r)) {
                throw new IllegalArgumentException("rim desconhecido: " + r);
            }
            JsonArray sc = p.getAsJsonArray("scroll");
            if (sc != null && sc.size() != 2) {
                throw new IllegalArgumentException("\"scroll\" precisa de [u, v]");
            }
            String blend = FxJson.string(p, "blend", "translucent");
            if (!List.of("translucent", "additive").contains(blend)) {
                throw new IllegalArgumentException("blend desconhecido: " + blend);
            }
            String map = FxJson.string(p, "map", "world");
            if (!List.of("world", "local", "forward").contains(map)) {
                throw new IllegalArgumentException("map desconhecido: " + map);
            }
            parsed.add(new Pass(texture(FxJson.string(p, "texture", "")),
                    Math.max(0.05F, FxJson.number(p, "tile", 2)),
                    sc == null ? 0F : sc.get(0).getAsFloat(),
                    sc == null ? 0F : sc.get(1).getAsFloat(),
                    FxColorCurve.parse(p.get("color"), FxColorCurve.WHITE),
                    FxCurve.parse(p.get("alpha"), FxCurve.ONE), r, blend.equals("additive"), !map.equals("world"),
                    FxJson.number(p, "spin", 0), Mth.clamp(FxJson.number(p, "flicker", 0), 0F, 1F),
                    map.equals("forward")));
        }
        this.passes = List.copyOf(parsed);
        JsonObject pr = FxJson.object(json, "prints");
        this.prints = pr == null ? null : new Prints(texture(FxJson.string(pr, "texture", "")),
                Math.max(0.05F, FxJson.number(pr, "size", 0.3F)), Math.max(1, FxJson.integer(pr, "life", 80)),
                FxColorCurve.parse(pr.get("color"), FxColorCurve.WHITE),
                FxCurve.parse(pr.get("alpha"), FxCurve.ONE));
    }

    private static ResourceLocation texture(String id) {
        if (id.isEmpty()) {
            throw new IllegalArgumentException("passe sem \"texture\"");
        }
        return ResourceLocation.parse(id).withPath(path -> "textures/fx/" + path + ".png");
    }

    @Override
    boolean drawn() {
        return true;
    }

    @Override
    boolean usesSteps() {
        return prints != null;
    }

    // --------------------------------------------------------------------------------------------- estado

    /** Uma coluna: altura da superfície, luz e os vértices da subdivisão ({@code (n+1)²}, x varia mais rápido). */
    static final class Column {
        final int bx;
        final int bz;
        final double y;
        final BlockPos air;
        final double[] dist;
        final double[] wob;
        float[] mask;
        float[] rim;

        Column(int bx, int bz, double y, BlockPos air, int verts) {
            this.bx = bx;
            this.bz = bz;
            this.y = y;
            this.air = air;
            this.dist = new double[verts];
            this.wob = new double[verts];
        }
    }

    /** Face vertical entre duas colunas: {@code n+1} pontos ao longo da aresta, de {@code low} a {@code high}. */
    record Wall(double[] x, double[] z, double[] dist, double[] wob, double low, double high, BlockPos air,
                boolean alongZ) {}

    record Print(double x, double z, float yaw, long born) {}

    static final class State {
        Vec3 builtAt;
        float builtScale;
        final List<Column> columns = new ArrayList<>();
        final Map<Long, Column> byPos = new HashMap<>();
        final List<Wall> walls = new ArrayList<>();
        final ArrayDeque<Print> prints = new ArrayDeque<>();
    }

    private State state(FxInstance instance) {
        return (State) instance.state.computeIfAbsent(this, k -> new State());
    }

    // --------------------------------------------------------------------------------------------- tick

    @Override
    void tick(FxInstance instance, int tick, int late) {
        if (prints == null || !active(tick) || instance.steps().isEmpty()) {
            return;
        }
        State s = state(instance);
        long now = instance.level.getGameTime();
        for (FxInstance.Step step : instance.steps()) {
            s.prints.addLast(new Print(step.pos().x, step.pos().z, step.yaw(), now));
            while (s.prints.size() > MAX_PRINTS) {
                s.prints.removeFirst();
            }
        }
    }

    // --------------------------------------------------------------------------------------------- malha

    /** Ruído da borda num ponto local (blocos a partir da origem): duas oitavas, em [-1, 1]. */
    double wobble(long seed, double lx, double lz) {
        long a = seed ^ hash;
        double s = 1.0 / noiseScale;
        return 0.65 * FxNoise.sample(a, lx * s, 0, lz * s)
                + 0.35 * FxNoise.sample(FxRandom.mix(a), lx * s * 2.3, 0, lz * s * 2.3);
    }

    private void build(FxInstance instance, State s) {
        s.columns.clear();
        s.byPos.clear();
        s.walls.clear();
        Vec3 o = instance.origin();
        s.builtAt = o;
        s.builtScale = instance.scale;
        double reach = instance.def.radius * instance.scale * radius.max() * (1 + noise) + 0.5;
        int r = (int) Math.ceil(reach);
        int cx = Mth.floor(o.x);
        int cz = Mth.floor(o.z);
        int y0 = Mth.floor(o.y - 0.01);
        int n = subdiv;
        ClientLevel level = instance.level;
        for (int dx = -r; dx <= r; dx++) {
            for (int dz = -r; dz <= r; dz++) {
                int bx = cx + dx;
                int bz = cz + dz;
                double nearX = Mth.clamp(o.x, bx, bx + 1) - o.x;
                double nearZ = Mth.clamp(o.z, bz, bz + 1) - o.z;
                if (nearX * nearX + nearZ * nearZ > reach * reach) {
                    continue;
                }
                Column col = surface(level, bx, bz, y0, (n + 1) * (n + 1));
                if (col == null) {
                    continue;
                }
                for (int j = 0; j <= n; j++) {
                    for (int i = 0; i <= n; i++) {
                        double lx = bx + i / (double) n - o.x;
                        double lz = bz + j / (double) n - o.z;
                        int k = j * (n + 1) + i;
                        col.dist[k] = Math.sqrt(lx * lx + lz * lz);
                        col.wob[k] = wobble(instance.seed, lx, lz);
                    }
                }
                s.columns.add(col);
                s.byPos.put(key(bx, bz), col);
            }
        }
        if (drip) {
            for (Column a : s.columns) {
                wall(instance, s, a, s.byPos.get(key(a.bx + 1, a.bz)), false);
                wall(instance, s, a, s.byPos.get(key(a.bx, a.bz + 1)), true);
            }
        }
    }

    private static long key(int x, int z) {
        return ((long) x << 32) ^ (z & 0xFFFFFFFFL);
    }

    /** A superfície da coluna mais perto de {@code y0} (o bloco do chão da origem), ou null. */
    private Column surface(ClientLevel level, int bx, int bz, int y0, int verts) {
        BlockPos.MutableBlockPos pos = new BlockPos.MutableBlockPos();
        for (int k = 0; k <= 2 * search; k++) {
            int y = y0 + ((k & 1) == 0 ? -(k / 2) : (k + 1) / 2);
            pos.set(bx, y, bz);
            BlockState state = level.getBlockState(pos);
            if (!state.getFluidState().isEmpty()) {
                if (y == y0) {
                    return null;          // água ou lava no chão: sem lama
                }
                continue;
            }
            VoxelShape shape = state.getCollisionShape(level, pos);
            if (shape.isEmpty()) {
                continue;
            }
            double top = shape.max(Direction.Axis.Y);
            BlockPos above = pos.above();
            BlockState up = level.getBlockState(above);
            if (top > 1.0 || !up.getCollisionShape(level, above).isEmpty() || !up.getFluidState().isEmpty()) {
                continue;                 // cerca, muro, ou não é a face de cima
            }
            return new Column(bx, bz, y + top, top < 1.0 ? pos.immutable() : above.immutable(), verts);
        }
        return null;
    }

    private void wall(FxInstance instance, State s, Column a, Column b, boolean alongZ) {
        if (b == null || Math.abs(a.y - b.y) < 0.05) {
            return;
        }
        Column low = a.y < b.y ? a : b;
        int n = subdiv;
        double[] x = new double[n + 1];
        double[] z = new double[n + 1];
        double[] dist = new double[n + 1];
        double[] wob = new double[n + 1];
        Vec3 o = instance.origin();
        for (int i = 0; i <= n; i++) {
            //  aresta comum: x = a.bx + 1 (vizinho em +x) ou z = a.bz + 1 (vizinho em +z)
            x[i] = alongZ ? a.bx + i / (double) n : a.bx + 1;
            z[i] = alongZ ? a.bz + 1 : a.bz + i / (double) n;
            double lx = x[i] - o.x;
            double lz = z[i] - o.z;
            dist[i] = Math.sqrt(lx * lx + lz * lz);
            wob[i] = wobble(instance.seed, lx, lz);
        }
        s.walls.add(new Wall(x, z, dist, wob, low.y, Math.max(a.y, b.y), low.air, alongZ));
    }

    // --------------------------------------------------------------------------------------------- desenho

    private float mask(double dist, double wob, double r) {
        if (r <= 1.0E-4) {
            return 0;
        }
        double e = r * (1 + noise * wob) - dist;
        float m = (float) Mth.clamp(e / soft, 0, 1);
        return m * m * (3 - 2 * m);
    }

    private float rim(double dist, double wob, double r) {
        double e = r * (1 + noise * wob) - dist;
        return (float) (1 - Mth.clamp(e / rimWidth, 0, 1));
    }

    @Override
    void render(FxInstance instance, FxRender ctx) {
        float tick = instance.renderTick(ctx.partialTick());
        if (tick < from || tick > to + 1) {
            return;
        }
        State s = state(instance);
        if (s.builtAt == null || s.builtAt.distanceToSqr(instance.origin()) > 0.25
                || Math.abs(s.builtScale - instance.scale) > 0.1F * Math.max(0.1F, s.builtScale)) {
            build(instance, s);
        }
        if (s.columns.isEmpty()) {
            return;
        }
        float t = Mth.clamp(to > from ? (tick - from) / (to - from) : 0F, 0F, 1F);
        double r = instance.def.radius * instance.scale * radius.at(t);
        int n = subdiv;
        int verts = (n + 1) * (n + 1);
        for (Column c : s.columns) {
            if (c.mask == null) {
                c.mask = new float[verts];
                c.rim = new float[verts];
            }
            for (int k = 0; k < verts; k++) {
                c.mask[k] = mask(c.dist[k], c.wob[k], r);
                c.rim[k] = rim(c.dist[k], c.wob[k], r);
            }
        }
        ClientLevel level = instance.level;
        Map<BlockPos, Integer> light = new HashMap<>();
        PoseStack.Pose pose = ctx.pose().last();
        Vec3 cam = ctx.camera();
        double clock = instance.renderClock(ctx.partialTick());
        float[] rgb = new float[3];
        Vec3 center = instance.renderOrigin(ctx.partialTick());
        for (int pi = 0; pi < passes.size(); pi++) {
            Pass pass = passes.get(pi);
            float alpha = pass.alpha.at(t);
            if (pass.flicker > 0) {
                alpha *= (float) (1 - pass.flicker * FxSettings.flickerScale()
                        * FxRandom.of(instance.tickSeed(), hash, pi, (long) Math.floor(tick)).nextDouble());
            }
            if (alpha <= 0.003F) {
                continue;
            }
            pass.color.at(t, rgb);
            float su = (float) frac(pass.scrollU * clock);
            float sv = (float) frac(pass.scrollV * clock);
            //  mapa local: o "tile" é o raio coberto pela textura, em raios da instância
            double half = pass.tile * instance.def.radius * instance.scale;
            double rot = pass.spin * clock;
            if (pass.forward) {
                //  "forward": o mapa local girado para a frente do efeito (o risco reto ao longo da linha, R5)
                Vec3 fwd = instance.forwardDir();
                rot += Math.atan2(fwd.z, fwd.x);
            }
            double[] lm = pass.local ? new double[] {center.x, center.z, Math.cos(rot), Math.sin(rot), half} : null;
            VertexConsumer vc = ctx.buffer(pass.additive ? FxRenderTypes.meshAdditive(pass.texture)
                    : RenderType.entityTranslucent(pass.texture));
            for (Column c : s.columns) {
                int packed = pass.additive ? FULL_BRIGHT
                        : light.computeIfAbsent(c.air, p -> LevelRenderer.getLightColor(level, p));
                double ox = Math.floor(c.bx / UV_WRAP) * UV_WRAP;
                double oz = Math.floor(c.bz / UV_WRAP) * UV_WRAP;
                double y = c.y + lift;
                for (int j = 0; j < n; j++) {
                    for (int i = 0; i < n; i++) {
                        int k00 = j * (n + 1) + i;
                        int k10 = k00 + 1;
                        int k01 = k00 + n + 1;
                        int k11 = k01 + 1;
                        if (c.mask[k00] + c.mask[k10] + c.mask[k01] + c.mask[k11] <= 0F) {
                            continue;
                        }
                        double x0 = c.bx + i / (double) n;
                        double x1 = c.bx + (i + 1) / (double) n;
                        double z0 = c.bz + j / (double) n;
                        double z1 = c.bz + (j + 1) / (double) n;
                        top(vc, pose, cam, pass, rgb, alpha, c, k00, x0, y, z0, ox, oz, su, sv, packed, lm);
                        top(vc, pose, cam, pass, rgb, alpha, c, k01, x0, y, z1, ox, oz, su, sv, packed, lm);
                        top(vc, pose, cam, pass, rgb, alpha, c, k11, x1, y, z1, ox, oz, su, sv, packed, lm);
                        top(vc, pose, cam, pass, rgb, alpha, c, k10, x1, y, z0, ox, oz, su, sv, packed, lm);
                    }
                }
            }
            for (Wall w : s.walls) {
                int packed = pass.additive ? FULL_BRIGHT
                        : light.computeIfAbsent(w.air(), p -> LevelRenderer.getLightColor(level, p));
                for (int i = 0; i < n; i++) {
                    float m0 = mask(w.dist()[i], w.wob()[i], r);
                    float m1 = mask(w.dist()[i + 1], w.wob()[i + 1], r);
                    if (m0 + m1 <= 0F) {
                        continue;
                    }
                    float f0 = rim(w.dist()[i], w.wob()[i], r);
                    float f1 = rim(w.dist()[i + 1], w.wob()[i + 1], r);
                    side(vc, pose, cam, pass, rgb, alpha, m0, f0, w, i, w.high(), su, sv, packed, lm);
                    side(vc, pose, cam, pass, rgb, alpha, m0, f0, w, i, w.low(), su, sv, packed, lm);
                    side(vc, pose, cam, pass, rgb, alpha, m1, f1, w, i + 1, w.low(), su, sv, packed, lm);
                    side(vc, pose, cam, pass, rgb, alpha, m1, f1, w, i + 1, w.high(), su, sv, packed, lm);
                }
            }
        }
        if (prints != null && !s.prints.isEmpty()) {
            renderPrints(instance, ctx, s, r, light);
        }
    }

    private static double frac(double v) {
        return v - Math.floor(v);
    }

    private void top(VertexConsumer vc, PoseStack.Pose pose, Vec3 cam, Pass pass, float[] rgb, float alpha, Column c,
                     int k, double x, double y, double z, double ox, double oz, float su, float sv, int light,
                     double[] lm) {
        float m = c.mask[k];
        float f = c.rim[k];
        if (lm != null) {
            emit(vc, pose, cam, pass, rgb, alpha, m, f, x, y, z, localU(lm, x, z), localV(lm, x, z), light, 0, 1, 0);
            return;
        }
        emit(vc, pose, cam, pass, rgb, alpha, m, f, x, y, z,
                (float) ((x - ox) / pass.tile) + su, (float) ((z - oz) / pass.tile) + sv, light, 0, 1, 0);
    }

    /** Mapa local: {cx, cz, cos, sin, raio coberto}; a textura vai de 0 a 1 no quadrado em volta do círculo. */
    private static float localU(double[] lm, double x, double z) {
        double dx = x - lm[0];
        double dz = z - lm[1];
        return (float) (0.5 + (dx * lm[2] + dz * lm[3]) / (2 * lm[4]));
    }

    private static float localV(double[] lm, double x, double z) {
        double dx = x - lm[0];
        double dz = z - lm[1];
        return (float) (0.5 + (-dx * lm[3] + dz * lm[2]) / (2 * lm[4]));
    }

    private void side(VertexConsumer vc, PoseStack.Pose pose, Vec3 cam, Pass pass, float[] rgb, float alpha,
                      float m, float f, Wall w, int i, double y, float su, float sv, int light, double[] lm) {
        double x = w.x()[i];
        double z = w.z()[i];
        if (lm != null) {
            emit(vc, pose, cam, pass, rgb, alpha, m, f, x, y + lift, z, localU(lm, x, z), localV(lm, x, z), light,
                    w.alongZ() ? 0 : 1, 0, w.alongZ() ? 1 : 0);
            return;
        }
        double along = w.alongZ() ? x : z;
        double o = Math.floor(along / UV_WRAP) * UV_WRAP;
        float u = (float) ((along - o) / pass.tile) + su;
        float v = (float) (frac(y / pass.tile)) + sv;
        emit(vc, pose, cam, pass, rgb, alpha, m, f, x, y + lift, z, u, v, light,
                w.alongZ() ? 0 : 1, 0, w.alongZ() ? 1 : 0);
    }

    private void emit(VertexConsumer vc, PoseStack.Pose pose, Vec3 cam, Pass pass, float[] rgb, float alpha, float m,
                      float f, double x, double y, double z, float u, float v, int light, float nx, float ny,
                      float nz) {
        float r = rgb[0];
        float g = rgb[1];
        float b = rgb[2];
        float a = alpha * m;
        switch (pass.rim) {
            case "tint" -> {
                r += (rimColor[0] - r) * f;
                g += (rimColor[1] - g) * f;
                b += (rimColor[2] - b) * f;
            }
            case "fade" -> a *= 1 - f;
            default -> { }
        }
        if (pass.additive) {
            //  soma ONE, ONE: a cor vai multiplicada pelo alfa
            r *= a;
            g *= a;
            b *= a;
            a = 1F;
        }
        vc.addVertex(pose, (float) (x - cam.x), (float) (y - cam.y), (float) (z - cam.z))
                .setColor(r, g, b, a)
                .setUv(u, v)
                .setOverlay(OverlayTexture.NO_OVERLAY)
                .setLight(light)
                .setNormal(pose, nx, ny, nz);
    }

    private void renderPrints(FxInstance instance, FxRender ctx, State s, double r, Map<BlockPos, Integer> light) {
        long now = instance.level.getGameTime();
        float partial = ctx.partialTick();
        Vec3 o = s.builtAt;
        PoseStack.Pose pose = ctx.pose().last();
        Vec3 cam = ctx.camera();
        VertexConsumer vc = ctx.buffer(RenderType.entityTranslucent(prints.texture));
        float[] rgb = new float[3];
        s.prints.removeIf(p -> now - p.born > prints.life);
        for (Print p : s.prints) {
            Column c = s.byPos.get(key(Mth.floor(p.x), Mth.floor(p.z)));
            if (c == null) {
                continue;
            }
            double lx = p.x - o.x;
            double lz = p.z - o.z;
            float m = mask(Math.sqrt(lx * lx + lz * lz), wobble(instance.seed, lx, lz), r);
            float age = Mth.clamp((now - p.born + partial) / prints.life, 0F, 1F);
            float a = prints.alpha.at(age) * m;
            if (a <= 0.003F) {
                continue;
            }
            prints.color.at(age, rgb);
            int packed = light.computeIfAbsent(c.air, q -> LevelRenderer.getLightColor(instance.level, q));
            double y = c.y + lift * 2;
            double h = prints.size;
            double fx = Math.cos(p.yaw) * h;
            double fz = Math.sin(p.yaw) * h;
            double sx = -fz * 0.6;
            double sz = fx * 0.6;
            //  marca alongada na direção do passo (o sprite tem a ponta do pé em v = 0)
            print(vc, pose, cam, p.x + fx - sx, y, p.z + fz - sz, 0, 0, rgb, a, packed);
            print(vc, pose, cam, p.x - fx - sx, y, p.z - fz - sz, 0, 1, rgb, a, packed);
            print(vc, pose, cam, p.x - fx + sx, y, p.z - fz + sz, 1, 1, rgb, a, packed);
            print(vc, pose, cam, p.x + fx + sx, y, p.z + fz + sz, 1, 0, rgb, a, packed);
        }
    }

    private static void print(VertexConsumer vc, PoseStack.Pose pose, Vec3 cam, double x, double y, double z, float u,
                              float v, float[] rgb, float a, int light) {
        vc.addVertex(pose, (float) (x - cam.x), (float) (y - cam.y), (float) (z - cam.z))
                .setColor(rgb[0], rgb[1], rgb[2], a)
                .setUv(u, v)
                .setOverlay(OverlayTexture.NO_OVERLAY)
                .setLight(light)
                .setNormal(pose, 0, 1, 0);
    }
}
