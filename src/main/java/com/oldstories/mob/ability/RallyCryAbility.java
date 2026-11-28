package com.oldstories.mob.ability;

import java.util.Comparator;
import java.util.List;
import java.util.Optional;

import com.mojang.serialization.Codec;
import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import com.oldstories.entity.GeoRpgMob;
import com.oldstories.fx.FxNet;
import com.oldstories.entity.RpgMob;
import com.oldstories.mob.fx.SoundSpec;

import net.minecraft.core.Holder;
import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.effect.MobEffect;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.phys.Vec3;
import org.joml.Vector3f;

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
                              Optional<SoundSpec> sound, Holder<MobEffect> effect, Optional<ResourceLocation> fx,
                              Optional<Link> link) implements MobAbility {

    /** Linha de brasa do líder até cada atendida: partículas a cada "spacing" blocos, da cor "color" (RGB 0..1). */
    public record Link(float spacing, List<Float> color, float scale) {
        public static final Codec<Link> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                Codec.floatRange(0.1F, 4F).optionalFieldOf("spacing", 0.35F).forGetter(Link::spacing),
                Codec.FLOAT.listOf(3, 3).optionalFieldOf("color", List.of(0.94F, 0.5F, 0.2F)).forGetter(Link::color),
                Codec.floatRange(0.1F, 4F).optionalFieldOf("scale", 1.1F).forGetter(Link::scale)
        ).apply(instance, Link::new));
    }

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
            SoundSpec.CODEC.optionalFieldOf("sound").forGetter(RallyCryAbility::sound),
            // Efeito de status do bufe (o "Força" vanilla se omitido) e visual V2 do grito (anel de brasa no impacto).
            BuiltInRegistries.MOB_EFFECT.holderByNameCodec().optionalFieldOf("effect", MobEffects.DAMAGE_BOOST)
                    .forGetter(RallyCryAbility::effect),
            ResourceLocation.CODEC.optionalFieldOf("fx").forGetter(RallyCryAbility::fx),
            Link.CODEC.optionalFieldOf("link").forGetter(RallyCryAbility::link)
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
        mob.addEffect(new MobEffectInstance(effect, durationSeconds * 20, amplifier));
        fx.ifPresent(id -> FxNet.play((ServerLevel) mob.level(), id, origin, Vec3.directionFromRotation(0F, mob.getYRot())));
        for (GeoRpgMob ally : callable(mob)) {
            int delay = answerDelayTicks <= 0 ? 0 : mob.getRandom().nextInt(answerDelayTicks + 1);
            ally.answerRally(player, mob.getUUID(), delay, alertSeconds);
            ally.addEffect(new MobEffectInstance(effect, durationSeconds * 20, amplifier));
            link.ifPresent(l -> drawLink((ServerLevel) mob.level(), mob, ally, l));
        }
    }

    /** O fio de brasa: poeira colorida do peito do líder ao peito da atendida, com uma faísca de vez em quando. */
    private static void drawLink(ServerLevel level, RpgMob from, GeoRpgMob to, Link link) {
        Vec3 a = from.position().add(0, from.getBbHeight() * 0.6, 0);
        Vec3 b = to.position().add(0, to.getBbHeight() * 0.5, 0);
        Vec3 d = b.subtract(a);
        double length = d.length();
        int points = Math.max(2, (int) (length / link.spacing()));
        DustParticleOptions dust = new DustParticleOptions(new Vector3f(link.color().get(0), link.color().get(1),
                link.color().get(2)), link.scale());
        for (int i = 0; i <= points; i++) {
            Vec3 p = a.add(d.scale(i / (double) points));
            level.sendParticles(dust, p.x, p.y, p.z, 1, 0.03, 0.03, 0.03, 0);
            if (i % 3 == 0) {
                level.sendParticles(ParticleTypes.SMALL_FLAME, p.x, p.y, p.z, 1, 0.05, 0.05, 0.05, 0.005);
            }
        }
    }
}
