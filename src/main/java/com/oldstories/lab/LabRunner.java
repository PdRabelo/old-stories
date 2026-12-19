package com.oldstories.lab;

import java.nio.file.Path;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.Iterator;
import java.util.List;
import java.util.Map;
import java.util.UUID;

import com.oldstories.OldStories;
import com.oldstories.lab.corpo.BotPlayer;
import com.oldstories.lab.corpo.CorpoRun;
import com.oldstories.lab.corpo.Roteiro;

import net.minecraft.core.BlockPos;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.level.GameRules;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.neoforge.event.server.ServerStartedEvent;
import net.neoforged.neoforge.event.server.ServerStoppingEvent;
import net.neoforged.neoforge.event.tick.LevelTickEvent;
import net.neoforged.neoforge.event.tick.ServerTickEvent;

/**
 * O relógio do laboratório (docs/LAB_COMBATE.md 4.3): põe cada jogador falso nas fases certas do tick e conduz as
 * passadas dos roteiros.
 * <ul>
 *   <li>{@code ServerTickEvent.Pre}, onde os pacotes de um cliente real teriam chegado: tick de cliente (B) e
 *       pacotes do cliente (C) de cada bot; depois, o começo de tick de cada passada (rastro).</li>
 *   <li>{@code LevelTickEvent.Post}, ainda na fase do mundo: eventos dos roteiros (golpes, mobs).</li>
 *   <li>{@code ServerTickEvent.Post}, depois da rede do servidor: o tick de rede (A) de cada bot.</li>
 * </ul>
 */
public final class LabRunner {
    private LabRunner() {}

    private static final List<BotPlayer> BOTS = new ArrayList<>();
    private static final Map<BotPlayer, CorpoRun> BOT_RUNS = new HashMap<>();
    private static final Map<UUID, CorpoRun> REAL_RUNS = new HashMap<>();
    /** Quem decide as teclas de cada bot de luta (F3): o cérebro, chamado no tick de cliente do bot. */
    private static final Map<BotPlayer, java.util.function.LongFunction<InputFrame>> BRAINS = new HashMap<>();
    private static int arenaSlots;
    /** Experimento de interferência: bots que só rodam A (rede) ou só B e C (cliente). */
    public static final java.util.Set<BotPlayer> ONLY_A = new java.util.HashSet<>();
    public static final java.util.Set<BotPlayer> ONLY_BC = new java.util.HashSet<>();

    /** Uma origem nova para cada passada, longe das outras (as passadas em paralelo não se misturam). */
    public static BlockPos nextOrigin() {
        int slot = arenaSlots++;
        return new BlockPos(256 * (slot % 32), 64, 256 * (slot / 32) + 512);
    }

    /**
     * Fora do servidor de laboratório (o /lab no mundo do usuário): a arena vai para o céu, acima de quem chamou
     * (y = 300, abaixo do teto do mundo), e só se tudo ali for ar. Nada do terreno é tocado.
     */
    public static BlockPos skyOrigin(ServerPlayer near, int index) {
        return new BlockPos(near.getBlockX() + 96 * index, 300, near.getBlockZ());
    }

    public static boolean isAllAir(ServerLevel level, BlockPos origin) {
        for (BlockPos pos : BlockPos.betweenClosed(origin.offset(-CorpoRun.CLEAR_RADIUS, -8, -CorpoRun.CLEAR_RADIUS),
                origin.offset(CorpoRun.CLEAR_RADIUS, 12, CorpoRun.CLEAR_RADIUS))) {
            if (!level.getBlockState(pos).isAir()) {
                return false;
            }
        }
        return true;
    }

    public static List<BotPlayer> bots() {
        return BOTS;
    }

    public static BotPlayer spawnBot(MinecraftServer server, String name) {
        UUID uuid = UUID.nameUUIDFromBytes(("oldstories-lab:" + name).getBytes(java.nio.charset.StandardCharsets.UTF_8));
        BotPlayer bot = BotPlayer.join(server, server.overworld(), name, uuid);
        BOTS.add(bot);
        return bot;
    }

    public static void setBrain(BotPlayer bot, java.util.function.LongFunction<InputFrame> brain) {
        BRAINS.put(bot, brain);
    }

    public static void removeBot(BotPlayer bot) {
        BRAINS.remove(bot);
        ONLY_A.remove(bot);
        ONLY_BC.remove(bot);
        BOT_RUNS.remove(bot);
        BOTS.remove(bot);
        bot.leave();
    }

    /**
     * Roda um roteiro com um bot (criado na hora; sai quando o roteiro termina). Fora do laboratório, {@code near}
     * diz onde pôr a arena (no céu, ver {@link #skyOrigin}); devolve nulo se lá não for tudo ar.
     */
    public static CorpoRun runWithBot(MinecraftServer server, Roteiro roteiro, int pingTicks, Path output,
                                      ServerPlayer near, int index) {
        BlockPos origin = Lab.enabled() || near == null ? nextOrigin() : skyOrigin(near, index);
        if (!Lab.enabled() && !isAllAir(server.overworld(), origin)) {
            return null;
        }
        BotPlayer bot = spawnBot(server, "lab-" + (BOTS.size() + 1) + "-" + Math.abs(roteiro.id().hashCode() % 1000));
        bot.setPingTicks(pingTicks);
        CorpoRun run = new CorpoRun(roteiro, bot, origin, output);
        run.prepare();
        BOT_RUNS.put(bot, run);
        return run;
    }

    /** Lado real: prepara a arena e o personagem do jogador; o cliente dele manda "começar" quando estiver pronto. */
    public static CorpoRun prepareReal(ServerPlayer player, Roteiro roteiro, Path output) {
        BlockPos origin = Lab.enabled() ? nextOrigin() : skyOrigin(player, 0);
        if (!Lab.enabled() && !isAllAir(player.serverLevel(), origin)) {
            return null;
        }
        CorpoRun run = new CorpoRun(roteiro, player, origin, output);
        run.prepare();
        REAL_RUNS.put(player.getUUID(), run);
        return run;
    }

