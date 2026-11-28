package com.oldstories.fx.client;

import java.util.ArrayList;
import java.util.Iterator;
import java.util.List;

import org.joml.Quaternionf;
import org.joml.Vector3f;

import com.google.gson.JsonObject;
import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import com.oldstories.fx.FxRandom;

import net.minecraft.client.Minecraft;
import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.client.renderer.LevelRenderer;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.client.renderer.texture.TextureAtlas;
import net.minecraft.client.renderer.texture.TextureAtlasSprite;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.Mth;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.client.extensions.common.IClientBlockExtensions;

/**
 * Camada {@code block_debris}: pedaços com a textura dos blocos do lugar (docs/FORJA_EFEITOS_V2.md, 3.2). Os
 * destroços do furacão, que mudam com o chão por onde ele passa.
 *
 * <pre>
 * {"type": "block_debris", "name": "destrocos", "from": 10, "to": 69,
 *  "rate": 1.2, "burst": 0,
 *  "pick": {"radius": 1.0, "search": 3, "plants": 0.4},
 *  "life": [40, 70], "size": [0.06, 0.14],
 *  "radius": [[0, 1], [0.25, 0.45], [0.8, 0.7], [1, 1.4]],
 *  "height": [[0, 0], [0.75, 5], [1, 3]],
 *  "spin": [0.18, 0.32], "tumble": [0.1, 0.4],
 *  "alpha": [[0, 1], [0.85, 1], [1, 0]],
 *  "fallback": "minecraft:dirt"}
 * </pre>
 *
 * <ul>
 *   <li>Cada pedaço nasce num ponto do chão em volta (ângulo sorteado, distância {@code radius}(0) × raio da instância
 *       × uma folga sorteada de 0,75 a 1,15) e pega o bloco de lá: a face de cima sólida mais perto da altura da
 *       origem (até {@code search} acima e abaixo). Com chance {@code plants}, se em cima dela houver planta (grama,
 *       flor, folhagem sem colisão), leva a planta: um cartão chato com a figura inteira, em vez de cubo. Sem chão,
 *       {@code fallback}.</li>
 *   <li>Depois é só conta de tempo (sem física): gira em volta do eixo da instância ({@code spin} rad/tick, que
 *       anda junto quando a zona anda), com distância ao eixo {@code radius} (fração do raio) e altura
 *       {@code height} (blocos × escala) pela vida, e capota ({@code tumble} rad/tick, eixo sorteado). Desenhado a
 *       cada quadro com o tick parcial: liso.</li>
 *   <li>Textura: o ícone de partícula do bloco (o mesmo dos fragmentos de quebra), um quarto dele por face, como o
 *       {@code TerrainParticle}; tinta do bioma onde o jogo tinge (folhas, grama). Luz do mundo no pedaço.</li>
 *   <li>Sorteios pela semente (forma, tempo, giro, tamanho iguais em todos os clientes); o bloco sai do mundo de cada
 *       cliente. Qualidade: o sorteio de "fica" é o primeiro, como nas partículas. Até 200 pedaços por camada.</li>
 * </ul>
 * Espelho em {@code art/forge/fx/v2/sim.py} ({@code DebrisLayer}).
 */
final class FxDebrisLayer extends FxLayer {
    private static final int MAX_PIECES = 200;

    final FxCurve rate;
    final int burst;
    final float pickRadius;
    final int search;
    final float plants;
    final float[] life;
    final float[] size;
    final FxCurve radius;
    final FxCurve height;
    final float[] spin;
    final float[] tumble;
    final FxCurve alpha;
    /** Bloco de quando não há chão; resolvido no primeiro uso (o registro de blocos já existe então). */
    final ResourceLocation fallbackId;
    private BlockState fallback;

