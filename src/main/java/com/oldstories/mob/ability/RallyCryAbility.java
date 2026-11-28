package com.oldstories.mob.ability;

import java.util.Comparator;
import java.util.List;
import java.util.Optional;

import com.mojang.serialization.Codec;
import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import com.oldstories.entity.GeoRpgMob;
import com.oldstories.entity.RpgMob;
import com.oldstories.mob.fx.SoundSpec;

import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.phys.Vec3;

/**
 * Grito de chamada: o líder de uma família ruge e chama os mobs da MESMA família ("model.family") que estão por
 * perto e fora de luta para atacar o jogador. Estátuas dormentes acordam (cada uma depois de um atraso
 * aleatório, para não acordarem todas no mesmo tick), quem voltava ao poleiro interrompe a volta, e todos
 * entram em alerta ({@code alert_seconds}, com a coleira "leash_range_alert" do poleiro). Quem atende e o próprio líder
 * ganham Força. Só é usado se houver alguém da família para chamar.
 *
 * "radius" é horizontal e "vertical" a tolerância de altura (torres); "max_answers" limita quantos atendem (os mais
 * próximos), para não acordar um castelo inteiro; "wake_dormant" liga/desliga o despertar das estátuas.
 */
public record RallyCryAbility(int cooldownSeconds, int windupTicks, Optional<String> anim, int animLength,
                              float radius, float vertical, int maxAnswers, int alertSeconds, boolean wakeDormant,
                              int answerDelayTicks, int durationSeconds, int amplifier,
                              Optional<SoundSpec> sound) implements MobAbility {

    public static final String TYPE = "rally_cry";
    public static final MapCodec<RallyCryAbility> CODEC = RecordCodecBuilder.mapCodec(instance -> instance.group(
            Codec.INT.optionalFieldOf("cooldown_seconds", 25).forGetter(RallyCryAbility::cooldownSeconds),
            Codec.INT.optionalFieldOf("windup_ticks", 16).forGetter(RallyCryAbility::windupTicks),
            Codec.STRING.optionalFieldOf("anim").forGetter(RallyCryAbility::anim),
            Codec.INT.optionalFieldOf("anim_ticks", 0).forGetter(RallyCryAbility::animLength),
            Codec.floatRange(1F, 128F).optionalFieldOf("radius", 28F).forGetter(RallyCryAbility::radius),
            Codec.floatRange(1F, 128F).optionalFieldOf("vertical", 24F).forGetter(RallyCryAbility::vertical),
            Codec.intRange(1, 64).optionalFieldOf("max_answers", 6).forGetter(RallyCryAbility::maxAnswers),
            Codec.intRange(1, 600).optionalFieldOf("alert_seconds", 20).forGetter(RallyCryAbility::alertSeconds),
            Codec.BOOL.optionalFieldOf("wake_dormant", true).forGetter(RallyCryAbility::wakeDormant),
            Codec.intRange(0, 200).optionalFieldOf("answer_delay_ticks", 20).forGetter(RallyCryAbility::answerDelayTicks),
            Codec.INT.optionalFieldOf("duration_seconds", 8).forGetter(RallyCryAbility::durationSeconds),
            Codec.INT.optionalFieldOf("amplifier", 0).forGetter(RallyCryAbility::amplifier),
            SoundSpec.CODEC.optionalFieldOf("sound").forGetter(RallyCryAbility::sound)
    ).apply(instance, RallyCryAbility::new));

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
        return target instanceof Player && mob.distanceToSqr(target) <= 24 * 24 && !callable(mob).isEmpty();
    }

    /** Os da família ao alcance e fora de luta, do mais perto ao mais longe, até "max_answers". */
    private List<GeoRpgMob> callable(RpgMob mob) {
        String family = mob.getFamily();
        if (family == null) {
            return List.of();
        }
        return mob.level().getEntitiesOfClass(GeoRpgMob.class, mob.getBoundingBox().inflate(radius, vertical, radius),
                        other -> other != mob && family.equals(other.getFamily()) && other.isIdleForRally()
                                && (wakeDormant || !other.isDormant())
                                && Math.abs(other.getY() - mob.getY()) <= vertical
                                && other.distanceToSqr(mob.getX(), other.getY(), mob.getZ()) <= (double) radius * radius)
                .stream().sorted(Comparator.comparingDouble(o -> mob.distanceToSqr(o))).limit(maxAnswers).toList();
    }

    @Override
    public void onStart(RpgMob mob, Vec3 origin) {
        sound.ifPresent(spec -> spec.play(mob.level(), mob));
    }

    @Override
    public void execute(RpgMob mob, LivingEntity target, Vec3 origin) {
        if (!(target instanceof Player player) || mob.level().isClientSide) {
            return;
        }
        mob.addEffect(new MobEffectInstance(MobEffects.DAMAGE_BOOST, durationSeconds * 20, amplifier));
        for (GeoRpgMob ally : callable(mob)) {
            int delay = answerDelayTicks <= 0 ? 0 : mob.getRandom().nextInt(answerDelayTicks + 1);
            ally.answerRally(player, mob.getUUID(), delay, alertSeconds);
            ally.addEffect(new MobEffectInstance(MobEffects.DAMAGE_BOOST, durationSeconds * 20, amplifier));
        }
    }
}