    public static CorpoRun realRun(ServerPlayer player) {
        return REAL_RUNS.get(player.getUUID());
    }

    public static int activeRuns() {
        int n = 0;
        for (CorpoRun run : BOT_RUNS.values()) {
            if (run.state() != CorpoRun.State.DONE) n++;
        }
        for (CorpoRun run : REAL_RUNS.values()) {
            if (run.state() != CorpoRun.State.DONE) n++;
        }
        return n;
    }

    static void onSkillRequested(ServerPlayer player, int slot) {
        CorpoRun run = player instanceof BotPlayer bot ? BOT_RUNS.get(bot) : REAL_RUNS.get(player.getUUID());
        if (run != null) {
            run.onSkillRequested(slot);
        }
        com.oldstories.lab.luta.LoteRunner.onSkillRequested(player, slot);
    }

    @SubscribeEvent
    public static void onServerStarted(ServerStartedEvent event) {
        if (!Lab.enabled()) {
            return;
        }
        MinecraftServer server = event.getServer();
        GameRules rules = server.getGameRules();
        rules.getRule(GameRules.RULE_DOMOBSPAWNING).set(false, server);
        rules.getRule(GameRules.RULE_DAYLIGHT).set(false, server);
        rules.getRule(GameRules.RULE_WEATHER_CYCLE).set(false, server);
        rules.getRule(GameRules.RULE_SPAWN_RADIUS).set(0, server);
        rules.getRule(GameRules.RULE_KEEPINVENTORY).set(true, server);
        rules.getRule(GameRules.RULE_SHOWDEATHMESSAGES).set(false, server);
        // sem ticks aleatórios de bloco: eles gastam o sorteio do mundo (grama, folhas) e quebram o replay (5.7)
        rules.getRule(GameRules.RULE_RANDOMTICKING).set(0, server);
        // o mundo é vazio: um chão no ponto de nascer, para ninguém cair no vazio enquanto espera
        ServerLevel level = server.overworld();
        BlockPos spawn = new BlockPos(0, 64, 0);
        for (BlockPos pos : BlockPos.betweenClosed(spawn.offset(-4, -1, -4), spawn.offset(4, -1, 4))) {
            level.setBlockAndUpdate(pos, net.minecraft.world.level.block.Blocks.STONE.defaultBlockState());
        }
        level.setDefaultSpawnPos(spawn, 0F);
        OldStories.LOGGER.info("lab: servidor de laboratório pronto (pasta {})", Lab.dir());
    }

    @SubscribeEvent
    public static void onServerStopping(ServerStoppingEvent event) {
        com.oldstories.lab.luta.LoteRunner.onServerStopping();
        for (BotPlayer bot : new ArrayList<>(BOTS)) {
            removeBot(bot);
        }
        REAL_RUNS.clear();
    }

    @SubscribeEvent
    public static void onTickPre(ServerTickEvent.Pre event) {
        if (BOTS.isEmpty() && REAL_RUNS.isEmpty()) {
            com.oldstories.lab.luta.LoteRunner.onTickPre(event.getServer());
            return;
        }
        long tick = event.getServer().getTickCount();
        for (BotPlayer bot : new ArrayList<>(BOTS)) {
            if (bot.hasDisconnected() || ONLY_A.contains(bot)) {
                continue;
            }
            CorpoRun run = BOT_RUNS.get(bot);
            java.util.function.LongFunction<InputFrame> brain = BRAINS.get(bot);
            bot.clientTick(run != null ? run.botFrame() : brain != null ? brain.apply(tick)
                    : InputFrame.idle((int) tick, bot.bodyYaw(), 0F));
            bot.deliverToServer();
        }
        com.oldstories.lab.luta.LoteRunner.onTickPre(event.getServer());
        for (Iterator<Map.Entry<BotPlayer, CorpoRun>> it = BOT_RUNS.entrySet().iterator(); it.hasNext();) {
            Map.Entry<BotPlayer, CorpoRun> entry = it.next();
            entry.getValue().onTickStart(tick);
            if (entry.getValue().state() == CorpoRun.State.DONE) {
                it.remove();
                BotPlayer bot = entry.getKey();
                BOTS.remove(bot);
                bot.leave();
            }
        }
        for (Iterator<CorpoRun> it = REAL_RUNS.values().iterator(); it.hasNext();) {
            CorpoRun run = it.next();
            run.onTickStart(tick);
            if (run.state() == CorpoRun.State.DONE || run.subject().hasDisconnected()) {
                it.remove();
            }
        }
    }

    @SubscribeEvent
    public static void onLevelTickPost(LevelTickEvent.Post event) {
        if (!(event.getLevel() instanceof ServerLevel level) || BOT_RUNS.isEmpty() && REAL_RUNS.isEmpty()) {
            return;
        }
        long tick = level.getServer().getTickCount();
        for (CorpoRun run : BOT_RUNS.values()) {
            if (run.subject().level() == level) {
                run.onLevelTick(tick);
            }
        }
        for (CorpoRun run : REAL_RUNS.values()) {
            if (run.subject().level() == level) {
                run.onLevelTick(tick);
            }
        }
    }

    @SubscribeEvent
    public static void onTickPost(ServerTickEvent.Post event) {
        for (BotPlayer bot : new ArrayList<>(BOTS)) {
            if (!ONLY_BC.contains(bot)) {
                bot.serverNetworkTick();
            }
        }
        com.oldstories.lab.luta.LoteRunner.onTickPost(event.getServer());
    }
}
