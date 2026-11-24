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
 * Áreas protegidas do mundo, lidas da pasta do mundo (como as zonas de spawn).
 * Recarregadas com /reload ou ao criar/remover por comando.
 */
public final class ProtectedAreaManager {
    private ProtectedAreaManager() {}

    private static final Gson GSON = new GsonBuilder().setPrettyPrinting().create();
    /** GMs (permissão 2) no modo criativo ignoram a proteção, para poder construir a vila. */
    private static final int GM_PERMISSION = 2;

    private static volatile Map<String, ProtectedArea> areas = Map.of();
    private static volatile boolean reloadRequested = true;

    public static Path folder(MinecraftServer server) {
        return server.getWorldPath(LevelResource.ROOT).resolve("oldstories").resolve("protected_areas");
    }

    public static Collection<Map.Entry<String, ProtectedArea>> areas() {
        return areas.entrySet();
    }

    /** A área que contém essa posição (id → área), ou null. */
    public static Map.Entry<String, ProtectedArea> areaAt(ResourceKey<Level> level, BlockPos pos) {
        for (Map.Entry<String, ProtectedArea> entry : areas.entrySet()) {
            if (entry.getValue().contains(level, pos)) {
                return entry;
            }
        }
        return null;
    }

    public static boolean isProtected(Level level, BlockPos pos) {
        return areaAt(level.dimension(), pos) != null;
    }

    /** O jogador ignora a proteção? Só GMs no criativo. */
    public static boolean canBypass(Player player) {
        return player.isCreative() && player.hasPermissions(GM_PERMISSION);
    }

    /** O jogador está impedido de mexer nesse bloco? */
    public static boolean isBlocked(Player player, BlockPos pos) {
        return !canBypass(player) && isProtected(player.level(), pos);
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
        Map<String, ProtectedArea> loaded = new LinkedHashMap<>();
        if (Files.isDirectory(folder)) {
            try (Stream<Path> files = Files.list(folder)) {
                for (Path file : files.filter(p -> p.toString().endsWith(".json")).sorted().toList()) {
                    String id = file.getFileName().toString().replaceFirst("\\.json$", "");
                    try {
                        JsonElement json = JsonParser.parseString(Files.readString(file, StandardCharsets.UTF_8));
                        ProtectedArea.CODEC.parse(JsonOps.INSTANCE, json)
                                .resultOrPartial(error -> OldStories.LOGGER.error("Área {} inválida: {}", id, error))
                                .ifPresent(area -> loaded.put(id, area));
                    } catch (Exception e) {
                        OldStories.LOGGER.error("Não foi possível ler a área {}", file, e);
                    }
                }
            } catch (IOException e) {
                OldStories.LOGGER.error("Não foi possível listar as áreas em {}", folder, e);
            }
        }
        areas = Map.copyOf(loaded);
        OldStories.LOGGER.info("{} áreas protegidas carregadas de {}", areas.size(), folder);
    }

    public static void save(MinecraftServer server, String id, ProtectedArea area) throws IOException {
        Path folder = folder(server);
        Files.createDirectories(folder);
        JsonElement json = ProtectedArea.CODEC.encodeStart(JsonOps.INSTANCE, area).getOrThrow();
        Files.writeString(folder.resolve(id + ".json"), GSON.toJson(json), StandardCharsets.UTF_8);
        requestReload();
    }

    public static boolean delete(MinecraftServer server, String id) throws IOException {
        boolean deleted = Files.deleteIfExists(folder(server).resolve(id + ".json"));
        requestReload();
        return deleted;
    }

    public static void clear() {
        areas = Map.of();
        reloadRequested = true;
    }
}
