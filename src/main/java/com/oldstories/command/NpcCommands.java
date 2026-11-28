package com.oldstories.command;

import java.util.Comparator;
import java.util.List;

import com.mojang.brigadier.arguments.StringArgumentType;
import com.mojang.brigadier.builder.LiteralArgumentBuilder;
import com.mojang.brigadier.exceptions.CommandSyntaxException;
import com.mojang.brigadier.suggestion.SuggestionProvider;
import com.oldstories.entity.NpcEntity;
import com.oldstories.npc.NpcDefinition;
import com.oldstories.player.PlayerFlags;
import com.oldstories.registry.ModAttachments;
import com.oldstories.registry.ModEntities;

import net.minecraft.commands.CommandSourceStack;
import net.minecraft.commands.Commands;
import net.minecraft.commands.SharedSuggestionProvider;
import net.minecraft.commands.arguments.ResourceLocationArgument;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;

/**
 * Comandos de NPCs e flags (GM).
 *   /oldstories npc spawn <npc>        coloca o NPC na sua posição, virado para onde você olha
 *   /oldstories npc remove             remove o NPC mais próximo (até 5 blocos)
 *   /oldstories flag list              mostra suas flags
 *   /oldstories flag set <flag>        adiciona uma flag em você
 *   /oldstories flag clear <flag>      remove uma flag de você
 */
public final class NpcCommands {
    private NpcCommands() {}

    private static final int GM_PERMISSION = 2;
    private static final double REMOVE_RANGE = 5.0;

    private static final SuggestionProvider<CommandSourceStack> NPC_IDS =
            (ctx, builder) -> SharedSuggestionProvider.suggestResource(NpcDefinition.ids(), builder);

    public static LiteralArgumentBuilder<CommandSourceStack> npc() {
        return Commands.literal("npc")
                .requires(source -> source.hasPermission(GM_PERMISSION))
                .then(Commands.literal("spawn")
                        .then(Commands.argument("npc", ResourceLocationArgument.id()).suggests(NPC_IDS)
                                .executes(ctx -> spawn(ctx.getSource(), ResourceLocationArgument.getId(ctx, "npc")))))
                .then(Commands.literal("remove")
                        .executes(ctx -> removeNearest(ctx.getSource())));
    }

    public static LiteralArgumentBuilder<CommandSourceStack> flag() {
        return Commands.literal("flag")
                .requires(source -> source.hasPermission(GM_PERMISSION))
                .then(Commands.literal("list")
                        .executes(ctx -> listFlags(ctx.getSource())))
                .then(Commands.literal("set")
                        .then(Commands.argument("flag", StringArgumentType.greedyString())
                                .executes(ctx -> setFlag(ctx.getSource(), StringArgumentType.getString(ctx, "flag"), true))))
                .then(Commands.literal("clear")
                        .then(Commands.argument("flag", StringArgumentType.greedyString())
                                .executes(ctx -> setFlag(ctx.getSource(), StringArgumentType.getString(ctx, "flag"), false))));
    }

    // --- NPCs ---

    private static int spawn(CommandSourceStack source, ResourceLocation npcId) throws CommandSyntaxException {
        ServerPlayer player = source.getPlayerOrException();
        NpcDefinition definition = NpcDefinition.get(npcId);
        if (definition == null) {
            source.sendFailure(Component.translatable("command.oldstories.npc.unknown", npcId.toString()));
            return 0;
        }
        ServerLevel level = player.serverLevel();
        NpcEntity npc = ModEntities.NPC.get().create(level);
        if (npc == null) {
            return 0;
        }
        npc.moveTo(player.getX(), player.getY(), player.getZ(), player.getYRot(), 0F);
        npc.setYHeadRot(player.getYRot());
        npc.setYBodyRot(player.getYRot());
        npc.setNpcId(npcId);
        level.addFreshEntity(npc);
        source.sendSuccess(() -> Component.translatable("command.oldstories.npc.spawned", definition.name()), true);
        return 1;
    }

    private static int removeNearest(CommandSourceStack source) throws CommandSyntaxException {
        ServerPlayer player = source.getPlayerOrException();
        List<NpcEntity> nearby = player.serverLevel().getEntitiesOfClass(NpcEntity.class,
                player.getBoundingBox().inflate(REMOVE_RANGE));
        NpcEntity nearest = nearby.stream().min(Comparator.comparingDouble(player::distanceToSqr)).orElse(null);
        if (nearest == null) {
            source.sendFailure(Component.translatable("command.oldstories.npc.none_nearby"));
            return 0;
        }
        String name = nearest.getPlainName();
        nearest.discard();
        source.sendSuccess(() -> Component.translatable("command.oldstories.npc.removed", name), true);
        return 1;
    }

    // --- Flags ---

    private static int listFlags(CommandSourceStack source) throws CommandSyntaxException {
        PlayerFlags flags = source.getPlayerOrException().getData(ModAttachments.PLAYER_FLAGS);
        String list = flags.all().isEmpty() ? "-" : String.join(", ", flags.all());
        source.sendSuccess(() -> Component.translatable("command.oldstories.flag.list", list), false);
        return flags.all().size();
    }

    private static int setFlag(CommandSourceStack source, String rawFlag, boolean value) throws CommandSyntaxException {
        String flag = PlayerFlags.normalize(rawFlag);   // "x" vira "marco:x", como a história escreve
        PlayerFlags flags = source.getPlayerOrException().getData(ModAttachments.PLAYER_FLAGS);
        if (value) {
            flags.set(flag);
        } else {
            flags.clear(flag);
        }
        source.sendSuccess(() -> Component.translatable(value ? "command.oldstories.flag.set"
                : "command.oldstories.flag.cleared", flag), true);
        return 1;
    }
}
