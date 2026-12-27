package com.oldstories.worldgen;

import java.io.IOException;
import java.io.Reader;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.atomic.AtomicInteger;

import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import com.oldstories.OldStories;

import net.minecraft.resources.ResourceLocation;

/**
 * Pacote de mundo lido de &lt;mundo&gt;/oldstories/worldgen/ (escrito por worldgen/, comando osw export).
 * Tudo é carregado sob demanda e guardado em cache; seguro para as threads de geração.
 * Sem pacote, o mundo vira mar raso (e o log avisa).
 */
public final class WorldData {
    private static final AtomicInteger EPOCH = new AtomicInteger();
    private static volatile WorldData current = new WorldData(null);

    public static final int SUPPORTED_FORMAT = 4;
    private static final int REGION_CACHE = 256;

    public final int epoch = EPOCH.incrementAndGet();
    public final boolean present;
    public final Path dir;
    public final String id;
    public final int minX, minZ, sizeX, sizeZ, seaLevel, oceanFloor, minY;
    public final int rasterScale, supertilePx, region, heightScale, detailScale;
    public final int tilesX, tilesZ;
    public final List<ResourceLocation> biomeIds;
    /** Bioma de fora do mapa e dos quadros que o pacote não gravou: o mar, se o pacote tem; senão -1. */
    public final int outsideBiome;
    /** Ruído fino do terreno (a amplitude vem do raster de detalhe). */
    public final Noise.Params detail;
    /** Deslocamento da borda dos biomas: amplitude em blocos e um fBm para cada eixo. */
    public final double warpAmp;
    public final Noise.Params warpX, warpZ;
    /** Regra de superfície por inclinação, por índice de bioma (null = sem regra). */
    public final List<SteepRule> steep;
    /** Ruído do vão: cavernas naturais e teto das câmaras (null = o pacote não tem cavernas). */
    public final CaveParams caves;
    /** Ruído das ilhas voadoras (world.json "sky", ver SkyModel); null = sem ilhas. */
    public final SkyParams sky;
    /** Regras de minério por província (índice = valor do raster de minério). */
    public final List<List<OreRule>> ores;

    private final Map<Long, short[]> heightTiles = new ConcurrentHashMap<>();
    private final Map<Long, byte[]> biomeTiles = new ConcurrentHashMap<>();
    private final Map<Long, byte[]> detailTiles = new ConcurrentHashMap<>();
    private final Map<Long, byte[]> caveTiles = new ConcurrentHashMap<>();
    private final Map<Long, byte[]> oreTiles = new ConcurrentHashMap<>();
    private final Map<String, Optional<Patch>> patches = new ConcurrentHashMap<>();
    private final Map<Long, RegionVectors> regions = Collections.synchronizedMap(
            new LinkedHashMap<>(64, 0.75f, true) {
                @Override
                protected boolean removeEldestEntry(Map.Entry<Long, RegionVectors> eldest) {
                    return size() > REGION_CACHE;
                }
            });
    /** Templates .nbt, carregados pelo PlannedPiecesFeature. */
    public final Map<String, Object> templateCache = new ConcurrentHashMap<>();

    public record Patch(int x0, int z0, int w, int d, short[] heights, byte[] alpha) {}

    /** Encosta com inclinação >= slope troca os depth blocos do topo por blocks (sorteio pela posição). */
    public record SteepRule(double slope, int depth, int minY, List<RegionVectors.Weighted> blocks) {}

    /**
     * Ruído do vão (world.json "caves", ver CaveModel): cavernas naturais entre min_y e (chão - roof),
     * sumindo em `fade` blocos; queijo (cheese: fbm3 acima do limiar) e espaguete (dois fbm3 perto de
     * zero); relevo do teto das câmaras (rough). Abaixo de lava_below, o vão das cavernas vira lava.
     */
    public record CaveParams(int roof, int minY, double fade, int lavaBelow,
                             Noise.Params cheese, double cheeseThreshold, double cheeseYScale,
                             Noise.Params spagA, Noise.Params spagB, double spagWidth, double spagYScale,
                             Noise.Params rough) {}

