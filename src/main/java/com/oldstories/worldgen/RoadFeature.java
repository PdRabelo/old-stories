package com.oldstories.worldgen;

import com.mojang.serialization.Codec;

import net.minecraft.core.BlockPos;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.WorldGenLevel;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.block.state.properties.SlabType;
import net.minecraft.world.level.levelgen.feature.Feature;
import net.minecraft.world.level.levelgen.feature.FeaturePlaceContext;
import net.minecraft.world.level.levelgen.feature.configurations.NoneFeatureConfiguration;

/**
 * Pavimenta as estradas do pacote. O terreno já veio cortado e aterrado pela densidade; aqui só entram
 * os blocos, segmento a segmento:
 *   ground  piso (sorteado pela posição), borda, aterro embaixo, espaço livre em cima; onde o perfil está
 *           na metade de um degrau, o bloco de cima vira laje (se o estilo tiver "slab"); poste de luz na
 *           coluna da borda do lado direito a cada light_every blocos (se tiver "light")
 *   bridge  tabuleiro com guarda-corpo e pilares até o fundo a cada 8 blocos, sem mexer no rio
 *   tunnel  piso e luz no chão (tunnel_light a cada tunnel_light_every, se a estrada tiver; senão a luz
 *           normal); o vão já foi escavado pela densidade (MapTerrainDensity, itens Tunnel do pacote)
 * Tudo vem do JSON da estrada; nada de design é decidido aqui.
 */
public final class RoadFeature extends Feature<NoneFeatureConfiguration> {
    private static final int FLAGS = 2;
    private static final int CLEAR_ABOVE = 4;
    private static final int FILL_BELOW = 6;
    private static final int PILLAR_EVERY = 8;
    private static final int PILLAR_MAX = 40;

    public RoadFeature(Codec<NoneFeatureConfiguration> codec) {
        super(codec);
    }

    @Override
    public boolean place(FeaturePlaceContext<NoneFeatureConfiguration> ctx) {
        WorldGenLevel level = ctx.level();
        ChunkPos cp = new ChunkPos(ctx.origin());
        RegionVectors rv = WorldData.get().region(cp.getMinBlockX(), cp.getMinBlockZ());
        if (rv.roads().isEmpty()) return false;

        BlockPos.MutableBlockPos pos = new BlockPos.MutableBlockPos();
        double[] out = new double[3];
        boolean placed = false;
        BlockState air = Blocks.AIR.defaultBlockState();

        for (RegionVectors.Road r : rv.roads()) {
            double hw = r.width() / 2.0;
            int salt = r.id().hashCode();
            BlockState fill = BlockStates.parse(r.fill());
            BlockState slab = r.slab().isEmpty() ? null : BlockStates.parse(r.slab());
            BlockState light = r.light().isEmpty() ? null : BlockStates.parse(r.light());
            BlockState tunnelLight = r.tunnelLight().isEmpty() ? light : BlockStates.parse(r.tunnelLight());
            int tunnelEvery = r.tunnelLight().isEmpty() ? r.lightEvery() : r.tunnelLightEvery();
            for (int x = cp.getMinBlockX(); x <= cp.getMaxBlockX(); x++) {
                for (int z = cp.getMinBlockZ(); z <= cp.getMaxBlockZ(); z++) {
                    double cx = x + 0.5, cz = z + 0.5;
                    Geom.polylineNearest(cx, cz, r.xs(), r.zs(), out);
                    double dist = out[0];
                    if (!(dist < hw)) continue;
                    int i = (int) out[2];
                    double t = out[1];
                    double yf = r.ys()[i] + (r.ys()[i + 1] - r.ys()[i]) * t;
                    int y = (int) Math.floor(yf + 0.5);
                    boolean edge = dist >= hw - 1.0;
                    double along = along(r, i, t);

                    if (r.bridge(i)) {
                        pos.set(x, y, z);
                        level.setBlock(pos, BlockStates.pick(r.deck(), x, z, salt), FLAGS);
                        for (int k = 1; k <= 3; k++) {
                            pos.set(x, y + k, z);
                            level.setBlock(pos, air, FLAGS);
                        }
                        if (edge) {
                            pos.set(x, y + 1, z);
                            level.setBlock(pos, rail(r, i), FLAGS);
                            if (((int) Math.floor(along)) % PILLAR_EVERY == 0) pillar(level, pos, x, y, z, r);
                        }
                    } else {
                        pos.set(x, y, z);
                        BlockState surface = BlockStates.pick(edge ? r.edge() : r.surface(), x, z, salt);
                        boolean half = slab != null && r.kinds()[i] == RegionVectors.GROUND && (yf + 0.5) - y < 0.5
                                && Math.floor(yf) == y - 1;
                        if (half) {
                            // o perfil passa pela metade do degrau: bloco cheio embaixo, laje em cima
                            level.setBlock(pos, slabState(slab), FLAGS);
                            pos.set(x, y - 1, z);
                            level.setBlock(pos, surface, FLAGS);
                        } else {
                            level.setBlock(pos, surface, FLAGS);
                        }
                        for (int k = 1; k <= CLEAR_ABOVE; k++) {
                            pos.set(x, y + k, z);
                            if (!level.getBlockState(pos).isAir()) level.setBlock(pos, air, FLAGS);
                        }
                        for (int k = half ? 2 : 1; k <= FILL_BELOW; k++) {
                            pos.set(x, y - k, z);
                            BlockState below = level.getBlockState(pos);
                            if (below.isAir() || !below.getFluidState().isEmpty()) level.setBlock(pos, fill, FLAGS);
                            else break;
                        }
                        boolean inTunnel = r.tunnel(i);
                        BlockState lit = inTunnel ? tunnelLight : light;
                        int every = inTunnel ? tunnelEvery : r.lightEvery();
                        // luz na coluna da borda, só do lado direito (sentido da estrada): vale também
                        // para estrada alinhada ao eixo com coordenada inteira, onde a borda é 0,5 + k
                        if (lit != null && edge && every > 0 && rightSide(r, i, cx, cz)
                                && ((int) Math.floor(along)) % every == 0) {
                            lamp(level, pos, x, y + 1, z, r, lit, inTunnel);
                        }
                    }
                    placed = true;
                }
            }
        }
        return placed;
    }

