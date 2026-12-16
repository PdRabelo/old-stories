package com.oldstories.entity.goal;

import java.util.EnumSet;
import java.util.List;

import com.oldstories.entity.GeoRpgMob;
import com.oldstories.entity.control.WaterColumn;
import com.oldstories.mob.MobSwim;

import net.minecraft.core.BlockPos;
import net.minecraft.world.entity.ai.goal.Goal;
import net.minecraft.world.phys.Vec3;

/**
 * Passeio de quem nada: escolhe um ponto com água funda o bastante ("min_depth") a poucos blocos e nada até lá
 * em linha reta (pelo controle de nado), sempre dentro d'água e do território. Em cardume, o centro da busca
 * puxa para o líder (o de menor id do mesmo mob por perto) quando o peixe se afasta mais de "school_radius".
 */
public class SwimStrollGoal extends Goal {
    private static final int RADIUS = 6;
    private static final int ATTEMPTS = 12;
    /** Desiste de um ponto depois disso (ticks): encalhou numa pedra, o rio mudou. */
    private static final int TIMEOUT_TICKS = 160;

    private final GeoRpgMob mob;
    private final MobSwim swim;
    private final double speed;
    private final int interval;
    private Vec3 point;
    private int ticks;

    public SwimStrollGoal(GeoRpgMob mob, MobSwim swim, double speed, int interval) {
        this.mob = mob;
        this.swim = swim;
        this.speed = speed;
        this.interval = interval;
        setFlags(EnumSet.of(Flag.MOVE));
    }

    @Override
    public boolean canUse() {
        if (mob.getTarget() != null || !mob.isInWater() || mob.isLeaping() || mob.isVehicle()
                || mob.getRandom().nextInt(reducedTickDelay(interval)) != 0) {
            return false;
        }
        Vec3 center = mob.position();
        GeoRpgMob leader = schoolLeader();
        if (leader != null && leader.distanceToSqr(mob) > swim.schoolRadius() * swim.schoolRadius()) {
            center = leader.position();
        }
        for (int i = 0; i < ATTEMPTS; i++) {
            double x = center.x + (mob.getRandom().nextDouble() * 2 - 1) * RADIUS;
            double z = center.z + (mob.getRandom().nextDouble() * 2 - 1) * RADIUS;
            BlockPos water = WaterColumn.findBelow(mob.level(), (int) Math.floor(x), (int) Math.floor(center.y) + 2,
                    (int) Math.floor(z), 6);
            if (water == null || !mob.isWithinRestriction(water)) {
                continue;
            }
            double top = WaterColumn.surface(mob.level(), water);
            double bottom = WaterColumn.floor(mob.level(), water);
            if (top - bottom < swim.minDepth()) {
                continue;
            }
            double low = bottom + 0.1;
            double high = Math.max(low, top - swim.surfaceGap() - mob.getBbHeight());
            double y = low + mob.getRandom().nextDouble() * (high - low);
            Vec3 at = new Vec3(x, y, z);
            if (!mob.canSwimStraightTo(at)) {
                continue;
            }
            point = at;
            return true;
        }
        return false;
    }

    @Override
    public boolean canContinueToUse() {
        return mob.getTarget() == null && mob.isInWater() && !mob.isLeaping() && ticks < TIMEOUT_TICKS
                && mob.distanceToSqr(point) > 0.5 * 0.5;
    }

    @Override
    public void start() {
        ticks = 0;
        mob.getNavigation().stop();
    }

    @Override
    public boolean requiresUpdateEveryTick() {
        return true;
    }

    @Override
    public void tick() {
        ticks++;
        mob.getMoveControl().setWantedPosition(point.x, point.y, point.z, speed);
    }

    @Override
    public void stop() {
        point = null;
    }

    /** O líder do cardume: o de menor id do mesmo mob a até 3 × "school_radius"; null se é ele mesmo ou está só. */
    private GeoRpgMob schoolLeader() {
        if (swim.schoolRadius() <= 0 || mob.getMobId() == null) {
            return null;
        }
        double range = swim.schoolRadius() * 3;
        List<GeoRpgMob> school = mob.level().getEntitiesOfClass(GeoRpgMob.class, mob.getBoundingBox().inflate(range),
                other -> other.isAlive() && mob.getMobId().equals(other.getMobId()) && other.isInWater());
        GeoRpgMob leader = mob;
        for (GeoRpgMob other : school) {
            if (other.getId() < leader.getId()) {
                leader = other;
            }
        }
        return leader == mob ? null : leader;
    }
}
