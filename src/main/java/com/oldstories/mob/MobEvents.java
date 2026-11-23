package com.oldstories.mob;

import com.oldstories.entity.RpgMob;
import com.oldstories.zone.SpawnZoneManager;

import net.minecraft.server.packs.resources.ResourceManagerReloadListener;
import net.minecraft.world.entity.MobSpawnType;
import net.minecraft.world.entity.monster.Enemy;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.phys.EntityHitResult;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.neoforge.event.AddReloadListenerEvent;
import net.neoforged.neoforge.event.entity.ProjectileImpactEvent;
import net.neoforged.neoforge.event.entity.living.FinalizeSpawnEvent;
import net.neoforged.neoforge.event.entity.living.LivingChangeTargetEvent;
import net.neoforged.neoforge.event.entity.living.LivingDamageEvent;
import net.neoforged.neoforge.event.entity.living.LivingIncomingDamageEvent;
import net.neoforged.neoforge.event.server.ServerStoppedEvent;
import net.neoforged.neoforge.event.tick.ServerTickEvent;

/** Eventos de mobs e zonas. Lado do servidor. */
public final class MobEvents {
    private MobEvents() {}

    /** /reload relê as definições de mob (datapack) e as zonas de spawn (pasta do mundo). */
    @SubscribeEvent
    public static void onAddReloadListeners(AddReloadListenerEvent event) {
        event.addListener(new MobDefinitions.Loader());
        event.addListener((ResourceManagerReloadListener) resourceManager -> SpawnZoneManager.requestReload());
    }

    @SubscribeEvent
    public static void onServerTick(ServerTickEvent.Post event) {
        SpawnZoneManager.tick(event.getServer());
    }

    @SubscribeEvent
    public static void onServerStopped(ServerStoppedEvent event) {
        SpawnZoneManager.clear();
    }

    /**
     * Mobs do mod não se ferem entre si (flecha perdida, golpe em área etc.).
     * A defesa do mob reduz o dano recebido.
     * (No futuro, hostilidade entre mobs vem das naturezas, como exceção a esta regra.)
     */
    @SubscribeEvent
    public static void onIncomingDamage(LivingIncomingDamageEvent event) {
        if (!(event.getEntity() instanceof RpgMob mob)) {
            return;
        }
        if (event.getSource().getEntity() instanceof RpgMob) {
            event.setCanceled(true);
            return;
        }
        if (mob.getDefense() > 0) {
            event.setAmount(event.getAmount() * 100F / (100F + mob.getDefense()));
        }
    }

    /** Flechas de um mob atravessam outros mobs do mod em vez de acertá-los. */
    @SubscribeEvent
    public static void onProjectileImpact(ProjectileImpactEvent event) {
        if (event.getRayTraceResult() instanceof EntityHitResult hit && hit.getEntity() instanceof RpgMob
                && event.getProjectile().getOwner() instanceof RpgMob) {
            event.setCanceled(true);
        }
    }

    /** Um mob do mod nunca escolhe outro mob do mod como alvo. */
    @SubscribeEvent
    public static void onChangeTarget(LivingChangeTargetEvent event) {
        if (event.getEntity() instanceof RpgMob && event.getNewAboutToBeSetTarget() instanceof RpgMob) {
            event.setCanceled(true);
        }
    }

    /** Dano causado por jogadores entra na tabela de agro do mob. */
    @SubscribeEvent
    public static void onDamageDealt(LivingDamageEvent.Post event) {
        if (event.getEntity() instanceof RpgMob mob && event.getSource().getEntity() instanceof Player player) {
            mob.addThreat(player, event.getNewDamage());
        }
    }

    /**
     * Monstros vanilla não nascem sozinhos no mundo: os inimigos vêm das zonas.
     * Animais continuam. Spawn eggs e comandos continuam funcionando.
     */
    @SubscribeEvent
    public static void onFinalizeSpawn(FinalizeSpawnEvent event) {
        MobSpawnType type = event.getSpawnType();
        boolean natural = type == MobSpawnType.NATURAL || type == MobSpawnType.CHUNK_GENERATION
                || type == MobSpawnType.PATROL || type == MobSpawnType.EVENT;
        if (natural && event.getEntity() instanceof Enemy && !(event.getEntity() instanceof RpgMob)) {
            event.setSpawnCancelled(true);
        }
    }
}
