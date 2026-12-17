package com.oldstories.entity.goal;

import java.util.EnumSet;

import com.oldstories.entity.GeoRpgMob;
import com.oldstories.mob.MobAttack;
import com.oldstories.mob.MobDefinition;

import net.minecraft.util.Mth;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.goal.Goal;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.phys.Vec3;

/**
 * Luta de um voador com voo novo ("cruise_speed"; ver {@link MobDefinition.Flight.Combat}). Em vez de ir até o
 * alvo e parar (como um mob de chão), alterna três fases:
 * <ul>
 * <li><b>Circular</b>: gira em volta do alvo, acima dele, trocando de sentido às vezes, enquanto o próximo golpe
 * recarrega e por um tempo sorteado (o jogador não sabe quando ela vem).</li>
 * <li><b>Investir</b>: já com o golpe escolhido, voa para a distância dele, mirando onde o alvo vai estar
 * (velocidade medida × tempo até o golpe). Golpes com "track" seguem mirando durante a armação.</li>
 * <li><b>Recuar</b>: terminado o golpe, se afasta e sobe por um instante — a janela para o jogador revidar.</li>
 * </ul>
 * Sem linha de visão, persegue pelo navegador (desvia de paredes) em vez de voar reto.
 */
public class FlyerCombatGoal extends Goal {
    private enum Phase { ORBIT, ENGAGE, RECOVER }

    /** Chance por tick de inverter o sentido do giro (em média a cada 4 s). */
    private static final float ORBIT_FLIP_CHANCE = 1F / 80F;
    /** Longe do ponto de giro (vezes o raio): volta nele na velocidade de investida. */
    private static final double ORBIT_CATCH_UP = 1.8;
    private static final int PATH_RECALC_TICKS = 10;

    protected final GeoRpgMob mob;
    protected final MobDefinition.Flight.Combat combat;
    private Phase phase = Phase.ORBIT;
    private int phaseTicks;
    private int orbitTicksWanted;
    private double orbitAngle;
    private int orbitDirection = 1;
    private int planned = -1;
    private boolean wasAttacking;
    private Vec3 recoverPoint;

    public FlyerCombatGoal(GeoRpgMob mob, MobDefinition.Flight.Combat combat) {
        this.mob = mob;
        this.combat = combat;
        setFlags(EnumSet.of(Flag.MOVE, Flag.LOOK));
    }

    @Override
    public boolean canUse() {
        LivingEntity target = mob.getTarget();
        if (target == null || !target.isAlive() || mob.isReturningHome() || mob.isReturningToPerch()) {
            return false;
        }
        return !(target instanceof Player player) || (!player.isCreative() && !player.isSpectator());
    }

    @Override
    public boolean canContinueToUse() {
        return mob.isAttacking() || canUse();
    }

    @Override
    public boolean requiresUpdateEveryTick() {
        return true;
    }

    @Override
    public void start() {
        LivingEntity target = mob.getTarget();
        orbitDirection = mob.getRandom().nextBoolean() ? 1 : -1;
        wasAttacking = false;
        planned = -1;
        if (target != null) {
            enterOrbit(target);
        }
        mob.setAggressive(true);
    }

    @Override
    public void stop() {
        mob.setDiveCommitted(false);
        mob.getNavigation().stop();
        mob.setAggressive(false);
        planned = -1;
    }

    @Override
    public void tick() {
        LivingEntity target = mob.getTarget();
        if (target == null) {
            return;
        }
        mob.getLookControl().setLookAt(target, 30F, 30F);
        mob.setAiState(switch (phase) {         // modo de depuração (R0 da reforma do Campeão Caído)
            case ORBIT -> "voo: rodeando";
            case ENGAGE -> "voo: mergulhando";
            case RECOVER -> "voo: recuando";
        });
        if (mob.isAttacking()) {
            wasAttacking = true;
            if (mob.isWindingUp()) {
                mob.faceTarget(target);
                if (mob.isTrackingWindup()) {
                    flyTo(target, strikePoint(target, planned >= 0 ? planned : -1), combat.engageSpeed());
                }
            }
            return;
        }
        if (wasAttacking) {
            wasAttacking = false;
            enterRecover(target);
        }
        phaseTicks++;
        switch (phase) {
            case ORBIT -> orbit(target);
            case ENGAGE -> engage(target);
            case RECOVER -> recover(target);
        }
    }

    // --- Fases ---

    private void enterOrbit(LivingEntity target) {
        mob.setDiveCommitted(false);
        phase = Phase.ORBIT;
        phaseTicks = 0;
        int spread = Math.max(0, combat.orbitMaxTicks() - combat.orbitMinTicks());
        orbitTicksWanted = combat.orbitMinTicks() + (spread > 0 ? mob.getRandom().nextInt(spread + 1) : 0);
        orbitAngle = Math.atan2(mob.getZ() - target.getZ(), mob.getX() - target.getX());
    }

    private void orbit(LivingEntity target) {
        double radius = combat.orbitRadius();
        double cruise = mob.getFlight().cruiseSpeed() / 20.0 * combat.orbitSpeed();
        if (mob.getRandom().nextFloat() < ORBIT_FLIP_CHANCE) {
            orbitDirection = -orbitDirection;
        }
        orbitAngle += orbitDirection * cruise / radius;
        Vec3 point = new Vec3(target.getX() + Math.cos(orbitAngle) * radius, target.getY() + combat.orbitHeight(),
                target.getZ() + Math.sin(orbitAngle) * radius);
        double far = radius * ORBIT_CATCH_UP;
        double speed = mob.distanceToSqr(point) > far * far ? combat.engageSpeed() : combat.orbitSpeed() * 1.4;
        flyTo(target, point, speed);
        if (phaseTicks >= orbitTicksWanted && mob.canStartAttack() && mayStrike(target)) {
            planned = mob.planAttack();
            if (planned >= 0 && !takeDiveSlot(target, planned)) {
                planned = -1;               // sem ficha: segue circulando e tenta de novo no próximo tick
            }
            if (planned >= 0) {
                phase = Phase.ENGAGE;
                phaseTicks = 0;
            }
        }
    }

