package com.oldstories.spell;

import java.util.Map;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;

import javax.annotation.Nullable;

import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.player.Player;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.neoforge.event.entity.player.PlayerEvent;

/**
 * O custo em vida ({@code cost.health_percent}, % da vida máxima; docs/CLASSE_GUERREIRO.md, Golpe de Sangue): cobrado no
 * começo do preparo, sem devolução se ele for cortado. Não é dano: não interrompe nada nem passa por defesa. Com vida igual
 * ou menor que o custo a skill não sai. Com {@code refund_on_kill}, a vida volta (uma vez) se o golpe da skill matar.
 */
public final class HealthCost {
    private HealthCost() {}

    private record Paid(SkillRun run, float amount) {
    }

    private static final Map<UUID, Paid> PAID = new ConcurrentHashMap<>();

    public static float amount(SkillCost cost, float maxHealth) {
        return cost.healthPercent() / 100F * maxHealth;
    }

    public static boolean canPay(SkillCost cost, float health, float maxHealth) {
        return cost.healthPercent() <= 0F || health > amount(cost, maxHealth);
    }

    /** Cobra; quem chama já conferiu {@link #canPay}. */
    public static void pay(ServerPlayer player, SkillCost cost, @Nullable SkillRun run) {
        if (cost.healthPercent() <= 0F) {
            return;
        }
        float amount = amount(cost, player.getMaxHealth());
        player.setHealth(player.getHealth() - amount);
        if (cost.refundOnKill() && run != null) {
            PAID.put(player.getUUID(), new Paid(run, amount));
        } else {
            PAID.remove(player.getUUID());
        }
    }

    /** O golpe de {@code run} matou alguém. */
    public static void killed(ServerPlayer player, SkillRun run) {
        Paid paid = PAID.get(player.getUUID());
        if (paid != null && paid.run() == run && player.isAlive()) {
            PAID.remove(player.getUUID());
            player.setHealth(Math.min(player.getMaxHealth(), player.getHealth() + paid.amount()));
        }
    }

    @SubscribeEvent
    public static void onLogout(PlayerEvent.PlayerLoggedOutEvent event) {
        forget(event.getEntity());
    }

    @SubscribeEvent
    public static void onRespawn(PlayerEvent.PlayerRespawnEvent event) {
        forget(event.getEntity());
    }

    private static void forget(Player player) {
        PAID.remove(player.getUUID());
    }
}
