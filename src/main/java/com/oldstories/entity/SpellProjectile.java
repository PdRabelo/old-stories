package com.oldstories.entity;

import com.oldstories.magic.Elements;
import com.oldstories.registry.ModEntities;
import com.oldstories.skill.Element;

import net.minecraft.core.particles.BlockParticleOption;
import net.minecraft.core.particles.ParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.decoration.ArmorStand;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.entity.projectile.ThrowableProjectile;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.EntityHitResult;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;

/**
 * Projétil mágico sem gravidade. Com raio zero acerta um alvo; com raio maior que zero explode em área.
 * O elemento decide o visual e os combos (água molha; terra em alvo molhado vira lamaçal).
 * Não tem modelo: o visual vem de partículas enviadas pelo servidor.
 * Não acerta jogadores (PvP ainda em aberto no design) nem NPCs; a área não acerta suportes de armadura.
 */
public class SpellProjectile extends ThrowableProjectile {
    private static final int MAX_LIFETIME_TICKS = 40;
    private static final ParticleOptions EARTH_DUST =
            new BlockParticleOption(ParticleTypes.BLOCK, Blocks.COARSE_DIRT.defaultBlockState());

    private float damage;
    private float areaRadius;
    private Element element = Element.ARCANE;
    private int wetTicks;

    public SpellProjectile(EntityType<? extends SpellProjectile> type, Level level) {
        super(type, level);
    }

    private SpellProjectile(LivingEntity shooter, Level level) {
        super(ModEntities.SPELL_PROJECTILE.get(), shooter, level);
    }

    public static void shoot(LivingEntity shooter, float damage, float areaRadius, float speed, Element element,
                             int wetTicks) {
        SpellProjectile projectile = new SpellProjectile(shooter, shooter.level());
        projectile.damage = damage;
        projectile.areaRadius = areaRadius;
        projectile.element = element;
        projectile.wetTicks = wetTicks;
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
            trail(serverLevel);
            if (tickCount > MAX_LIFETIME_TICKS) {
                if (areaRadius > 0) {
                    explode(position());
                }
                discard();
            }
        }
    }

    private void trail(ServerLevel level) {
        switch (element) {
            case WATER -> {
                level.sendParticles(ParticleTypes.SPLASH, getX(), getY(), getZ(), 4, 0.08, 0.08, 0.08, 0.0);
                level.sendParticles(ParticleTypes.DRIPPING_WATER, getX(), getY(), getZ(), 1, 0.05, 0.05, 0.05, 0.0);
            }
            case EARTH -> level.sendParticles(EARTH_DUST, getX(), getY(), getZ(), 3, 0.08, 0.08, 0.08, 0.0);
            default -> level.sendParticles(areaRadius > 0 ? ParticleTypes.DRAGON_BREATH : ParticleTypes.WITCH,
                    getX(), getY(), getZ(), areaRadius > 0 ? 6 : 2, 0.05, 0.05, 0.05, 0.0);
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
        } else {
            if (result instanceof EntityHitResult entityHit) {
                hit(entityHit.getEntity());
            }
            impact(result.getLocation());
        }
        discard();
    }

    private void hit(Entity target) {
        boolean hurt = target.hurt(damageSources().indirectMagic(this, getOwner()), damage);
        // Mesmo se o golpe matou, o combo acontece (o lamaçal fica no chão para os outros).
        if (hurt && target instanceof LivingEntity living) {
            Elements.onHit(living, element, wetTicks);
        }
    }

    /** Efeito visual do impacto de projéteis de alvo único. */
    private void impact(Vec3 at) {
        if (!(level() instanceof ServerLevel serverLevel)) {
            return;
        }
        switch (element) {
            case WATER -> {
                serverLevel.sendParticles(ParticleTypes.SPLASH, at.x, at.y, at.z, 20, 0.3, 0.3, 0.3, 0.1);
                serverLevel.playSound(null, at.x, at.y, at.z, SoundEvents.GENERIC_SPLASH, SoundSource.PLAYERS, 0.5F, 1.4F);
            }
            case EARTH -> {
                serverLevel.sendParticles(EARTH_DUST, at.x, at.y, at.z, 16, 0.25, 0.25, 0.25, 0.1);
                serverLevel.playSound(null, at.x, at.y, at.z, SoundEvents.GRAVEL_BREAK, SoundSource.PLAYERS, 0.8F, 0.8F);
            }
            default -> {
            }
        }
    }

    private void explode(Vec3 center) {
        if (!(level() instanceof ServerLevel serverLevel)) {
            return;
        }
        AABB area = new AABB(center, center).inflate(areaRadius);
        for (LivingEntity target : serverLevel.getEntitiesOfClass(LivingEntity.class, area,
                entity -> entity.isAlive() && !(entity instanceof Player) && !(entity instanceof NpcEntity)
                        && !(entity instanceof ArmorStand)
                        && entity.distanceToSqr(center) <= areaRadius * areaRadius)) {
            hit(target);
        }
        ParticleOptions burst = switch (element) {
            case WATER -> ParticleTypes.SPLASH;
            case EARTH -> EARTH_DUST;
            default -> ParticleTypes.DRAGON_BREATH;
        };
        serverLevel.sendParticles(ParticleTypes.EXPLOSION, center.x, center.y, center.z, 1, 0, 0, 0, 0);
        serverLevel.sendParticles(burst, center.x, center.y, center.z, 40,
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
