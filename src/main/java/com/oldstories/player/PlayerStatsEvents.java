package com.oldstories.player;

import com.oldstories.combat.DamageNumbers;
import com.oldstories.combat.melee.MeleeStrike;
import com.oldstories.combat.melee.WeaponEffects;
import com.oldstories.entity.RpgMob;
import com.oldstories.quest.QuestManager;

import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.damagesource.DamageTypes;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.neoforge.event.entity.living.LivingDeathEvent;
import net.neoforged.neoforge.event.entity.player.PlayerEvent;
import net.neoforged.neoforge.event.tick.PlayerTickEvent;

/** Liga os eventos do jogo às regras do personagem. Lado do servidor. */
public final class PlayerStatsEvents {
    private PlayerStatsEvents() {}

    @SubscribeEvent
    public static void onLogin(PlayerEvent.PlayerLoggedInEvent event) {
        if (event.getEntity() instanceof ServerPlayer player) {
            PlayerStatsManager.onLogin(player);
        }
    }

    @SubscribeEvent
    public static void onRespawn(PlayerEvent.PlayerRespawnEvent event) {
        if (event.getEntity() instanceof ServerPlayer player) {
            PlayerStatsManager.onRespawn(player);
        }
    }

    @SubscribeEvent
    public static void onChangeDimension(PlayerEvent.PlayerChangedDimensionEvent event) {
        if (event.getEntity() instanceof ServerPlayer player) {
            PlayerStatsManager.sync(player);
        }
    }

    @SubscribeEvent
    public static void onPlayerTick(PlayerTickEvent.Post event) {
        if (event.getEntity() instanceof ServerPlayer player) {
            PlayerStatsManager.tick(player);
        }
    }

    /**
     * Matar um mob do mod dá a XP e as moedas definidas no JSON dele. Mobs vanilla não dão nada.
     * A XP vai inteira para quem causou mais dano ao mob (não para quem deu o último golpe),
     * para ninguém "roubar" o abate. Divisão em grupo fica para quando houver grupos.
     */
    @SubscribeEvent
    public static void onKill(LivingDeathEvent event) {
        if (!(event.getEntity() instanceof RpgMob mob)) {
            return;
        }
        ServerPlayer killer = event.getSource().getEntity() instanceof ServerPlayer player ? player : null;
        if (killer != null) {
            staminaOnKill(killer, event.getSource());
        }
        ServerPlayer recipient = reward(mob, killer);
        if (recipient != null) {
            QuestManager.onKill(recipient, mob.getMobId());
        }
    }

    /** A XP e as moedas do mob para quem mais bateu nele. Também é chamado por quem perde sem morrer (o Campeão de joelhos). */
    @javax.annotation.Nullable
    public static ServerPlayer reward(RpgMob mob, @javax.annotation.Nullable ServerPlayer killer) {
        ServerPlayer recipient = mob.getTopDamageDealer(killer);
        if (recipient != null) {
            PlayerStatsManager.addXp(recipient, mob.getRpgXp());
            int coins = mob.rollCoins();
            if (coins > 0) {
                PlayerStatsManager.addCoins(recipient, coins);
                DamageNumbers.send(recipient, mob, coins, DamageNumbers.Kind.COINS);
            }
        }
        return recipient;
    }

    /** Segundo Fôlego: quem deu o último golpe recupera stamina; com uma skill, mais (o rank 5). */
    private static void staminaOnKill(ServerPlayer killer, DamageSource source) {
        PlayerStats stats = PlayerStatsManager.get(killer);
        float gain = stats.stats().get("stamina_on_kill");
        // golpe comum da arma (não o de skill), sangramento e o clique do jogo não são skill
        boolean plain = MeleeStrike.isMelee(source) && !MeleeStrike.pendingSkill() || source.is(WeaponEffects.BLEED)
                || source.is(DamageTypes.PLAYER_ATTACK);
        if (!plain) {
            gain += stats.stats().get("stamina_on_skill_kill");
        }
        if (gain > 0F) {
            stats.setStamina(stats.getStamina() + gain);
        }
    }
}
