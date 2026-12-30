package com.oldstories.client;

import javax.annotation.Nullable;

import com.oldstories.combat.CombatMode;
import com.oldstories.combat.melee.MeleeStrike;
import com.oldstories.effect.StatusVisuals;
import com.oldstories.registry.ModAttachments;

import net.minecraft.client.Minecraft;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;

/**
 * Em quem a barra de skills pensa ao acender (docs/INTERFACE_COMBATE.md 3.2): quem está na mira; sem ninguém nela, o último
 * acertado. É só para mostrar: nenhuma skill escolhe alvo por aqui.
 */
public final class ClientTarget {
    private ClientTarget() {}

    /** O mesmo alcance dos ícones de estado em cima dos mobs. */
    private static final double RANGE = 24;
    /** Folga em volta do corpo: a mira que passa raspando ainda conta. */
    private static final double MARGIN = 0.4;
    /** Por quanto tempo o último acertado continua sendo o alvo. */
    private static final int LAST_HIT_TICKS = 100;

    @Nullable
    private static LivingEntity target;

    public static void tick(Minecraft mc) {
        LocalPlayer player = mc.player;
        if (player == null || mc.level == null || !CombatMode.isLocalActive()) {
            target = null;
            return;
        }
        target = aimed(player);
        if (target == null && ClientDamageNumbers.lastHitAge() <= LAST_HIT_TICKS
                && mc.level.getEntity(ClientDamageNumbers.lastHit()) instanceof LivingEntity hit && hit.isAlive()
                && hit.distanceToSqr(player) <= RANGE * RANGE) {
            target = hit;
        }
    }

    @Nullable
    private static LivingEntity aimed(LocalPlayer player) {
        Vec3 eye = player.getEyePosition();
        Vec3 end = eye.add(player.getViewVector(1F).scale(RANGE));
        HitResult wall = player.level().clip(new ClipContext(eye, end, ClipContext.Block.COLLIDER, ClipContext.Fluid.NONE, player));
        if (wall.getType() != HitResult.Type.MISS) {
            end = wall.getLocation();
        }
        LivingEntity best = null;
        double nearest = Double.MAX_VALUE;
        for (LivingEntity e : player.level().getEntitiesOfClass(LivingEntity.class, new AABB(eye, end).inflate(1.0),
                e -> MeleeStrike.isTarget(player, e))) {
            AABB box = e.getBoundingBox().inflate(MARGIN);
            Vec3 at = box.contains(eye) ? eye : box.clip(eye, end).orElse(null);
            if (at != null && at.distanceToSqr(eye) < nearest) {
                nearest = at.distanceToSqr(eye);
                best = e;
            }
        }
        return best;
    }

    /** O estado do alvo que a skill do lugar aproveitaria se saísse agora; null = a tecla não acende. */
    @Nullable
    public static ResourceLocation litBy(int place) {
        return ClientSkillState.isWaiting(place) ? firstStatus(ClientSkillState.skillInSlot(place).exploits()) : null;
    }

    /** O primeiro dos estados que o alvo tem agora, ou null. */
    @Nullable
    private static ResourceLocation firstStatus(Iterable<ResourceLocation> statuses) {
        StatusVisuals visuals = target == null || !target.isAlive() ? null
                : target.getExistingData(ModAttachments.STATUS_VISUALS).orElse(null);
        if (visuals == null || visuals.isEmpty()) {
            return null;
        }
        long now = target.level().getGameTime();
        for (ResourceLocation status : statuses) {
            if (visuals.has(status, now)) {
                return status;
            }
        }
        return null;
    }

    public static void reset() {
        target = null;
    }
}