    /**
     * Uma regra de minério (ores.json): veios de `size` blocos, `count` por chunk, y sorteado em
     * [y0, y1] (uniforme ou trapézio), em 1 chunk a cada `rarity`. deepslate = variante na ardósia ("" = nenhuma).
     */
    public record SkyParams(Noise.Params top, Noise.Params under) {}

    public record OreRule(String block, String deepslate, int size, int count, int y0, int y1, boolean trapezoid,
                          int rarity, float airDiscard) {}

    public static WorldData get() {
        return current;
    }

    public static void open(Path dir) {
        current = new WorldData(dir);
    }

    public static void close() {
        current = new WorldData(null);
    }

    private WorldData(Path dir) {
        JsonObject w = null;
        List<ResourceLocation> biomes = new ArrayList<>();
        List<SteepRule> steepRules = new ArrayList<>();
        List<List<OreRule>> oreRules = new ArrayList<>();
        if (dir != null && Files.isRegularFile(dir.resolve("world.json"))) {
            try {
                w = readJson(dir.resolve("world.json")).getAsJsonObject();
                int format = w.get("format_version").getAsInt();
                if (format != SUPPORTED_FORMAT) {
                    OldStories.LOGGER.error("Pacote de mundo em {} tem format_version {}, o mod lê {}. Ignorando "
                            + "(rode osw export de novo com a ferramenta atual).", dir, format, SUPPORTED_FORMAT);
                    w = null;
                } else {
                    for (JsonElement e : readJson(dir.resolve("biomes.json")).getAsJsonArray()) {
                        biomes.add(ResourceLocation.parse(e.getAsString()));
                    }
                    Path surface = dir.resolve("surface.json");
                    if (Files.isRegularFile(surface)) {
                        for (JsonElement e : readJson(surface).getAsJsonArray()) {
                            steepRules.add(e.isJsonNull() ? null : parseSteep(e.getAsJsonObject()));
                        }
                    }
                    Path ores = dir.resolve("ores.json");
                    if (Files.isRegularFile(ores)) oreRules = parseOres(readJson(ores).getAsJsonObject());
                }
            } catch (IOException | RuntimeException e) {
                OldStories.LOGGER.error("Pacote de mundo em {} ilegível: {}", dir, e.toString());
                w = null;
            }
        } else if (dir != null) {
            OldStories.LOGGER.warn("Sem pacote de mundo em {}: o terreno vai ser mar raso. Rode osw export.", dir);
        }
        Noise.Params detailP = Noise.Params.NONE, wx = Noise.Params.NONE, wz = Noise.Params.NONE;
        double wa = 0;
        CaveParams cp = null;
        SkyParams skyP = null;
        if (w != null) {
            try {
                detailP = noise(w.getAsJsonObject("detail"));
                JsonObject warp = w.getAsJsonObject("biome_warp");
                wa = warp.get("amp").getAsDouble();
                wx = noise(warp.getAsJsonObject("x"));
                wz = noise(warp.getAsJsonObject("z"));
                if (w.has("caves") && w.get("caves").isJsonObject()) cp = parseCaves(w.getAsJsonObject("caves"));
                if (w.has("sky") && w.get("sky").isJsonObject()) {
                    JsonObject sk = w.getAsJsonObject("sky");
                    skyP = new SkyParams(noise(sk.getAsJsonObject("top")), noise(sk.getAsJsonObject("under")));
                }
            } catch (RuntimeException e) {
                OldStories.LOGGER.error("world.json em {} com parâmetros de ruído inválidos: {}", dir, e.toString());
                w = null;
            }
        }
        this.present = w != null;
        this.dir = dir;
        if (w != null) {
            id = w.get("id").getAsString();
            minX = w.get("min_x").getAsInt();
            minZ = w.get("min_z").getAsInt();
            sizeX = w.get("size_x").getAsInt();
            sizeZ = w.get("size_z").getAsInt();
            seaLevel = w.get("sea_level").getAsInt();
            oceanFloor = w.get("ocean_floor").getAsInt();
            minY = w.get("min_y").getAsInt();
            rasterScale = w.get("raster_scale").getAsInt();
            supertilePx = w.get("supertile_px").getAsInt();
            region = w.get("region").getAsInt();
            heightScale = w.get("height_scale").getAsInt();
            detailScale = w.get("detail_scale").getAsInt();
            biomeIds = List.copyOf(biomes);
            steep = Collections.unmodifiableList(steepRules);
            ores = List.copyOf(oreRules);
            OldStories.LOGGER.info("Pacote de mundo '{}' carregado de {} ({}x{} blocos, {} biomas)",
                    id, dir, sizeX, sizeZ, biomeIds.size());
        } else {
            id = "vazio";
            minX = 0; minZ = 0; sizeX = 0; sizeZ = 0;
            seaLevel = 63; oceanFloor = 45; minY = -64;
            rasterScale = 16; supertilePx = 512; region = 512; heightScale = 16; detailScale = 8;
            biomeIds = List.of();
            steep = List.of();
            ores = List.of();
        }
        outsideBiome = biomeIds.indexOf(ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "mar"));
        detail = detailP;
        warpAmp = wa;
        warpX = wx;
        warpZ = wz;
        caves = w != null ? cp : null;
        sky = w != null ? skyP : null;
        int tileBlocks = rasterScale * supertilePx;
        tilesX = sizeX == 0 ? 0 : (sizeX + tileBlocks - 1) / tileBlocks;
        tilesZ = sizeZ == 0 ? 0 : (sizeZ + tileBlocks - 1) / tileBlocks;
    }

    private static Noise.Params noise(JsonObject o) {
        return new Noise.Params(o.get("seed").getAsLong(), o.get("wavelength").getAsDouble(),
                o.get("octaves").getAsInt(), o.get("gain").getAsDouble());
    }

    private static SteepRule parseSteep(JsonObject o) {
        List<RegionVectors.Weighted> blocks = new ArrayList<>();
        for (JsonElement e : o.getAsJsonArray("blocks")) {
            blocks.add(new RegionVectors.Weighted(e.getAsJsonArray().get(0).getAsString(),
                    e.getAsJsonArray().get(1).getAsInt()));
        }
        return new SteepRule(o.get("slope").getAsDouble(), o.get("depth").getAsInt(), o.get("min_y").getAsInt(),
                List.copyOf(blocks));
    }

    private static CaveParams parseCaves(JsonObject o) {
        JsonObject ch = o.getAsJsonObject("cheese");
        JsonObject sp = o.getAsJsonObject("spaghetti");
        return new CaveParams(o.get("roof").getAsInt(), o.get("min_y").getAsInt(), o.get("fade").getAsDouble(),
                o.has("lava_below") ? o.get("lava_below").getAsInt() : Integer.MIN_VALUE,
                noise(ch), ch.get("threshold").getAsDouble(), ch.get("y_scale").getAsDouble(),
                noise(sp.getAsJsonObject("a")), noise(sp.getAsJsonObject("b")), sp.get("width").getAsDouble(),
                sp.get("y_scale").getAsDouble(), noise(o.getAsJsonObject("chamber_rough")));
    }

    private static List<List<OreRule>> parseOres(JsonObject o) {
        List<List<OreRule>> out = new ArrayList<>();
        for (JsonElement pe : o.getAsJsonArray("provinces")) {
            List<OreRule> rules = new ArrayList<>();
            for (JsonElement re : pe.getAsJsonObject().getAsJsonArray("rules")) {
                JsonObject r = re.getAsJsonObject();
                rules.add(new OreRule(r.get("block").getAsString(),
                        r.has("deepslate") ? r.get("deepslate").getAsString() : "",
                        r.get("size").getAsInt(), r.get("count").getAsInt(),
                        r.getAsJsonArray("y").get(0).getAsInt(), r.getAsJsonArray("y").get(1).getAsInt(),
                        "trapezoid".equals(r.get("shape").getAsString()), Math.max(1, r.get("rarity").getAsInt()),
                        r.get("air_discard").getAsFloat()));
            }
            out.add(List.copyOf(rules));
        }
        return out;
    }

    static JsonElement readJson(Path p) throws IOException {
        try (Reader r = Files.newBufferedReader(p, StandardCharsets.UTF_8)) {
            return JsonParser.parseReader(r);
        }
    }

    // ------------------------------------------------------------------ rasters

    /** Altura h (primeiro ar) gravada no pixel global (px, pz). Fora da grade: fundo do mar. */
    public double rasterHeight(int px, int pz) {
        double outside = oceanFloor + 1.0;
        if (!present || px < 0 || pz < 0) return outside;
        int sx = px / supertilePx, sz = pz / supertilePx;
        if (sx >= tilesX || sz >= tilesZ) return outside;
        short[] tile = heightTiles.computeIfAbsent(key(sx, sz), k -> loadShorts("raster/height/" + sx + "_" + sz + ".u16"));
        if (tile.length == 0) return outside;
        int v = tile[(pz % supertilePx) * supertilePx + (px % supertilePx)] & 0xFFFF;
        return (double) v / heightScale + minY;
    }

    /** Valor cru (0..255) do raster de detalhe no pixel global (px, pz). Fora da grade: 0. */
    public double detailRaw(int px, int pz) {
        return byteAt(detailTiles, "raster/detail/", px, pz);
    }

    /** Intensidade de caverna (0..255) no pixel global (px, pz). */
    public double caveRaw(int px, int pz) {
        if (caves == null) return 0;
        return byteAt(caveTiles, "raster/cave/", px, pz);
    }

    /** Província de minério da coluna (x, z) (pixel que cobre o bloco, sem deslocamento). -1 = nenhuma. */
    public int oreProvince(int x, int z) {
        if (!present || ores.isEmpty()) return -1;
        int px = Math.floorDiv(x - minX, rasterScale), pz = Math.floorDiv(z - minZ, rasterScale);
        if (px < 0 || pz < 0 || px >= tilesX * supertilePx || pz >= tilesZ * supertilePx) return -1;
        int v = byteAt(oreTiles, "raster/ore/", px, pz);
        return v == 255 || v >= ores.size() ? -1 : v;
    }

    private int byteAt(Map<Long, byte[]> cache, String folder, int px, int pz) {
        if (!present || px < 0 || pz < 0) return 0;
        int sx = px / supertilePx, sz = pz / supertilePx;
        if (sx >= tilesX || sz >= tilesZ) return 0;
        byte[] tile = cache.computeIfAbsent(key(sx, sz), k -> loadBytes(folder + sx + "_" + sz + ".u8"));
        if (tile.length == 0) return 0;
        return tile[(pz % supertilePx) * supertilePx + (px % supertilePx)] & 0xFF;
    }

    /**
     * Índice do bioma na coluna (x, z), com a borda deslocada pelo ruído (igual a heightmodel.biome_index
     * no Python). Fora do mundo: outsideBiome.
     */
    public int biomeIndex(int x, int z) {
        if (!present) return -1;
        double fx = x, fz = z;
        if (warpAmp > 0 && warpX.octaves() > 0) {
            double dx = warpAmp * warpX.sample(fx, fz);
            double dz = warpAmp * warpZ.sample(fx, fz);
            fx = fx + dx;
            fz = fz + dz;
        }
        int px = (int) Math.floor((fx - minX) / rasterScale), pz = (int) Math.floor((fz - minZ) / rasterScale);
        if (px < 0 || pz < 0) return outsideBiome;
        int sx = px / supertilePx, sz = pz / supertilePx;
        if (sx >= tilesX || sz >= tilesZ) return outsideBiome;
        byte[] tile = biomeTiles.computeIfAbsent(key(sx, sz), k -> loadBytes("raster/biome/" + sx + "_" + sz + ".u8"));
        if (tile.length == 0) return outsideBiome;
        return tile[(pz % supertilePx) * supertilePx + (px % supertilePx)] & 0xFF;
    }

    public SteepRule steepRule(int biome) {
        return biome >= 0 && biome < steep.size() ? steep.get(biome) : null;
    }

    public Patch patch(String patchId) {
        return patches.computeIfAbsent(patchId, this::loadPatch).orElse(null);
    }

    private Optional<Patch> loadPatch(String patchId) {
        try {
            JsonObject j = readJson(dir.resolve("patch/" + patchId + ".json")).getAsJsonObject();
            int w = j.get("w").getAsInt(), d = j.get("d").getAsInt();
            short[] h = loadShorts("patch/" + patchId + ".u16");
            byte[] a = loadBytes("patch/" + patchId + ".a8");
            if (h.length != w * d || a.length != w * d) {
                OldStories.LOGGER.error("Patch {} com tamanho errado", patchId);
                return Optional.empty();
            }
            return Optional.of(new Patch(j.get("x0").getAsInt(), j.get("z0").getAsInt(), w, d, h, a));
        } catch (IOException | RuntimeException e) {
            OldStories.LOGGER.error("Patch {} ilegível: {}", patchId, e.toString());
            return Optional.empty();
        }
    }

    private short[] loadShorts(String rel) {
        Path p = dir.resolve(rel);
        if (!Files.isRegularFile(p)) return new short[0];
        try {
            ByteBuffer buf = ByteBuffer.wrap(Files.readAllBytes(p)).order(ByteOrder.LITTLE_ENDIAN);
            short[] out = new short[buf.remaining() / 2];
            buf.asShortBuffer().get(out);
            return out;
        } catch (IOException e) {
            OldStories.LOGGER.error("Não li {}: {}", p, e.toString());
            return new short[0];
        }
    }

    private byte[] loadBytes(String rel) {
        Path p = dir.resolve(rel);
        if (!Files.isRegularFile(p)) return new byte[0];
        try {
            return Files.readAllBytes(p);
        } catch (IOException e) {
            OldStories.LOGGER.error("Não li {}: {}", p, e.toString());
            return new byte[0];
        }
    }

    // ------------------------------------------------------------------ vetores por região

    /** Itens que tocam a região do bloco (x, z), já com margem. */
    public RegionVectors region(int x, int z) {
        if (!present) return RegionVectors.EMPTY;
        int rx = Math.floorDiv(x, region), rz = Math.floorDiv(z, region);
        long k = key(rx, rz);
        RegionVectors cached = regions.get(k);
        if (cached != null) return cached;
        RegionVectors loaded = loadRegion(rx, rz);
        regions.put(k, loaded);
        return loaded;
    }

    private RegionVectors loadRegion(int rx, int rz) {
        Path p = dir.resolve("vector/r." + rx + "." + rz + ".json");
        if (!Files.isRegularFile(p)) return RegionVectors.EMPTY;
        try {
            return RegionVectors.parse(readJson(p).getAsJsonObject());
        } catch (IOException | RuntimeException e) {
            OldStories.LOGGER.error("Região {} ilegível: {}", p, e.toString());
            return RegionVectors.EMPTY;
        }
    }

    // ------------------------------------------------------------------ consultas

    /** Rua, lote, rio, lago ou construção: árvores e pedras soltas não nascem aqui. */
    public boolean isReserved(int x, int z) {
        RegionVectors rv = region(x, z);
        if (rv.isEmpty()) return false;
        double cx = x + 0.5, cz = z + 0.5;
        for (RegionVectors.Rect r : rv.reserved()) {
            if (r.contains(x, z)) return true;
        }
        for (RegionVectors.Piece p : rv.pieces()) {
            if (p.reserves() && x >= p.x() - 2 && x < p.x() + p.sx() + 2 && z >= p.z() - 2 && z < p.z() + p.sz() + 2) {
                return true;
            }
        }
        double[] out = new double[3];
        for (RegionVectors.Road r : rv.roads()) {
            Geom.polylineNearest(cx, cz, r.xs(), r.zs(), out);
            // trecho em túnel passa por baixo: a superfície lá em cima continua livre
            if (out[0] < r.width() / 2 + 3 && !r.tunnel((int) out[2])) return true;
        }
        for (RegionVectors.River r : rv.rivers()) {
            Geom.polylineNearest(cx, cz, r.xs(), r.zs(), out);
            if (out[0] < r.width() / 2 + 2) return true;
        }
        for (RegionVectors.Lake l : rv.lakes()) {
            if (cx >= l.minX() - 2 && cx <= l.maxX() + 2 && cz >= l.minZ() - 2 && cz <= l.maxZ() + 2
                    && (Geom.pointInPolygon(cx, cz, l.xs(), l.zs()) || Geom.polygonEdgeDist(cx, cz, l.xs(), l.zs()) < 2)) {
                return true;
            }
        }
        return false;
    }

    public Path templatePath(String template) {
        if (template.contains("..") || template.startsWith("/") || template.contains(":")) return null;
        return dir.resolve("templates").resolve(template + ".nbt");
    }

    private static long key(int a, int b) {
        return ((long) a << 32) ^ (b & 0xFFFFFFFFL);
    }
}
