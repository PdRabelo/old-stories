package com.oldstories.fx.client;

import com.mojang.brigadier.arguments.FloatArgumentType;
import com.mojang.brigadier.arguments.IntegerArgumentType;
import com.mojang.brigadier.builder.LiteralArgumentBuilder;
import com.mojang.brigadier.context.CommandContext;
import com.mojang.brigadier.suggestion.SuggestionProvider;

import net.minecraft.client.Minecraft;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.commands.Commands;
import net.minecraft.commands.SharedSuggestionProvider;
import net.minecraft.commands.arguments.ResourceLocationArgument;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.client.event.RegisterClientCommandsEvent;

/**
 * Depuração dos efeitos V2 no próprio cliente (3.6). Raiz própria, {@code /osfx}, e não {@code /oldstories fx}:
 * o NeoForge tenta o comando do cliente primeiro e só manda ao servidor quando o cliente não conhece o
 * comando; dividir a raiz {@code oldstories} com o servidor faria erros de argumento do cliente engolirem
 * comandos do servidor.
 *
 * <pre>
 *   /osfx play &lt;id&gt; [raio] [loop|once] [lento]   toca na mira, só para você (lento 4 = 4× mais devagar)
 *   /osfx stop                                    para as instâncias (laços incluídos)
 *   /osfx reload                                  relê assets/&lt;ns&gt;/fx/ (texturas novas pedem F3+T)
 *   /osfx list                                    efeitos carregados
 *   /osfx stats                                   instâncias e partículas vivas
 *   /osfx debug                                   liga/desliga a sobreposição de depuração ({@link FxDebug})
 *   /osfx qualidade [alta|media|baixa]            opção "qualidade dos efeitos" (sem argumento: mostra)
 *   /osfx tremor [0..100]                         opção "tremor de câmera" em % (sem número: mostra)
 *   /osfx claroes [reduzir|normal]                opção "reduzir clarões" (sem argumento: mostra)
 *   /osfx particulas [soma|translucida]           desenho das partículas somadas (teste com shaders, passo 8)
 * </pre>
 * As opções gravam na configuração do cliente ({@link FxConfig}, {@code config/oldstories-fx-client.toml}), a mesma
 * da tela Mods → Old Stories → Configurar.
 *
 * Para ver o mesmo efeito em dois clientes, o servidor manda: {@code /oldstories fx send <id> [raio]}.
 */
public final class FxClientCommands {
    private FxClientCommands() {}

    private static final double REACH = 32;

    private static final SuggestionProvider<CommandSourceStack> IDS =
            (ctx, builder) -> SharedSuggestionProvider.suggestResource(FxDefinitions.ids(), builder);

    public static void register(RegisterClientCommandsEvent event) {
        LiteralArgumentBuilder<CommandSourceStack> root = Commands.literal("osfx")
                .then(Commands.literal("play")
                        .then(Commands.argument("fx", ResourceLocationArgument.id()).suggests(IDS)
                                .executes(ctx -> play(ctx, 0F, false, 1F))
                                .then(Commands.argument("radius", FloatArgumentType.floatArg(0F, 64F))
                                        .executes(ctx -> play(ctx, radius(ctx), false, 1F))
                                        .then(Commands.literal("loop")
                                                .executes(ctx -> play(ctx, radius(ctx), true, 1F))
                                                .then(Commands.argument("slow", FloatArgumentType.floatArg(1F, 50F))
                                                        .executes(ctx -> play(ctx, radius(ctx), true, slow(ctx)))))
                                        .then(Commands.literal("once")
                                                .executes(ctx -> play(ctx, radius(ctx), false, 1F))
                                                .then(Commands.argument("slow", FloatArgumentType.floatArg(1F, 50F))
                                                        .executes(ctx -> play(ctx, radius(ctx), false, slow(ctx))))))))
                .then(Commands.literal("stop").executes(ctx -> {
                    int n = FxClient.stopAll();
                    say(ctx, n + " efeitos parados");
                    return n;
                }))
                .then(Commands.literal("reload").executes(ctx -> {
                    int[] r = FxDefinitions.reload(Minecraft.getInstance().getResourceManager());
                    say(ctx, r[0] + " efeitos V2 carregados" + (r[1] > 0 ? ", " + r[1] + " com erro (ver log)" : ""));
                    return r[0];
                }))
                .then(Commands.literal("list").executes(ctx -> {
                    var ids = FxDefinitions.ids().stream().map(ResourceLocation::toString).sorted().toList();
                    say(ctx, ids.isEmpty() ? "Nenhum efeito V2 carregado." : ids.size() + ": " + String.join(", ", ids));
                    return ids.size();
                }))
                .then(Commands.literal("stats").executes(ctx -> {
                    say(ctx, FxClient.instances() + " instâncias, " + FxClient.particles() + " partículas V2");
                    return 1;
                }))
                .then(Commands.literal("debug").executes(ctx -> {
                    FxDebug.enabled = !FxDebug.enabled;
                    say(ctx, FxDebug.enabled ? "Sobreposição de depuração ligada." : "Sobreposição de depuração desligada.");
                    return 1;
                }))
                .then(Commands.literal("qualidade")
                        .executes(FxClientCommands::quality)
                        .then(Commands.literal("alta").executes(ctx -> quality(ctx, FxConfig.Quality.ALTA)))
                        .then(Commands.literal("media").executes(ctx -> quality(ctx, FxConfig.Quality.MEDIA)))
                        .then(Commands.literal("baixa").executes(ctx -> quality(ctx, FxConfig.Quality.BAIXA))))
                .then(Commands.literal("tremor")
                        .executes(ctx -> {
                            say(ctx, "Tremor de câmera: " + Math.round(FxSettings.shake * 100) + "%");
                            return 1;
                        })
                        .then(Commands.argument("percent", IntegerArgumentType.integer(0, 100)).executes(ctx -> {
                            FxConfig.set(FxConfig.SHAKE, IntegerArgumentType.getInteger(ctx, "percent"));
                            say(ctx, "Tremor de câmera: " + Math.round(FxSettings.shake * 100) + "%");
                            return 1;
                        })))
                .then(Commands.literal("claroes")
                        .executes(FxClientCommands::flashes)
                        .then(Commands.literal("reduzir").executes(ctx -> {
                            FxConfig.set(FxConfig.REDUCE_FLASHES, true);
                            return flashes(ctx);
                        }))
                        .then(Commands.literal("normal").executes(ctx -> {
                            FxConfig.set(FxConfig.REDUCE_FLASHES, false);
                            return flashes(ctx);
                        })))
                .then(Commands.literal("particulas")
                        .executes(FxClientCommands::particles)
                        .then(Commands.literal("soma").executes(ctx -> {
                            FxConfig.set(FxConfig.ADDITIVE_PARTICLES, true);
                            return particles(ctx);
                        }))
                        .then(Commands.literal("translucida").executes(ctx -> {
                            FxConfig.set(FxConfig.ADDITIVE_PARTICLES, false);
                            return particles(ctx);
                        })));
        event.getDispatcher().register(root);
    }

