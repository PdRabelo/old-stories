package com.oldstories.gameplay;

import net.minecraft.world.entity.player.Player;
import net.minecraft.world.food.FoodData;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.neoforge.event.entity.living.LivingExperienceDropEvent;
import net.neoforged.neoforge.event.entity.player.PlayerXpEvent;
import net.neoforged.neoforge.event.tick.PlayerTickEvent;

/**
 * Desliga sistemas vanilla que o mod substitui. Lado do servidor (lógica).
 */
public final class VanillaOverrides {
    private VanillaOverrides() {}

    /**
     * Sem fome. A comida fica travada em 17: alto o bastante para correr (precisa de mais de 6)
     * e baixo o bastante para não ativar a regeneração vanilla (precisa de 18).
     * A regeneração de vida é feita pelo mod.
     */
    @SubscribeEvent
    public static void onPlayerTick(PlayerTickEvent.Post event) {
        Player player = event.getEntity();
        if (player.level().isClientSide()) {
            return;
        }
        FoodData food = player.getFoodData();
        food.setFoodLevel(17);
        food.setSaturation(0.0F);
        food.setExhaustion(0.0F);
    }

    /** Mobs não soltam orbes de XP vanilla. */
    @SubscribeEvent
    public static void onExperienceDrop(LivingExperienceDropEvent event) {
        event.setDroppedExperience(0);
    }

    /** A XP vanilla não é usada: o mod tem a própria. */
    @SubscribeEvent
    public static void onVanillaXpChange(PlayerXpEvent.XpChange event) {
        event.setCanceled(true);
    }
}
