package com.oldstories.command;

import com.mojang.brigadier.arguments.FloatArgumentType;
import com.mojang.brigadier.builder.LiteralArgumentBuilder;
import com.mojang.brigadier.exceptions.CommandSyntaxException;
import com.mojang.brigadier.suggestion.SuggestionProvider;
import com.oldstories.ambient.AmbientEffect;
import com.oldstories.fx.FxNet;

import net.minecraft.commands.CommandSourceStack;
import net.minecraft.commands.Commands;
import net.minecraft.commands.SharedSuggestionProvider;
import net.minecraft.commands.arguments.ResourceLocationArgument;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;

/**
 * Conferência dos efeitos no jogo (GM). Os antigos {@code fx list} e {@code fx play} (motor V1) foram apagados;
 * para ver a lista e tocar um efeito no próprio cliente: {@code /osfx list} e {@code /osfx play}.
 *
 *   /oldstories fx ambient &lt;id&gt;     toca um efeito de ambiente em você, como o vento faria
 *   /oldstories fx send &lt;id&gt; [raio]  efeito V2 na mira, para todos que veem o lugar (um pacote; o
 *                                      cliente desenha). Teste de "todos veem igual" com dois jogos abertos.
 *                                      Só no próprio cliente, com laço e câmera lenta: /osfx play.
 *
 * Os efeitos são escritos pela forja em art/forge/fx/skills e instalados com
 * `python -m forge.fx.v2 install`; depois, /reload.
 */
public final class FxCommands {
    private FxCommands() {}

    private static final int GM_PERMISSION = 2;

    private static final SuggestionProvider<CommandSourceStack> AMBIENT_IDS =
            (ctx, builder) -> SharedSuggestionProvider.suggestResource(AmbientEffect.DEFINITIONS.ids(), builder);

    public static LiteralArgumentBuilder<CommandSourceStack> fx() {
        return Commands.literal("fx")
                .requires(source -> source.hasPermission(GM_PERMISSION))
                .then(Commands.literal("send")
                        .then(Commands.argument("fx", ResourceLocationArgument.id())
                                .executes(ctx -> send(ctx.getSource(), ResourceLocationArgument.getId(ctx, "fx"), 0F))
                                .then(Commands.argument("radius", FloatArgumentType.floatArg(0F, 64F))
                                        .executes(ctx -> send(ctx.getSource(), ResourceLocationArgument.getId(ctx, "fx"),
                                                FloatArgumentType.getFloat(ctx, "radius"))))))
                .then(Commands.literal("ambient")
                        .then(Commands.argument("ambient", ResourceLocationArgument.id()).suggests(AMBIENT_IDS)
                                .executes(ctx -> ambient(ctx.getSource(),
                                        ResourceLocationArgument.getId(ctx, "ambient")))));
    }

    /** Efeito V2: o servidor não conhece os efeitos (recurso do cliente), então não confere o id. */
    private static int send(CommandSourceStack source, ResourceLocation id, float radius) throws CommandSyntaxException {
        ServerPlayer player = source.getPlayerOrException();
        HitResult hit = player.pick(32, 1F, false);
        Vec3 target;
        if (hit.getType() != HitResult.Type.MISS) {
            target = hit.getLocation();
        } else {
            Vec3 look = player.getLookAngle();
            Vec3 flat = new Vec3(look.x, 0, look.z);
            target = player.position().add((flat.lengthSqr() < 1.0E-6 ? new Vec3(1, 0, 0) : flat.normalize()).scale(6));
        }
        long seed = FxNet.play(player.serverLevel(), id, target, player.getLookAngle(), radius, null, player,
                java.util.List.of());
        source.sendSuccess(() -> Component.literal("Efeito V2 " + id + " enviado (semente " + Long.toHexString(seed)
                + "). Se não aparecer, confira /osfx list no cliente."), false);
        return 1;
    }

    private static int ambient(CommandSourceStack source, ResourceLocation id) throws CommandSyntaxException {
        ServerPlayer player = source.getPlayerOrException();
        AmbientEffect effect = AmbientEffect.DEFINITIONS.get(id);
        if (effect == null) {
            source.sendFailure(Component.literal("Ambiente desconhecido: " + id));
            return 0;
        }
        Vec3 wind = effect.windDirection(player.serverLevel());
        effect.playNear(player.serverLevel(), player, wind);
        source.sendSuccess(() -> Component.literal("Rajada de " + id + " em você"), false);
        return 1;
    }
}
