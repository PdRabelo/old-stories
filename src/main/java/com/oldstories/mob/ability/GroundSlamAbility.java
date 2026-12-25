package com.oldstories.mob.ability;

import java.util.List;
import java.util.Optional;

import org.joml.Vector3f;

import com.mojang.serialization.Codec;
import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import com.oldstories.entity.GeoRpgMob;
import com.oldstories.entity.RpgMob;
import com.oldstories.fx.FxNet;
import com.oldstories.mob.fx.Burst;
import com.oldstories.mob.fx.SoundSpec;

import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.InteractionHand;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;

/**
 * Golpe em área telegrafado ("Golpe Devastador").
 * Durante a preparação, um círculo marca o chão e um anel interno cresce até a borda:
 * quando ele chega na borda, o golpe sai. Quem está dentro do círculo leva dano e é empurrado.
 * Dá para escapar saindo do círculo ou esquivando no momento certo.
 *
 * O JSON pode trocar a cor do círculo ("edge_color" e "fill_color", RGB de 0 a 1), a animação do
 * mob ("anim"), os sons e as partículas do impacto ("hit_particles"), para o golpe combinar com a
 * criatura; sem esses campos vale o padrão quente (vermelho e laranja, rugido e explosão). "hit_sounds" toca mais
 * sons junto com "hit_sound" (impacto em camadas) e "fx" (id de um efeito V2, assets/oldstories/fx/&lt;id&gt;.json, feito
 * na forja de efeitos) toca no ponto do impacto, virado para onde o mob olha: é por ele que o chão levanta (camada
 * ground_wave no modo anel, que desenha o bloco de verdade). Não existe mais o "shockwave" de blocos falsos.
 *
 * Mob voador (model.flight): o círculo marca o chão sob o alvo, o mob sobe {@link #FLY_ALTITUDE} blocos, paira
 * sobre o ponto e mergulha nos últimos {@link #DIVE_TICKS} ticks da preparação, batendo no chão no impacto.
 */
