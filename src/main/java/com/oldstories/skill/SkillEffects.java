package com.oldstories.skill;

import com.mojang.serialization.Codec;
import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import com.oldstories.data.TypedRegistry;
import com.oldstories.entity.SpellProjectile;
import com.oldstories.magic.Tremors;
import com.oldstories.player.PlayerStats;

import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;

/**
 * Tipos de efeito de skill disponíveis no JSON.
 *
 *   Projétil (raio 0 = um alvo; raio > 0 = explode em área):
 *   { "type": "projectile", "element": "water", "damage": { "base": 6, "per_int": 1.2 },
 *     "speed": 1.8, "radius": 0, "wet_ticks": 120 }
 *
 *   Escudo que absorve dano:
 *   { "type": "shield", "amount": { "base": 20, "per_int": 4 }, "duration_ticks": 160 }
 *
 *   Tremor (onda de terra para a frente, com blocos subindo):
 *   { "type": "tremor", "damage": { "base": 10, "per_int": 2 }, "length": 8, "width": 3, "knockup": 0.45 }
 *
 * Combos: dano de água aplica Molhado ("wet_ticks"); dano de terra em alvo molhado vira lamaçal.
 */
public final class SkillEffects {
    private SkillEffects() {}

    public static final TypedRegistry<SkillEffect> REGISTRY = new TypedRegistry<>("Efeito de skill", SkillEffect::type);

    public record Projectile(Element element, Scaling damage, float speed, float radius, int wetTicks)
            implements SkillEffect {
        static final MapCodec<Projectile> CODEC = RecordCodecBuilder.mapCodec(instance -> instance.group(
                Element.CODEC.optionalFieldOf("element", Element.ARCANE).forGetter(Projectile::element),
                Scaling.CODEC.fieldOf("damage").forGetter(Projectile::damage),
                Codec.floatRange(0.1F, 10F).optionalFieldOf("speed", 1.5F).forGetter(Projectile::speed),
                Codec.floatRange(0F, 16F).optionalFieldOf("radius", 0F).forGetter(Projectile::radius),
                Codec.intRange(0, 72_000).optionalFieldOf("wet_ticks", 0).forGetter(Projectile::wetTicks)
        ).apply(instance, Projectile::new));

        @Override
        public String type() {
            return "projectile";
        }

        @Override
        public void execute(ServerPlayer player, PlayerStats stats) {
            SpellProjectile.shoot(player, damage.value(stats), radius, speed, element, wetTicks);
            switch (element) {
                case WATER -> player.level().playSound(null, player.blockPosition(), SoundEvents.BUCKET_EMPTY,
                        SoundSource.PLAYERS, 0.9F, 1.3F);
                case EARTH -> player.level().playSound(null, player.blockPosition(), SoundEvents.STONE_BREAK,
                        SoundSource.PLAYERS, 1.0F, 0.7F);
                default -> player.level().playSound(null, player.blockPosition(),
                        radius > 0 ? SoundEvents.BLAZE_SHOOT : SoundEvents.AMETHYST_BLOCK_CHIME,
                        SoundSource.PLAYERS, 0.9F, radius > 0 ? 0.8F : 1.4F);
            }
        }
    }

    public record Shield(Scaling amount, int durationTicks) implements SkillEffect {
        static final MapCodec<Shield> CODEC = RecordCodecBuilder.mapCodec(instance -> instance.group(
                Scaling.CODEC.fieldOf("amount").forGetter(Shield::amount),
                Codec.intRange(1, 72_000).fieldOf("duration_ticks").forGetter(Shield::durationTicks)
        ).apply(instance, Shield::new));

        @Override
        public String type() {
            return "shield";
        }

        @Override
        public void execute(ServerPlayer player, PlayerStats stats) {
            SkillManager.applyShield(player, amount.value(stats), durationTicks);
            player.level().playSound(null, player.blockPosition(), SoundEvents.ILLUSIONER_CAST_SPELL,
                    SoundSource.PLAYERS, 0.8F, 1.3F);
        }
    }

    public record Tremor(Scaling damage, int length, int width, float knockup) implements SkillEffect {
        static final MapCodec<Tremor> CODEC = RecordCodecBuilder.mapCodec(instance -> instance.group(
                Scaling.CODEC.fieldOf("damage").forGetter(Tremor::damage),
                Codec.intRange(1, 32).optionalFieldOf("length", 8).forGetter(Tremor::length),
                Codec.intRange(1, 9).optionalFieldOf("width", 3).forGetter(Tremor::width),
                Codec.floatRange(0F, 3F).optionalFieldOf("knockup", 0.45F).forGetter(Tremor::knockup)
        ).apply(instance, Tremor::new));

        @Override
        public String type() {
            return "tremor";
        }

        @Override
        public void onCastStart(ServerPlayer player) {
            player.level().playSound(null, player.blockPosition(), SoundEvents.RAVAGER_ROAR,
                    SoundSource.PLAYERS, 0.4F, 1.6F);
        }

        @Override
        public void execute(ServerPlayer player, PlayerStats stats) {
            Tremors.start(player, damage.value(stats), length, width, knockup);
            player.level().playSound(null, player.blockPosition(), SoundEvents.GENERIC_EXPLODE.value(),
                    SoundSource.PLAYERS, 0.5F, 0.6F);
        }
    }

    static {
        REGISTRY.register("projectile", Projectile.CODEC);
        REGISTRY.register("shield", Shield.CODEC);
        REGISTRY.register("tremor", Tremor.CODEC);
    }

    public static final Codec<SkillEffect> CODEC = REGISTRY.codec();
}
