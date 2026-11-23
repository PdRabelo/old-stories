package com.oldstories.combat;

import com.oldstories.network.DamageNumberPayload;

import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.Entity;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.neoforge.event.entity.living.LivingDamageEvent;
import net.neoforged.neoforge.network.PacketDistributor;

/**
 * Números de dano flutuantes. Cada jogador vê só o que importa para ele:
 * o dano que causou (branco) e o dano que levou (vermelho), além de absorção e esquiva.
 */
public final class DamageNumbers {
    private DamageNumbers() {}

    public enum Kind {
        /** Dano que você causou. */
        DEALT(0xFFFFFFFF),
        /** Dano que você levou. */
        TAKEN(0xFFFF5555),
        /** Dano absorvido pelo seu escudo. */
        ABSORBED(0xFF9FD8FF),
        /** Golpe evitado pela esquiva. */
        DODGED(0xFFDDDDDD);

        private final int color;

        Kind(int color) {
            this.color = color;
        }

        public int color() {
            return color;
        }

        public static Kind byOrdinal(int ordinal) {
            Kind[] values = values();
            return ordinal >= 0 && ordinal < values.length ? values[ordinal] : DEALT;
        }
    }

    /** Mostra um número acima de {@code at} apenas para {@code viewer}. */
    public static void send(ServerPlayer viewer, Entity at, float amount, Kind kind) {
        PacketDistributor.sendToPlayer(viewer, new DamageNumberPayload(
                at.getX(), at.getY() + at.getBbHeight() + 0.3, at.getZ(), amount, kind.ordinal()));
    }

    @SubscribeEvent
    public static void onDamage(LivingDamageEvent.Post event) {
        float damage = event.getNewDamage();
        if (damage <= 0) {
            return;
        }
        Entity victim = event.getEntity();
        if (event.getSource().getEntity() instanceof ServerPlayer attacker && attacker != victim) {
            send(attacker, victim, damage, Kind.DEALT);
        }
        if (victim instanceof ServerPlayer player) {
            send(player, player, damage, Kind.TAKEN);
        }
    }
}