    FxDebrisLayer(JsonObject json, int index) {
        super(json, index);
        this.rate = FxCurve.parse(json.get("rate"), FxCurve.ZERO);
        this.burst = Math.max(0, FxJson.integer(json, "burst", 0));
        JsonObject pick = FxJson.object(json, "pick");
        this.pickRadius = pick == null ? 1F : Math.max(0F, FxJson.number(pick, "radius", 1F));
        this.search = pick == null ? 3 : Mth.clamp(FxJson.integer(pick, "search", 3), 0, 8);
        this.plants = pick == null ? 0F : Mth.clamp(FxJson.number(pick, "plants", 0F), 0F, 1F);
        this.life = FxJson.range(json, "life", 40);
        this.life[0] = Math.max(1, life[0]);
        this.life[1] = Math.max(life[0], life[1]);
        this.size = FxJson.range(json, "size", 0.1F);
        this.radius = FxCurve.parse(json.get("radius"), FxCurve.ONE);
        this.height = FxCurve.parse(json.get("height"), FxCurve.ZERO);
        this.spin = FxJson.range(json, "spin", 0.2F);
        this.tumble = FxJson.range(json, "tumble", 0.2F);
        this.alpha = FxCurve.parse(json.get("alpha"), FxCurve.ONE);
        this.fallbackId = ResourceLocation.parse(FxJson.string(json, "fallback", "minecraft:dirt"));
    }

    @Override
    int tail() {
        return (int) Math.ceil(life[1]);
    }

    @Override
    boolean drawn() {
        return true;
    }

    /** Um pedaço: o que o sorteio decidiu e o bloco que ele pegou. */
    private static final class Piece {
        double born;
        float life;
        double angle;
        float jitter;
        float spin;
        float size;
        Vector3f axis;
        float tumble;
        float tumble0;
        float uo;
        float vo;
        boolean plant;
        TextureAtlasSprite sprite;
        float r;
        float g;
        float b;
    }

    private static final class State {
        final List<Piece> pieces = new ArrayList<>();
    }

    private State state(FxInstance instance) {
        return (State) instance.state.computeIfAbsent(this, k -> new State());
    }

    // --------------------------------------------------------------------------------------------- tick

    /** Quantos pedaços o tick pede (a mesma conta da {@link FxParticleLayer#count}). */
    private int count(FxInstance instance, int tick) {
        float r = Math.max(0, rate.at(progress(tick)));
        int n = (int) r;
        if (FxRandom.of(instance.tickSeed(), hash, tick).nextDouble() < r - n) {
            n++;
        }
        if (tick == from) {
            n += burst;
        }
        return n;
    }

    @Override
    void tick(FxInstance instance, int tick, int late) {
        if (!active(tick)) {
            return;
        }
        int n = count(instance, tick);
        if (n == 0 || late >= life[1]) {
            return;
        }
        State s = state(instance);
        float quality = essential ? 1F : instance.quality();
        double now = instance.renderClock(0) - late;
        double R = instance.def.radius * instance.scale;
        for (int i = 0; i < n; i++) {
            //  ordem dos sorteios: a mesma do sim.py
            FxRandom rnd = FxRandom.of(instance.tickSeed(), hash, tick, i);
            boolean keep = rnd.nextDouble() < quality;
            Piece p = new Piece();
            p.angle = rnd.nextDouble() * Math.PI * 2;
            p.jitter = (float) rnd.range(0.75, 1.15);
            p.life = (float) rnd.range(life[0], life[1] + 1.0E-3);
            p.spin = (float) rnd.range(spin[0], spin[1]);
            p.size = (float) rnd.range(size[0], size[1]);
            p.tumble = (float) rnd.range(tumble[0], tumble[1]);
            p.tumble0 = (float) (rnd.nextDouble() * Math.PI * 2);
            double ax = rnd.nextDouble() * 2 - 1;
            double ay = rnd.nextDouble() * 2 - 1;
            double az = rnd.nextDouble() * 2 - 1;
            boolean wantsPlant = rnd.nextDouble() < plants;
            p.uo = (float) rnd.nextDouble() * 3F;
            p.vo = (float) rnd.nextDouble() * 3F;
            if (!keep || s.pieces.size() >= MAX_PIECES || late >= p.life) {
                continue;
            }
            Vector3f axis = new Vector3f((float) ax, (float) ay, (float) az);
            p.axis = axis.lengthSquared() < 1.0E-4 ? new Vector3f(0, 1, 0) : axis.normalize();
            p.born = now;
            double r0 = radius.at(0) * R * p.jitter * pickRadius;
            Vec3 at = instance.origin().add(Math.cos(p.angle) * r0, 0, Math.sin(p.angle) * r0);
            pickBlock(instance.level, at, wantsPlant, p);
            s.pieces.add(p);
        }
    }

