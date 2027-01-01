package com.oldstories.dialogue;

import com.oldstories.equipment.Refining;
import com.oldstories.shop.ShopManager;
import com.oldstories.smithing.Tempering;

import net.minecraft.server.level.ServerPlayer;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.neoforge.event.entity.living.LivingDamageEvent;
import net.neoforged.neoforge.event.entity.player.PlayerEvent;
import net.neoforged.neoforge.event.server.ServerStoppedEvent;

/** Limpa conversas e lojas abertas quando o jogador sai, morre ou o servidor para. */
public final class DialogueEvents {
    private DialogueEvents() {}

    @SubscribeEvent
    public static void onLogout(PlayerEvent.PlayerLoggedOutEvent event) {
        if (event.getEntity() instanceof ServerPlayer player) {
            DialogueManager.forget(player);
            ShopManager.forget(player);
            Refining.forget(player);
            Tempering.forget(player);
        }
    }

    @SubscribeEvent
    public static void onRespawn(PlayerEvent.PlayerRespawnEvent event) {
        if (event.getEntity() instanceof ServerPlayer player) {
            DialogueManager.close(player);
            Tempering.deliver(player);
        }
    }

    @SubscribeEvent
    public static void onLogin(PlayerEvent.PlayerLoggedInEvent event) {
        if (event.getEntity() instanceof ServerPlayer player) {
            Tempering.deliver(player);
        }
    }

    /** O mundo não para durante a conversa: apanhar a encerra na hora, para dar tempo de reagir. */
    @SubscribeEvent
    public static void onHurt(LivingDamageEvent.Post event) {
        if (event.getEntity() instanceof ServerPlayer player && event.getNewDamage() > 0F) {
            DialogueManager.close(player);
        }
    }

    @SubscribeEvent
    public static void onServerStopped(ServerStoppedEvent event) {
        DialogueManager.clear();
        ShopManager.clear();
        Refining.clear();
        Tempering.clear();
    }
}
