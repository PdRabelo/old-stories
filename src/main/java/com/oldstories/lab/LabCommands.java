package com.oldstories.lab;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;
import java.util.stream.Stream;

import com.mojang.brigadier.arguments.IntegerArgumentType;
import com.mojang.brigadier.arguments.StringArgumentType;
import com.mojang.brigadier.builder.LiteralArgumentBuilder;
import com.mojang.brigadier.context.CommandContext;
import com.mojang.brigadier.exceptions.CommandSyntaxException;
import com.oldstories.lab.corpo.CorpoRun;
import com.oldstories.lab.corpo.Roteiro;

import net.minecraft.commands.CommandSourceStack;
import net.minecraft.commands.Commands;
import net.minecraft.commands.arguments.ResourceLocationArgument;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.level.GameType;
import net.neoforged.neoforge.event.RegisterCommandsEvent;

/**
 * {@code /lab}: o laboratório de combate (docs/LAB_COMBATE.md). No servidor de laboratório não pede operador; no
 * jogo normal, só operador.
 * <ul>
 *   <li>{@code /lab corpo bot <roteiro|todos> [ping]}: roda roteiro(s) do corpo com jogadores falsos;</li>
 *   <li>{@code /lab corpo preparar <roteiro>} e {@code /lab corpo comecar}: o lado real da conformidade (o
 *       {@code ConformanceRunner} do cliente manda os dois);</li>
 *   <li>{@code /lab velocidade <lutas> <ticks> <mob>}: mede quantos ticks por segundo o servidor roda com várias
 *       lutas ao mesmo tempo (4.7);</li>
 *   <li>{@code /lab estado}.</li>
 * </ul>
 */
public final class LabCommands {
    private LabCommands() {}

