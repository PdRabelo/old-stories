package com.oldstories.zone;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.Collection;
import java.util.Iterator;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.stream.Stream;

import com.google.gson.Gson;
import com.google.gson.GsonBuilder;
import com.google.gson.JsonElement;
import com.google.gson.JsonParser;
import com.mojang.serialization.JsonOps;
import com.oldstories.OldStories;
import com.oldstories.entity.RpgMob;
import com.oldstories.mob.MobDefinition;
import com.oldstories.mob.MobDefinitions;
import com.oldstories.registry.ModEntities;

import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.util.RandomSource;
import net.minecraft.world.Difficulty;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.level.storage.LevelResource;

/**
 * Mantém cada zona povoada: conta os mobs vivos, agenda respawn de quem morreu
 * e cria mobs novos quando há um jogador por perto.
 */
public final class SpawnZoneManager {
    private SpawnZoneManager() {}

    private static final Gson GSON = new GsonBuilder().setPrettyPrinting().create();
    private static final int CHECK_INTERVAL_TICKS = 20;
    private static final int MAX_SPAWNS_PER_CHECK = 2;
    private static final int SPAWN_ATTEMPTS = 12;

    private static final Map<String, ZoneRuntime> ZONES = new LinkedHashMap<>();
    private static volatile boolean reloadRequested = true;

    /** Estado em memória de uma zona: mobs vivos e respawns agendados. */
    public static final class ZoneRuntime {
        private SpawnZone zone;
        private final List<RpgMob> alive = new ArrayList<>();
        private final List<Long> respawnAt = new ArrayList<>();

        public SpawnZone zone() {
            return zone;
        }

        public int aliveCount() {
            return alive.size();
        }

        public int pendingRespawns() {
            return respawnAt.size();
        }
    }

    public static Path zonesFolder(MinecraftServer server) {
        return server.getWorldPath(LevelResource.ROOT).resolve("oldstories").resolve("spawn_zones");
    }

    public static Collection<Map.Entry<String, ZoneRuntime>> zones() {
        return ZONES.entrySet();
    }

    /** Pede para reler os arquivos de zona no próximo tick (chamado no /reload). */
    public static void requestReload() {
        reloadRequested = true;
    }

    public static void clear() {
        ZONES.clear();
        reloadRequested = true;
    }

    // --- Arquivos ---

    private static void load(MinecraftServer server) {
        Path folder = zonesFolder(server);
        Map<String, SpawnZone> loaded = new LinkedHashMap<>();
        if (Files.isDirectory(folder)) {
            try (Stream<Path> files = Files.list(folder)) {
                for (Path file : files.filter(p -> p.toString().endsWith(".json")).sorted().toList()) {
                    String id = file.getFileName().toString().replaceFirst("\\.json$", "");
                    try {
                        JsonElement json = JsonParser.parseString(Files.readString(file, StandardCharsets.UTF_8));
                        SpawnZone.CODEC.parse(JsonOps.INSTANCE, json)
                                .resultOrPartial(error -> OldStories.LOGGER.error("Zona {} inválida: {}", id, error))
                                .ifPresent(zone -> loaded.put(id, zone));
                    } catch (Exception e) {
                        OldStories.LOGGER.error("Não foi possível ler a zona {}", file, e);
                    }
                }
            } catch (IOException e) {
                OldStories.LOGGER.error("Não foi possível listar as zonas em {}", folder, e);
            }
        }

        // Zonas removidas: tira os mobs delas do mundo.
        Iterator<Map.Entry<String, ZoneRuntime>> it = ZONES.entrySet().iterator();
        while (it.hasNext()) {
            Map.Entry<String, ZoneRuntime> entry = it.next();
            if (!loaded.containsKey(entry.getKey())) {
                entry.getValue().alive.forEach(Entity::discard);
                it.remove();
            }
        }
        // Zonas novas ou alteradas: mantém os mobs vivos e troca a definição.
        loaded.forEach((id, zone) -> ZONES.computeIfAbsent(id, key -> new ZoneRuntime()).zone = zone);
        OldStories.LOGGER.info("{} zonas de spawn carregadas de {}", ZONES.size(), folder);
    }

    public static void save(MinecraftServer server, String id, SpawnZone zone) throws IOException {
        Path folder = zonesFolder(server);
        Files.createDirectories(folder);
        JsonElement json = SpawnZone.CODEC.encodeStart(JsonOps.INSTANCE, zone).getOrThrow();
        Files.writeString(folder.resolve(id + ".json"), GSON.toJson(json), StandardCharsets.UTF_8);
        requestReload();
    }

    public static boolean delete(MinecraftServer server, String id) throws IOException {
        boolean deleted = Files.deleteIfExists(zonesFolder(server).resolve(id + ".json"));
        requestReload();
        return deleted;
    }

