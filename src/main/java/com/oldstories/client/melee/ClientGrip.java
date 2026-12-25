package com.oldstories.client.melee;

import java.util.HashMap;
import java.util.Iterator;
import java.util.Map;

import javax.annotation.Nullable;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.math.Axis;
import com.oldstories.combat.melee.HurlPath;
import com.oldstories.fx.client.FxClient;
import com.oldstories.network.GripPayload;

import net.minecraft.client.Minecraft;
import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.phys.Vec3;

/**
 * O Arremesso no cliente ({@link GripPayload}): o mob na mão anda com o corpo de quem segura (sem esperar a rede), deita sobre
 * a mão e, no voo, roda; e, para quem segura, o arco no chão que mostra onde ele cai.
 */
public final class ClientGrip {
    private ClientGrip() {}

    /** Preso mais que isto, o pacote de soltar se perdeu. */
    private static final int LIMIT = 120;
    /** Deitado de costas, a cabeça para a frente: como o corpo chega ao fim do voo. */
    private static final float FLAT = 90F;

    private static final class Grip {
        final GripPayload plan;
        final long start;

        Grip(GripPayload plan, long start) {
            this.plan = plan;
            this.start = start;
        }
    }

    private static final Map<Integer, Grip> GRIPS = new HashMap<>();
    @Nullable
    private static FxClient.Held aim;

    public static void onGrip(GripPayload p) {
        Minecraft mc = Minecraft.getInstance();
        if (mc.level == null) {
            return;
        }
        LocalPlayer me = mc.player;
        if (p.mode() == GripPayload.RELEASE) {
            Grip old = GRIPS.remove(p.mob());
            if (old != null && me != null && old.plan.holder() == me.getId()) {
                stopAim();
            }
            return;
        }
        GRIPS.put(p.mob(), new Grip(p, mc.level.getGameTime()));
        if (me != null && p.holder() == me.getId()) {
            stopAim();
            if (p.mode() == GripPayload.HOLD) {
                p.aimFx().ifPresent(fx -> aim = FxClient.playHeld(fx, HurlPath.aimed(me, p.distance()), facing(me)));
            }
        }
    }

    private static Vec3 facing(Player player) {
        return Vec3.directionFromRotation(0F, player.getYRot());
    }

    private static void stopAim() {
        if (aim != null) {
            aim.release();
            aim = null;
        }
    }

    /** Antes do tick das entidades: o lugar do mob na mão é o alvo da interpolação dele neste tick. */
    static void tick(LocalPlayer me) {
        ClientLevel level = me.clientLevel;
        long now = level.getGameTime();
        boolean mine = false;
        for (Iterator<Grip> it = GRIPS.values().iterator(); it.hasNext(); ) {
            Grip g = it.next();
            if (now - g.start > LIMIT || !(level.getEntity(g.plan.mob()) instanceof LivingEntity mob) || !mob.isAlive()) {
                it.remove();
                continue;
            }
            if (g.plan.mode() != GripPayload.HOLD || !(level.getEntity(g.plan.holder()) instanceof Player who)) {
                continue;
            }
            float t = now - g.start;
            Vec3 at = HurlPath.held(who.position(), who.getYRot(), g.plan.start(), g.plan.hold(), t, g.plan.up(),
                    mob.getBbHeight());
            float yaw = who.getYRot() + 180F + HurlPath.row(g.plan.hold(), t)[4];
            mob.lerpTo(at.x, at.y, at.z, yaw, 0F, 1);
            mob.setYBodyRot(yaw);
            if (who == me) {
                mine = true;
                if (aim != null) {
                    aim.move(HurlPath.aimed(me, g.plan.distance()), facing(me));
                }
            }
        }
        if (!mine) {
            stopAim();
        }
    }

    /**
     * Deita o corpo em volta do meio dele, antes de desenhar (dentro de um {@code pushPose} de quem chama).
     *
     * @param bodyYaw para onde o corpo está virado
     */
    public static void tilt(LivingEntity mob, float bodyYaw, float partial, PoseStack pose) {
        Grip g = GRIPS.isEmpty() ? null : GRIPS.get(mob.getId());
        if (g == null) {
            return;
        }
        float t = mob.level().getGameTime() - g.start + partial;
        float pitch = HurlPath.row(g.plan.hold(), t)[3];
        if (g.plan.mode() == GripPayload.FLY) {
            pitch += (FLAT - pitch) * Math.min(1F, Math.max(0F, t) / Math.max(1, g.plan.up()));
        }
        double mid = mob.getBbHeight() / 2.0;
        pose.translate(0, mid, 0);
        pose.mulPose(Axis.YP.rotationDegrees(180F - bodyYaw));
        pose.mulPose(Axis.XP.rotationDegrees(pitch));
        pose.mulPose(Axis.YP.rotationDegrees(bodyYaw - 180F));
        pose.translate(0, -mid, 0);
    }

    static void reset() {
        GRIPS.clear();
        aim = null;
    }
}
