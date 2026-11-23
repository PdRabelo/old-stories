package com.oldstories.mob.ability;

import org.joml.Vector3f;

import com.mojang.serialization.Codec;
import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import com.oldstories.entity.RpgMob;

import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;

/**
 * Golpe em área telegrafado ("Golpe Devastador").
 * Durante a preparação, um círculo vermelho marca o chão e um anel interno cresce até a borda:
 * quando ele chega na borda, o golpe sai. Quem está dentro do círculo leva dano e é empurrado.
 * Dá para escapar saindo do círculo ou esquivando no momento certo.
 */
public record GroundSlamAbility(int cooldownSeconds, int windupTicks, float radius, float damage,
                                float knockback, float triggerRange) implements MobAbility {

    public static final String TYPE = "ground_slam";
    public static final MapCodec<GroundSlamAbility> CODEC = RecordCodecBuilder.mapCodec(instance -> instance.group(
            Codec.INT.optionalFieldOf("cooldown_seconds", 8).forGetter(GroundSlamAbility::cooldownSeconds),
            Codec.INT.optionalFieldOf("windup_ticks", 30).forGetter(GroundSlamAbility::windupTicks),
            Codec.FLOAT.optionalFieldOf("radius", 4F).forGetter(GroundSlamAbility::radius),
            Codec.FLOAT.fieldOf("damage").forGetter(GroundSlamAbility::damage),
            Codec.FLOAT.optionalFieldOf("knockback", 1.2F).forGetter(GroundSlamAbility::knockback),
            Codec.FLOAT.optionalFieldOf("trigger_range", 5F).forGetter(GroundSlamAbility::triggerRange)
    ).apply(instance, GroundSlamAbility::new));

    private static final DustParticleOptions EDGE = new DustParticleOptions(new Vector3f(1.0F, 0.1F, 0.1F), 1.4F);
    private static final DustParticleOptions FILL = new DustParticleOptions(new Vector3f(1.0F, 0.55F, 0.1F), 1.0F);
    /** Altura máxima de diferença para ser atingido (quem está muito acima ou abaixo escapa). */
    private static final double MAX_HEIGHT_DIFFERENCE = 2.5;

    @Override
    public String type() {
        return TYPE;
    }

    @Override
    public int cooldownTicks() {
        return cooldownSeconds * 20;
    }

    @Override
    public boolean canStart(RpgMob mob, LivingEntity target) {
        return mob.distanceToSqr(target) <= triggerRange * triggerRange;
    }

    @Override
    public void onStart(RpgMob mob, Vec3 origin) {
        mob.level().playSound(null, origin.x, origin.y, origin.z, SoundEvents.RAVAGER_ROAR, SoundSource.HOSTILE,
                0.7F, 1.3F);
    }

    @Override
    public void tickWindup(RpgMob mob, int tick, Vec3 origin) {
        if (!(mob.level() instanceof ServerLevel level) || tick % 2 != 0) {
            return;
        }
        float progress = Math.min(1F, tick / (float) windupTicks);
        ring(level, origin, radius, EDGE);
        ring(level, origin, Math.max(0.3F, radius * progress), FILL);
    }

    private static void ring(ServerLevel level, Vec3 center, float radius, DustParticleOptions particle) {
        int points = Math.max(12, (int) (radius * 10));
        for (int i = 0; i < points; i++) {
            double angle = 2 * Math.PI * i / points;
            level.sendParticles(particle, center.x + Math.cos(angle) * radius, center.y + 0.15,
                    center.z + Math.sin(angle) * radius, 1, 0, 0, 0, 0);
        }
    }

    @Override
    public void execute(RpgMob mob, LivingEntity target, Vec3 origin) {
        if (!(mob.level() instanceof ServerLevel level)) {
            return;
        }
        mob.swing(InteractionHand.MAIN_HAND);
        AABB area = new AABB(origin, origin).inflate(radius, MAX_HEIGHT_DIFFERENCE, radius);
        for (Player player : level.getEntitiesOfClass(Player.class, area)) {
            if (player.isCreative() || player.isSpectator()) {
                continue;
            }
            double dx = player.getX() - origin.x;
            double dz = player.getZ() - origin.z;
            if (dx * dx + dz * dz > radius * radius) {
                continue;
            }
            // Parede entre o mob e o jogador protege do golpe.
            if (!mob.hasLineOfSight(player)) {
                continue;
            }
            if (player.hurt(mob.damageSources().mobAttack(mob), damage)) {
                player.knockback(knockback, origin.x - player.getX(), origin.z - player.getZ());
                player.hurtMarked = true;
            }
        }
        level.sendParticles(ParticleTypes.EXPLOSION, origin.x, origin.y + 0.5, origin.z, 3, radius / 3, 0.2,
                radius / 3, 0);
        level.sendParticles(ParticleTypes.CAMPFIRE_COSY_SMOKE, origin.x, origin.y + 0.2, origin.z, 20, radius / 2,
                0.1, radius / 2, 0.02);
        level.playSound(null, origin.x, origin.y, origin.z, SoundEvents.GENERIC_EXPLODE, SoundSource.HOSTILE,
                0.8F, 0.7F);
        level.playSound(null, origin.x, origin.y, origin.z, SoundEvents.ANVIL_LAND, SoundSource.HOSTILE, 0.6F, 0.6F);
    }
}