    // --- Ciclo ---

    public static void tick(MinecraftServer server) {
        if (reloadRequested) {
            reloadRequested = false;
            load(server);
        }
        if (server.getTickCount() % CHECK_INTERVAL_TICKS != 0) {
            return;
        }
        for (ZoneRuntime runtime : ZONES.values()) {
            ServerLevel level = server.getLevel(runtime.zone.dimension());
            if (level != null) {
                tickZone(level, runtime);
            }
        }
    }

    private static void tickZone(ServerLevel level, ZoneRuntime runtime) {
        SpawnZone zone = runtime.zone;
        long now = level.getGameTime();

        // Quem morreu entra na fila de respawn. Quem só saiu da memória (chunk descarregado) libera a vaga na hora.
        Iterator<RpgMob> it = runtime.alive.iterator();
        while (it.hasNext()) {
            RpgMob mob = it.next();
            if (mob.isRemoved()) {
                if (mob.getRemovalReason() == Entity.RemovalReason.KILLED) {
                    runtime.respawnAt.add(now + zone.respawnSeconds() * 20L);
                }
                it.remove();
            }
        }
        runtime.respawnAt.removeIf(time -> time <= now);

        if (level.getDifficulty() == Difficulty.PEACEFUL || !hasPlayerNearby(level, zone)) {
            return;
        }
        int missing = zone.maxMobs() - runtime.alive.size() - runtime.respawnAt.size();
        for (int i = 0; i < Math.min(missing, MAX_SPAWNS_PER_CHECK); i++) {
            RpgMob mob = trySpawn(level, zone, runtime);
            if (mob != null) {
                runtime.alive.add(mob);
            }
        }
    }

    private static boolean hasPlayerNearby(ServerLevel level, SpawnZone zone) {
        double range = (double) zone.activationRange() * zone.activationRange();
        for (ServerPlayer player : level.players()) {
            if (!player.isSpectator() && zone.distanceSqrTo(player.getX(), player.getY(), player.getZ()) <= range) {
                return true;
            }
        }
        return false;
    }

    private static RpgMob trySpawn(ServerLevel level, SpawnZone zone, ZoneRuntime runtime) {
        RandomSource random = level.getRandom();
        SpawnZone.Entry entry = pickEntry(zone, random);
        if (entry == null) {
            return null;
        }
        MobDefinition definition = MobDefinitions.get(entry.mob());
        if (definition == null) {
            return null;
        }
        for (int attempt = 0; attempt < SPAWN_ATTEMPTS; attempt++) {
            int x = zone.minX() + random.nextInt(zone.maxX() - zone.minX() + 1);
            int z = zone.minZ() + random.nextInt(zone.maxZ() - zone.minZ() + 1);
            BlockPos column = new BlockPos(x, zone.minY(), z);
            if (!level.isLoaded(column)) {
                continue;
            }
            int y = level.getHeight(Heightmap.Types.MOTION_BLOCKING_NO_LEAVES, x, z);
            if (y < zone.minY() || y > zone.maxY() + 1) {
                continue;
            }
            BlockPos pos = new BlockPos(x, y, z);
            RpgMob mob = spawn(level, definition, pos, zone.leashRange(), null);
            if (mob != null) {
                return mob;
            }
        }
        return null;
    }

    /** Cria um mob no mundo. Retorna null se não houver espaço livre na posição. */
    public static RpgMob spawn(ServerLevel level, MobDefinition definition, BlockPos pos, int leashRange, String zoneId) {
        RpgMob mob = ModEntities.RPG_MOB.get().create(level);
        if (mob == null) {
            return null;
        }
        mob.moveTo(pos.getX() + 0.5, pos.getY(), pos.getZ() + 0.5, level.getRandom().nextFloat() * 360F, 0F);
        mob.applyDefinition(definition);
        if (!level.noCollision(mob)) {
            mob.discard();
            return null;
        }
        mob.setHome(pos, leashRange, zoneId);
        level.addFreshEntity(mob);
        level.sendParticles(ParticleTypes.POOF, mob.getX(), mob.getY() + 0.5, mob.getZ(), 8, 0.3, 0.5, 0.3, 0.02);
        return mob;
    }

    private static SpawnZone.Entry pickEntry(SpawnZone zone, RandomSource random) {
        int total = 0;
        for (SpawnZone.Entry entry : zone.mobs()) {
            total += Math.max(0, entry.weight());
        }
        if (total <= 0) {
            return null;
        }
        int roll = random.nextInt(total);
        for (SpawnZone.Entry entry : zone.mobs()) {
            roll -= Math.max(0, entry.weight());
            if (roll < 0) {
                return entry;
            }
        }
        return null;
    }
}