    public static void register(RegisterCommandsEvent event) {
        LiteralArgumentBuilder<CommandSourceStack> lab = Commands.literal("lab")
                .requires(source -> Lab.enabled() || source.hasPermission(2))
                .then(Commands.literal("corpo")
                        .then(Commands.literal("bot")
                                .then(Commands.argument("roteiros", StringArgumentType.greedyString())
                                        .executes(LabCommands::bot)))
                        .then(Commands.literal("preparar")
                                .then(Commands.argument("roteiro", StringArgumentType.word())
                                        .executes(LabCommands::prepare)))
                        .then(Commands.literal("comecar").executes(LabCommands::start)))
                .then(Commands.literal("velocidade")
                        .then(Commands.argument("lutas", IntegerArgumentType.integer(1, 256))
                                .then(Commands.argument("ticks", IntegerArgumentType.integer(20, 72000))
                                        .then(Commands.argument("mob", ResourceLocationArgument.id())
                                                .executes(ctx -> speed(ctx, 0, false))
                                                .then(Commands.argument("bots_extras", IntegerArgumentType.integer(0, 256))
                                                        .executes(ctx -> speed(ctx,
                                                                IntegerArgumentType.getInteger(ctx, "bots_extras"), false))
                                                        .then(Commands.literal("passivos")
                                                                .executes(ctx -> speed(ctx, IntegerArgumentType
                                                                        .getInteger(ctx, "bots_extras"), true)))
                                                        .then(Commands.literal("so_rede")
                                                                .executes(ctx -> {
                                                                    SpeedTest.EXTRA_MODE = "so_rede";
                                                                    return speed(ctx, IntegerArgumentType
                                                                            .getInteger(ctx, "bots_extras"), false);
                                                                }))
                                                        .then(Commands.literal("sem_pacotes")
                                                                .executes(ctx -> {
                                                                    SpeedTest.EXTRA_MODE = "sem_pacotes";
                                                                    return speed(ctx, IntegerArgumentType
                                                                            .getInteger(ctx, "bots_extras"), false);
                                                                }))
                                                        .then(Commands.literal("sem_fisica")
                                                                .executes(ctx -> {
                                                                    SpeedTest.EXTRA_MODE = "sem_fisica";
                                                                    return speed(ctx, IntegerArgumentType
                                                                            .getInteger(ctx, "bots_extras"), false);
                                                                }))
                                                        .then(Commands.literal("sem_segurar")
                                                                .executes(ctx -> {
                                                                    SpeedTest.NO_HOLD = true;
                                                                    return speed(ctx, IntegerArgumentType
                                                                            .getInteger(ctx, "bots_extras"), false);
                                                                }))
                                                        .then(Commands.literal("so_cliente")
                                                                .executes(ctx -> {
                                                                    SpeedTest.EXTRA_MODE = "so_cliente";
                                                                    return speed(ctx, IntegerArgumentType
                                                                            .getInteger(ctx, "bots_extras"), false);
                                                                })))))))
                .then(Commands.literal("estado").executes(LabCommands::status))
                .then(Commands.literal("lote")
                        .then(Commands.argument("nome", StringArgumentType.word()).executes(LabCommands::lote)))
                .then(Commands.literal("luta")
                        .then(Commands.argument("mob", ResourceLocationArgument.id())
                                .executes(ctx -> fight(ctx, "plano", "parado", 1L))
                                .then(Commands.argument("arena", StringArgumentType.word())
                                        .executes(ctx -> fight(ctx, StringArgumentType.getString(ctx, "arena"),
                                                "parado", 1L))
                                        .then(Commands.argument("bot", StringArgumentType.word())
                                                .executes(ctx -> fight(ctx, StringArgumentType.getString(ctx, "arena"),
                                                        StringArgumentType.getString(ctx, "bot"), 1L))
                                                .then(Commands.argument("semente", IntegerArgumentType.integer(0))
                                                        .executes(ctx -> fight(ctx,
                                                                StringArgumentType.getString(ctx, "arena"),
                                                                StringArgumentType.getString(ctx, "bot"),
                                                                IntegerArgumentType.getInteger(ctx, "semente"))))))))
                .then(Commands.literal("rever")
                        .then(Commands.argument("lote", StringArgumentType.word())
                                .suggests((ctx, sb) -> net.minecraft.commands.SharedSuggestionProvider.suggest(
                                        com.oldstories.lab.luta.LoteRunner.loteNames(), sb))
                                .then(Commands.argument("luta", StringArgumentType.word())
                                        // Tab completa o nome da luta (são longos: mob.arena.bot.semente)
                                        .suggests((ctx, sb) -> {
                                            String lote = StringArgumentType.getString(ctx, "lote");
                                            String pre = sb.getRemaining();
                                            int n = 0;
                                            for (String id : com.oldstories.lab.luta.LoteRunner.ids(lote)) {
                                                if (id.startsWith(pre) && n++ < 200) sb.suggest(id);
                                            }
                                            return sb.buildFuture();
                                        })
                                        .executes(LabCommands::rever))))
                .then(Commands.literal("assistir")
                        .executes(ctx -> assistir(ctx, 0))
                        .then(Commands.argument("n", IntegerArgumentType.integer(0))
                                .executes(ctx -> assistir(ctx, IntegerArgumentType.getInteger(ctx, "n")))))
                // as cenas de foto gastam mana mais rápido do que ela volta
                .then(Commands.literal("encher").executes(ctx -> fill(ctx, 1F)))
                .then(Commands.literal("descansar").executes(ctx -> {     // cheio e sem recarga nenhuma
                    ctx.getSource().getServer().getPlayerList().getPlayers()
                            .forEach(com.oldstories.skill.SkillManager::resetForLab);
                    return fill(ctx, 1F);
                }))
                // o próximo refino já sai decidido: 0 sempre dá certo, 100 sempre falha
                .then(Commands.literal("refino").then(Commands.argument("sorteio", com.mojang.brigadier.arguments.FloatArgumentType.floatArg(0F, 100F))
                        .executes(ctx -> {
                            ctx.getSource().getServer().getPlayerList().getPlayers().forEach(p -> com.oldstories.equipment.Refining.load(p,
                                    com.mojang.brigadier.arguments.FloatArgumentType.getFloat(ctx, "sorteio")));
                            return 1;
                        })))
                .then(Commands.literal("esvaziar").executes(ctx -> fill(ctx, 0F)))
                .then(Commands.literal("cancelar").executes(ctx -> {
                    com.oldstories.lab.luta.LoteRunner.cancel(ctx.getSource().getServer());
                    ctx.getSource().sendSuccess(() -> Component.literal("lab: lutas canceladas"), false);
                    return 1;
                }));
        event.getDispatcher().register(lab);
    }

