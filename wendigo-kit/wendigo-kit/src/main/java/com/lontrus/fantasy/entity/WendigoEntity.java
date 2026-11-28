package com.lontrus.fantasy.entity;

import java.util.EnumSet;

import org.jspecify.annotations.Nullable;

import com.lontrus.fantasy.LontrusFantasy;

import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.util.Mth;
import net.minecraft.util.RandomSource;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.AnimationState;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.ai.goal.FloatGoal;
import net.minecraft.world.entity.ai.goal.Goal;
import net.minecraft.world.entity.ai.goal.LookAtPlayerGoal;
import net.minecraft.world.entity.ai.goal.MeleeAttackGoal;
import net.minecraft.world.entity.ai.goal.RandomLookAroundGoal;
import net.minecraft.world.entity.ai.goal.WaterAvoidingRandomStrollGoal;
import net.minecraft.world.entity.ai.goal.target.HurtByTargetGoal;
import net.minecraft.world.entity.ai.goal.target.NearestAttackableTargetGoal;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.entity.npc.villager.AbstractVillager;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.ServerLevelAccessor;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.Vec3;

/**
 * Wendigo: a starving, antlered horror of the frozen forests.
 * <ul>
 *   <li>Stalks upright; once its prey is further than a few blocks it drops to all fours and gallops.</li>
 *   <li>Alternates a lunging bite (heals itself, inflicts Hunger) and a raking claw swipe (heavy knockback).</li>
 *   <li>Damage lands on the frame the blow connects, not when the animation starts.</li>
 *   <li>Screams when it spots new prey: stands its ground while the chest tears open; everyone close is
 *       slowed and blinded by darkness.</li>
 * </ul>
 * Animations: client-side {@link AnimationState}s started by entity events; the gallop blend follows the synced
 * sprint flag.
 */
public class WendigoEntity extends Monster {
    public static final byte EVENT_BITE = 80;
    public static final byte EVENT_SWIPE_RIGHT = 81;
    public static final byte EVENT_SWIPE_LEFT = 82;
    public static final byte EVENT_SCREAM = 83;

    private static final int BITE_HIT_TICK = 7;     // 0.36 s into WendigoAnimations.BITE
    private static final int BITE_LENGTH = 16;      // 0.8 s
    private static final int SWIPE_HIT_TICK = 9;    // 0.46 s into WendigoAnimations.SWIPE_* (impact frame)
    private static final int SWIPE_LENGTH = 18;     // 0.9 s
    private static final int ATTACK_COOLDOWN = 8;   // extra ticks between attacks
    private static final int SCREAM_LENGTH = 48;    // 2.4 s, WendigoAnimations.SCREAM
    private static final int SCREAM_IMPACT = 14;    // 0.7 s: head to the sky, jaw dislocates, the scream hits
    private static final int SCREAM_COOLDOWN = 30 * 20;
    private static final double SCREAM_RADIUS = 12.0;
    private static final double CHARGE_DISTANCE = 6.0;

    private static final Identifier CHARGE_SPEED_ID = LontrusFantasy.id("wendigo_charge");

    public final AnimationState biteAnimationState = new AnimationState();
    public final AnimationState swipeRightAnimationState = new AnimationState();
    public final AnimationState swipeLeftAnimationState = new AnimationState();
    public final AnimationState screamAnimationState = new AnimationState();

    // server: pending blow
    private int attackTick;
    private int hitTick;
    private boolean pendingBite;
    private int cooldown;
    private int screamTick;
    private int screamCooldown;
    // client: gallop blend
    private float runAnim;
    private float runAnimO;

    public WendigoEntity(EntityType<? extends WendigoEntity> type, Level level) {
        super(type, level);
        xpReward = 25;
    }

    public static AttributeSupplier.Builder createAttributes() {
        return Monster.createMonsterAttributes()
                .add(Attributes.MAX_HEALTH, 90.0)
                .add(Attributes.ATTACK_DAMAGE, 9.0)
                .add(Attributes.ATTACK_KNOCKBACK, 0.4)
                .add(Attributes.MOVEMENT_SPEED, 0.28)
                .add(Attributes.ARMOR, 4.0)
                .add(Attributes.KNOCKBACK_RESISTANCE, 0.6)
                .add(Attributes.FOLLOW_RANGE, 40.0)
                .add(Attributes.STEP_HEIGHT, 1.5);
    }

    @Override
    protected void registerGoals() {
        goalSelector.addGoal(0, new FloatGoal(this));
        goalSelector.addGoal(1, new ScreamGoal());
        goalSelector.addGoal(2, new WendigoAttackGoal());
        goalSelector.addGoal(5, new WaterAvoidingRandomStrollGoal(this, 0.7));
        goalSelector.addGoal(6, new LookAtPlayerGoal(this, Player.class, 16.0F));
        goalSelector.addGoal(7, new RandomLookAroundGoal(this));

        targetSelector.addGoal(1, new HurtByTargetGoal(this));
        targetSelector.addGoal(2, new NearestAttackableTargetGoal<>(this, Player.class, true));
        targetSelector.addGoal(3, new NearestAttackableTargetGoal<>(this, AbstractVillager.class, true));
    }

