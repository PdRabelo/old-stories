package com.oldstories.command;

import com.mojang.brigadier.arguments.IntegerArgumentType;
import com.mojang.brigadier.builder.LiteralArgumentBuilder;
import com.mojang.brigadier.exceptions.CommandSyntaxException;
import com.mojang.brigadier.suggestion.SuggestionProvider;
import com.oldstories.player.PlayerStats;
import com.oldstories.player.PlayerStatsManager;
import com.oldstories.shop.ShopManager;

import net.minecraft.commands.CommandSourceStack;
import net.minecraft.commands.Commands;
import net.minecraft.commands.SharedSuggestionProvider;
import net.minecraft.commands.arguments.ResourceLocationArgument;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;

/**
 * Comandos de moedas e lojas (GM).
 *   /oldstories coins add <quantidade>   dá moedas (negativo tira)
 *   /oldstories coins set <quantidade>   define as moedas
 *   /oldstories shop open <loja>         abre uma loja sem NPC (para testar)
 */
public final class EconomyCommands {
    private EconomyCommands() {}

    private static final int GM_PERMISSION = 2;

    private static final SuggestionProvider<CommandSourceStack> SHOP_IDS =
            (ctx, builder) -> SharedSuggestionProvider.suggestResource(ShopManager.SHOPS.ids(), builder);

    public static LiteralArgumentBuilder<CommandSourceStack> coins() {
        return Commands.literal("coins")
                .requires(source -> source.hasPermission(GM_PERMISSION))
                .then(Commands.literal("add")
                        .then(Commands.argument("amount", IntegerArgumentType.integer())
                                .executes(ctx -> addCoins(ctx.getSource(), IntegerArgumentType.getInteger(ctx, "amount")))))
                .then(Commands.literal("set")
                        .then(Commands.argument("amount", IntegerArgumentType.integer(0))
                                .executes(ctx -> setCoins(ctx.getSource(), IntegerArgumentType.getInteger(ctx, "amount")))));
    }

    public static LiteralArgumentBuilder<CommandSourceStack> shop() {
        return Commands.literal("shop")
                .requires(source -> source.hasPermission(GM_PERMISSION))
                .then(Commands.literal("open")
                        .then(Commands.argument("shop", ResourceLocationArgument.id()).suggests(SHOP_IDS)
                                .executes(ctx -> openShop(ctx.getSource(), ResourceLocationArgument.getId(ctx, "shop")))));
    }

    private static int addCoins(CommandSourceStack source, int amount) throws CommandSyntaxException {
        ServerPlayer player = source.getPlayerOrException();
        PlayerStatsManager.addCoins(player, amount);
        int total = PlayerStatsManager.get(player).getCoins();
        source.sendSuccess(() -> Component.translatable("command.oldstories.coins", total), true);
        return 1;
    }

    private static int setCoins(CommandSourceStack source, int amount) throws CommandSyntaxException {
        ServerPlayer player = source.getPlayerOrException();
        PlayerStats stats = PlayerStatsManager.get(player);
        stats.setCoins(amount);
        PlayerStatsManager.sync(player);
        source.sendSuccess(() -> Component.translatable("command.oldstories.coins", amount), true);
        return 1;
    }

    private static int openShop(CommandSourceStack source, ResourceLocation shopId) throws CommandSyntaxException {
        ServerPlayer player = source.getPlayerOrException();
        if (ShopManager.SHOPS.get(shopId) == null) {
            source.sendFailure(Component.translatable("command.oldstories.shop.unknown", shopId.toString()));
            return 0;
        }
        ShopManager.open(player, shopId, null);
        return 1;
    }
}
