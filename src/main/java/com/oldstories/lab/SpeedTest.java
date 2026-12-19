package com.oldstories.lab;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.StandardOpenOption;
import java.util.ArrayList;
import java.util.List;

import com.google.gson.JsonObject;
import com.oldstories.OldStories;
import com.oldstories.lab.corpo.BotPlayer;

import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.neoforge.event.tick.ServerTickEvent;

/**
 * Mede a velocidade do servidor de laboratório (docs/LAB_COMBATE.md 4.7): N lutas ao mesmo tempo, cada uma com um
 * bot parado (curado a cada tick, para a luta não acabar) e um mob de verdade, em arenas planas longe umas das
 * outras, com o relógio acelerado ({@code requestGameToSprint}). Grava ticks por segundo em
 * {@code <lab>/velocidade.jsonl}.
 */
public final class SpeedTest {
    private SpeedTest() {}

    private static List<BotPlayer> bots = List.of();
    private static List<Entity> mobs = new ArrayList<>();
    private static long startNanos;
    private static long startTick;
    private static int targetTicks;
    private static int fights;
    private static String mobId;
    private static boolean warmingUp;
    private static int warmup;
    private static double damageTaken;
    private static double[] perFight = new double[0];
    private static int[] hits = new int[0];
    // diagnóstico da interferência (F3): ticks em que o mob não ticou, sem alvo, e teleportes de correção no bot
    private static int[] frozen = new int[0];
    private static int[] frozenWarm = new int[0];
    private static int[] noTarget = new int[0];
    private static int[] teleports = new int[0];
    private static int[] lastMobTick = new int[0];
    private static String mode = "";
    private static final List<BlockPos> origins = new ArrayList<>();
    private static boolean waitingChunks;
    private static int waitedTicks;
    /** Experimento: sem segurar os chunks das arenas (o comportamento antigo, para reproduzir a interferência). */
    public static boolean NO_HOLD;
    private static final List<BotPlayer> extras = new ArrayList<>();
    /** Experimento: bots extras só presentes, sem tick (o laboratório não roda B, C nem A deles). */
    private static boolean PASSIVE_EXTRAS;
    public static String EXTRA_MODE = "";

    public static String status() {
        return bots.isEmpty() ? "parada" : (warmingUp ? "aquecendo" : "medindo") + " " + fights + " luta(s)";
    }

    public static String start(MinecraftServer server, int n, int ticks, ResourceLocation mob) {
        return start(server, n, ticks, mob, 0);
    }

    /** {@code extraBots}: bots sozinhos em arenas sem mob (separa o efeito de "mais jogadores" do de "mais lutas"). */
    public static String start(MinecraftServer server, int n, int ticks, ResourceLocation mob, int extraBots) {
        return start(server, n, ticks, mob, extraBots, false);
    }

