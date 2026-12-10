package com.oldstories.entity;

import java.util.ArrayList;
import java.util.List;
import java.util.Set;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;

import com.oldstories.mob.BossKit;
import com.oldstories.mob.MobAttack;
import com.oldstories.network.BossDebugPayload;

import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.network.PacketDistributor;

/**
 * Modo de depuração dos chefes (R0 da reforma do Campeão Caído): quem liga o /oldstories boss debug recebe, a cada 2
 * ticks, o estado de cada chefe a até {@link #RANGE} blocos (ver {@link BossDebugPayload}). Só no servidor.
 */
public final class BossDebug {
    private static final double RANGE = 64;
    /** Caixa de ataque do vanilla: a do mob crescida sqrt(2,04) - 0,6 na horizontal (Mob.getAttackBoundingBox). */
    private static final double ATTACK_INFLATE = Math.sqrt(2.04) - 0.6;

    private static final Set<UUID> WATCHERS = ConcurrentHashMap.newKeySet();

    private BossDebug() {
    }

    /** Liga ou desliga para o jogador; true = ficou ligado. */
    public static boolean toggle(ServerPlayer player) {
        if (WATCHERS.remove(player.getUUID())) {
            return false;
        }
        WATCHERS.add(player.getUUID());
        return true;
    }

    /** Chamado pelo chefe a cada tick do servidor. */
    public static void tick(GeoRpgMob mob, ServerLevel level) {
        if (WATCHERS.isEmpty() || mob.tickCount % 2 != 0) {
            return;
        }
        List<ServerPlayer> to = new ArrayList<>();
        for (ServerPlayer p : level.players()) {
            if (WATCHERS.contains(p.getUUID()) && p.distanceToSqr(mob) <= RANGE * RANGE) {
                to.add(p);
            }
        }
        if (to.isEmpty()) {
            return;
        }
        BossDebugPayload payload = snapshot(mob);
        for (ServerPlayer p : to) {
            PacketDistributor.sendToPlayer(p, payload);
        }
    }

    private static BossDebugPayload snapshot(GeoRpgMob mob) {
        MobAttack attack = mob.currentAttack();
        int hitTick = -1;
        float arc = 0F;
        float radius = 0F;
        float safe = 0F;
        if (attack != null) {
            int now = mob.currentAttackTick();
            MobAttack.Hit next = null;
            for (MobAttack.Hit h : attack.hits()) {
                if (h.tick() >= now && (next == null || h.tick() < next.tick())) {
                    next = h;
                }
            }
            if (next != null) {
                hitTick = next.tick() - now;
                arc = next.arc();
                radius = (float) (mob.getBbWidth() * 0.5 + ATTACK_INFLATE + next.reach());
            }
            BossKit.Move move = mob.getBossRunner().current();
            if (move != null) {
                safe = move.iai().map(BossKit.Iai::safeRadius).orElse(0F);
            }
        }
        List<Double> segments = new ArrayList<>();
        for (Vec3[] line : mob.getBossRunner().debugLines()) {
            segments.add(line[0].x);
            segments.add(line[0].y);
            segments.add(line[0].z);
            segments.add(line[1].x);
            segments.add(line[1].y);
            segments.add(line[1].z);
        }
        // a mira prevista (R3): um traço de pé no ponto para onde ele mira (a antecipação da fase ou da punição)
        Vec3 aim = mob.debugAim();
        if (aim != null) {
            segments.add(aim.x);
            segments.add(aim.y);
            segments.add(aim.z);
            segments.add(aim.x);
            segments.add(aim.y + 2.2);
            segments.add(aim.z);
        }
        return new BossDebugPayload(mob.getId(), mob.debugState(), mob.getYRot(), hitTick, arc, radius, safe, segments,
                mob.telemetry().summary());
    }
}
