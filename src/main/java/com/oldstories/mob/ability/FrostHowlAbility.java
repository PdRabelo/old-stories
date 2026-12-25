package com.oldstories.mob.ability;

import java.util.List;
import java.util.Optional;

import com.mojang.serialization.Codec;
import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import com.oldstories.entity.RpgMob;
import com.oldstories.mob.fx.Burst;
import com.oldstories.mob.fx.SoundSpec;

import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;

/**
 * Uivo: o mob joga a cabeça para trás, telegrafa com partículas e solta um grito em volta.
 * Quem está no raio leva dano e os efeitos listados no JSON (lentidão, fome, fraqueza...) e é
 * empurrado para longe. Diferente do {@link GroundSlamAbility}, não dá para sair do círculo em
 * tempo: é um castigo por ficar perto, e quem está atrás de parede escapa.
 *
 * Tudo vem do JSON — animação, partículas, sons e efeitos:
 * <pre>
 * { "type": "frost_howl", "anim": "howl", "windup_ticks": 26, "cooldown_seconds": 16,
 *   "radius": 7, "damage": 9, "knockback": 0.9, "trigger_range": 8,
 *   "effects": [ { "id": "minecraft:slowness", "duration": 120, "amplifier": 1 } ],
 *   "particles": [ { "tick": 10, "particle": { "type": "minecraft:snowflake" }, "count": 20 } ],
 *   "hit_particles": [ { "particle": { "type": "minecraft:snowflake" }, "shape": "ring" } ] }
 * </pre>
 */
public record FrostHowlAbility(int cooldownSeconds, int windupTicks, Optional<String> anim, int animLength,
                               float radius, float damage, float knockback, float triggerRange,
                               List<MobEffectInstance> effects, List<Burst> particles,
                               List<Burst> hitParticles, Optional<SoundSpec> sound,
                               Optional<SoundSpec> hitSound) implements MobAbility {

    public static final String TYPE = "frost_howl";
    public static final MapCodec<FrostHowlAbility> CODEC = RecordCodecBuilder.mapCodec(instance -> instance.group(
            Codec.INT.optionalFieldOf("cooldown_seconds", 16).forGetter(FrostHowlAbility::cooldownSeconds),
            Codec.INT.optionalFieldOf("windup_ticks", 25).forGetter(FrostHowlAbility::windupTicks),
            Codec.STRING.optionalFieldOf("anim").forGetter(FrostHowlAbility::anim),
            Codec.INT.optionalFieldOf("anim_ticks", 0).forGetter(FrostHowlAbility::animLength),
            Codec.FLOAT.optionalFieldOf("radius", 6F).forGetter(FrostHowlAbility::radius),
            Codec.FLOAT.fieldOf("damage").forGetter(FrostHowlAbility::damage),
            Codec.FLOAT.optionalFieldOf("knockback", 0.8F).forGetter(FrostHowlAbility::knockback),
            Codec.FLOAT.optionalFieldOf("trigger_range", 8F).forGetter(FrostHowlAbility::triggerRange),
            MobEffectInstance.CODEC.listOf().optionalFieldOf("effects", List.of()).forGetter(FrostHowlAbility::effects),
            Burst.CODEC.listOf().optionalFieldOf("particles", List.of()).forGetter(FrostHowlAbility::particles),
            Burst.CODEC.listOf().optionalFieldOf("hit_particles", List.of())
                    .forGetter(FrostHowlAbility::hitParticles),
            SoundSpec.CODEC.optionalFieldOf("sound").forGetter(FrostHowlAbility::sound),
            SoundSpec.CODEC.optionalFieldOf("hit_sound").forGetter(FrostHowlAbility::hitSound)
    ).apply(instance, FrostHowlAbility::new));

    /** Altura máxima de diferença para ser atingido (quem está muito acima ou abaixo escapa). */
    private static final double MAX_HEIGHT_DIFFERENCE = 3.0;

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
        sound.ifPresent(spec -> spec.play(mob.level(), mob));
    }

    @Override
    public void tickWindup(RpgMob mob, int tick, Vec3 origin) {
        if (mob.level() instanceof ServerLevel level) {
            Burst.emitAt(particles, tick, level, mob, mob.getTarget());
        }
    }

    @Override
    public void execute(RpgMob mob, LivingEntity target, Vec3 origin) {
        if (!(mob.level() instanceof ServerLevel level)) {
            return;
        }
        hitSound.ifPresent(spec -> spec.play(level, mob));
        for (Burst burst : hitParticles) {
            burst.emit(level, mob, target);
        }
        AABB area = new AABB(origin, origin).inflate(radius, MAX_HEIGHT_DIFFERENCE, radius);
        for (Player player : level.getEntitiesOfClass(Player.class, area)) {
            if (player.isCreative() || player.isSpectator()) {
                continue;
            }
            double dx = player.getX() - origin.x;
            double dz = player.getZ() - origin.z;
            if (dx * dx + dz * dz > radius * radius || !mob.hasLineOfSight(player)) {
                continue;
            }
            if (!player.hurt(mob.damageSources().mobAttack(mob), damage)) {
                continue;
            }
            for (MobEffectInstance effect : effects) {
                player.addEffect(new MobEffectInstance(effect));
            }
            if (knockback > 0) {
                player.knockback(knockback, origin.x - player.getX(), origin.z - player.getZ());
                player.hurtMarked = true;
            }
        }
    }
}