    /** O bloco do chão embaixo de {@code at} (ou a planta em cima dele), com sprite e tinta. */
    private void pickBlock(ClientLevel level, Vec3 at, boolean wantsPlant, Piece p) {
        BlockPos.MutableBlockPos pos = new BlockPos.MutableBlockPos();
        int bx = Mth.floor(at.x);
        int bz = Mth.floor(at.z);
        int y0 = Mth.floor(at.y - 0.01);
        BlockState found = null;
        BlockPos foundPos = null;
        for (int k = 0; k <= 2 * search && found == null; k++) {
            int y = y0 + ((k & 1) == 0 ? -(k / 2) : (k + 1) / 2);
            pos.set(bx, y, bz);
            BlockState state = level.getBlockState(pos);
            if (state.isAir() || !state.getFluidState().isEmpty()
                    || state.getCollisionShape(level, pos).isEmpty()) {
                continue;
            }
            BlockPos above = pos.above();
            BlockState up = level.getBlockState(above);
            if (!up.getCollisionShape(level, above).isEmpty()) {
                continue;
            }
            if (wantsPlant && !up.isAir() && up.getFluidState().isEmpty()) {
                found = up;
                foundPos = above.immutable();
                p.plant = true;
            } else {
                found = state;
                foundPos = pos.immutable();
            }
        }
        if (found == null) {
            if (fallback == null) {
                fallback = BuiltInRegistries.BLOCK.getOptional(fallbackId).orElse(Blocks.DIRT).defaultBlockState();
            }
            found = fallback;
            foundPos = BlockPos.containing(at);
        }
        Minecraft mc = Minecraft.getInstance();
        p.sprite = mc.getBlockRenderer().getBlockModelShaper().getParticleIcon(found);
        p.r = p.g = p.b = 1F;
        if (IClientBlockExtensions.of(found).areBreakingParticlesTinted(found, level, foundPos)) {
            int c = mc.getBlockColors().getColor(found, level, foundPos, 0);
            if (c != -1) {
                p.r = (c >> 16 & 0xFF) / 255F;
                p.g = (c >> 8 & 0xFF) / 255F;
                p.b = (c & 0xFF) / 255F;
            }
        }
    }

    // --------------------------------------------------------------------------------------------- desenho

    @Override
    void render(FxInstance instance, FxRender ctx) {
        State s = (State) instance.state.get(this);
        if (s == null || s.pieces.isEmpty()) {
            return;
        }
        double clock = instance.renderClock(ctx.partialTick());
        Vec3 o = instance.renderOrigin(ctx.partialTick());
        double R = instance.def.radius * instance.scale;
        VertexConsumer vc = ctx.buffer(RenderType.entityTranslucent(TextureAtlas.LOCATION_BLOCKS));
        PoseStack.Pose pose = ctx.pose().last();
        Vec3 cam = ctx.camera();
        Quaternionf q = new Quaternionf();
        Vector3f[] corners = new Vector3f[8];
        for (int i = 0; i < 8; i++) {
            corners[i] = new Vector3f();
        }
        Iterator<Piece> it = s.pieces.iterator();
        while (it.hasNext()) {
            Piece p = it.next();
            double age = clock - p.born;
            if (age >= p.life || age < -1) {
                it.remove();
                continue;
            }
            age = Math.max(0, age);
            float t = (float) (age / p.life);
            float a = Math.max(0, Math.min(1, alpha.at(t)));
            if (a <= 0.003F) {
                continue;
            }
            double ang = p.angle + p.spin * age;
            double r = radius.at(t) * R * p.jitter;
            double y = height.at(t) * instance.scale;
            Vec3 c = o.add(Math.cos(ang) * r, y, Math.sin(ang) * r);
            int light = LevelRenderer.getLightColor(instance.level, BlockPos.containing(c));
            q.identity().rotateAxis((float) (p.tumble0 + p.tumble * age), p.axis);
            float cx = (float) (c.x - cam.x);
            float cy = (float) (c.y - cam.y);
            float cz = (float) (c.z - cam.z);
            if (p.plant) {
                plant(vc, pose, q, p, cx, cy, cz, a, light);
            } else {
                cube(vc, pose, q, corners, p, cx, cy, cz, a, light);
            }
        }
    }

