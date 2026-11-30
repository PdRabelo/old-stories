package com.oldstories.command;

import com.mojang.brigadier.arguments.FloatArgumentType;
import com.mojang.brigadier.arguments.IntegerArgumentType;
import com.mojang.brigadier.builder.LiteralArgumentBuilder;
import com.mojang.brigadier.exceptions.CommandSyntaxException;
import com.oldstories.block.ForgeHearthBlock;
import com.oldstories.block.ForgeHearthBlockEntity;
import com.oldstories.smithing.Station;
import com.oldstories.smithing.Workshop;

import net.minecraft.commands.CommandSourceStack;
import net.minecraft.commands.Commands;
import net.minecraft.commands.arguments.EntityArgument;
import net.minecraft.commands.arguments.ResourceLocationArgument;
import net.minecraft.core.BlockPos;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.MutableComponent;
import net.minecraft.server.level.ServerPlayer;

/**
 * Oficina da ferraria (docs/OFICIOS_FERRARIA.md seção 6), no braseiro mais perto de quem roda (até 8 blocos):
 *   /oldstories workshop                         calor, carvão, dono, quem usa e os blocos ligados
 *   /oldstories workshop owner <jogador>         dá a posse da oficina (só o dono usa); a escritura de lote é depois
 *   /oldstories workshop unowner                 tira o dono (qualquer um com o ofício usa, um por vez)
 *   /oldstories workshop heat <0-100>            põe o calor (GM)
 *   /oldstories workshop coal <unidades>         põe o carvão (GM)
 *   /oldstories workshop rental <npc>            liga a oficina ao NPC que a aluga (O7; o id do forge_rental)
 *   /oldstories workshop rental none             deixa de ser de aluguel
 *   /oldstories workshop rent time <jogador> <s> põe quanto falta no contrato do jogador (testar os avisos)
 *   /oldstories workshop rent end <jogador>      acaba o contrato agora (tudo vai para o penhor)
 */
public final class WorkshopCommands {
    private WorkshopCommands() {}

    private static final int GM_PERMISSION = 2;
    private static final int SEARCH = 8;

    public static LiteralArgumentBuilder<CommandSourceStack> workshop() {
        return Commands.literal("workshop")
                .requires(source -> source.hasPermission(GM_PERMISSION))
                .executes(ctx -> info(ctx.getSource()))
                .then(Commands.literal("owner")
                        .then(Commands.argument("player", EntityArgument.player())
                                .executes(ctx -> owner(ctx.getSource(), EntityArgument.getPlayer(ctx, "player")))))
                .then(Commands.literal("unowner").executes(ctx -> owner(ctx.getSource(), null)))
                .then(Commands.literal("heat")
                        .then(Commands.argument("value", FloatArgumentType.floatArg(0F, 100F))
                                .executes(ctx -> set(ctx.getSource(), FloatArgumentType.getFloat(ctx, "value"), null))))
                .then(Commands.literal("coal")
                        .then(Commands.argument("value", FloatArgumentType.floatArg(0F, 1000F))
                                .executes(ctx -> set(ctx.getSource(), null, FloatArgumentType.getFloat(ctx, "value")))))
                .then(Commands.literal("rental")
                        .then(Commands.literal("none").executes(ctx -> rental(ctx.getSource(), null)))
                        .then(Commands.argument("npc", ResourceLocationArgument.id())
                                .executes(ctx -> rental(ctx.getSource(), ResourceLocationArgument.getId(ctx, "npc")))))
                .then(Commands.literal("rent")
                        .then(Commands.literal("time")
                                .then(Commands.argument("player", EntityArgument.player())
                                        .then(Commands.argument("seconds", IntegerArgumentType.integer(0, 86_400))
                                                .executes(ctx -> rentTime(ctx.getSource(),
                                                        EntityArgument.getPlayer(ctx, "player"),
                                                        IntegerArgumentType.getInteger(ctx, "seconds"))))))
                        .then(Commands.literal("end")
                                .then(Commands.argument("player", EntityArgument.player())
                                        .executes(ctx -> rentEnd(ctx.getSource(),
                                                EntityArgument.getPlayer(ctx, "player"))))));
    }

    private static ForgeHearthBlockEntity nearest(CommandSourceStack source) throws CommandSyntaxException {
        ServerPlayer player = source.getPlayerOrException();
        BlockPos at = player.blockPosition();
        BlockPos best = null;
        double bestDistance = Double.MAX_VALUE;
        for (BlockPos p : BlockPos.betweenClosed(at.offset(-SEARCH, -SEARCH, -SEARCH), at.offset(SEARCH, SEARCH, SEARCH))) {
            if (player.level().getBlockState(p).getBlock() instanceof ForgeHearthBlock) {
                double d = p.distSqr(at);
                if (d < bestDistance) {
                    bestDistance = d;
                    best = p.immutable();
                }
            }
        }
        ForgeHearthBlockEntity core = best == null ? null : ForgeHearthBlockEntity.core(player.level(), best);
        if (core == null) {
            source.sendFailure(Component.translatable("command.oldstories.workshop.none"));
        }
        return core;
    }

