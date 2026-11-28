package com.oldstories.harvest;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.util.Mth;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.properties.AttachFace;
import net.minecraft.world.level.levelgen.LegacyRandomSource;
import net.minecraft.world.phys.shapes.Shapes;
import net.minecraft.world.phys.shapes.VoxelShape;

/**
 * Formas de seleção/colisão de um ponto de coleta, lidas de {@code oldstories_blocks.json} (escritas pela
 * forja, {@code art/forge/block/node.py}): caixas em px, autoradas no CHÃO com a frente para o norte, por
 * estágio (e, no veio, por direção e posição da fenda) e por arranjo.
 *
 * <p>O jogo sorteia o arranjo desenhado pela posição ({@code WeightedBakedModel}: {@code RandomSource}
 * semeado com {@link Mth#getSeed}, primeiro {@code nextLong()}); {@link #arrangementAt} faz a mesma conta,
 * então o contorno de seleção coincide com o arranjo que aparece. A orientação repete a rotação do
 * blockstate ({@code BlockModelRotation}: Ry(-y)·Rx(-x) em volta do centro): chão x=0, parede x=90,
 * teto x=180, y pela direção (norte 0, leste 90, sul 180, oeste 270). Estágios além dos que o ponto usa
 * desenham (e medem) o estágio maduro, como no blockstate.
 */
public final class NodeShapes {
    private static final int MAX_STAGES = 4;

    private final int stages;
    private final int[] weights;
    private final int totalWeight;
    /** estágio ("0", "1"...) -> arranjo -> caixas [x0,y0,z0,x1,y1,z1]. */
    private final Map<String, List<List<double[]>>> raw = new HashMap<>();
    private final VoxelShape[] cache;

    public NodeShapes(JsonObject definition) {
        this.stages = definition.has("stages") ? definition.get("stages").getAsInt() : 1;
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
                List<List<double[]>> arrangements = new ArrayList<>();
                for (JsonElement arrangement : entry.getValue().getAsJsonArray()) {
                    List<double[]> boxes = new ArrayList<>();
                    for (JsonElement box : arrangement.getAsJsonArray()) {
                        JsonArray b = box.getAsJsonArray();
                        double[] v = new double[6];
                        for (int i = 0; i < 6; i++) {
                            v[i] = b.get(i).getAsDouble();
                        }
                        boxes.add(v);
                    }
                    arrangements.add(boxes);
                }
                raw.put(entry.getKey(), arrangements);
            }
        }
        this.cache = new VoxelShape[MAX_STAGES * weights.length * 12];
    }

    /** Índice do arranjo que o jogo desenha nesta posição (mesma conta do WeightedBakedModel). */
    public int arrangementAt(BlockPos pos) {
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

    public VoxelShape shape(int stage, BlockPos pos, AttachFace face, Direction facing) {
        int s = Math.min(stage, stages - 1);
        int arrangement = arrangementAt(pos);
        int index = ((s * weights.length + arrangement) * 3 + face.ordinal()) * 4 + facing.get2DDataValue();
        VoxelShape cached = cache[index];
        if (cached == null) {
            cached = build(s, arrangement, face, facing);
            cache[index] = cached;
        }
        return cached;
    }

    private VoxelShape build(int stage, int arrangement, AttachFace face, Direction facing) {
        List<List<double[]>> arrangements = raw.get(String.valueOf(stage));
        if (arrangements == null || arrangements.isEmpty()) {
            return Block.box(2, 0, 2, 14, 8, 14);
        }
        List<double[]> boxes = arrangements.get(Math.min(arrangement, arrangements.size() - 1));
        int xSteps = switch (face) {
            case FLOOR -> 0;
            case WALL -> 1;
            case CEILING -> 2;
        };
        int ySteps = switch (facing) {
            case EAST -> 1;
            case SOUTH -> 2;
            case WEST -> 3;
            default -> 0;
        };
        VoxelShape shape = Shapes.empty();
        for (double[] b : boxes) {
            double[] lo = {16, 16, 16};
            double[] hi = {0, 0, 0};
            for (int corner = 0; corner < 8; corner++) {
                double[] p = {
                        (corner & 1) == 0 ? b[0] : b[3],
                        (corner & 2) == 0 ? b[1] : b[4],
                        (corner & 4) == 0 ? b[2] : b[5]};
                rotate(p, xSteps, ySteps);
                for (int i = 0; i < 3; i++) {
                    lo[i] = Math.min(lo[i], p[i]);
                    hi[i] = Math.max(hi[i], p[i]);
                }
            }
            shape = Shapes.or(shape, Block.box(lo[0], lo[1], lo[2], hi[0], hi[1], hi[2]));
        }
        return shape.optimize();
    }

    /** Rx(-90) xSteps vezes e depois Ry(-90) ySteps vezes, em volta de (8, 8, 8). */
    private static void rotate(double[] p, int xSteps, int ySteps) {
        double x = p[0] - 8, y = p[1] - 8, z = p[2] - 8;
        for (int i = 0; i < xSteps; i++) {      // (x, y, z) -> (x, z, -y): o topo vai para o norte
            double ny = z;
            z = -y;
            y = ny;
        }
        for (int i = 0; i < ySteps; i++) {      // (x, y, z) -> (-z, y, x): o norte vai para o leste
            double nx = -z;
            z = x;
            x = nx;
        }
        p[0] = x + 8;
        p[1] = y + 8;
        p[2] = z + 8;
    }

    public int stages() {
        return stages;
    }

    /** O estágio maduro, o único que se colhe. */
    public int mature() {
        return Math.max(0, stages - 1);
    }
}