    /** O ponto (cx, cz) está à direita do segmento seg, olhando no sentido da estrada? */
    private static boolean rightSide(RegionVectors.Road r, int seg, double cx, double cz) {
        double ax = r.xs()[seg], az = r.zs()[seg];
        return (r.xs()[seg + 1] - ax) * (cz - az) - (r.zs()[seg + 1] - az) * (cx - ax) > 0;
    }

    /** Distância ao longo da estrada até o ponto projetado (para espaçar postes e pilares). */
    private static double along(RegionVectors.Road r, int seg, double t) {
        double s = 0;
        for (int k = 0; k < seg; k++) s += Math.hypot(r.xs()[k + 1] - r.xs()[k], r.zs()[k + 1] - r.zs()[k]);
        return s + t * Math.hypot(r.xs()[seg + 1] - r.xs()[seg], r.zs()[seg + 1] - r.zs()[seg]);
    }

    private static BlockState slabState(BlockState slab) {
        if (slab.hasProperty(BlockStateProperties.SLAB_TYPE)) slab = slab.setValue(BlockStateProperties.SLAB_TYPE, SlabType.BOTTOM);
        if (slab.hasProperty(BlockStateProperties.WATERLOGGED)) slab = slab.setValue(BlockStateProperties.WATERLOGGED, false);
        return slab;
    }

    /** Pilar de ponte: do tabuleiro até achar chão sólido (atravessa a água). */
    private static void pillar(WorldGenLevel level, BlockPos.MutableBlockPos pos, int x, int y, int z, RegionVectors.Road r) {
        BlockState column = BlockStates.parse(r.fill());
        for (int k = 1; k <= PILLAR_MAX; k++) {
            pos.set(x, y - k, z);
            BlockState here = level.getBlockState(pos);
            if (!here.isAir() && here.getFluidState().isEmpty()) break;
            level.setBlock(pos, column, FLAGS);
        }
    }

    /** Poste com luz: cerca (guarda-corpo do estilo) de 2 blocos e a luz em cima; no túnel, a luz direto no chão. */
    private static void lamp(WorldGenLevel level, BlockPos.MutableBlockPos pos, int x, int y, int z, RegionVectors.Road r,
                             BlockState light, boolean tunnel) {
        if (tunnel) {
            pos.set(x, y, z);
            level.setBlock(pos, lightState(light, false), FLAGS);
            return;
        }
        BlockState post = BlockStates.parse(r.rail());
        for (int k = 0; k < 2; k++) {
            pos.set(x, y + k, z);
            level.setBlock(pos, post, FLAGS);
        }
        pos.set(x, y + 2, z);
        level.setBlock(pos, lightState(light, false), FLAGS);
    }

    private static BlockState lightState(BlockState light, boolean hanging) {
        if (light.hasProperty(BlockStateProperties.HANGING)) light = light.setValue(BlockStateProperties.HANGING, hanging);
        return light;
    }

    /** Guarda-corpo já conectado no sentido da estrada (a geração não recalcula conexões). */
    private static BlockState rail(RegionVectors.Road r, int seg) {
        BlockState s = BlockStates.parse(r.rail());
        double dx = Math.abs(r.xs()[seg + 1] - r.xs()[seg]);
        double dz = Math.abs(r.zs()[seg + 1] - r.zs()[seg]);
        boolean alongX = dx >= dz;
        if (s.hasProperty(BlockStateProperties.EAST)) {
            s = s.setValue(BlockStateProperties.EAST, alongX).setValue(BlockStateProperties.WEST, alongX)
                    .setValue(BlockStateProperties.NORTH, !alongX).setValue(BlockStateProperties.SOUTH, !alongX);
        }
        return s;
    }
}
