package com.oldstories.gameplay;

import net.minecraft.world.entity.player.Player;
import net.minecraft.world.food.FoodData;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.neoforge.event.tick.PlayerTickEvent;

/**
 * Desliga sistemas vanilla que o mod substitui. Lado do servidor (lógica).
 */
public final class VanillaOverrides {
    private VanillaOverrides() {}

    /** Sem fome: a barra de comida fica sempre cheia e nunca cai. */
    @SubscribeEvent
    public static void onPlayerTick(PlayerTickEvent.Post event) {
        Player player = event.getEntity();
        if (player.level().isClientSide()) {
            return;
        }
        FoodData food = player.getFoodData();
        food.setFoodLevel(20);
        food.setSaturation(5.0F);
        food.setExhaustion(0.0F);
    }
}
