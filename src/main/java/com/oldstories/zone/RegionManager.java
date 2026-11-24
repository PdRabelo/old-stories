package com.oldstories.zone;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Collection;
import java.util.LinkedHashMap;
import java.util.Map;
import java.util.stream.Stream;

import com.google.gson.Gson;
import com.google.gson.GsonBuilder;
import com.google.gson.JsonElement;
import com.google.gson.JsonParser;
import com.mojang.serialization.JsonOps;
import com.oldstories.OldStories;

import net.minecraft.core.BlockPos;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.MinecraftServer;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.storage.LevelResource;

/**
 * Regiões do mundo, lidas da pasta do mundo (como as zonas de spawn), e as regras de cada lugar.
 *
 * O mapa inteiro é indestrutível por padrão: fora de qualquer região valem as regras do tipo "wild".
 * Regiões só mudam as regras (cidade sem mobs, um lote onde se pode construir...).
 * GMs (permissão 2) no modo criativo ignoram a proteção, para poder construir o mapa.
 */
public final class RegionManager {
    private RegionManager() {}

    private static final Gson GSON = new GsonBuilder().setPrettyPrinting().create();
    private static final int GM_PERMISSION = 2;

    private static volatile Map<String, Region> regions = Map.of();
    private static volatile boolean reloadRequested = true;

    public static Path folder(MinecraftServer server) {
        return server.getWorldPath(LevelResource.ROOT).resolve("oldstories").resolve("regions");
    }

    public static Collection<Map.Entry<String, Region>> regions() {
        return regions.entrySet();
    }

    /** A região que vale nessa posição (a menor que a contém), ou null se for "terra de ninguém". */
    public static Map.Entry<String, Region> regionAt(ResourceKey<Level> level, BlockPos pos) {
        Map.Entry<String, Region> best = null;
        for (Map.Entry<String, Region> entry : regions.entrySet()) {
            if (entry.getValue().contains(level, pos)
                    && (best == null || entry.getValue().volume() < best.getValue().volume())) {
                best = entry;
            }
        }
        return best;
    }

    public static boolean allowsBuild(Level level, BlockPos pos) {
        Map.Entry<String, Region> region = regionAt(level.dimension(), pos);
        return region != null ? region.getValue().allowsBuild() : RegionType.get(RegionType.WILD).build();
    }

    public static boolean allowsMobSpawns(Level level, BlockPos pos) {
        Map.Entry<String, Region> region = regionAt(level.dimension(), pos);
        return region != null ? region.getValue().allowsMobSpawns() : RegionType.get(RegionType.WILD).mobSpawns();
    }

    /** O jogador ignora a proteção? Só GMs no criativo. */
    public static boolean canBypass(Player player) {
        return player.isCreative() && player.hasPermissions(GM_PERMISSION);
    }

    /** O jogador pode mexer nesse bloco? (GM no criativo, ou região que permite e da qual ele é morador) */
    public static boolean canBuild(Player player, BlockPos pos) {
        if (canBypass(player)) {
            return true;
        }
        Map.Entry<String, Region> region = regionAt(player.level().dimension(), pos);
        return region != null
                ? region.getValue().allowsBuildFor(player.getGameProfile().getName())
                : RegionType.get(RegionType.WILD).build();
    }

    // --- Arquivos ---

    public static void requestReload() {
        reloadRequested = true;
    }

    /** Chamado a cada tick do servidor: relê os arquivos se alguém pediu. */
    public static void tick(MinecraftServer server) {
        if (reloadRequested) {
            reloadRequested = false;
            load(server);
        }
    }

    private static void load(MinecraftServer server) {
        Path folder = folder(server);
        Map<String, Region> loaded = new LinkedHashMap<>();
        if (Files.isDirectory(folder)) {
            try (Stream<Path> files = Files.list(folder)) {
                for (Path file : files.filter(p -> p.toString().endsWith(".json")).sorted().toList()) {
                    String id = file.getFileName().toString().replaceFirst("\\.json$", "");
                    try {
                        JsonElement json = JsonParser.parseString(Files.readString(file, StandardCharsets.UTF_8));
                        Region.CODEC.parse(JsonOps.INSTANCE, json)
                                .resultOrPartial(error -> OldStories.LOGGER.error("Região {} inválida: {}", id, error))
                                .ifPresent(region -> loaded.put(id, region));
                    } catch (Exception e) {
                        OldStories.LOGGER.error("Não foi possível ler a região {}", file, e);
                    }
                }
            } catch (IOException e) {
                OldStories.LOGGER.error("Não foi possível listar as regiões em {}", folder, e);
            }
        }
        regions = Map.copyOf(loaded);
        OldStories.LOGGER.info("{} regiões carregadas de {}", regions.size(), folder);
    }

    public static void save(MinecraftServer server, String id, Region region) throws IOException {
        Path folder = folder(server);
        Files.createDirectories(folder);
        JsonElement json = Region.CODEC.encodeStart(JsonOps.INSTANCE, region).getOrThrow();
        Files.writeString(folder.resolve(id + ".json"), GSON.toJson(json), StandardCharsets.UTF_8);
        requestReload();
    }

    public static boolean delete(MinecraftServer server, String id) throws IOException {
        boolean deleted = Files.deleteIfExists(folder(server).resolve(id + ".json"));
        requestReload();
        return deleted;
    }

    public static void clear() {
        regions = Map.of();
        reloadRequested = true;
    }
}
