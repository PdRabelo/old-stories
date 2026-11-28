package com.oldstories.fx.client;

import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Set;

import com.google.gson.JsonObject;
import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import com.oldstories.fx.FxRandom;

import net.minecraft.client.Minecraft;
import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.client.renderer.LevelRenderer;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.block.model.BakedQuad;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.client.resources.model.BakedModel;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.Mth;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.block.RenderShape;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.client.RenderTypeHelper;
import net.neoforged.neoforge.client.model.data.ModelData;

/**
 * Camada {@code ground_wave}: o chão de verdade subindo numa onda que corre para a frente (o Tremor). O cliente
 * desenha <b>o modelo do próprio bloco</b> de cada coluna (o mesmo do mundo: textura de cada face, a variante
 * sorteada pela posição como no chunk, a cor do bioma na grama), alinhado na grade, erguido e tombando um pouco
 * para a frente quando a crista passa, e depois assentado. Opcionalmente, uma rachadura no topo de cada coluna
 * depois que ela assenta.
 *
 * <pre>
 * {"type": "ground_wave", "name": "onda", "from": 0, "to": 0, "essential": true,
 *  "speed": 1.0, "start": 1.0, "length": 10.5, "width": 1.5,     blocos/tick da crista; de onde a onde; meia largura
 *  "search": 2, "lag": 0.6,                                        degrau por fileira; atraso (ticks) por bloco do eixo
 *  "life": 10, "rise": [[0, 0], [0.3, 1], [0.55, 0.85], [1, 0]],  ticks no ar; altura pela vida (fração de height)
 *  "height": 0.6, "jitter": 0.25, "tilt": 0.18,                    blocos; variação por coluna; tombo (rad) no pico
 *  "crack": {"texture": "oldstories:tremor_crack", "life": 40,
 *            "alpha": [[0, 0.9], [0.6, 0.9], [1, 0]]}}
 * </pre>
 *
 * <ul>
 *   <li>Tudo é calculado no tick {@code from} (o primeiro que a instância toca; atrasada, a crista já anda): a
 *       linha do eixo, de {@code start} a {@code length} blocos à frente da origem, amostrada a cada 0,5 bloco, e em
 *       cada ponto as colunas de {@code -width} a {@code width} para o lado. A coluna é o bloco com colisão cuja
 *       face de cima tem ar (ou planta) em cima, buscado a até {@code search} blocos da altura da fileira anterior.
 *       Sem chão no eixo (parede alta ou buraco fundo), a onda <b>para ali</b>, como a zona com
 *       {@code "blocked": "end"}.</li>
 *   <li>Cada coluna sobe quando a crista chega a ela: {@code (distância − start) / speed + lag × |lado|} ticks
 *       depois do {@code from}; fica {@code life} ticks no ar, com altura {@code height × rise(t) × (1 + jitter ×
 *       sorteio)} e tombo {@code tilt × rise(t)} para a frente. Abaixo de 0,02 bloco não desenha (seria o bloco do
 *       mundo no mesmo lugar, piscando).</li>
 *   <li>Só blocos de modelo comum ({@code RenderShape.MODEL}). A planta em cima do bloco fica no lugar (o bloco
 *       erguido a engole e ela sai pelo topo, como chão empurrado de baixo).</li>
 *   <li>Desenho: tipo de entidade do bloco (sólido/recorte), luz do ar em cima da coluna, tinta do bioma pelo
 *       {@code BlockColors} com o mundo (o {@code renderSingleBlock} do jogo pinta a grama de verde genérico).</li>
 *   <li>Sorteio por coluna: {@code FxRandom.of(semente, hash(nome), x, z)}: altura e depois giro da rachadura.
 *       Mesmos lugares e alturas em todos os clientes.</li>
 * </ul>
 *
 * <p><b>Modo anel</b> ({@code "mode": "ring"}; o padrão é {@code "line"}): a onda sai da origem para todos os lados,
 * como o impacto da queda da gárgula.
 * <pre>
 * {"type": "ground_wave", "name": "anel", "mode": "ring", "from": 0, "to": 0, "essential": true,
 *  "speed": 1.0, "start": 0, "length": 3.75, "search": 2,           blocos/tick do anel; raio de dentro e de fora
 *  "life": 12, "rise": [...], "height": 0.9, "edge": 0.45,           altura no centro; fração dela na borda
 *  "jitter": 0.2, "tilt": 0.12}                                      tombo para fora (rad) no pico
 * </pre>
 * <ul>
 *   <li>Colunas: todo bloco cujo centro fica entre {@code start} e {@code length} da origem (no plano), por ordem
 *       de distância (o limite de colunas corta as de fora). O chão é buscado a até {@code search} blocos da altura
 *       da origem; coluna sem chão fica de fora (o resto do anel segue). {@code width} e {@code lag} não valem.</li>
 *   <li>Cada coluna sobe {@code (distância − start) / speed} ticks depois do {@code from}, com a altura do modo linha
 *       vezes a queda até a borda: 1 em {@code start}, {@code edge} em {@code length}. O tombo é para fora, na
 *       direção da origem para a coluna (a do centro não tomba).</li>
 * </ul>
 * Espelho em {@code art/forge/fx/v2/sim.py} ({@code GroundWaveLayer}).
 */