    /**
     * Fichas de ataque: golpe com investida (mergulho) só começa se houver menos de "max_divers" da mesma família
     * mergulhando no mesmo alvo. Golpe sem investida, ou sem limite configurado, sempre passa.
     */
    private boolean takeDiveSlot(LivingEntity target, int index) {
        int max = combat.maxDivers();
        if (max <= 0 || mob.attackAt(index).lunges().isEmpty()) {
            return true;
        }
        String family = mob.getFamily();
        long diving = mob.level().getEntitiesOfClass(GeoRpgMob.class, mob.getBoundingBox().inflate(32.0),
                other -> other != mob && other.isAlive() && other.isDiveCommitted() && other.getTarget() == target
                        && java.util.Objects.equals(other.getFamily(), family)).size();
        if (diving >= max) {
            return false;
        }
        mob.setDiveCommitted(true);
        return true;
    }

    private void engage(LivingEntity target) {
        if (planned < 0 || !mayStrike(target)) {
            planned = -1;
            enterOrbit(target);
            return;
        }
        if (mob.getSensing().hasLineOfSight(target) && mob.startAttack(target, planned)) {
            // O golpe começou; "planned" fica para a mira da armação.
            return;
        }
        if (phaseTicks > combat.engageTimeoutTicks()) {
            planned = -1;
            enterOrbit(target);
            return;
        }
        flyTo(target, strikePoint(target, planned), combat.engageSpeed());
    }

    private void enterRecover(LivingEntity target) {
        mob.setDiveCommitted(false);
        phase = Phase.RECOVER;
        phaseTicks = 0;
        planned = -1;
        Vec3 away = new Vec3(mob.getX() - target.getX(), 0, mob.getZ() - target.getZ());
        if (away.lengthSqr() < 1.0E-4) {
            float yaw = mob.getYRot() * Mth.DEG_TO_RAD;
            away = new Vec3(Mth.sin(yaw), 0, -Mth.cos(yaw));
        }
        recoverPoint = mob.position().add(away.normalize().scale(combat.recoverDistance()))
                .add(0, combat.recoverHeight(), 0);
    }

    private void recover(LivingEntity target) {
        flyTo(target, recoverPoint, combat.engageSpeed());
        if (phaseTicks < combat.recoverTicks()) {
            return;
        }
        // Combo ("follow_up"): emenda o próximo golpe sem circular.
        if (mob.hasFollowUp() && mob.canStartAttack()) {
            planned = mob.planAttack();
            mob.setDiveCommitted(planned >= 0 && !mob.attackAt(planned).lunges().isEmpty());
            phase = Phase.ENGAGE;
            phaseTicks = 0;
        } else {
            enterOrbit(target);
        }
    }

    // --- Ganchos (o nado, SwimmerCombatGoal) ---

    /** Pode escolher e começar um golpe contra o alvo agora (o voador sempre pode). */
    protected boolean mayStrike(LivingEntity target) {
        return true;
    }

    /** Circulando o alvo, sem golpe em andamento nem planejado. */
    protected boolean isOrbiting() {
        return phase == Phase.ORBIT && planned < 0 && !mob.isAttacking();
    }

    // --- Movimento ---

    /**
     * Ponto de onde o golpe planejado alcança o alvo: na linha entre o alvo (onde ele vai estar) e o mob, à
     * distância do meio da faixa de alcance do golpe. Golpes de longe (rasante) esperam na altura do giro; os de
     * perto, na altura de combate.
     */
    private Vec3 strikePoint(LivingEntity target, int index) {
        if (index < 0) {
            return mob.predictPosition(target, combat.leadTicks()).add(0, mob.getFlight().combatHeight(), 0);
        }
        MobAttack attack = mob.attackAt(index);
        Vec3 predicted = mob.predictPosition(target, Math.min(combat.leadTicks(), attack.firstHitTick()));
        Vec3 away = new Vec3(mob.getX() - predicted.x, 0, mob.getZ() - predicted.z);
        if (away.lengthSqr() < 1.0E-4) {
            away = new Vec3(1, 0, 0);
        }
        double gap = (attack.minRange() + attack.maxRange()) * 0.5;
        double centers = gap + (mob.getBbWidth() + target.getBbWidth()) * 0.5;
        double height = attack.minRange() > 1.5 ? combat.orbitHeight() : mob.getFlight().combatHeight();
        Vec3 flat = away.normalize().scale(centers);
        return new Vec3(predicted.x + flat.x, target.getY() + height, predicted.z + flat.z);
    }

    /** Voa reto até o ponto com o alvo à vista; sem linha de visão, pelo navegador até o alvo. */
    private void flyTo(LivingEntity target, Vec3 point, double speed) {
        if (mob.getSensing().hasLineOfSight(target)) {
            mob.getNavigation().stop();
            mob.getMoveControl().setWantedPosition(point.x, point.y, point.z, speed);
        } else if (phaseTicks % PATH_RECALC_TICKS == 0 || mob.getNavigation().isDone()) {
            mob.getNavigation().moveTo(target, speed);
        }
    }
}
