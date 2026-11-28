package com.oldstories.block;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.util.Mth;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.levelgen.LegacyRandomSource;
import net.minecraft.world.phys.shapes.Shapes;
import net.minecraft.world.phys.shapes.VoxelShape;

/**
 * Formas de seleção/colisão das peças 3D da forja (FORJA_ITENS_V3 5.7: shape, pillar, beam, connected), lidas de
 * {@code oldstories_blocks.json}: {@code "shapes": {"<chave>": [[caixas da variante 0], [variante 1]...]}} em px,
 * autoradas com a frente para o norte, e {@code "weights"} das variantes. A chave é a face (shape: floor, wall,
 * ceiling) ou a parte da conexão (pillar: single/base/middle/top...). As peças só giram em volta de Y (a
 * {@code facing} ou o eixo da viga), como o blockstate: {@code ySteps} vezes 90° (norte -> leste).
 *
 * <p>A variante desenhada é a que o jogo sorteia pela posição ({@code WeightedBakedModel}), a mesma conta de
 * {@link com.oldstories.harvest.NodeShapes#arrangementAt}, então o contorno coincide com o desenho.
 */
public final class PieceShapes {
    private final Map<String, List<List<double[]>>> raw = new HashMap<>();
    private final int[] weights;
    private final int totalWeight;
    private final Map<String, VoxelShape> cache = new ConcurrentHashMap<>();

    public PieceShapes(JsonObject definition) {
        JsonArray w = definition.has("weights") ? definition.getAsJsonArray("weights") : new JsonArray();
        this.weights = new int[Math.max(1, w.size())];
        int total = 0;
        for (int i = 0; i < weights.length; i++) {
            weights[i] = w.isEmpty() ? 1 : Math.max(1, w.get(i).getAsInt());
            total += weights[i];
        }
        this.totalWeight = total;
        if (definition.has("shapes")) {
            for (Map.Entry<String, JsonElement> entry : definition.getAsJsonObject("shapes").entrySet()) {
                List<List<double[]>> variants = new ArrayList<>();
                for (JsonElement variant : entry.getValue().getAsJsonArray()) {
                    List<double[]> boxes = new ArrayList<>();
                    for (JsonElement box : variant.getAsJsonArray()) {
                        JsonArray b = box.getAsJsonArray();
                        double[] v = new double[6];
                        for (int i = 0; i < 6; i++) {
                            v[i] = b.get(i).getAsDouble();
                        }
                        boxes.add(v);
                    }
                    variants.add(boxes);
                }
                raw.put(entry.getKey(), variants);
            }
        }
    }

    /** Índice da variante que o jogo desenha nesta posição. */
    public int variantAt(BlockPos pos) {
        if (weights.length == 1) {
            return 0;
        }
        LegacyRandomSource random = new LegacyRandomSource(Mth.getSeed(pos));
        int w = Math.abs((int) random.nextLong()) % totalWeight;
        for (int i = 0; i < weights.length; i++) {
            w -= weights[i];
            if (w < 0) {
                return i;
            }
        }
        return 0;
    }

    /** Quartos de volta do blockstate para uma {@code facing} (norte 0, leste 1, sul 2, oeste 3). */
    public static int stepsOf(Direction facing) {
        return switch (facing) {
            case EAST -> 1;
            case SOUTH -> 2;
            case WEST -> 3;
            default -> 0;
        };
    }

    public VoxelShape shape(String key, int ySteps, BlockPos pos) {
        int variant = variantAt(pos);
        String cacheKey = key + "|" + ySteps + "|" + variant;
        VoxelShape cached = cache.get(cacheKey);
        if (cached == null) {
            cached = build(key, ySteps, variant);
            cache.put(cacheKey, cached);
        }
        return cached;
    }

    private VoxelShape build(String key, int ySteps, int variant) {
        List<List<double[]>> variants = raw.get(key);
        if (variants == null || variants.isEmpty()) {
            return Shapes.block();
        }
        List<double[]> boxes = variants.get(Math.min(variant, variants.size() - 1));
        VoxelShape shape = Shapes.empty();
        for (double[] b : boxes) {
            double[] lo = {16, 16, 16};
            double[] hi = {0, 0, 0};
            for (int corner = 0; corner < 8; corner++) {
                double[] p = {
                        (corner & 1) == 0 ? b[0] : b[3],
                        (corner & 2) == 0 ? b[1] : b[4],
                        (corner & 4) == 0 ? b[2] : b[5]};
                double x = p[0] - 8, z = p[2] - 8;
                for (int i = 0; i < ySteps; i++) {      // (x, y, z) -> (-z, y, x): o norte vai para o leste
                    double nx = -z;
                    z = x;
                    x = nx;
                }
                p[0] = x + 8;
                p[2] = z + 8;
                for (int i = 0; i < 3; i++) {
                    lo[i] = Math.min(lo[i], p[i]);
                    hi[i] = Math.max(hi[i], p[i]);
                }
            }
            shape = Shapes.or(shape, Block.box(lo[0], lo[1], lo[2], hi[0], hi[1], hi[2]));
        }
        return shape.optimize();
    }
}