final class FxGroundWaveLayer extends FxLayer {
    private static final int MAX_COLUMNS = 400;
    private static final double STEP = 0.5;

    final boolean ring;
    final float edge;
    final float speed;
    final float start;
    final float length;
    final float width;
    final int search;
    final float lag;
    final float life;
    final FxCurve rise;
    final float height;
    final float jitter;
    final float tilt;
    final ResourceLocation crackTexture;
    final float crackLife;
    final FxCurve crackAlpha;

    FxGroundWaveLayer(JsonObject json, int index) {
        super(json, index);
        String mode = FxJson.string(json, "mode", "line");
        if (!mode.equals("line") && !mode.equals("ring")) {
            throw new IllegalArgumentException("mode \"" + mode + "\" (aceitos: line, ring)");
        }
        this.ring = mode.equals("ring");
        this.edge = Mth.clamp(FxJson.number(json, "edge", 1F), 0F, 2F);
        this.speed =Math.max(0.05F, FxJson.number(json, "speed", 1F));
        this.start = Math.max(0F, FxJson.number(json, "start", 1F));
        this.length = Math.max(start, FxJson.number(json, "length", 10F));
        this.width = Mth.clamp(FxJson.number(json, "width", 1.5F), 0F, 8F);
        this.search = Mth.clamp(FxJson.integer(json, "search", 2), 0, 6);
        this.lag = Math.max(0F, FxJson.number(json, "lag", 0F));
        this.life = Math.max(1F, FxJson.number(json, "life", 10F));
        this.rise = FxCurve.parse(json.get("rise"), FxCurve.ONE);
        this.height = FxJson.number(json, "height", 0.6F);
        this.jitter = Mth.clamp(FxJson.number(json, "jitter", 0F), 0F, 1F);
        this.tilt = FxJson.number(json, "tilt", 0F);
        JsonObject crack = FxJson.object(json, "crack");
        if (crack != null) {
            String id = FxJson.string(crack, "texture", "");
            if (id.isEmpty()) {
                throw new IllegalArgumentException("crack sem \"texture\"");
            }
            this.crackTexture = ResourceLocation.parse(id).withPath(path -> "textures/fx/" + path + ".png");
            this.crackLife = Math.max(1F, FxJson.number(crack, "life", 40F));
            this.crackAlpha = FxCurve.parse(crack.get("alpha"), FxCurve.ONE);
        } else {
            this.crackTexture = null;
            this.crackLife = 0F;
            this.crackAlpha = FxCurve.ZERO;
        }
    }

    /** Até a última coluna assentar e a rachadura dela sumir. */
    @Override
    int tail() {
        if (ring) {
            return (int) Math.ceil((length - start) / speed + life + crackLife);
        }
        return (int) Math.ceil((length - start) / speed + lag * (width + 0.5F) + life + crackLife);
    }

    @Override
    boolean drawn() {
        return true;
    }

    /** Uma coluna: quando sobe, quanto (sorteio × queda até a borda), giro da rachadura e eixo do tombo. */
    private record Column(BlockPos pos, BlockState state, float born, float lift, int crackTurn, float axisX,
                          float axisZ) {}

    private static final class State {
        final List<Column> columns = new ArrayList<>();
        double t0;
    }

    // --------------------------------------------------------------------------------------------- tick

    @Override
    void tick(FxInstance instance, int tick, int late) {
        if (tick != from || instance.state.containsKey(this)) {
            return;
        }
        State s = new State();
        s.t0 = instance.renderClock(0) - late;
        instance.state.put(this, s);
        if (ring) {
            buildRing(instance, s);
        } else {
            build(instance, s);
        }
    }