    // ------------------------------------------------------------------ combat

    @Override
    public void setTarget(@Nullable LivingEntity target) {
        LivingEntity previous = getTarget();
        super.setTarget(target);
        if (target != null && target != previous && !level().isClientSide()) {
            if (screamCooldown <= 0 && !isAttacking()) {
                screamTick = SCREAM_LENGTH;
                screamCooldown = SCREAM_COOLDOWN;
                level().broadcastEntityEvent(this, EVENT_SCREAM);
                playSound(SoundEvents.WARDEN_SNIFF, 2.0F, 0.5F); // the long inhale
            } else {
                playSound(SoundEvents.ZOGLIN_ANGRY, 1.5F, 0.5F);
            }
        }
    }

    boolean isAttacking() {
        return attackTick > 0;
    }

    public boolean isScreaming() {
        return screamTick > 0;
    }

    private void tickScream(ServerLevel level) {
        if (screamCooldown > 0) screamCooldown--;
        if (screamTick <= 0) return;
        screamTick--;
        if (screamTick != SCREAM_LENGTH - SCREAM_IMPACT) return;
        playSound(SoundEvents.GOAT_SCREAMING_AMBIENT, 4.0F, 0.4F);
        playSound(SoundEvents.FOX_SCREECH, 3.0F, 0.45F);
        playSound(SoundEvents.RAVAGER_ROAR, 1.5F, 1.4F);
        for (Player p : level.getEntitiesOfClass(Player.class, getBoundingBox().inflate(SCREAM_RADIUS),
                p -> p.isAlive() && !p.isSpectator() && !p.isCreative())) {
            p.addEffect(new MobEffectInstance(MobEffects.SLOWNESS, 3 * 20, 1), this);
            p.addEffect(new MobEffectInstance(MobEffects.DARKNESS, 5 * 20, 0), this);
        }
        Vec3 mouth = position().add(getLookAngle().scale(0.6)).add(0, 3.0, 0); // the skull points up
        level.sendParticles(ParticleTypes.CLOUD, mouth.x, mouth.y, mouth.z, 25, 0.25, 0.2, 0.25, 0.06);
        level.sendParticles(ParticleTypes.SNOWFLAKE, getX(), getY() + 1.5, getZ(), 50, 2.5, 1.0, 2.5, 0.12);
    }

    /** Starts a bite or a swipe; the damage is dealt later, in {@link #tickAttack}. */
    void beginAttack(ServerLevel level, LivingEntity target) {
        pendingBite = random.nextFloat() < 0.45F;
        int length = pendingBite ? BITE_LENGTH : SWIPE_LENGTH;
        attackTick = length;
        hitTick = length - (pendingBite ? BITE_HIT_TICK : SWIPE_HIT_TICK);
        cooldown = length + ATTACK_COOLDOWN;
        byte event = pendingBite ? EVENT_BITE : (random.nextBoolean() ? EVENT_SWIPE_RIGHT : EVENT_SWIPE_LEFT);
        level.broadcastEntityEvent(this, event);
        if (pendingBite) {
            playSound(SoundEvents.ZOGLIN_ANGRY, 1.2F, 0.55F);
        } else {
            playSound(SoundEvents.RAVAGER_ROAR, 0.6F, 1.6F);
        }
    }

    private void tickAttack(ServerLevel level) {
        if (cooldown > 0) cooldown--;
        if (attackTick <= 0) return;
        attackTick--;
        if (attackTick != hitTick) return;
        LivingEntity target = getTarget();
        if (target == null || !target.isAlive()) return;
        // A little more reach than the default: the lunge and the long arms cover it.
        if (distanceToSqr(target) > Mth.square(getBbWidth() * 1.2 + target.getBbWidth() + 1.4)) {
            playSound(SoundEvents.PLAYER_ATTACK_NODAMAGE, 1.0F, 0.6F);
            return;
        }
        if (pendingBite) {
            playSound(SoundEvents.FOX_BITE, 1.5F, 0.5F);
            if (doHurtTarget(level, target)) {
                target.addEffect(new MobEffectInstance(MobEffects.HUNGER, 10 * 20, 1), this);
                heal(3.0F); // it feeds
            }
        } else {
            playSound(SoundEvents.PLAYER_ATTACK_SWEEP, 1.2F, 0.6F);
            if (doHurtTarget(level, target)) {
                Vec3 away = target.position().subtract(position()).multiply(1, 0, 1);
                if (away.lengthSqr() > 1.0E-4) {
                    away = away.normalize().scale(0.9);
                    target.push(away.x, 0.35, away.z);
                    target.syncVelocity = true; // players only receive their own velocity changes through this flag
                }
            }
        }
    }

