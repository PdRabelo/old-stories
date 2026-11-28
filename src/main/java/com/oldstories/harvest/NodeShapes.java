package com.oldstories.harvest;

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
import net.minecraft.core.Vec3i;
import net.minecraft.util.Mth;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.properties.AttachFace;
import net.minecraft.world.level.levelgen.LegacyRandomSource;
import net.minecraft.world.phys.AABB;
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
 *
 * <p>Ponto GRANDE ({@code "multiblock": true}): as caixas vêm inteiras (de -16 a 32 px em volta da casa do
 * centro). Cada casa fica com o pedaço que cai dentro dela; uma casa vizinha só ganha uma parte
 * ({@code HarvestPartBlock}) se alguma caixa entrar nela ao menos {@link #MIN_OVERLAP} px nos três eixos.
 * Cliente e servidor fazem a mesma conta a partir do mesmo JSON.
 */
public final class NodeShapes {
    private static final int MAX_STAGES = 4;
    /** Sobra de poucos pixels não cria parte na casa vizinha. */
    private static final double MIN_OVERLAP = 4.0;

    private final int stages;
    private final int[] weights;
    private final int totalWeight;
    /** estágio ("0", "1"...) -> arranjo -> caixas [x0,y0,z0,x1,y1,z1]. */
    private final Map<String, List<List<double[]>>> raw = new HashMap<>();
    private final VoxelShape[] cache;
    private final boolean multiblock;
    private final Map<Integer, List<Vec3i>> cellCache = new ConcurrentHashMap<>();
    private final Map<Integer, VoxelShape> partCache = new ConcurrentHashMap<>();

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
        this.multiblock = definition.has("multiblock") && definition.get("multiblock").getAsBoolean();
    }

    /** O desenho passa da casa do centro e precisa de partes nas vizinhas. */
    public boolean multiblock() {
        return multiblock;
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

    private int index(int stage, int arrangement, AttachFace face, Direction facing) {
        return ((stage * weights.length + arrangement) * 3 + face.ordinal()) * 4 + facing.get2DDataValue();
    }

    /** A forma na casa do centro. */
    public VoxelShape shape(int stage, BlockPos pos, AttachFace face, Direction facing) {
        int s = Math.min(stage, stages - 1);
        int arrangement = arrangementAt(pos);
        int index = index(s, arrangement, face, facing);
        VoxelShape cached = cache[index];
        if (cached == null) {
            cached = cell(rotated(s, arrangement, face, facing), Vec3i.ZERO);
            cache[index] = cached;
        }
        return cached;
    }

    /** A forma do pedaço que cai na casa {@code offset} (relativa ao centro, cada eixo de -1 a 1). */
    public VoxelShape partShape(int stage, BlockPos core, AttachFace face, Direction facing, Vec3i offset) {
        int s = Math.min(stage, stages - 1);
        int arrangement = arrangementAt(core);
        int key = index(s, arrangement, face, facing) * 27
                + (offset.getX() + 1) * 9 + (offset.getY() + 1) * 3 + offset.getZ() + 1;
        return partCache.computeIfAbsent(key, k -> cell(rotated(s, arrangement, face, facing), offset));
    }

    /** As casas vizinhas (sem a do centro) que precisam de uma parte. Vazia em ponto pequeno. */
    public List<Vec3i> cells(int stage, BlockPos core, AttachFace face, Direction facing) {
        if (!multiblock) {
            return List.of();
        }
        int s = Math.min(stage, stages - 1);
        int arrangement = arrangementAt(core);
        return cellCache.computeIfAbsent(index(s, arrangement, face, facing), k -> {
            List<double[]> boxes = rotated(s, arrangement, face, facing);
            List<Vec3i> out = new ArrayList<>();
            for (int x = -1; x <= 1; x++) {
                for (int y = -1; y <= 1; y++) {
                    for (int z = -1; z <= 1; z++) {
                        if ((x != 0 || y != 0 || z != 0) && occupies(boxes, new Vec3i(x, y, z))) {
                            out.add(new Vec3i(x, y, z));
                        }
                    }
                }
            }
            return List.copyOf(out);
        });
    }

    /** A caixa do desenho inteiro, em blocos, relativa ao canto da casa do centro (cintilância). */
    public AABB bounds(int stage, BlockPos core, AttachFace face, Direction facing) {
        int s = Math.min(stage, stages - 1);
        double[] all = {Double.MAX_VALUE, Double.MAX_VALUE, Double.MAX_VALUE,
                -Double.MAX_VALUE, -Double.MAX_VALUE, -Double.MAX_VALUE};
        for (double[] b : rotated(s, arrangementAt(core), face, facing)) {
            for (int i = 0; i < 3; i++) {
                all[i] = Math.min(all[i], b[i]);
                all[i + 3] = Math.max(all[i + 3], b[i + 3]);
            }
        }
        return new AABB(all[0] / 16, all[1] / 16, all[2] / 16, all[3] / 16, all[4] / 16, all[5] / 16);
    }

    private static boolean occupies(List<double[]> boxes, Vec3i cell) {
        int[] c = {cell.getX(), cell.getY(), cell.getZ()};
        for (double[] b : boxes) {
            boolean inside = true;
            for (int i = 0; i < 3 && inside; i++) {
                inside = Math.min(b[i + 3], c[i] * 16 + 16) - Math.max(b[i], c[i] * 16) >= MIN_OVERLAP;
            }
            if (inside) {
                return true;
            }
        }
        return false;
    }

    /** As caixas já giradas para a face e a direção, ainda em px da casa do centro. */
    private List<double[]> rotated(int stage, int arrangement, AttachFace face, Direction facing) {
        List<List<double[]>> arrangements = raw.get(String.valueOf(stage));
        if (arrangements == null || arrangements.isEmpty()) {
            return List.of(new double[] {2, 0, 2, 14, 8, 14});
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
        List<double[]> out = new ArrayList<>(boxes.size());
        for (double[] b : boxes) {
            double[] r = {Double.MAX_VALUE, Double.MAX_VALUE, Double.MAX_VALUE,
                    -Double.MAX_VALUE, -Double.MAX_VALUE, -Double.MAX_VALUE};
            for (int corner = 0; corner < 8; corner++) {
                double[] p = {
                        (corner & 1) == 0 ? b[0] : b[3],
                        (corner & 2) == 0 ? b[1] : b[4],
                        (corner & 4) == 0 ? b[2] : b[5]};
                rotate(p, xSteps, ySteps);
                for (int i = 0; i < 3; i++) {
                    r[i] = Math.min(r[i], p[i]);
                    r[i + 3] = Math.max(r[i + 3], p[i]);
                }
            }
            out.add(r);
        }
        return out;
    }

    /** O recorte das caixas na casa {@code cell}, em coordenadas dessa casa. */
    private static VoxelShape cell(List<double[]> boxes, Vec3i cell) {
        double[] origin = {cell.getX() * 16, cell.getY() * 16, cell.getZ() * 16};
        VoxelShape shape = Shapes.empty();
        for (double[] b : boxes) {
            double[] v = new double[6];
            boolean empty = false;
            for (int i = 0; i < 3; i++) {
                v[i] = Mth.clamp(b[i] - origin[i], 0, 16);
                v[i + 3] = Mth.clamp(b[i + 3] - origin[i], 0, 16);
                empty |= v[i + 3] - v[i] < 0.01;
            }
            if (!empty) {
                shape = Shapes.or(shape, Block.box(v[0], v[1], v[2], v[3], v[4], v[5]));
            }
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
