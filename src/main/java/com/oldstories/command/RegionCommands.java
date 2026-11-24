package com.oldstories.command;

import java.io.IOException;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.Optional;

import com.mojang.brigadier.arguments.IntegerArgumentType;
import com.mojang.brigadier.arguments.StringArgumentType;
import com.mojang.brigadier.builder.LiteralArgumentBuilder;
import com.mojang.brigadier.exceptions.CommandSyntaxException;
import com.mojang.brigadier.suggestion.SuggestionProvider;
import com.oldstories.zone.Region;
import com.oldstories.zone.RegionManager;
import com.oldstories.zone.RegionType;

import net.minecraft.commands.CommandSourceStack;
import net.minecraft.commands.Commands;
import net.minecraft.commands.SharedSuggestionProvider;
import net.minecraft.commands.arguments.ResourceLocationArgument;
import net.minecraft.commands.arguments.coordinates.BlockPosArgument;
import net.minecraft.core.BlockPos;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.level.Level;

/**
 * Regiões (GM). O mapa inteiro já é indestrutível; regiões dão nome e mudam regras de um pedaço dele.
 *   /oldstories region create <id> <raio> <tipo>       quadrado em volta de você, do fundo ao topo do mundo
 *   /oldstories region box <id> <de> <até> <tipo>      caixa exata entre duas posições
 *   /oldstories region list                            lista as regiões
 *   /oldstories region here                            região, regras e se você ignora a proteção (diagnóstico)
 *   /oldstories region remove <id>                     apaga a região
 *   /oldstories region member add|remove <id> <nome>   moradores (só eles constroem onde a região permite)
 * Tipos: oldstories:city (sem mobs), oldstories:wild (padrão). O nome mostrado é o id; troque o "name" no JSON.
 */
public final class RegionCommands {
    private RegionCommands() {}

    private static final int GM_PERMISSION = 2;

    private static final SuggestionProvider<CommandSourceStack> REGION_IDS =
            (ctx, builder) -> SharedSuggestionProvider.suggest(
                    RegionManager.regions().stream().map(Map.Entry::getKey), builder);
    private static final SuggestionProvider<CommandSourceStack> TYPE_IDS =
            (ctx, builder) -> SharedSuggestionProvider.suggestResource(RegionType.TYPES.ids(), builder);

    public static LiteralArgumentBuilder<CommandSourceStack> region() {
        return Commands.literal("region")
                .requires(source -> source.hasPermission(GM_PERMISSION))
                .then(Commands.literal("create")
                        .then(Commands.argument("id", StringArgumentType.word())
                                .then(Commands.argument("radius", IntegerArgumentType.integer(1, 2048))
                                        .then(Commands.argument("type", ResourceLocationArgument.id()).suggests(TYPE_IDS)
                                                .executes(ctx -> createAround(ctx.getSource(),
                                                        StringArgumentType.getString(ctx, "id"),
                                                        IntegerArgumentType.getInteger(ctx, "radius"),
                                                        ResourceLocationArgument.getId(ctx, "type")))))))
                .then(Commands.literal("box")
                        .then(Commands.argument("id", StringArgumentType.word())
                                .then(Commands.argument("from", BlockPosArgument.blockPos())
                                        .then(Commands.argument("to", BlockPosArgument.blockPos())
                                                .then(Commands.argument("type", ResourceLocationArgument.id()).suggests(TYPE_IDS)
                                                        .executes(ctx -> create(ctx.getSource(),
                                                                StringArgumentType.getString(ctx, "id"),
                                                                BlockPosArgument.getBlockPos(ctx, "from"),
                                                                BlockPosArgument.getBlockPos(ctx, "to"),
                                                                ResourceLocationArgument.getId(ctx, "type"))))))))
                .then(Commands.literal("list").executes(ctx -> list(ctx.getSource())))
                .then(Commands.literal("here").executes(ctx -> here(ctx.getSource())))
                .then(Commands.literal("remove")
                        .then(Commands.argument("id", StringArgumentType.word()).suggests(REGION_IDS)
                                .executes(ctx -> remove(ctx.getSource(), StringArgumentType.getString(ctx, "id")))))
                .then(Commands.literal("member")
                        .then(Commands.literal("add")
                                .then(Commands.argument("id", StringArgumentType.word()).suggests(REGION_IDS)
                                        .then(Commands.argument("name", StringArgumentType.word())
                                                .executes(ctx -> member(ctx.getSource(), StringArgumentType.getString(ctx, "id"),
                                                        StringArgumentType.getString(ctx, "name"), true)))))
                        .then(Commands.literal("remove")
                                .then(Commands.argument("id", StringArgumentType.word()).suggests(REGION_IDS)
                                        .then(Commands.argument("name", StringArgumentType.word())
                                                .executes(ctx -> member(ctx.getSource(), StringArgumentType.getString(ctx, "id"),
                                                        StringArgumentType.getString(ctx, "name"), false))))));
    }