    public static String start(MinecraftServer server, int n, int ticks, ResourceLocation mob, int extraBots,
                               boolean passiveExtras) {
        PASSIVE_EXTRAS = passiveExtras;
        if (!bots.isEmpty()) {
            return "já tem uma medição rodando";
        }
        if (!Lab.enabled()) {
            return "a medição de velocidade só roda no servidor de laboratório (ela limpa áreas grandes do mundo)";
        }
        if (com.oldstories.mob.MobDefinitions.get(mob) == null && !BuiltInRegistries.ENTITY_TYPE.containsKey(mob)) {
            return "mob " + mob + " não existe";
        }
        ServerLevel level = server.overworld();
        List<BotPlayer> newBots = new ArrayList<>();
        List<Entity> newMobs = new ArrayList<>();
        for (int i = 0; i < n; i++) {
            BlockPos origin = LabRunner.nextOrigin();
            // arena plana de 41 x 41 com parede de 4: o empurrão não joga o bot no vazio
            if (!NO_HOLD) LabArena.hold(level, origin, com.oldstories.lab.corpo.CorpoRun.CLEAR_RADIUS);
            origins.add(origin);
            com.oldstories.lab.corpo.CorpoRun.clearBox(level, origin, -40, -8, -40, 40, 12, 40);
            for (BlockPos pos : BlockPos.betweenClosed(origin.offset(-21, -1, -21), origin.offset(21, 3, 21))) {
                boolean wall = Math.abs(pos.getX() - origin.getX()) == 21 || Math.abs(pos.getZ() - origin.getZ()) == 21;
                if (pos.getY() == origin.getY() - 1) {
                    level.setBlock(pos, Blocks.GRASS_BLOCK.defaultBlockState(), Block.UPDATE_CLIENTS);
                } else if (wall) {
                    level.setBlock(pos, Blocks.STONE_BRICKS.defaultBlockState(), Block.UPDATE_CLIENTS);
                }
            }
            BotPlayer bot = LabRunner.spawnBot(server, "vel-" + (i + 1));
            bot.teleportTo(level, origin.getX() + 0.5, origin.getY(), origin.getZ() + 0.5, 0F, 0F);
            newBots.add(bot);
            Entity entity = LabMobs.spawn(level, mob, origin.getX() + 0.5, origin.getY(), origin.getZ() + 4.5, 180F,
                    false);
            newMobs.add(entity);   // pode ser nulo (sem espaço): a lista fica alinhada com a dos bots
        }
        for (int i = 0; i < extraBots; i++) {
            BlockPos origin = LabRunner.nextOrigin();
            if (!NO_HOLD) LabArena.hold(level, origin, com.oldstories.lab.corpo.CorpoRun.CLEAR_RADIUS);
            origins.add(origin);
            com.oldstories.lab.corpo.CorpoRun.clearBox(level, origin, -40, -8, -40, 40, 12, 40);
            for (BlockPos pos : BlockPos.betweenClosed(origin.offset(-21, -1, -21), origin.offset(21, -1, 21))) {
                level.setBlock(pos, Blocks.GRASS_BLOCK.defaultBlockState(), Block.UPDATE_CLIENTS);
            }
            BotPlayer bot;
            if (PASSIVE_EXTRAS) {
                // só presença: entra no jogo, mas o laboratório não roda o tick dele (sem B, C nem A)
                java.util.UUID uuid = java.util.UUID.nameUUIDFromBytes(("oldstories-lab:vel-extra-" + i)
                        .getBytes(java.nio.charset.StandardCharsets.UTF_8));
                bot = BotPlayer.join(server, level, "vel-extra-" + (i + 1), uuid);
            } else {
                bot = LabRunner.spawnBot(server, "vel-extra-" + (i + 1));
                if ("so_rede".equals(EXTRA_MODE)) LabRunner.ONLY_A.add(bot);
                if ("so_cliente".equals(EXTRA_MODE)) LabRunner.ONLY_BC.add(bot);
                if ("sem_fisica".equals(EXTRA_MODE)) bot.skipPhysicsForExperiment = true;
                if ("sem_pacotes".equals(EXTRA_MODE)) bot.dropPacketsForExperiment = true;
            }
            bot.teleportTo(level, origin.getX() + 0.5, origin.getY(), origin.getZ() + 0.5, 0F, 0F);
            extras.add(bot);
        }
        mode = (passiveExtras ? "passivos" : EXTRA_MODE);
        EXTRA_MODE = "";   // o modo do experimento vale só para esta medição
        bots = newBots;
        mobs = newMobs;
        fights = n;
        targetTicks = ticks;
        mobId = mob.toString();
        warmingUp = true;
        waitingChunks = !NO_HOLD;
        waitedTicks = 0;
        warmup = 40;
        damageTaken = 0;
        perFight = new double[n];
        hits = new int[n];
        frozen = new int[n];
        frozenWarm = new int[n];
        noTarget = new int[n];
        teleports = new int[n];
        lastMobTick = new int[n];
        java.util.Arrays.fill(lastMobTick, -1);
        return null;
    }

