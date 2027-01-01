package com.oldstories.command;

import com.mojang.brigadier.arguments.IntegerArgumentType;
import com.mojang.brigadier.arguments.StringArgumentType;
import com.mojang.brigadier.builder.LiteralArgumentBuilder;
import com.mojang.brigadier.exceptions.CommandSyntaxException;
import com.oldstories.equipment.EquipmentDefinition;
import com.oldstories.equipment.EquipmentState;
import com.oldstories.equipment.RefineRules;
import com.oldstories.equipment.Refining;
import com.oldstories.equipment.RollRules;
import com.oldstories.equipment.Rolling;
import com.oldstories.player.Places;
import com.oldstories.player.PlayerStatsManager;
import com.oldstories.registry.ModDataComponents;

import net.minecraft.commands.CommandSourceStack;
import net.minecraft.commands.Commands;
import net.minecraft.commands.SharedSuggestionProvider;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.item.ItemStack;

/**
 * Comandos de GM do refino (docs/REFINO.md):
 *   /oldstories refine open        abre a bancada sem ferreiro
 *   /oldstories refine set <n>     põe a peça da mão em +n
 *   /oldstories refine roll [q]    sorteia de novo a peça da mão (q: a qualidade; sem ela, como num drop)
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
                .then(Commands.literal("roll").executes(ctx -> roll(ctx.getSource(), ""))
                        .then(Commands.argument("quality", StringArgumentType.word())
                                .suggests((ctx, builder) -> SharedSuggestionProvider.suggest(
                                        RollRules.get().qualities().stream().map(RollRules.Quality::id), builder))
                                .executes(ctx -> roll(ctx.getSource(), StringArgumentType.getString(ctx, "quality")))))
                .then(Commands.literal("break").executes(ctx -> change(ctx.getSource(), -1)));
    }

    private static int roll(CommandSourceStack source, String quality) throws CommandSyntaxException {
        ServerPlayer player = source.getPlayerOrException();
        ItemStack stack = player.getMainHandItem();
        EquipmentDefinition def = EquipmentDefinition.of(stack);
        if (RollRules.get().line(def).isEmpty()) {
            source.sendFailure(Component.translatable("command.oldstories.refine.none"));
            return 0;
        }
        if (quality.isEmpty()) {
            stack.remove(ModDataComponents.EQUIPMENT_STATE.get());
            Rolling.roll(stack, player.getRandom(), "", Rolling.luckOf(player));
        } else {
            Rolling.write(stack, def, quality, player.getRandom());
        }
        PlayerStatsManager.refresh(player);
        source.sendSuccess(() -> Component.literal(String.valueOf(EquipmentState.of(stack))), false);
        return 1;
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