    private static int quality(CommandContext<CommandSourceStack> ctx, FxConfig.Quality q) {
        FxConfig.set(FxConfig.QUALITY, q);
        return quality(ctx);
    }

    private static int quality(CommandContext<CommandSourceStack> ctx) {
        FxConfig.Quality q = FxConfig.QUALITY.get();
        say(ctx, "Qualidade dos efeitos: " + q.name().toLowerCase() + " (" + q.factor + ")");
        return 1;
    }

    private static int flashes(CommandContext<CommandSourceStack> ctx) {
        say(ctx, FxSettings.reduceFlashes
                ? "Clarões reduzidos: sem clarão na tela, luzes até 50%, sem piscar."
                : "Clarões normais.");
        return 1;
    }

    private static int particles(CommandContext<CommandSourceStack> ctx) {
        say(ctx, FxSettings.additiveParticles
                ? "Partículas somadas: soma própria (padrão)."
                : "Partículas somadas: translúcidas com brilho cheio (desvio para shaders). Vale para as novas.");
        return 1;
    }

    private static float radius(CommandContext<CommandSourceStack> ctx) {
        return FloatArgumentType.getFloat(ctx, "radius");
    }

    private static float slow(CommandContext<CommandSourceStack> ctx) {
        return FloatArgumentType.getFloat(ctx, "slow");
    }

    private static int play(CommandContext<CommandSourceStack> ctx, float radius, boolean loop, float slow) {
        ResourceLocation id = ResourceLocationArgument.getId(ctx, "fx");
        Player player = Minecraft.getInstance().player;
        if (player == null) {
            return 0;
        }
        Vec3 target = aim(player);
        long seed = player.getRandom().nextLong();
        if (!FxClient.playLocal(id, target, player.getLookAngle(), radius, loop, slow, seed)) {
            ctx.getSource().sendFailure(Component.literal("Efeito V2 desconhecido: " + id));
            return 0;
        }
        say(ctx, "Tocando " + id + (loop ? " em laço" : "") + (slow > 1 ? " (" + slow + "× mais lento)" : ""));
        return 1;
    }

    /** O ponto na mira (bloco ou entidade até 32 blocos); sem nada, 6 blocos à frente no chão dos pés. */
    static Vec3 aim(Player player) {
        HitResult hit = player.pick(REACH, 0F, false);
        if (hit.getType() != HitResult.Type.MISS) {
            return hit.getLocation();
        }
        Vec3 look = player.getLookAngle();
        Vec3 flat = new Vec3(look.x, 0, look.z);
        flat = flat.lengthSqr() < 1.0E-6 ? new Vec3(1, 0, 0) : flat.normalize();
        return player.position().add(flat.scale(6));
    }

    private static void say(CommandContext<CommandSourceStack> ctx, String text) {
        ctx.getSource().sendSuccess(() -> Component.literal(text), false);
    }
}