    private static int info(CommandSourceStack source) throws CommandSyntaxException {
        ForgeHearthBlockEntity core = nearest(source);
        if (core == null) {
            return 0;
        }
        int stations = Workshop.stations(core);
        MutableComponent linked = Component.empty();
        boolean any = false;
        for (Station station : Station.values()) {
            if ((stations & station.bit()) != 0) {
                linked.append(any ? Component.literal(", ") : Component.empty())
                        .append(Component.translatable(station.langKey()));
                any = true;
            }
        }
        BlockPos p = core.getBlockPos();
        source.sendSuccess(() -> Component.translatable("command.oldstories.workshop.info",
                p.getX() + " " + p.getY() + " " + p.getZ(), core.row().size(), Math.round(core.heat()),
                String.format("%.1f", core.coal()),
                core.isSimulated() ? Component.translatable("command.oldstories.workshop.simulated")
                        : Component.translatable("command.oldstories.workshop.decorative"),
                core.owner() == null ? "-" : core.ownerName(), core.user() == null ? "-" : core.userName(),
                linked), false);
        net.minecraft.server.level.ServerLevel level = (net.minecraft.server.level.ServerLevel) core.getLevel();
        net.minecraft.resources.ResourceLocation rental = com.oldstories.smithing.Rentals.rentalOf(level, p);
        if (rental != null) {
            com.oldstories.smithing.RentalData.Contract c = com.oldstories.smithing.RentalData.get(source.getServer())
                    .contractAt(com.oldstories.smithing.Rentals.where(level, p));
            source.sendSuccess(() -> Component.translatable("command.oldstories.workshop.rental_info", rental.toString(),
                    c == null ? "-" : c.playerName,
                    c == null ? 0 : c.remainingMs(System.currentTimeMillis()) / 1000L), false);
        }
        return 1;
    }

    private static int owner(CommandSourceStack source, ServerPlayer owner) throws CommandSyntaxException {
        ForgeHearthBlockEntity core = nearest(source);
        if (core == null) {
            return 0;
        }
        if (owner == null) {
            core.setOwner(null, "");
            source.sendSuccess(() -> Component.translatable("command.oldstories.workshop.unowned"), true);
        } else {
            core.setOwner(owner.getUUID(), owner.getGameProfile().getName());
            source.sendSuccess(() -> Component.translatable("command.oldstories.workshop.owned",
                    owner.getGameProfile().getName()), true);
        }
        return 1;
    }

    private static int set(CommandSourceStack source, Float heat, Float coal) throws CommandSyntaxException {
        ForgeHearthBlockEntity core = nearest(source);
        if (core == null) {
            return 0;
        }
        core.gmSet(heat, coal);
        source.sendSuccess(() -> Component.translatable("command.oldstories.workshop.set", Math.round(core.heat()),
                String.format("%.1f", core.coal())), true);
        return 1;
    }

    // --- aluguel (O7)

    private static int rental(CommandSourceStack source, net.minecraft.resources.ResourceLocation npc)
            throws CommandSyntaxException {
        ForgeHearthBlockEntity core = nearest(source);
        if (core == null) {
            return 0;
        }
        if (npc != null && com.oldstories.smithing.RentalDefinition.get(npc) == null) {
            source.sendFailure(Component.translatable("command.oldstories.workshop.rental_unknown", npc.toString()));
            return 0;
        }
        if (npc != null && core.owner() != null) {
            core.setOwner(null, "");                          // oficina de aluguel não tem dono
        }
        com.oldstories.smithing.RentalData.get(source.getServer()).setRental(
                com.oldstories.smithing.Rentals.where(core.getLevel(), core.getBlockPos()), npc);
        source.sendSuccess(() -> npc == null
                ? Component.translatable("command.oldstories.workshop.rental_none")
                : Component.translatable("command.oldstories.workshop.rental_set", npc.toString()), true);
        return 1;
    }

    private static int rentTime(CommandSourceStack source, ServerPlayer player, int seconds) {
        if (!com.oldstories.smithing.Rentals.setRemaining(player, seconds)) {
            source.sendFailure(Component.translatable("command.oldstories.workshop.rent_none",
                    player.getGameProfile().getName()));
            return 0;
        }
        source.sendSuccess(() -> Component.translatable("command.oldstories.workshop.rent_time",
                player.getGameProfile().getName(), seconds), true);
        return 1;
    }

    private static int rentEnd(CommandSourceStack source, ServerPlayer player) {
        com.oldstories.smithing.RentalData.Contract c = com.oldstories.smithing.Rentals.contract(player);
        if (c == null) {
            source.sendFailure(Component.translatable("command.oldstories.workshop.rent_none",
                    player.getGameProfile().getName()));
            return 0;
        }
        com.oldstories.smithing.Rentals.expire(source.getServer(), c);
        source.sendSuccess(() -> Component.translatable("command.oldstories.workshop.rent_end",
                player.getGameProfile().getName()), true);
        return 1;
    }
}