    /** Cubo de aresta 2×size; cada face com um quarto do ícone (como o fragmento de quebra do jogo). */
    private static void cube(VertexConsumer vc, PoseStack.Pose pose, Quaternionf q, Vector3f[] corners, Piece p,
                             float cx, float cy, float cz, float a, int light) {
        float h = p.size;
        for (int i = 0; i < 8; i++) {
            corners[i].set((i & 1) == 0 ? -h : h, (i & 2) == 0 ? -h : h, (i & 4) == 0 ? -h : h).rotate(q);
        }
        float u0 = p.sprite.getU(p.uo / 4F);
        float u1 = p.sprite.getU((p.uo + 1F) / 4F);
        float v0 = p.sprite.getV(p.vo / 4F);
        float v1 = p.sprite.getV((p.vo + 1F) / 4F);
        //  faces: índices dos cantos em ordem e a normal local
        int[][] faces = {
                {0, 1, 3, 2}, {4, 6, 7, 5}, {0, 4, 5, 1}, {2, 3, 7, 6}, {0, 2, 6, 4}, {1, 5, 7, 3}};
        Direction[] normals = {Direction.NORTH, Direction.SOUTH, Direction.DOWN, Direction.UP, Direction.WEST,
                Direction.EAST};
        Vector3f n = new Vector3f();
        for (int f = 0; f < 6; f++) {
            n.set(normals[f].getStepX(), normals[f].getStepY(), normals[f].getStepZ()).rotate(q);
            int[] idx = faces[f];
            vertex(vc, pose, corners[idx[0]], cx, cy, cz, u0, v0, p, a, light, n);
            vertex(vc, pose, corners[idx[1]], cx, cy, cz, u1, v0, p, a, light, n);
            vertex(vc, pose, corners[idx[2]], cx, cy, cz, u1, v1, p, a, light, n);
            vertex(vc, pose, corners[idx[3]], cx, cy, cz, u0, v1, p, a, light, n);
        }
    }

    /** Planta: um cartão com o ícone inteiro (tufo de grama, flor), um pouco maior que o cubo. */
    private static void plant(VertexConsumer vc, PoseStack.Pose pose, Quaternionf q, Piece p, float cx, float cy,
                              float cz, float a, int light) {
        float h = p.size * 1.8F;
        Vector3f n = new Vector3f(0, 0, 1).rotate(q);
        Vector3f c00 = new Vector3f(-h, -h, 0).rotate(q);
        Vector3f c10 = new Vector3f(h, -h, 0).rotate(q);
        Vector3f c11 = new Vector3f(h, h, 0).rotate(q);
        Vector3f c01 = new Vector3f(-h, h, 0).rotate(q);
        float u0 = p.sprite.getU0();
        float u1 = p.sprite.getU1();
        float v0 = p.sprite.getV0();
        float v1 = p.sprite.getV1();
        vertex(vc, pose, c00, cx, cy, cz, u0, v1, p, a, light, n);
        vertex(vc, pose, c10, cx, cy, cz, u1, v1, p, a, light, n);
        vertex(vc, pose, c11, cx, cy, cz, u1, v0, p, a, light, n);
        vertex(vc, pose, c01, cx, cy, cz, u0, v0, p, a, light, n);
    }

    private static void vertex(VertexConsumer vc, PoseStack.Pose pose, Vector3f c, float cx, float cy, float cz,
                               float u, float v, Piece p, float a, int light, Vector3f n) {
        vc.addVertex(pose, cx + c.x, cy + c.y, cz + c.z)
                .setColor(p.r, p.g, p.b, a)
                .setUv(u, v)
                .setOverlay(OverlayTexture.NO_OVERLAY)
                .setLight(light)
                .setNormal(pose, n.x, n.y, n.z);
    }
}
