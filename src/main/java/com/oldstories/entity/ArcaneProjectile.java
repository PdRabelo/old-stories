package com.oldstories.entity;

import com.oldstories.registry.ModEntities;

import net.minecraft.core.particles.ParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.entity.projectile.ThrowableProjectile;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.EntityHitResult;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;

/**
 * Projétil mágico sem gravidade. Com raio zero acerta um alvo; com raio maior que zero explode em área.
 * Não tem modelo: o visual vem de partículas enviadas pelo servidor.
 * Não acerta jogadores (PvP ainda em aberto no design) nem NPCs.
 */
public class ArcaneProjectile extends ThrowableProjectile {
    public enum Style {
        BOLT(ParticleTypes.WITCH, 2),
        BLAST(ParticleTypes.DRAGON_BREATH, 6);

        final ParticleOptions trail;
        final int trailCount;

        Style(ParticleOptions trail, int trailCount) {
            this.trail = trail;
            this.trailCount = trailCount;
        }
    }

    private static final int MAX_LIFETIME_TICKS = 40;

    private float damage;
    private float areaRadius;
    private Style style = Style.BOLT;

    public ArcaneProjectile(EntityType<? extends ArcaneProjectile> type, Level level) {
        super(type, level);
    }

    private ArcaneProjectile(LivingEntity shooter, Level level) {
        super(ModEntities.ARCANE_PROJECTILE.get(), shooter, level);
    }

    public static void shoot(LivingEntity shooter, float damage, float areaRadius, float speed, Style style) {
        ArcaneProjectile projectile = new ArcaneProjectile(shooter, shooter.level());
        projectile.damage = damage;
        projectile.areaRadius = areaRadius;
        projectile.style = style;
        Vec3 look = shooter.getLookAngle();
        projectile.shoot(look.x, look.y, look.z, speed, 0F);
        shooter.level().addFreshEntity(projectile);
    }

    @Override
    protected void defineSynchedData(SynchedEntityData.Builder builder) {
    }

    @Override
    protected double getDefaultGravity() {
        return 0.0;
    }

    @Override
    public void tick() {
        super.tick();
        if (level() instanceof ServerLevel serverLevel && !isRemoved()) {
            serverLevel.sendParticles(style.trail, getX(), getY(), getZ(), style.trailCount, 0.05, 0.05, 0.05, 0.0);
            if (tickCount > MAX_LIFETIME_TICKS) {
                if (areaRadius > 0) {
                    explode(position());
                }
                discard();
            }
        }
    }

    @Override
    protected boolean canHitEntity(Entity target) {
        return super.canHitEntity(target) && !(target instanceof Player) && !(target instanceof NpcEntity);
    }

    @Override
    protected void onHit(HitResult result) {
        super.onHit(result);
        if (level().isClientSide()) {
            return;
        }
        if (areaRadius > 0) {
            explode(result.getLocation());
        } else if (result instanceof EntityHitResult entityHit) {
            entityHit.getEntity().hurt(damageSources().indirectMagic(this, getOwner()), damage);
        }
        discard();
    }

    private void explode(Vec3 center) {
        if (!(level() instanceof ServerLevel serverLevel)) {
            return;
        }
        AABB area = new AABB(center, center).inflate(areaRadius);
        for (LivingEntity target : serverLevel.getEntitiesOfClass(LivingEntity.class, area,
                entity -> entity.isAlive() && !(entity instanceof Player) && !(entity instanceof NpcEntity)
                        && entity.distanceToSqr(center) <= areaRadius * areaRadius)) {
            target.hurt(damageSources().indirectMagic(this, getOwner()), damage);
        }
        serverLevel.sendParticles(ParticleTypes.EXPLOSION, center.x, center.y, center.z, 1, 0, 0, 0, 0);
        serverLevel.sendParticles(ParticleTypes.DRAGON_BREATH, center.x, center.y, center.z, 40,
                areaRadius / 2, areaRadius / 3, areaRadius / 2, 0.02);
        serverLevel.playSound(null, center.x, center.y, center.z, SoundEvents.GENERIC_EXPLODE,
                SoundSource.PLAYERS, 0.6F, 1.4F);
    }

    /** Projéteis são efêmeros: não são salvos no mundo. */
    @Override
    public boolean shouldBeSaved() {
        return false;
    }
}