    /** Mana e fôlego de todos os jogadores numa fração do máximo. */
    private static int fill(CommandContext<CommandSourceStack> ctx, float part) {
        for (ServerPlayer player : ctx.getSource().getServer().getPlayerList().getPlayers()) {
            var stats = com.oldstories.player.PlayerStatsManager.get(player);
            stats.setMana(stats.getMaxMana() * part);
            stats.setStamina(stats.getMaxStamina() * part);
        }
        return 1;
    }

    private static Path roteiroFile(String id) {
        return Lab.corpoDir().resolve("roteiros").resolve(id + ".json");
    }

    private static Path traceFile(String id, String suffix) {
        return Lab.corpoDir().resolve("rastros").resolve(id + "." + suffix + ".jsonl");
    }

    /** {@code /lab corpo bot <roteiro ...|todos> [ping=N]}: ids separados por espaço ou vírgula. */
    private static int bot(CommandContext<CommandSourceStack> ctx) {
        String arg = StringArgumentType.getString(ctx, "roteiros");
        MinecraftServer server = ctx.getSource().getServer();
        List<String> ids = new ArrayList<>();
        int ping = 0;
        for (String token : arg.split("[,\\s]+")) {
            if (token.isBlank()) {
                continue;
            }
            if (token.startsWith("ping=")) {
                ping = Math.max(0, Math.min(40, Integer.parseInt(token.substring(5))));
            } else if (token.equals("todos")) {
                try (Stream<Path> files = Files.list(Lab.corpoDir().resolve("roteiros"))) {
                    files.map(p -> p.getFileName().toString()).filter(n -> n.endsWith(".json"))
                            .map(n -> n.substring(0, n.length() - 5)).sorted().forEach(ids::add);
                } catch (IOException e) {
                    ctx.getSource().sendFailure(Component.literal("lab: sem roteiros em " + Lab.corpoDir()));
                    return 0;
                }
            } else {
                ids.add(token);
            }
        }
        int started = 0;
        ServerPlayer near = ctx.getSource().getPlayer();
        for (String id : ids) {
            try {
                Roteiro roteiro = Roteiro.read(roteiroFile(id));
                String suffix = ping > 0 ? "bot-p" + ping : "bot";
                if (LabRunner.runWithBot(server, roteiro, ping, traceFile(id, suffix), near, started) == null) {
                    ctx.getSource().sendFailure(Component.literal("lab: o céu acima de você (y = 300) não está vazio; "
                            + "o laboratório não mexe no terreno"));
                    return started;
                }
                started++;
            } catch (Exception e) {
                ctx.getSource().sendFailure(Component.literal("lab: roteiro " + id + ": " + e.getMessage()));
            }
        }
        int n = started;
        ctx.getSource().sendSuccess(() -> Component.literal("lab: " + n + " roteiro(s) com bot"), false);
        return started;
    }

    private static int prepare(CommandContext<CommandSourceStack> ctx) throws CommandSyntaxException {
        ServerPlayer player = ctx.getSource().getPlayerOrException();
        String id = StringArgumentType.getString(ctx, "roteiro");
        try {
            Roteiro roteiro = Roteiro.read(roteiroFile(id));
            player.setGameMode(GameType.SURVIVAL);          // quem entra no laboratório chega como espectador (LoteRunner.onLogin)
            if (LabRunner.prepareReal(player, roteiro, traceFile(id, "servidor")) == null) {
                ctx.getSource().sendFailure(Component.literal("lab: o céu acima de você (y = 300) não está vazio"));
                return 0;
            }
            ctx.getSource().sendSuccess(() -> Component.literal("lab: " + id + " preparado"), false);
            return 1;
        } catch (Exception e) {
            ctx.getSource().sendFailure(Component.literal("lab: roteiro " + id + ": " + e.getMessage()));
            return 0;
        }
    }

