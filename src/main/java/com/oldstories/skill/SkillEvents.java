package com.oldstories.skill;

import com.oldstories.combat.DamageNumbers;

import net.minecraft.server.level.ServerPlayer;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.neoforge.event.entity.living.LivingDamageEvent;
import net.neoforged.neoforge.event.entity.living.LivingIncomingDamageEvent;
import net.neoforged.neoforge.event.entity.player.PlayerEvent;
import net.neoforged.neoforge.event.tick.PlayerTickEvent;

/** Liga os eventos do jogo ao sistema de skills. Lado do servidor. */
public final class SkillEvents {
    private SkillEvents() {}

    @SubscribeEvent
    public static void onPlayerTick(PlayerTickEvent.Post event) {
        if (event.getEntity() instanceof ServerPlayer player) {
            SkillManager.tick(player);
        }
    }

    /** Esquiva anula o golpe; senão, o escudo absorve antes de qualquer outro cálculo. */
    @SubscribeEvent
    public static void onIncomingDamage(LivingIncomingDamageEvent event) {
        if (event.getEntity() instanceof ServerPlayer player) {
            if (SkillManager.isDodging(player)) {
                event.setCanceled(true);
                DamageNumbers.send(player, player, 0, DamageNumbers.Kind.DODGED);
                return;
            }
            float remaining = SkillManager.absorbWithShield(player, event.getAmount());
            if (remaining <= 0) {
                event.setCanceled(true);
            } else {
                event.setAmount(remaining);
            }
        }
    }

    @SubscribeEvent
    public static void onDamageTaken(LivingDamageEvent.Post event) {
        if (event.getEntity() instanceof ServerPlayer player) {
            SkillManager.onDamageTaken(player, event.getNewDamage());
        }
    }

    @SubscribeEvent
    public static void onLogin(PlayerEvent.PlayerLoggedInEvent event) {
        if (event.getEntity() instanceof ServerPlayer player) {
            SkillManager.sync(player);
        }
    }

    @SubscribeEvent
    public static void onRespawn(PlayerEvent.PlayerRespawnEvent event) {
        if (event.getEntity() instanceof ServerPlayer player) {
            SkillManager.sync(player);
        }
    }
}
