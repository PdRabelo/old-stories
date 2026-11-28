package com.oldstories.mob.ability;

import java.util.ArrayList;
import java.util.List;
import java.util.Optional;

import com.mojang.serialization.Codec;
import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import com.oldstories.entity.RpgMob;

import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.phys.Vec3;

/**
 * Grito de Guerra: o mob ruge e dá Força aos aliados próximos (incluindo ele mesmo).
 * Só é usado se houver pelo menos um aliado por perto. Incentiva matar o chefe primeiro
 * ou afastar os capangas dele.
 */
public record WarCryAbility(int cooldownSeconds, int windupTicks, Optional<String> anim, int animLength,
                            float radius, int durationSeconds, int amplifier) implements MobAbility {

    public static final String TYPE = "war_cry";
    public static final MapCodec<WarCryAbility> CODEC = RecordCodecBuilder.mapCodec(instance -> instance.group(
            Codec.INT.optionalFieldOf("cooldown_seconds", 20).forGetter(WarCryAbility::cooldownSeconds),
            Codec.INT.optionalFieldOf("windup_ticks", 15).forGetter(WarCryAbility::windupTicks),
            Codec.STRING.optionalFieldOf("anim").forGetter(WarCryAbility::anim),
            Codec.INT.optionalFieldOf("anim_ticks", 0).forGetter(WarCryAbility::animLength),
            Codec.FLOAT.optionalFieldOf("radius", 10F).forGetter(WarCryAbility::radius),
            Codec.INT.optionalFieldOf("duration_seconds", 8).forGetter(WarCryAbility::durationSeconds),
            Codec.INT.optionalFieldOf("amplifier", 0).forGetter(WarCryAbility::amplifier)
    ).apply(instance, WarCryAbility::new));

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
        return mob.distanceToSqr(target) <= 16 * 16 && !allies(mob).isEmpty();
    }

    private List<RpgMob> allies(RpgMob mob) {
        return mob.level().getEntitiesOfClass(RpgMob.class, mob.getBoundingBox().inflate(radius),
                ally -> ally != mob && ally.isAlive());
    }

    @Override
    public void onStart(RpgMob mob, Vec3 origin) {
        mob.level().playSound(null, origin.x, origin.y, origin.z, SoundEvents.PILLAGER_CELEBRATE,
                SoundSource.HOSTILE, 1.0F, 0.7F);
    }

    @Override
    public void execute(RpgMob mob, LivingEntity target, Vec3 origin) {
        if (!(mob.level() instanceof ServerLevel level)) {
            return;
        }
        List<RpgMob> buffed = new ArrayList<>(allies(mob));
        buffed.add(mob);
        for (RpgMob ally : buffed) {
            ally.addEffect(new MobEffectInstance(MobEffects.DAMAGE_BOOST, durationSeconds * 20, amplifier));
            level.sendParticles(ParticleTypes.ANGRY_VILLAGER, ally.getX(), ally.getY() + ally.getBbHeight() + 0.3,
                    ally.getZ(), 3, 0.3, 0.2, 0.3, 0);
        }
        level.playSound(null, origin.x, origin.y, origin.z, SoundEvents.EVOKER_PREPARE_ATTACK, SoundSource.HOSTILE,
                1.0F, 0.6F);
    }
}