public record GroundSlamAbility(int cooldownSeconds, int windupTicks, Optional<String> anim, int animLength,
                                float radius, float damage, float knockback, float triggerRange,
                                Vec3 edgeColor, Vec3 fillColor, List<Burst> hitParticles,
                                Optional<SoundSpec> sound, Optional<SoundSpec> hitSound, List<SoundSpec> hitSounds,
                                Optional<ResourceLocation> fx) implements MobAbility {

    public static final String TYPE = "ground_slam";
    public static final MapCodec<GroundSlamAbility> CODEC = RecordCodecBuilder.mapCodec(instance -> instance.group(
            Codec.INT.optionalFieldOf("cooldown_seconds", 8).forGetter(GroundSlamAbility::cooldownSeconds),
            Codec.INT.optionalFieldOf("windup_ticks", 30).forGetter(GroundSlamAbility::windupTicks),
            Codec.STRING.optionalFieldOf("anim").forGetter(GroundSlamAbility::anim),
            Codec.INT.optionalFieldOf("anim_ticks", 0).forGetter(GroundSlamAbility::animLength),
            Codec.FLOAT.optionalFieldOf("radius", 4F).forGetter(GroundSlamAbility::radius),
            Codec.FLOAT.fieldOf("damage").forGetter(GroundSlamAbility::damage),
            Codec.FLOAT.optionalFieldOf("knockback", 1.2F).forGetter(GroundSlamAbility::knockback),
            Codec.FLOAT.optionalFieldOf("trigger_range", 5F).forGetter(GroundSlamAbility::triggerRange),
            Vec3.CODEC.optionalFieldOf("edge_color", new Vec3(1.0, 0.1, 0.1)).forGetter(GroundSlamAbility::edgeColor),
            Vec3.CODEC.optionalFieldOf("fill_color", new Vec3(1.0, 0.55, 0.1)).forGetter(GroundSlamAbility::fillColor),
            Burst.CODEC.listOf().optionalFieldOf("hit_particles", List.of())
                    .forGetter(GroundSlamAbility::hitParticles),
            SoundSpec.CODEC.optionalFieldOf("sound").forGetter(GroundSlamAbility::sound),
            SoundSpec.CODEC.optionalFieldOf("hit_sound").forGetter(GroundSlamAbility::hitSound),
            SoundSpec.CODEC.listOf().optionalFieldOf("hit_sounds", List.of()).forGetter(GroundSlamAbility::hitSounds),
            ResourceLocation.CODEC.optionalFieldOf("fx").forGetter(GroundSlamAbility::fx)
    ).apply(instance, GroundSlamAbility::new));

    /** Altura máxima de diferença para ser atingido (quem está muito acima ou abaixo escapa). */
    private static final double MAX_HEIGHT_DIFFERENCE = 2.5;
    /** Mob voador: altura do pairo antes do mergulho (blocos acima do chão do alvo) e duração do mergulho. */
    private static final double FLY_ALTITUDE = 6.0;
    private static final int DIVE_TICKS = 8;

    private static boolean isFlyer(RpgMob mob) {
        return mob instanceof GeoRpgMob geo && geo.isFlyer();
    }

    /** Voando, o golpe cai no chão sob o alvo (o mob está no ar); no chão, onde o mob está. */
    @Override
    public Vec3 targetOrigin(RpgMob mob, LivingEntity target) {
        if (!isFlyer(mob) || target == null) {
            return mob.position();
        }
        Level level = mob.level();
        BlockPos.MutableBlockPos pos = target.blockPosition().mutable();
        for (int i = 0; i < 24 && pos.getY() >= level.getMinBuildHeight(); i++, pos.move(0, -1, 0)) {
            var shape = level.getBlockState(pos).getCollisionShape(level, pos);
            if (!shape.isEmpty()) {
                return new Vec3(target.getX(), pos.getY() + shape.max(net.minecraft.core.Direction.Axis.Y), target.getZ());
            }
        }
        return target.position();
    }

    /** Sobe, paira sobre o ponto e mergulha. Só o movimento: o gesto é da animação. */
    private void flyWindup(RpgMob mob, int tick, Vec3 origin) {
        Vec3 pos = mob.position();
        double vx = Mth.clamp((origin.x - pos.x) * 0.2, -0.5, 0.5);
        double vz = Mth.clamp((origin.z - pos.z) * 0.2, -0.5, 0.5);
        double vy;
        int diveStart = windupTicks - DIVE_TICKS;
        if (tick < diveStart) {
            vy = Mth.clamp((origin.y + FLY_ALTITUDE - pos.y) * 0.2, -0.4, 0.45);
        } else {
            vy = Math.max(-(0.3 + 0.2 * (tick - diveStart)), origin.y - pos.y);
            vx *= 0.5;
            vz *= 0.5;
        }
        mob.setDeltaMovement(vx, vy, vz);
    }

    @Override
    public boolean hurts() {
        return true;
    }

    @Override
    public String type() {
        return TYPE;
    }

    @Override
    public int cooldownTicks() {
        return cooldownSeconds * 20;
    }

    @Override
    public int animTicks() {
        return animLength > 0 ? animLength : windupTicks + 12;
    }

    @Override
    public boolean canStart(RpgMob mob, LivingEntity target) {
        return mob.distanceToSqr(target) <= triggerRange * triggerRange;
    }

    @Override
    public void onStart(RpgMob mob, Vec3 origin) {
        if (mob instanceof GeoRpgMob geo && geo.isFlyer()) {
            geo.setFlightControlled(true);
        }
        if (sound.isPresent()) {
            sound.get().play(mob.level(), mob);
        } else {
            mob.level().playSound(null, origin.x, origin.y, origin.z, SoundEvents.RAVAGER_ROAR, SoundSource.HOSTILE,
                    0.7F, 1.3F);
        }
    }

    @Override
    public void tickWindup(RpgMob mob, int tick, Vec3 origin) {
        if (isFlyer(mob)) {
            flyWindup(mob, tick, origin);
        }
        if (!(mob.level() instanceof ServerLevel level) || tick % 2 != 0) {
            return;
        }
        float progress = Math.min(1F, tick / (float) windupTicks);
        ring(level, origin, radius, dust(edgeColor, 1.4F));
        ring(level, origin, Math.max(0.3F, radius * progress), dust(fillColor, 1.0F));
    }

    private static DustParticleOptions dust(Vec3 color, float scale) {
        return new DustParticleOptions(new Vector3f((float) color.x, (float) color.y, (float) color.z), scale);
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
        if (mob instanceof GeoRpgMob geo && geo.isFlyer()) {
            geo.setFlightControlled(false);
            mob.setDeltaMovement(Vec3.ZERO);
        }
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
        if (hitParticles.isEmpty()) {
            level.sendParticles(ParticleTypes.EXPLOSION, origin.x, origin.y + 0.5, origin.z, 3, radius / 3, 0.2,
                    radius / 3, 0);
            level.sendParticles(ParticleTypes.CAMPFIRE_COSY_SMOKE, origin.x, origin.y + 0.2, origin.z, 20, radius / 2,
                    0.1, radius / 2, 0.02);
        } else {
            for (Burst burst : hitParticles) {
                burst.emit(level, mob, target);
            }
        }
        if (fx.isPresent()) {
            Vec3 look = mob.getLookAngle();
            Vec3 forward = new Vec3(look.x, 0, look.z);
            FxNet.play(level, fx.get(), origin, forward.lengthSqr() < 1.0E-4 ? new Vec3(0, 0, 1) : forward.normalize());
        }
        for (SoundSpec extra : hitSounds) {
            extra.play(level, mob);
        }
        if (hitSound.isPresent()) {
            hitSound.get().play(level, mob);
        } else if (hitSounds.isEmpty()) {
            level.playSound(null, origin.x, origin.y, origin.z, SoundEvents.GENERIC_EXPLODE, SoundSource.HOSTILE,
                    0.8F, 0.7F);
            level.playSound(null, origin.x, origin.y, origin.z, SoundEvents.ANVIL_LAND, SoundSource.HOSTILE, 0.6F,
                    0.6F);
        }
    }
}