    private static int start(CommandContext<CommandSourceStack> ctx) throws CommandSyntaxException {
        ServerPlayer player = ctx.getSource().getPlayerOrException();
        CorpoRun run = LabRunner.realRun(player);
        if (run == null) {
            ctx.getSource().sendFailure(Component.literal("lab: nada preparado"));
            return 0;
        }
        run.startNow();
        return 1;
    }

    private static int speed(CommandContext<CommandSourceStack> ctx, int extraBots, boolean passive) {
        int fights = IntegerArgumentType.getInteger(ctx, "lutas");
        int ticks = IntegerArgumentType.getInteger(ctx, "ticks");
        ResourceLocation mob = ResourceLocationArgument.getId(ctx, "mob");
        String error = SpeedTest.start(ctx.getSource().getServer(), fights, ticks, mob, extraBots, passive);
        if (error != null) {
            ctx.getSource().sendFailure(Component.literal("lab: " + error));
            return 0;
        }
        ctx.getSource().sendSuccess(() -> Component.literal("lab: velocidade com " + fights + " luta(s), "
                + ticks + " ticks"), false);
        return 1;
    }

    private static int status(CommandContext<CommandSourceStack> ctx) {
        MinecraftServer server = ctx.getSource().getServer();
        String text = "lab: passadas ativas " + LabRunner.activeRuns() + ", bots " + LabRunner.bots().size()
                + ", velocidade " + SpeedTest.status() + ", tick " + server.getTickCount() + ", "
                + com.oldstories.lab.luta.LoteRunner.status() + ", vagas prontas "
                + LabArena.readySlots(server.overworld()) + "/" + LabArena.slotCount();
        ctx.getSource().sendSuccess(() -> Component.literal(text), false);
        return LabRunner.activeRuns();
    }

    // --- F3: lutas ----------------------------------------------------------------------------------------------

    private static int lote(CommandContext<CommandSourceStack> ctx) {
        if (!Lab.enabled()) {
            ctx.getSource().sendFailure(Component.literal("lab: as lutas só rodam no servidor de laboratório"));
            return 0;
        }
        String name = StringArgumentType.getString(ctx, "nome");
        String error = com.oldstories.lab.luta.LoteRunner.startLote(ctx.getSource().getServer(), name);
        if (error != null) {
            ctx.getSource().sendFailure(Component.literal("lab: " + error));
            return 0;
        }
        ctx.getSource().sendSuccess(() -> Component.literal("lab: " + com.oldstories.lab.luta.LoteRunner.status()),
                false);
        return 1;
    }