    private void build(FxInstance instance, State s) {
        ClientLevel level = instance.level;
        Vec3 o = instance.origin();
        Vec3 fw = instance.forwardDir();
        Vec3 side = new Vec3(-fw.z, 0, fw.x);
        Set<Long> seen = new HashSet<>();
        BlockPos.MutableBlockPos pos = new BlockPos.MutableBlockPos();
        int rowY = Mth.floor(o.y - 0.01);
        for (double d = start; d <= length + 1.0E-6; d += STEP) {
            Vec3 axis = o.add(fw.scale(d));
            int y = ground(level, Mth.floor(axis.x), rowY, Mth.floor(axis.z), search, pos);
            if (y == Integer.MIN_VALUE) {
                return;                       // parede ou buraco: a onda para aqui
            }
            rowY = y;
            float born = (float) ((d - start) / speed);
            for (double l = -width; l <= width + 1.0E-6; l += STEP) {
                Vec3 p = axis.add(side.scale(l));
                int bx = Mth.floor(p.x);
                int bz = Mth.floor(p.z);
                long key = BlockPos.asLong(bx, 0, bz);
                if (!seen.add(key)) {
                    continue;
                }
                int cy = ground(level, bx, rowY, bz, 1, pos);
                if (cy == Integer.MIN_VALUE) {
                    continue;
                }
                BlockPos at = new BlockPos(bx, cy, bz);
                BlockState state = level.getBlockState(at);
                //  ordem dos sorteios: a mesma do sim.py
                FxRandom rnd = FxRandom.of(instance.seed, hash, bx, bz);
                float lift = (float) (1 + jitter * (rnd.nextDouble() * 2 - 1));
                int turn = rnd.nextInt(4);
                if (state.getRenderShape() != RenderShape.MODEL || s.columns.size() >= MAX_COLUMNS) {
                    continue;
                }
                //  tombo para a frente = giro em volta do eixo lateral
                s.columns.add(new Column(at, state, born + lag * (float) Math.abs(l), lift, turn, (float) -fw.z,
                        (float) fw.x));
            }
        }
    }

    /** Modo anel: as colunas em volta da origem, de {@code start} a {@code length}, da mais perto para a mais longe. */
    private void buildRing(FxInstance instance, State s) {
        ClientLevel level = instance.level;
        Vec3 o = instance.origin();
        BlockPos.MutableBlockPos pos = new BlockPos.MutableBlockPos();
        int y0 = Mth.floor(o.y - 0.01);
        record Spot(int bx, int bz, double dx, double dz, double d) {}
        List<Spot> spots = new ArrayList<>();
        for (int bx = Mth.floor(o.x - length); bx <= Mth.floor(o.x + length); bx++) {
            for (int bz = Mth.floor(o.z - length); bz <= Mth.floor(o.z + length); bz++) {
                double dx = bx + 0.5 - o.x;
                double dz = bz + 0.5 - o.z;
                double d = Math.sqrt(dx * dx + dz * dz);
                if (d >= start && d <= length + 1.0E-6) {
                    spots.add(new Spot(bx, bz, dx, dz, d));
                }
            }
        }
        spots.sort((a, b) -> Double.compare(a.d, b.d));
        float span = length - start;
        for (Spot p : spots) {
            if (s.columns.size() >= MAX_COLUMNS) {
                return;
            }
            int cy = ground(level, p.bx, y0, p.bz, search, pos);
            if (cy == Integer.MIN_VALUE) {
                continue;
            }
            BlockPos at = new BlockPos(p.bx, cy, p.bz);
            BlockState state = level.getBlockState(at);
            //  ordem dos sorteios: a mesma do sim.py
            FxRandom rnd = FxRandom.of(instance.seed, hash, p.bx, p.bz);
            float lift = (float) (1 + jitter * (rnd.nextDouble() * 2 - 1));
            int turn = rnd.nextInt(4);
            if (state.getRenderShape() != RenderShape.MODEL) {
                continue;
            }
            float frac = span > 1.0E-4F ? Mth.clamp((float) (p.d - start) / span, 0F, 1F) : 0F;
            float falloff = 1F + (edge - 1F) * frac;
            //  tombo para fora: o "para a frente" do modo linha com a frente apontando da origem para a coluna
            float ax = 0F;
            float az = 0F;
            if (p.d > 1.0E-3) {
                ax = (float) (-p.dz / p.d);
                az = (float) (p.dx / p.d);
            }
            s.columns.add(new Column(at, state, (float) ((p.d - start) / speed), lift * falloff, turn, ax, az));
        }
    }

    /** Altura do bloco de chão da coluna (x, z) mais perto de {@code y0}, até {@code reach} acima e abaixo. */
    private static int ground(ClientLevel level, int x, int y0, int z, int reach, BlockPos.MutableBlockPos pos) {
        for (int k = 0; k <= 2 * reach; k++) {
            int y = y0 + ((k & 1) == 0 ? -(k / 2) : (k + 1) / 2);
            pos.set(x, y, z);
            BlockState state = level.getBlockState(pos);
            if (state.isAir() || !state.getFluidState().isEmpty() || state.getCollisionShape(level, pos).isEmpty()) {
                continue;
            }
            pos.set(x, y + 1, z);
            if (!level.getBlockState(pos).getCollisionShape(level, pos).isEmpty()) {
                continue;
            }
            return y;
        }
        return Integer.MIN_VALUE;
    }

    // --------------------------------------------------------------------------------------------- desenho

