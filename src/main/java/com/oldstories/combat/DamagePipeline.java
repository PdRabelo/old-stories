package com.oldstories.combat;

import com.oldstories.entity.RpgMob;
import com.oldstories.player.PlayerStatsManager;
import com.oldstories.skill.SkillManager;

import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.neoforge.event.entity.living.LivingDamageEvent;
import net.neoforged.neoforge.event.entity.living.LivingIncomingDamageEvent;

/**
 * Todo o tratamento de dano do mod, num lugar só e em ordem explícita.
 * Para adicionar uma regra nova (ex.: afinidade por natureza), encaixe uma etapa na posição certa.
 *
 * Antes do dano ({@link #onIncoming}), cada etapa pode cancelar ou alterar o valor:
 *   1. Fogo amigo     mobs do mod não ferem uns aos outros
 *   2. Esquiva        jogador na janela de esquiva não leva dano
 *   3. Escudo         a Barreira absorve antes de chegar na vida
 *   4. Defesa do mob  dano × 100 / (100 + defesa)
 *
 * Depois do dano ({@link #onApplied}), com o valor final que saiu da vida:
 *   1. Jogador ferido marca o momento (regeneração) e interrompe conjuração
 *   2. Mob ferido     soma agro para quem bateu
 *   3. Números de dano
 */
public final class DamagePipeline {
    private DamagePipeline() {}

    // --- Antes do dano ---

    @SubscribeEvent
    public static void onIncoming(LivingIncomingDamageEvent event) {
        LivingEntity victim = event.getEntity();
        Entity attacker = event.getSource().getEntity();

        // 1. Fogo amigo
        if (victim instanceof RpgMob && attacker instanceof RpgMob) {
            event.setCanceled(true);
            return;
        }

        if (victim instanceof ServerPlayer player) {
            // 2. Esquiva
            if (SkillManager.isDodging(player)) {
                event.setCanceled(true);
                DamageNumbers.send(player, player, 0, DamageNumbers.Kind.DODGED);
                return;
            }
            // 3. Escudo
            float remaining = SkillManager.absorbWithShield(player, event.getAmount());
            if (remaining <= 0) {
                event.setCanceled(true);
                return;
            }
            event.setAmount(remaining);
        }

        // 4. Defesa do mob
        if (victim instanceof RpgMob mob && mob.getDefense() > 0) {
            event.setAmount(event.getAmount() * 100F / (100F + mob.getDefense()));
        }
    }

    // --- Depois do dano ---

    @SubscribeEvent
    public static void onApplied(LivingDamageEvent.Post event) {
        float damage = event.getNewDamage();
        if (damage <= 0) {
            return;
        }
        LivingEntity victim = event.getEntity();
        Entity attacker = event.getSource().getEntity();

        // 1. Jogador ferido
        if (victim instanceof ServerPlayer player) {
            PlayerStatsManager.onHurt(player);
            SkillManager.onDamageTaken(player, damage);
        }

        // 2. Mob ferido
        if (victim instanceof RpgMob mob && attacker instanceof Player player) {
            mob.addThreat(player, damage);
        }

        // 3. Números de dano
        if (attacker instanceof ServerPlayer source && source != victim) {
            DamageNumbers.send(source, victim, damage, DamageNumbers.Kind.DEALT);
        }
        if (victim instanceof ServerPlayer player) {
            DamageNumbers.send(player, player, damage, DamageNumbers.Kind.TAKEN);
        }
    }
}