    /** Uma luta avulsa (modo replay), para ver: se quem pediu é gente, vai assistir quando ela começar. */
    private static int fight(CommandContext<CommandSourceStack> ctx, String arena, String bot, long seed) {
        if (!Lab.enabled()) {
            ctx.getSource().sendFailure(Component.literal("lab: as lutas só rodam no servidor de laboratório"));
            return 0;
        }
        ResourceLocation mob = ResourceLocationArgument.getId(ctx, "mob");
        // "stubble_reaper" sem prefixo vira minecraft:stubble_reaper no comando: o laboratório é dos mobs do mod
        if (mob.getNamespace().equals("minecraft") && !ctx.getInput().contains("minecraft:")) {
            mob = ResourceLocation.fromNamespaceAndPath("oldstories", mob.getPath());
        }
        com.oldstories.mob.MobDefinition def = com.oldstories.mob.MobDefinitions.get(mob);
        if (def == null) {
            ctx.getSource().sendFailure(Component.literal("lab: não conheço o mob " + mob.getPath()
                    + " (ex.: stubble_reaper, wolf, fallen_champion)"));
            return 0;
        }
        try {
            com.oldstories.lab.luta.Arena.read(arena);
        } catch (java.io.IOException e) {
            ctx.getSource().sendFailure(Component.literal("lab: não conheço a arena " + arena + " (plano, degrau1, "
                    + "degrau2, rampa, borda, buraco, pilares, corredor, teto_baixo, agua_rasa, agua_funda, arvores)"));
            return 0;
        }
        int level = Math.max(1, def.level());
        String id = mob.getPath() + "-" + arena + "-" + bot + "-s" + seed;
        // o encontro é o jogador chegando no mob (igual ao lote.py): dormente nasce dentro do alcance de acordar,
        // neutro dentro do alcance do aviso; senão ninguém começa a luta e os dois ficam se olhando
        double dist = 0.0;
        var dormant = def.model().flatMap(m -> m.dormant());
        if (dormant.isPresent()) {
            dist = Math.max(2.5, Math.min(8.0, dormant.get().wakeRange() - 1.5));
        } else if (def.temperament().isPresent()) {
            dist = Math.max(2.5, Math.min(8.0, def.temperament().get().warnRange() - 1.0));
        }
        com.oldstories.lab.luta.Luta luta = new com.oldstories.lab.luta.Luta(id, mob, arena, bot, seed, 20 * 300,
                ResourceLocation.parse("oldstories:mage"), level, 1, dist, true, -1, new com.google.gson.JsonObject());
        if ("cerebro".equals(bot)) {
            // o cérebro precisa dos parâmetros sorteados, do kit e do personagem, que o Python monta no lote
            ctx.getSource().sendFailure(Component.literal("lab: o bot com cérebro vem de um lote "
                    + "(python -m forge lab cerebro); para assistir, /lab rever <lote> <luta>"));
            return 0;
        }
        return startOne(ctx, "avulsas", luta);
    }

    private static int rever(CommandContext<CommandSourceStack> ctx) {
        String lote = StringArgumentType.getString(ctx, "lote");
        String id = StringArgumentType.getString(ctx, "luta");
        com.oldstories.lab.luta.Luta luta = com.oldstories.lab.luta.LoteRunner.find(lote, id);
        if (luta == null) {
            ctx.getSource().sendFailure(Component.literal("lab: não achei a luta " + id + " no lote " + lote));
            return 0;
        }
        return startOne(ctx, "rever-" + lote, luta.withReplay(true));
    }

    private static int startOne(CommandContext<CommandSourceStack> ctx, String dir, com.oldstories.lab.luta.Luta luta) {
        MinecraftServer server = ctx.getSource().getServer();
        String error = com.oldstories.lab.luta.LoteRunner.enqueue(server, dir, List.of(luta), 1);
        if (error != null) {
            ctx.getSource().sendFailure(Component.literal("lab: " + error));
            return 0;
        }
        ServerPlayer asker = ctx.getSource().getPlayer();
        com.oldstories.lab.luta.LoteRunner.pendingWatcher = asker == null ? null : asker.getUUID();
        ctx.getSource().sendSuccess(() -> Component.literal("lab: preparando a luta " + luta.id()
                + (asker == null ? "" : "; você vai até ela em alguns segundos")), false);
        return 1;
    }

    private static int assistir(CommandContext<CommandSourceStack> ctx, int n) throws CommandSyntaxException {
        ServerPlayer player = ctx.getSource().getPlayerOrException();
        List<com.oldstories.lab.luta.FightRun> running = com.oldstories.lab.luta.LoteRunner.running();
        if (running.isEmpty()) {
            ctx.getSource().sendFailure(Component.literal("lab: nenhuma luta rodando ("
                    + com.oldstories.lab.luta.LoteRunner.status() + ")"));
            return 0;
        }
        com.oldstories.lab.luta.LoteRunner.watch(player, running.get(Math.min(n, running.size() - 1)));
        return 1;
    }
}