    @Override
    void render(FxInstance instance, FxRender ctx) {
        State s = (State) instance.state.get(this);
        if (s == null || s.columns.isEmpty()) {
            return;
        }
        double now = instance.renderClock(ctx.partialTick()) - s.t0;
        Minecraft mc = Minecraft.getInstance();
        ClientLevel level = instance.level;
        Vec3 cam = ctx.camera();
        PoseStack pose = ctx.pose();
        RandomSource random = RandomSource.create();
        for (Column c : s.columns) {
            double age = now - c.born;
            if (age < 0) {
                continue;
            }
            if (age < life) {
                float r = rise.at((float) (age / life));
                float up = height * r * c.lift;
                if (up > 0.02F) {
                    drawBlock(mc, level, pose, ctx, random, c, up, tilt * r, cam);
                }
            } else if (crackTexture != null && age < life + crackLife) {
                float a = Mth.clamp(crackAlpha.at((float) ((age - life) / crackLife)), 0F, 1F);
                if (a > 0.003F) {
                    drawCrack(level, pose, ctx, c, a, cam);
                }
            }
        }
    }

    private static final Direction[] FACES = Direction.values();

    private void drawBlock(Minecraft mc, ClientLevel level, PoseStack pose, FxRender ctx, RandomSource random,
                           Column c, float up, float angle, Vec3 cam) {
        BlockState state = c.state;
        BlockPos p = c.pos;
        BakedModel model = mc.getBlockRenderer().getBlockModel(state);
        int color = mc.getBlockColors().getColor(state, level, p, 0);
        float r = color == -1 ? 1F : (color >> 16 & 0xFF) / 255F;
        float g = color == -1 ? 1F : (color >> 8 & 0xFF) / 255F;
        float b = color == -1 ? 1F : (color & 0xFF) / 255F;
        int light = LevelRenderer.getLightColor(level, p.above());
        long seed = state.getSeed(p);
        pose.pushPose();
        pose.translate(p.getX() - cam.x + 0.5, p.getY() - cam.y + up + 0.5, p.getZ() - cam.z + 0.5);
        if (angle != 0 && (c.axisX != 0 || c.axisZ != 0)) {
            pose.mulPose(new org.joml.Quaternionf().rotateAxis(angle, c.axisX, 0, c.axisZ));
        }
        pose.translate(-0.5, -0.5, -0.5);
        PoseStack.Pose last = pose.last();
        random.setSeed(seed);
        for (RenderType rt : model.getRenderTypes(state, random, ModelData.EMPTY)) {
            VertexConsumer vc = ctx.buffer(RenderTypeHelper.getEntityRenderType(rt, false));
            for (Direction dir : FACES) {
                random.setSeed(seed);
                quads(vc, last, model.getQuads(state, dir, random, ModelData.EMPTY, rt), r, g, b, light);
            }
            random.setSeed(seed);
            quads(vc, last, model.getQuads(state, null, random, ModelData.EMPTY, rt), r, g, b, light);
        }
        pose.popPose();
    }

    private static void quads(VertexConsumer vc, PoseStack.Pose pose, List<BakedQuad> quads, float r, float g, float b,
                              int light) {
        for (BakedQuad q : quads) {
            if (q.isTinted()) {
                vc.putBulkData(pose, q, r, g, b, 1F, light, OverlayTexture.NO_OVERLAY);
            } else {
                vc.putBulkData(pose, q, 1F, 1F, 1F, 1F, light, OverlayTexture.NO_OVERLAY);
            }
        }
    }

    /** Rachadura: um quadrado no topo da coluna assentada, girado de 90 em 90 graus pelo sorteio. */
    private void drawCrack(ClientLevel level, PoseStack pose, FxRender ctx, Column c, float a, Vec3 cam) {
        BlockPos p = c.pos;
        VertexConsumer vc = ctx.buffer(RenderType.entityTranslucent(crackTexture));
        PoseStack.Pose last = pose.last();
        int light = LevelRenderer.getLightColor(level, p.above());
        float x0 = (float) (p.getX() - cam.x);
        float z0 = (float) (p.getZ() - cam.z);
        float y = (float) (p.getY() + 1.01 - cam.y);
        float[][] uv = {{0, 0}, {0, 1}, {1, 1}, {1, 0}};
        float[][] xz = {{0, 0}, {0, 1}, {1, 1}, {1, 0}};
        for (int i = 0; i < 4; i++) {
            float[] t = uv[(i + c.crackTurn) & 3];
            vc.addVertex(last, x0 + xz[i][0], y, z0 + xz[i][1])
                    .setColor(1F, 1F, 1F, a)
                    .setUv(t[0], t[1])
                    .setOverlay(OverlayTexture.NO_OVERLAY)
                    .setLight(light)
                    .setNormal(last, 0, 1, 0);
        }
    }
}
