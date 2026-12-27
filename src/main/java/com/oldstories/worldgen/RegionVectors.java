package com.oldstories.worldgen;

import java.util.ArrayList;
import java.util.List;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;

/**
 * Itens vetoriais de um arquivo de região (vector/r.X.Z.json). Formato definido em
 * worldgen/osw/core/items.py; "y" é sempre o bloco do chão, "level" o bloco de água mais alto.
 * Polilinhas (rios, estradas, túneis) vêm recortadas para a região: só a faixa de segmentos que chega perto.
 */
public record RegionVectors(List<String> patches, List<Lake> lakes, List<River> rivers, List<Pad> pads,
                            List<Road> roads, List<Piece> pieces, List<Rect> reserved, List<Chamber> chambers,
                            List<Tunnel> tunnels, List<Npc> npcs, List<Abyss> abysses, List<Island> islands) {

    public static final RegionVectors EMPTY = new RegionVectors(List.of(), List.of(), List.of(), List.of(),
            List.of(), List.of(), List.of(), List.of(), List.of(), List.of(), List.of(), List.of());

    public static final byte GROUND = 0, BRIDGE = 1, TUNNEL = 2;

    public boolean isEmpty() {
        return patches.isEmpty() && lakes.isEmpty() && rivers.isEmpty() && pads.isEmpty()
                && roads.isEmpty() && pieces.isEmpty() && reserved.isEmpty() && chambers.isEmpty()
                && tunnels.isEmpty() && npcs.isEmpty() && abysses.isEmpty() && islands.isEmpty();
    }

    public record Rect(int x0, int z0, int x1, int z1) {
        public boolean contains(int x, int z) {
            return x >= x0 && x <= x1 && z >= z0 && z <= z1;
        }
    }

    /** fluid: "minecraft:water" (padrão) ou "minecraft:lava" (W7, cratera). */
    public record Lake(String id, int level, double depth, String bed, double[] xs, double[] zs,
                       double minX, double minZ, double maxX, double maxZ, boolean lava) {}

    /** W7: abismo até o fundo do mundo (TerrainModel, passo 3b). O polígono já tem a borda irregular. */
    public record Abyss(String id, double edge, double[] xs, double[] zs,
                        double minX, double minZ, double maxX, double maxZ) {
        public boolean inBox(double cx, double cz) {
            return cx >= minX && cx <= maxX && cz >= minZ && cz <= maxZ;
        }
    }

    /** W7: ilha voadora (SkyModel). */
    public record Island(String id, double cx, double cz, double rx, double rz, double top, double depth,
                         double dome, double rough, double under) {
        public boolean touchesColumn(int x, int z) {
            return x + 1 >= cx - rx && x <= cx + rx && z + 1 >= cz - rz && z <= cz + rz;
        }
    }

    /** O nível do segmento i é levels[i]: a água anda em patamares. */
    public record River(String id, double width, double depth, String bed, double[] xs, int[] levels, double[] zs) {}

    public record Pad(String id, int x0, int z0, int x1, int z1, int y, double blend) {}

    public record Weighted(String state, int weight) {}

    /**
     * kinds[i]: GROUND (corta e aterra), BRIDGE (tabuleiro) ou TUNNEL (escava por dentro) para o segmento i.
     * tunnelLight/tunnelLightEvery: luz no chão dos trechos de túnel ("" = usa light/lightEvery).
     */
    public record Road(String id, double width, double[] xs, double[] ys, double[] zs, byte[] kinds,
                       List<Weighted> surface, List<Weighted> edge, List<Weighted> deck, String fill, String rail,
                       String slab, String light, int lightEvery, String tunnelLight, int tunnelLightEvery) {
        public boolean bridge(int seg) {
            return kinds[seg] == BRIDGE;
        }

        public boolean tunnel(int seg) {
            return kinds[seg] == TUNNEL;
        }
    }

    /** reserves = árvores e pedras soltas não nascem em volta (falso para árvores gigantes, por exemplo). */
    public record Piece(String id, String template, int x, int y, int z, int sx, int sy, int sz, boolean reserves,
                        boolean manual) {
        public boolean overlaps(int minX, int minZ, int maxX, int maxZ) {
            return x <= maxX && x + sx - 1 >= minX && z <= maxZ && z + sz - 1 >= minZ;
        }

        public boolean containsColumn(int bx, int bz) {
            return bx >= x && bx < x + sx && bz >= z && bz < z + sz;
        }
    }

    /** Câmara de caverna: elipsoide (centro, raios) com piso plano em floor (o bloco do chão); rough = relevo do teto. */
    public record Chamber(String id, double cx, double cy, double cz, double rx, double ry, double rz, int floor,
                          double rough) {
        public boolean touchesColumn(int x, int z) {
            double dx = (x + 0.5 - cx) / rx, dz = (z + 0.5 - cz) / rz;
            return dx * dx + dz * dz < 1.0;
        }
    }

    /** Túnel: polilinha 3D (y do piso) com largura do vão, altura livre no eixo e parede reta (side) antes do arco. */
    public record Tunnel(String id, double width, int height, int side, double[] xs, double[] ys, double[] zs) {}

    /** NPC fixo colocado na geração, no chunk que contém pos. */
    public record Npc(String npc, double x, double y, double z, float yaw, String piece) {}

    // ------------------------------------------------------------------ leitura

    public static RegionVectors parse(JsonObject o) {
        List<String> patches = new ArrayList<>();
        for (JsonElement e : arr(o, "patches")) patches.add(e.getAsString());

        List<Lake> lakes = new ArrayList<>();
        for (JsonElement e : arr(o, "lakes")) {
            JsonObject l = e.getAsJsonObject();
            JsonArray poly = l.getAsJsonArray("polygon");
            double[] xs = new double[poly.size()], zs = new double[poly.size()];
            double minX = Double.MAX_VALUE, minZ = Double.MAX_VALUE, maxX = -Double.MAX_VALUE, maxZ = -Double.MAX_VALUE;
            for (int i = 0; i < poly.size(); i++) {
                JsonArray p = poly.get(i).getAsJsonArray();
                xs[i] = p.get(0).getAsDouble();
                zs[i] = p.get(1).getAsDouble();
                minX = Math.min(minX, xs[i]); maxX = Math.max(maxX, xs[i]);
                minZ = Math.min(minZ, zs[i]); maxZ = Math.max(maxZ, zs[i]);
            }
            lakes.add(new Lake(l.get("id").getAsString(), l.get("level").getAsInt(), l.get("depth").getAsDouble(),
                    str(l, "bed", "minecraft:gravel"), xs, zs, minX, minZ, maxX, maxZ,
                    "minecraft:lava".equals(str(l, "fluid", "minecraft:water"))));
        }

        List<River> rivers = new ArrayList<>();
        for (JsonElement e : arr(o, "rivers")) {
            JsonObject r = e.getAsJsonObject();
            JsonArray pts = r.getAsJsonArray("points");
            double[] xs = new double[pts.size()], zs = new double[pts.size()];
            int[] levels = new int[pts.size()];
            for (int i = 0; i < pts.size(); i++) {
                JsonArray p = pts.get(i).getAsJsonArray();
                xs[i] = p.get(0).getAsDouble();
                levels[i] = p.get(1).getAsInt();
                zs[i] = p.get(2).getAsDouble();
            }
            rivers.add(new River(r.get("id").getAsString(), r.get("width").getAsDouble(), r.get("depth").getAsDouble(),
                    str(r, "bed", "minecraft:gravel"), xs, levels, zs));
        }

        List<Pad> pads = new ArrayList<>();
        for (JsonElement e : arr(o, "pads")) {
            JsonObject p = e.getAsJsonObject();
            JsonArray b = p.getAsJsonArray("box");
            pads.add(new Pad(p.get("id").getAsString(), b.get(0).getAsInt(), b.get(1).getAsInt(),
                    b.get(2).getAsInt(), b.get(3).getAsInt(), p.get("y").getAsInt(), p.get("blend").getAsDouble()));
        }

        List<Road> roads = new ArrayList<>();
        for (JsonElement e : arr(o, "roads")) {
            JsonObject r = e.getAsJsonObject();
            double[][] p = points3(r.getAsJsonArray("points"));
            JsonArray kj = r.getAsJsonArray("kinds");
            byte[] kinds = new byte[kj.size()];
            for (int i = 0; i < kj.size(); i++) {
                String k = kj.get(i).getAsString();
                kinds[i] = "bridge".equals(k) ? BRIDGE : "tunnel".equals(k) ? TUNNEL : GROUND;
            }
            JsonObject blocks = r.getAsJsonObject("blocks");
            roads.add(new Road(r.get("id").getAsString(), r.get("width").getAsDouble(), p[0], p[1], p[2], kinds,
                    weighted(blocks, "surface"), weighted(blocks, "edge"), weighted(blocks, "deck"),
                    str(blocks, "fill", "minecraft:dirt"), str(blocks, "rail", "minecraft:oak_fence"),
                    str(blocks, "slab", ""), str(blocks, "light", ""),
                    blocks.has("light_every") ? blocks.get("light_every").getAsInt() : 0,
                    str(blocks, "tunnel_light", ""),
                    blocks.has("tunnel_light_every") ? blocks.get("tunnel_light_every").getAsInt() : 0));
        }

        List<Piece> pieces = new ArrayList<>();
        for (JsonElement e : arr(o, "pieces")) {
            JsonObject p = e.getAsJsonObject();
            JsonArray pos = p.getAsJsonArray("pos");
            JsonArray size = p.getAsJsonArray("size");
            pieces.add(new Piece(p.get("id").getAsString(), p.get("template").getAsString(),
                    pos.get(0).getAsInt(), pos.get(1).getAsInt(), pos.get(2).getAsInt(),
                    size.get(0).getAsInt(), size.get(1).getAsInt(), size.get(2).getAsInt(),
                    !p.has("reserve") || p.get("reserve").getAsBoolean(),
                    p.has("manual") && p.get("manual").getAsBoolean()));
        }

        List<Rect> reserved = new ArrayList<>();
        for (JsonElement e : arr(o, "reserved")) {
            JsonArray b = e.getAsJsonArray();
            reserved.add(new Rect(b.get(0).getAsInt(), b.get(1).getAsInt(), b.get(2).getAsInt(), b.get(3).getAsInt()));
        }

        List<Chamber> chambers = new ArrayList<>();
        for (JsonElement e : arr(o, "chambers")) {
            JsonObject c = e.getAsJsonObject();
            JsonArray ce = c.getAsJsonArray("center"), ra = c.getAsJsonArray("radius");
            chambers.add(new Chamber(c.get("id").getAsString(), ce.get(0).getAsDouble(), ce.get(1).getAsDouble(),
                    ce.get(2).getAsDouble(), ra.get(0).getAsDouble(), ra.get(1).getAsDouble(), ra.get(2).getAsDouble(),
                    c.get("floor").getAsInt(), c.has("rough") ? c.get("rough").getAsDouble() : 0.0));
        }

        List<Tunnel> tunnels = new ArrayList<>();
        for (JsonElement e : arr(o, "tunnels")) {
            JsonObject t = e.getAsJsonObject();
            double[][] p = points3(t.getAsJsonArray("points"));
            tunnels.add(new Tunnel(t.get("id").getAsString(), t.get("width").getAsDouble(), t.get("height").getAsInt(),
                    t.has("side") ? t.get("side").getAsInt() : 3, p[0], p[1], p[2]));
        }

        List<Npc> npcs = new ArrayList<>();
        for (JsonElement e : arr(o, "npcs")) {
            JsonObject n = e.getAsJsonObject();
            JsonArray pos = n.getAsJsonArray("pos");
            npcs.add(new Npc(n.get("npc").getAsString(), pos.get(0).getAsDouble(), pos.get(1).getAsDouble(),
                    pos.get(2).getAsDouble(), n.has("yaw") ? n.get("yaw").getAsFloat() : 0f, str(n, "piece", "")));
        }
        List<Abyss> abysses = new ArrayList<>();
        for (JsonElement e : arr(o, "abysses")) {
            JsonObject a = e.getAsJsonObject();
            JsonArray poly = a.getAsJsonArray("polygon");
            double[] xs = new double[poly.size()], zs = new double[poly.size()];
            double minX = Double.MAX_VALUE, minZ = Double.MAX_VALUE, maxX = -Double.MAX_VALUE, maxZ = -Double.MAX_VALUE;
            for (int i = 0; i < poly.size(); i++) {
                JsonArray p = poly.get(i).getAsJsonArray();
                xs[i] = p.get(0).getAsDouble();
                zs[i] = p.get(1).getAsDouble();
                minX = Math.min(minX, xs[i]); maxX = Math.max(maxX, xs[i]);
                minZ = Math.min(minZ, zs[i]); maxZ = Math.max(maxZ, zs[i]);
            }
            abysses.add(new Abyss(a.get("id").getAsString(), a.get("edge").getAsDouble(), xs, zs, minX, minZ, maxX, maxZ));
        }

        List<Island> islands = new ArrayList<>();
        for (JsonElement e : arr(o, "islands")) {
            JsonObject i = e.getAsJsonObject();
            JsonArray c = i.getAsJsonArray("center"), r = i.getAsJsonArray("radius");
            islands.add(new Island(i.get("id").getAsString(), c.get(0).getAsDouble(), c.get(1).getAsDouble(),
                    r.get(0).getAsDouble(), r.get(1).getAsDouble(), i.get("top").getAsDouble(),
                    i.get("depth").getAsDouble(), i.get("dome").getAsDouble(), i.get("rough").getAsDouble(),
                    i.get("under").getAsDouble()));
        }
        return new RegionVectors(patches, lakes, rivers, pads, roads, pieces, reserved, chambers, tunnels, npcs,
                abysses, islands);
    }

    private static double[][] points3(JsonArray pts) {
        double[] xs = new double[pts.size()], ys = new double[pts.size()], zs = new double[pts.size()];
        for (int i = 0; i < pts.size(); i++) {
            JsonArray p = pts.get(i).getAsJsonArray();
            xs[i] = p.get(0).getAsDouble();
            ys[i] = p.get(1).getAsDouble();
            zs[i] = p.get(2).getAsDouble();
        }
        return new double[][] {xs, ys, zs};
    }

    private static JsonArray arr(JsonObject o, String key) {
        return o.has(key) ? o.getAsJsonArray(key) : new JsonArray();
    }

    private static String str(JsonObject o, String key, String fallback) {
        return o.has(key) && !o.get(key).isJsonNull() ? o.get(key).getAsString() : fallback;
    }

    private static List<Weighted> weighted(JsonObject o, String key) {
        List<Weighted> out = new ArrayList<>();
        if (!o.has(key)) return out;
        for (JsonElement e : o.getAsJsonArray(key)) {
            JsonArray pair = e.getAsJsonArray();
            out.add(new Weighted(pair.get(0).getAsString(), pair.get(1).getAsInt()));
        }
        return out;
    }
}
