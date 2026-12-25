package com.oldstories.entity.goal;

import java.util.EnumSet;
import java.util.List;

import com.oldstories.entity.GeoRpgMob;
import com.oldstories.entity.RpgMob;
import com.oldstories.mob.ability.MobAbility;

import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.goal.Goal;
import net.minecraft.world.phys.Vec3;

/**
 * Usa as habilidades do mob (definidas no JSON). Tem prioridade sobre o ataque normal:
 * quando uma habilidade fica pronta, o mob para, telegrafa e executa.
 */
public final class UseAbilityGoal extends Goal {
    /** Atraso antes da primeira habilidade depois que o mob encontra um alvo. */
    private static final int INITIAL_DELAY_TICKS = 60;

    private final RpgMob mob;
    private final List<MobAbility> abilities;
    private final long[] readyAt;
    private boolean initialized;

    private MobAbility current;
    private LivingEntity target;
    private Vec3 origin;
    private int ticks;
    private int pendingIndex = -1;

    public UseAbilityGoal(RpgMob mob, List<MobAbility> abilities) {
        this.mob = mob;
        this.abilities = abilities;
        this.readyAt = new long[abilities.size()];
        setFlags(EnumSet.of(Flag.MOVE, Flag.LOOK));
    }

    @Override
    public boolean canUse() {
        if (mob.isReturningHome() || mob.isSilenced() || com.oldstories.combat.melee.WeaponEffects.isStunned(mob)) {
            return false;
        }
        LivingEntity candidate = mob.getTarget();
        if (candidate == null || !candidate.isAlive()) {
            initialized = false;
            return false;
        }
        long now = mob.level().getGameTime();
        if (!initialized) {
            initialized = true;
            for (int i = 0; i < readyAt.length; i++) {
                readyAt[i] = Math.max(readyAt[i], now + INITIAL_DELAY_TICKS);
            }
        }
        for (int i = 0; i < abilities.size(); i++) {
            if (now >= readyAt[i] && abilities.get(i).canStart(mob, candidate)) {
                pendingIndex = i;
                target = candidate;
                return true;
            }
        }
        return false;
    }

    @Override
    public void start() {
        current = abilities.get(pendingIndex);
        readyAt[pendingIndex] = mob.level().getGameTime() + current.cooldownTicks();
        origin = current.targetOrigin(mob, target);
        ticks = 0;
        mob.getNavigation().stop();
        if (mob instanceof GeoRpgMob geo) {
            current.anim().ifPresent(anim -> geo.playAction(anim, current.animTicks()));
        }
        current.onStart(mob, origin);
        if (current.hurts()) {
            com.oldstories.lab.LabTap.abilityStarted(mob, labName(current), origin, current.radius(),
                    current.windupTicks(), target);
        }
    }

    private static String labName(MobAbility ability) {
        return "hab:" + ability.anim().orElse(ability.type());
    }

    @Override
    public boolean canContinueToUse() {
        return current != null && mob.isAlive() && !mob.isReturningHome() && !com.oldstories.spell.Airborne.is(mob);
    }

    @Override
    public boolean requiresUpdateEveryTick() {
        return true;
    }

    @Override
    public void tick() {
        if (current == null) {
            return;
        }
        ticks++;
        mob.getNavigation().stop();
        if (target != null) {
            mob.getLookControl().setLookAt(target, 30F, 30F);
        }
        current.tickWindup(mob, ticks, origin);
        if (ticks >= current.windupTicks()) {
            current.execute(mob, target, origin);
            if (current.hurts()) {
                com.oldstories.lab.LabTap.abilityLanded(mob, labName(current), origin, current.radius(), target);
            }
            current = null;
        }
    }

    @Override
    public void stop() {
        if (mob instanceof GeoRpgMob geo) {
            geo.setFlightControlled(false);
        }
        current = null;
        target = null;
        pendingIndex = -1;
    }
}
