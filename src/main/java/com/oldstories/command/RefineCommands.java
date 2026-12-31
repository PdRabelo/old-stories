package com.oldstories.command;

import com.mojang.brigadier.arguments.IntegerArgumentType;
import com.mojang.brigadier.builder.LiteralArgumentBuilder;
import com.mojang.brigadier.exceptions.CommandSyntaxException;
import com.oldstories.equipment.EquipmentState;
import com.oldstories.equipment.RefineRules;
import com.oldstories.equipment.Refining;
import com.oldstories.player.Places;
import com.oldstories.player.PlayerStatsManager;
import com.oldstories.registry.ModDataComponents;

import net.minecraft.commands.CommandSourceStack;
import net.minecraft.commands.Commands;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.item.ItemStack;

/**
 * Comandos de GM do refino (docs/REFINO.md):
 *   /oldstories refine open        abre a bancada sem ferreiro
 *   /oldstories refine set <n>     põe a peça da mão em +n
 *   /oldstories refine break       quebra a peça da mão (ela vai para a mochila)
 */
final class RefineCommands {
    private RefineCommands() {}

    private static final int GM_PERMISSION = 2;

    static LiteralArgumentBuilder<CommandSourceStack> refine() {
        return Commands.literal("refine")
                .requires(source -> source.hasPermission(GM_PERMISSION))
                .then(Commands.literal("open").executes(ctx -> {
                    Refining.open(ctx.getSource().getPlayerOrException(), null);
                    return 1;
                }))
                .then(Commands.literal("set").then(Commands.argument("level", IntegerArgumentType.integer(0))
                        .executes(ctx -> change(ctx.getSource(), IntegerArgumentType.getInteger(ctx, "level")))))
                .then(Commands.literal("break").executes(ctx -> change(ctx.getSource(), -1)));
    }

    /** @param level -1 = quebrar */
    private static int change(CommandSourceStack source, int level) throws CommandSyntaxException {
        ServerPlayer player = source.getPlayerOrException();
        ItemStack stack = player.getMainHandItem();
        RefineRules rules = RefineRules.of(stack);
        if (rules == null) {
            source.sendFailure(Component.translatable("command.oldstories.refine.none"));
            return 0;
        }
        EquipmentState state = EquipmentState.of(stack);
        int to = Math.min(level, rules.steps().size());
        stack.set(ModDataComponents.EQUIPMENT_STATE.get(), level < 0 ? state.shattered() : state.withRefine(to));
        if (level < 0 && Places.managed(player)) {
            Places.sweep(player);
        }
        PlayerStatsManager.refresh(player);
        source.sendSuccess(() -> level < 0 ? Component.translatable("command.oldstories.refine.broken", stack.getHoverName())
                : Component.translatable("command.oldstories.refine.set", stack.getHoverName(), to), true);
        return 1;
    }
}