    // ------------------------------------------------------------------ ticking

    @Override
    public void aiStep() {
        super.aiStep();
        if (level().isClientSide()) {
            runAnimO = runAnim;
            runAnim += Mth.clamp((isSprinting() ? 1.0F : 0.0F) - runAnim, -0.12F, 0.12F);
        } else {
            tickAttack((ServerLevel) level());
            tickScream((ServerLevel) level());
            updateCharge();
        }
    }

    /** Charging a distant target: drop to all fours (sprint flag is synced) and run much faster. */
    private void updateCharge() {
        LivingEntity target = getTarget();
        boolean charging = target != null && !isAttacking() && !isScreaming() && distanceToSqr(target) > CHARGE_DISTANCE * CHARGE_DISTANCE;
        if (charging != isSprinting()) setSprinting(charging);
        var speed = getAttribute(Attributes.MOVEMENT_SPEED);
        if (speed == null) return;
        if (charging && !speed.hasModifier(CHARGE_SPEED_ID)) {
            speed.addTransientModifier(new AttributeModifier(CHARGE_SPEED_ID, 0.6, AttributeModifier.Operation.ADD_MULTIPLIED_BASE));
        } else if (!charging && speed.hasModifier(CHARGE_SPEED_ID)) {
            speed.removeModifier(CHARGE_SPEED_ID);
        }
    }

    public float getRunAmount(float partialTicks) {
        return Mth.lerp(partialTicks, runAnimO, runAnim);
    }

    @Override
    public void handleEntityEvent(byte id) {
        switch (id) {
            case EVENT_BITE -> biteAnimationState.start(tickCount);
            case EVENT_SWIPE_RIGHT -> swipeRightAnimationState.start(tickCount);
            case EVENT_SWIPE_LEFT -> swipeLeftAnimationState.start(tickCount);
            case EVENT_SCREAM -> screamAnimationState.start(tickCount);
            default -> super.handleEntityEvent(id);
        }
    }

    /** Melee goal that hands the actual blow over to the entity's timed attack. */
    private class WendigoAttackGoal extends MeleeAttackGoal {
        WendigoAttackGoal() {
            super(WendigoEntity.this, 1.0, true);
        }

        @Override
        protected void checkAndPerformAttack(LivingEntity target) {
            if (cooldown <= 0 && !isAttacking() && !isScreaming() && canPerformAttack(target)) {
                resetAttackCooldown();
                beginAttack(getServerLevel(mob), target);
            }
        }

        @Override
        protected boolean canPerformAttack(LivingEntity target) {
            double reach = getBbWidth() * 1.2 + target.getBbWidth() + 1.0;
            return mob.distanceToSqr(target) <= reach * reach && mob.getSensing().hasLineOfSight(target);
        }
    }

    /** Holds still (and stares at the prey) while the scream plays. */
    private class ScreamGoal extends Goal {
        ScreamGoal() {
            setFlags(EnumSet.of(Flag.MOVE, Flag.LOOK, Flag.JUMP));
        }

        @Override
        public boolean canUse() {
            return isScreaming();
        }

        @Override
        public void start() {
            getNavigation().stop();
        }

        @Override
        public void tick() {
            LivingEntity target = getTarget();
            if (target != null) getLookControl().setLookAt(target, 30.0F, 30.0F);
        }

        @Override
        public boolean requiresUpdateEveryTick() {
            return true;
        }
    }

    // ------------------------------------------------------------------ misc

    @Override
    public boolean canFreeze() {
        return false;
    }

    @Override
    public float getVoicePitch() {
        return super.getVoicePitch() * 0.6F;
    }

    @Override
    public int getAmbientSoundInterval() {
        return 200;
    }

    @Override
    protected @Nullable SoundEvent getAmbientSound() {
        return random.nextInt(3) == 0 ? SoundEvents.FOX_SCREECH : SoundEvents.SKELETON_HORSE_AMBIENT;
    }

    @Override
    protected SoundEvent getHurtSound(DamageSource source) {
        return SoundEvents.ZOMBIE_HORSE_HURT;
    }

    @Override
    protected SoundEvent getDeathSound() {
        return SoundEvents.ZOMBIE_HORSE_DEATH;
    }

    @Override
    protected void playStepSound(BlockPos pos, BlockState state) {
        playSound(SoundEvents.SKELETON_STEP, 0.5F, 0.6F);
    }

    /** Spawn rule: dark surface, like other monsters (biome selection is done by the biome modifier). */
    public static boolean checkSpawnRules(EntityType<WendigoEntity> type, ServerLevelAccessor level,
                                          EntitySpawnReason reason, BlockPos pos, RandomSource random) {
        return Monster.checkSurfaceMonstersSpawnRules(type, level, reason, pos, random);
    }
}