    private static int createAround(CommandSourceStack source, String id, int radius, ResourceLocation type)
            throws CommandSyntaxException {
        ServerPlayer player = source.getPlayerOrException();
        Level level = player.level();
        BlockPos center = player.blockPosition();
        BlockPos from = new BlockPos(center.getX() - radius, level.getMinBuildHeight(), center.getZ() - radius);
        BlockPos to = new BlockPos(center.getX() + radius, level.getMaxBuildHeight() - 1, center.getZ() + radius);
        return create(source, id, from, to, type);
    }

    private static int create(CommandSourceStack source, String id, BlockPos from, BlockPos to, ResourceLocation type)
            throws CommandSyntaxException {
        ServerPlayer player = source.getPlayerOrException();
        if (RegionType.TYPES.get(type) == null) {
            source.sendFailure(Component.translatable("command.oldstories.region.unknown_type", type.toString()));
            return 0;
        }
        Region region = new Region(id, type, player.level().dimension(), from, to, Optional.empty(), Optional.empty(),
                List.of());
        try {
            RegionManager.save(source.getServer(), id, region);
        } catch (IOException e) {
            source.sendFailure(Component.literal(e.getMessage()));
            return 0;
        }
        String path = RegionManager.folder(source.getServer()).resolve(id + ".json").toString();
        source.sendSuccess(() -> Component.translatable("command.oldstories.region.created", id, path), true);
        return 1;
    }

    private static int list(CommandSourceStack source) {
        if (RegionManager.regions().isEmpty()) {
            source.sendSuccess(() -> Component.translatable("command.oldstories.region.none"), false);
            return 0;
        }
        for (Map.Entry<String, Region> entry : RegionManager.regions()) {
            Region region = entry.getValue();
            source.sendSuccess(() -> Component.translatable("command.oldstories.region.entry", entry.getKey(),
                    region.name(), region.type().toString(), region.from().toShortString(),
                    region.to().toShortString()), false);
        }
        return RegionManager.regions().size();
    }

    /** Diagnóstico: onde estou e o que vale aqui. */
    private static int here(CommandSourceStack source) throws CommandSyntaxException {
        ServerPlayer player = source.getPlayerOrException();
        BlockPos pos = player.blockPosition();
        Map.Entry<String, Region> region = RegionManager.regionAt(player.level().dimension(), pos);
        String name = region != null ? region.getValue().name() + " (" + region.getKey() + ", "
                + region.getValue().type() + ")" : "-";
        boolean build = RegionManager.allowsBuild(player.level(), pos);
        boolean mobs = RegionManager.allowsMobSpawns(player.level(), pos);
        boolean bypass = RegionManager.canBypass(player);
        source.sendSuccess(() -> Component.translatable("command.oldstories.region.here", name,
                yesNo(build), yesNo(mobs), yesNo(bypass)), false);
        return 1;
    }

    private static Component yesNo(boolean value) {
        return Component.translatable(value ? "command.oldstories.region.yes" : "command.oldstories.region.no");
    }

    private static int member(CommandSourceStack source, String id, String name, boolean add) {
        Region region = RegionManager.regions().stream().filter(entry -> entry.getKey().equals(id))
                .map(Map.Entry::getValue).findFirst().orElse(null);
        if (region == null) {
            source.sendFailure(Component.translatable("command.oldstories.region.not_found", id));
            return 0;
        }
        List<String> members = new ArrayList<>(region.members());
        members.removeIf(name::equalsIgnoreCase);
        if (add) {
            members.add(name);
        }
        Region updated = new Region(region.name(), region.type(), region.dimension(), region.from(), region.to(),
                region.build(), region.mobSpawns(), List.copyOf(members));
        try {
            RegionManager.save(source.getServer(), id, updated);
        } catch (IOException e) {
            source.sendFailure(Component.literal(e.getMessage()));
            return 0;
        }
        source.sendSuccess(() -> Component.translatable("command.oldstories.region.members", id,
                members.isEmpty() ? "-" : String.join(", ", members)), true);
        return 1;
    }

    private static int remove(CommandSourceStack source, String id) {
        try {
            if (!RegionManager.delete(source.getServer(), id)) {
                source.sendFailure(Component.translatable("command.oldstories.region.not_found", id));
                return 0;
            }
        } catch (IOException e) {
            source.sendFailure(Component.literal(e.getMessage()));
            return 0;
        }
        source.sendSuccess(() -> Component.translatable("command.oldstories.region.removed", id), true);
        return 1;
    }
}
