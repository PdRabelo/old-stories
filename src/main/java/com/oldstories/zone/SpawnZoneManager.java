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
import com.oldstories.entity.control.WaterColumn;
import com.oldstories.mob.MobDefinition;
import com.oldstories.mob.MobDefinitions;
import com.oldstories.mob.MobSwim;
import com.oldstories.registry.ModEntities;

import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.util.Mth;
import net.minecraft.util.RandomSource;
import net.minecraft.world.Difficulty;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.level.storage.LevelResource;
import net.minecraft.world.phys.AABB;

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

    /** Um respawn agendado: quando e qual mob volta (o chefe volta como chefe). */
    private record PendingRespawn(long time, ResourceLocation mob) {}

    /** Estado em memória de uma zona: mobs vivos (com o id de cada um) e respawns agendados. */
    public static final class ZoneRuntime {
        private SpawnZone zone;
        private final Map<RpgMob, ResourceLocation> alive = new LinkedHashMap<>();
        private final List<PendingRespawn> respawnAt = new ArrayList<>();

        // Modo sincronizado
        private boolean groupWaiting;
        private long groupRespawnAt;
        private boolean needsRefill;
        private long lastPlayerNearby;

        /** Quantos deste mob existem ou estão para voltar. */
        private int countOf(ResourceLocation mob) {
            int count = 0;
            for (ResourceLocation id : alive.values()) {
                if (id.equals(mob)) {
                    count++;
                }
            }
            for (PendingRespawn pending : respawnAt) {
                if (pending.mob().equals(mob)) {
                    count++;
                }
            }
            return count;
        }

        public SpawnZone zone() {
            return zone;
        }

        public int aliveCount() {
            return alive.size();
        }

        public int pendingRespawns() {
            if (zone.respawnMode() == SpawnZone.RespawnMode.SYNCHRONIZED) {
                return groupWaiting ? zone.maxMobs() : 0;
            }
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
                entry.getValue().alive.keySet().forEach(Entity::discard);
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
        boolean synchronized_ = zone.respawnMode() == SpawnZone.RespawnMode.SYNCHRONIZED;
        long now = level.getGameTime();

        // Tira da lista quem saiu do mundo. Quem morreu (modo individual) entra na fila de respawn.
        // Quem só saiu da memória (chunk descarregado) libera a vaga na hora.
        boolean anyKilled = false;
        Iterator<Map.Entry<RpgMob, ResourceLocation>> it = runtime.alive.entrySet().iterator();
        while (it.hasNext()) {
            Map.Entry<RpgMob, ResourceLocation> entry = it.next();
            RpgMob mob = entry.getKey();
            if (mob.isRemoved()) {
                if (mob.getRemovalReason() == Entity.RemovalReason.KILLED) {
                    anyKilled = true;
                    if (!synchronized_) {
                        runtime.respawnAt.add(new PendingRespawn(now + zone.respawnSeconds() * 20L, entry.getValue()));
                    }
                }
                it.remove();
            }
        }
        runtime.respawnAt.removeIf(pending -> pending.time() <= now);

        boolean playerNearby = hasPlayerNearby(level, zone);
        if (playerNearby) {
            runtime.lastPlayerNearby = now;
        }
        if (level.getDifficulty() == Difficulty.PEACEFUL) {
            return;
        }
        if (synchronized_) {
            tickSynchronized(level, runtime, now, playerNearby, anyKilled);
            return;
        }
        if (!playerNearby) {
            return;
        }
        int missing = zone.maxMobs() - runtime.alive.size() - runtime.respawnAt.size();
        for (int i = 0; i < Math.min(missing, MAX_SPAWNS_PER_CHECK); i++) {
            trySpawn(level, zone, runtime);
        }
    }

    /**
     * Modo sincronizado: o grupo volta inteiro, de uma vez.
     * - O último morreu: começa a contagem de respawn_seconds; depois, todos voltam juntos.
     * - Grupo deixado pela metade, sem jogadores perto por reset_after_seconds: quem sobrou cura
     *   e os que faltam voltam juntos quando alguém se aproximar.
     */
    private static void tickSynchronized(ServerLevel level, ZoneRuntime runtime, long now, boolean playerNearby,
                                         boolean anyKilled) {
        SpawnZone zone = runtime.zone;

        if (runtime.alive.isEmpty() && anyKilled && !runtime.groupWaiting) {
            runtime.groupWaiting = true;
            runtime.groupRespawnAt = now + zone.respawnSeconds() * 20L;
        }

        boolean partial = !runtime.alive.isEmpty() && runtime.alive.size() < zone.maxMobs();
        if (partial && !playerNearby && now - runtime.lastPlayerNearby >= zone.resetAfterSeconds() * 20L) {
            runtime.alive.keySet().forEach(mob -> mob.setHealth(mob.getMaxHealth()));
            runtime.needsRefill = true;
        }

        if (!playerNearby) {
            return;
        }
        boolean shouldFill = runtime.needsRefill
                || (runtime.groupWaiting && now >= runtime.groupRespawnAt)
                || (runtime.alive.isEmpty() && !runtime.groupWaiting);
        if (!shouldFill) {
            return;
        }
        int missing = zone.maxMobs() - runtime.alive.size();
        for (int i = 0; i < missing; i++) {
            trySpawn(level, zone, runtime);
        }
        runtime.groupWaiting = false;
        runtime.needsRefill = false;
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

    private static void trySpawn(ServerLevel level, SpawnZone zone, ZoneRuntime runtime) {
        RandomSource random = level.getRandom();
        SpawnZone.Entry entry = pickEntry(zone, runtime, random);
        if (entry == null) {
            return;
        }
        MobDefinition definition = MobDefinitions.get(entry.mob());
        if (definition == null) {
            return;
        }
        MobSwim swim = definition.swim().orElse(null);
        // Cardume: quem nada nasce perto de um vivo do mesmo mob da zona (metade das tentativas), senão onde der.
        RpgMob school = swim == null ? null : runtime.alive.entrySet().stream()
                .filter(e -> e.getValue().equals(entry.mob()) && e.getKey().isAlive() && e.getKey().isInWater())
                .map(Map.Entry::getKey).findFirst().orElse(null);
        for (int attempt = 0; attempt < SPAWN_ATTEMPTS; attempt++) {
            int x = zone.minX() + random.nextInt(zone.maxX() - zone.minX() + 1);
            int z = zone.minZ() + random.nextInt(zone.maxZ() - zone.minZ() + 1);
            if (school != null && attempt < SPAWN_ATTEMPTS / 2) {
                x = Mth.clamp(school.getBlockX() + random.nextInt(7) - 3, zone.minX(), zone.maxX());
                z = Mth.clamp(school.getBlockZ() + random.nextInt(7) - 3, zone.minZ(), zone.maxZ());
            }
            // Checa o chunk pela coluna (x, z). Checar por uma posição com y fora do mundo
            // (ex.: zona em mundo superplano descendo abaixo de y = -64) sempre dava "não carregado".
            if (!level.hasChunk(x >> 4, z >> 4)) {
                continue;
            }
            int y = level.getHeight(Heightmap.Types.MOTION_BLOCKING_NO_LEAVES, x, z);
            if (y < zone.minY() || y > zone.maxY() + 1) {
                continue;
            }
            BlockPos pos = new BlockPos(x, y, z);
            if (swim != null) {
                // Quem nada nasce no fundo de uma coluna d'água funda o bastante ("min_depth").
                BlockPos water = WaterColumn.findBelow(level, x, y, z, 2);
                if (water == null) {
                    continue;
                }
                double top = WaterColumn.surface(level, water);
                double bottom = WaterColumn.floor(level, water);
                if (top - bottom < swim.minDepth() || bottom < zone.minY()) {
                    continue;
                }
                pos = new BlockPos(x, (int) Math.floor(bottom), z);
            }
            // Quem se enterra só nasce onde pode se enterrar (na praia, a areia; nunca a lâmina do mar ao lado).
            if (definition.burrow().isPresent()
                    && !definition.burrow().get().accepts(level.getBlockState(pos.below()))) {
                continue;
            }
            // Cidades (e outras regiões sem mobs) nunca recebem mobs, mesmo se uma zona encostar nelas.
            if (!RegionManager.allowsMobSpawns(level, pos)) {
                continue;
            }
            RpgMob mob = spawn(level, entry.mob(), definition, pos, zone.territory(), zone.leashRange());
            if (mob != null) {
                runtime.alive.put(mob, entry.mob());
                return;
            }
        }
    }

    /**
     * Cria um mob no mundo. {@code territory} é a área onde ele vive (a zona); a coleira conta da borda dela.
     * Retorna null se não houver espaço livre na posição.
     */
    public static RpgMob spawn(ServerLevel level, ResourceLocation mobId, MobDefinition definition, BlockPos pos,
                               AABB territory, int leashRange) {
        RpgMob mob = spawnQuiet(level, mobId, definition, pos, territory, leashRange);
        if (mob != null) {
            level.sendParticles(ParticleTypes.POOF, mob.getX(), mob.getY() + 0.5, mob.getZ(), 8, 0.3, 0.5, 0.3, 0.02);
        }
        return mob;
    }

    /** Como {@link #spawn}, sem a fumaça: o lacaio de chefe tem a própria entrada (animação e efeito). */
    public static RpgMob spawnQuiet(ServerLevel level, ResourceLocation mobId, MobDefinition definition, BlockPos pos,
                                    AABB territory, int leashRange) {
        RpgMob mob = definition.model().isPresent()
                ? ModEntities.GEO_RPG_MOB.get().create(level)
                : ModEntities.RPG_MOB.get().create(level);
        if (mob == null) {
            return null;
        }
        mob.moveTo(pos.getX() + 0.5, pos.getY(), pos.getZ() + 0.5, level.getRandom().nextFloat() * 360F, 0F);
        mob.applyDefinition(mobId, definition);
        if (!level.noCollision(mob)) {
            mob.discard();
            return null;
        }
        mob.setHome(pos, territory, leashRange);
        level.addFreshEntity(mob);
        return mob;
    }

    /** Sorteia pelo peso, entre os mobs que ainda não atingiram o próprio "max". */
    private static SpawnZone.Entry pickEntry(SpawnZone zone, ZoneRuntime runtime, RandomSource random) {
        List<SpawnZone.Entry> available = new ArrayList<>();
        int total = 0;
        for (SpawnZone.Entry entry : zone.mobs()) {
            boolean hasRoom = entry.max().map(max -> runtime.countOf(entry.mob()) < max).orElse(true);
            if (hasRoom && entry.weight() > 0) {
                available.add(entry);
                total += entry.weight();
            }
        }
        if (total <= 0) {
            return null;
        }
        int roll = random.nextInt(total);
        for (SpawnZone.Entry entry : available) {
            roll -= entry.weight();
            if (roll < 0) {
                return entry;
            }
        }
        return null;
    }
}