    @SubscribeEvent
    public static void onTickPost(ServerTickEvent.Post event) {
        if (bots.isEmpty()) {
            return;
        }
        MinecraftServer server = event.getServer();
        for (int i = 0; i < bots.size(); i++) {
            BotPlayer bot = bots.get(i);
            if (!warmingUp && bot.getLastDamageSource() != null
                    && bot.getLastDamageSource().getEntity() instanceof net.minecraft.world.entity.Mob) {
                float d = bot.getMaxHealth() - bot.getHealth();
                damageTaken += d;
                perFight[i] += d;
                if (d > 0) hits[i]++;
            }
            bot.setHealth(bot.getMaxHealth());
            Entity mob = i < mobs.size() ? mobs.get(i) : null;
            if (mob != null) {
                boolean ticked = mob.tickCount != lastMobTick[i];
                lastMobTick[i] = mob.tickCount;
                if (!ticked) {
                    if (warmingUp) frozenWarm[i]++; else frozen[i]++;
                }
                if (!warmingUp && mob instanceof net.minecraft.world.entity.Mob m && m.getTarget() == null) noTarget[i]++;
            }
            if (!warmingUp && bot.tickEvents().contains("teleporte")) teleports[i]++;
        }
        if (waitingChunks) {
            waitedTicks++;
            ServerLevel lvl = server.overworld();
            for (BlockPos o : origins) {
                if (!LabArena.ready(lvl, o, com.oldstories.lab.corpo.CorpoRun.CLEAR_RADIUS)) return;
            }
            waitingChunks = false;
            java.util.Arrays.fill(frozenWarm, 0);
        }
        if (warmingUp) {
            if (--warmup <= 0) {
                warmingUp = false;
                startTick = server.getTickCount();
                startNanos = System.nanoTime();
                server.tickRateManager().requestGameToSprint(targetTicks + 5);
            }
            return;
        }
        long done = server.getTickCount() - startTick;
        if (done < targetTicks) {
            return;
        }
        double seconds = (System.nanoTime() - startNanos) / 1e9;
        double tps = done / seconds;
        int alive = 0;
        int near = 0;
        for (int i = 0; i < mobs.size(); i++) {
            Entity mob = mobs.get(i);
            if (mob == null || !mob.isAlive()) continue;
            alive++;
            if (i < bots.size() && mob.distanceTo(bots.get(i)) < 8.0) near++;
        }
        JsonObject row = new JsonObject();
        row.addProperty("bots_extras", extras.size());
        row.addProperty("modo", mode + (NO_HOLD ? " sem_segurar" : ""));
        row.addProperty("ticks_esperando_chunks", waitedTicks);
        row.addProperty("lutas", fights);
        row.addProperty("mob", mobId);
        row.addProperty("ticks", done);
        row.addProperty("segundos", seconds);
        row.addProperty("tps", tps);
        row.addProperty("vezes_tempo_real", tps / 20.0);
        row.addProperty("mobs_vivos", alive);
        row.addProperty("mobs_perto_do_bot", near);
        row.addProperty("dano_nos_bots", damageTaken);
        row.addProperty("dano_por_luta_por_minuto", damageTaken / fights / (done / 1200.0));
        com.google.gson.JsonArray detail = new com.google.gson.JsonArray();
        for (int i = 0; i < bots.size(); i++) {
            Entity mob = i < mobs.size() ? mobs.get(i) : null;
            BotPlayer bot = bots.get(i);
            JsonObject f = new JsonObject();
            f.addProperty("dano", Math.round(perFight[i]));
            f.addProperty("golpes", hits[i]);
            f.addProperty("mob_congelado", frozen[i]);
            f.addProperty("mob_congelado_aquecendo", frozenWarm[i]);
            f.addProperty("sem_alvo", noTarget[i]);
            f.addProperty("teleportes", teleports[i]);
            f.addProperty("mob_vivo", mob != null && mob.isAlive());
            f.addProperty("dist", mob == null ? -1 : Math.round(mob.distanceTo(bot) * 10) / 10.0);
            f.addProperty("bot_y", Math.round(bot.getY() - 64));
            f.addProperty("mob_y", mob == null ? 0 : Math.round(mob.getY() - 64));
            detail.add(f);
        }
        row.add("lutas_detalhe", detail);
        try {
            Files.createDirectories(Lab.dir());
            Files.writeString(Lab.dir().resolve("velocidade.jsonl"), row + "\n", StandardCharsets.UTF_8,
                    StandardOpenOption.CREATE, StandardOpenOption.APPEND);
        } catch (IOException e) {
            OldStories.LOGGER.error("lab: não deu para gravar a velocidade", e);
        }
        OldStories.LOGGER.info("lab: velocidade {} luta(s): {} tps ({}x tempo real)", fights,
                String.format("%.1f", tps), String.format("%.1f", tps / 20.0));
        server.tickRateManager().stopSprinting();
        for (BotPlayer bot : bots) {
            LabRunner.removeBot(bot);
        }
        for (BotPlayer bot : extras) {
            if (PASSIVE_EXTRAS) {
                bot.leave();
            } else {
                LabRunner.removeBot(bot);
            }
        }
        extras.clear();
        for (Entity mob : mobs) {
            if (mob != null) mob.discard();
        }
        if (!NO_HOLD) {
            for (BlockPos o : origins) LabArena.release(server.overworld(), o, com.oldstories.lab.corpo.CorpoRun.CLEAR_RADIUS);
        }
        origins.clear();
        NO_HOLD = false;
        bots = List.of();
        mobs = new ArrayList<>();
    }
}
