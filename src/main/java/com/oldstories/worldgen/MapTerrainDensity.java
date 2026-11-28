package com.oldstories.worldgen;

import com.mojang.serialization.Codec;
import com.mojang.serialization.MapCodec;

import net.minecraft.util.KeyDispatchDataCodec;
import net.minecraft.world.level.levelgen.DensityFunction;

/**
 * Densidade do terreno a partir do pacote de mundo: positiva abaixo do chão, negativa acima.
 * Avaliada por bloco (sem interpolação do vanilla), então estradas e lotes saem com altura exata.
 * Usada no JSON de ruído como {"type": "oldstories:map_terrain"} (só a superfície) ou
 * {"type": "oldstories:map_terrain", "caves": true} (o mundo final: a superfície menos o vão, ver
 * CaveModel, mais as ilhas voadoras, ver SkyModel). A densidade inicial fica sem o vão e sem as ilhas: o
 * jogo tira dela a superfície preliminar que a regra de superfície usa.
 */
public final class MapTerrainDensity implements DensityFunction.SimpleFunction {
    public static final MapTerrainDensity INSTANCE = new MapTerrainDensity(false);
    public static final MapTerrainDensity WITH_CAVES = new MapTerrainDensity(true);
    public static final KeyDispatchDataCodec<MapTerrainDensity> CODEC = KeyDispatchDataCodec.of(
            Codec.BOOL.optionalFieldOf("caves", false).xmap(c -> c ? WITH_CAVES : INSTANCE, f -> f.caves));

    private static final double LIMIT = 64.0;
    private static final double CARVED = -1.0;
    private static final double ISLAND = 1.0;

    private final boolean caves;

    private MapTerrainDensity(boolean caves) {
        this.caves = caves;
    }

    @Override
    public double compute(FunctionContext ctx) {
        int x = ctx.blockX(), y = ctx.blockY(), z = ctx.blockZ();
        ColumnCache c = ColumnCache.get();
        double h = c.height(x, z);
        double v = h - y - 0.5;
        if (caves && v > 0.0) {
            CaveModel.Column col = c.column(x, z);
            if (col.any() && y >= col.minY && CaveModel.carved(c.data, col, y)) return CARVED;
        }
        if (caves && v <= 0.0 && c.data.sky != null) {
            SkyModel.Column sc = c.sky(x, z);
            if (sc.any() && SkyModel.solid(sc, y)) return ISLAND;
        }
        return Math.max(-LIMIT, Math.min(LIMIT, v));
    }

    @Override
    public double minValue() {
        return -LIMIT;
    }

    @Override
    public double maxValue() {
        return LIMIT;
    }

    @Override
    public KeyDispatchDataCodec<? extends DensityFunction> codec() {
        return CODEC;
    }

    /**
     * Altura e vão por coluna, guardados por thread: a mesma coluna é pedida uma vez por bloco de altura.
     * As duas tabelas usam a mesma chave (x &amp; 15, z &amp; 15).
     */
    static final class ColumnCache {
        private static final ThreadLocal<ColumnCache> LOCAL = ThreadLocal.withInitial(ColumnCache::new);

        private final int[] keyX = new int[256];
        private final int[] keyZ = new int[256];
        private final double[] value = new double[256];
        private final boolean[] valid = new boolean[256];
        private final int[] colX = new int[256];
        private final int[] colZ = new int[256];
        private final boolean[] colValid = new boolean[256];
        private final CaveModel.Column[] cols = new CaveModel.Column[256];
        private final int[] skyX = new int[256];
        private final int[] skyZ = new int[256];
        private final boolean[] skyValid = new boolean[256];
        private final SkyModel.Column[] skies = new SkyModel.Column[256];
        private int epoch = -1;
        WorldData data;

        static ColumnCache get() {
            ColumnCache c = LOCAL.get();
            WorldData d = WorldData.get();
            if (c.epoch != d.epoch) {
                java.util.Arrays.fill(c.valid, false);
                java.util.Arrays.fill(c.colValid, false);
                java.util.Arrays.fill(c.skyValid, false);
                c.epoch = d.epoch;
                c.data = d;
            }
            return c;
        }

        double height(int x, int z) {
            int i = (x & 15) | ((z & 15) << 4);
            if (valid[i] && keyX[i] == x && keyZ[i] == z) return value[i];
            double h = TerrainModel.height(data, x, z);
            keyX[i] = x;
            keyZ[i] = z;
            value[i] = h;
            valid[i] = true;
            return h;
        }

        SkyModel.Column sky(int x, int z) {
            int i = (x & 15) | ((z & 15) << 4);
            SkyModel.Column col = skies[i];
            if (col == null) {
                col = new SkyModel.Column();
                skies[i] = col;
            }
            if (skyValid[i] && skyX[i] == x && skyZ[i] == z) return col;
            SkyModel.fill(data, x, z, col);
            skyX[i] = x;
            skyZ[i] = z;
            skyValid[i] = true;
            return col;
        }

        CaveModel.Column column(int x, int z) {
            int i = (x & 15) | ((z & 15) << 4);
            CaveModel.Column col = cols[i];
            if (col == null) {
                col = new CaveModel.Column();
                cols[i] = col;
            }
            if (colValid[i] && colX[i] == x && colZ[i] == z) return col;
            CaveModel.fill(data, x, z, height(x, z), col);
            colX[i] = x;
            colZ[i] = z;
            colValid[i] = true;
            return col;
        }
    }
}
