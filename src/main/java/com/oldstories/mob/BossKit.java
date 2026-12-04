package com.oldstories.mob;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.Optional;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import com.oldstories.mob.fx.Burst;
import com.oldstories.mob.fx.SoundSpec;

import net.minecraft.core.particles.ParticleOptions;
import net.minecraft.core.particles.ParticleTypes;

/**
 * Kit de chefe ("boss" dentro de "model"), primeiro usado pelo Campeão Caído (art/forge/fichas/fallen_champion.md).
 * Tudo aqui é opcional; um mob comum não tem o bloco.
 * <ul>
 * <li>translucent: ossos cujo nome começa com "bone_prefix" (e os filhos deles) são desenhados translúcidos, com
 *     "alpha" (a sombra do campeão).</li>
 * <li>duel: IA de duelista no chão ({@link Duel}).</li>
 * <li>phases: várias fases em sequência ({@link Phase}); substitui "model.phases". O controlador de fase toca
 *     "phase1", depois "phase_break2" e "phase2", "phase_break3" e "phase3"...</li>
 * <li>moves: extras por golpe, pela "anim" do ataque ({@link Move}): passo-relâmpago, corte em linha, marca no
 *     chão e sons marcados.</li>
 * </ul>
 * Campos que ainda não têm Java (projéteis, fendas, guarda, pilares, sombra solta, falas, trilha, fim
 * ajoelhado) ficam no JSON e são ignorados até existirem.
 */
public record BossKit(Optional<Translucent> translucent, Optional<Duel> duel, List<Phase> phases,
                      Map<String, Move> moves) {

    public static final Codec<BossKit> CODEC = RecordCodecBuilder.create(instance -> instance.group(
            Translucent.CODEC.optionalFieldOf("translucent").forGetter(BossKit::translucent),
            Duel.CODEC.optionalFieldOf("duel").forGetter(BossKit::duel),
            Phase.CODEC.listOf().optionalFieldOf("phases", List.of()).forGetter(BossKit::phases),
            Codec.unboundedMap(Codec.STRING, Move.CODEC).optionalFieldOf("moves", Map.of()).forGetter(BossKit::moves)
    ).apply(instance, BossKit::new));

    public record Translucent(String bonePrefix, float alpha) {
        public static final Codec<Translucent> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                Codec.STRING.fieldOf("bone_prefix").forGetter(Translucent::bonePrefix),
                Codec.floatRange(0.05F, 1F).optionalFieldOf("alpha", 0.55F).forGetter(Translucent::alpha)
        ).apply(instance, Translucent::new));

        public String encode() {
            return bonePrefix + "|" + alpha;
        }
    }

    /**
     * Duelista: fora do golpe, mantém de "min_distance" a "max_distance" blocos do alvo andando de lado ("strafe_left",
     * "strafe_right", a "strafe_speed" da velocidade), trocando de lado a cada "strafe_ticks_min".."max". Quando a
     * recarga acaba, escolhe o golpe e fecha a distância até ele alcançar. Se apanha "backstep_after_hits" vezes em
     * "backstep_window_ticks", salta para trás ("backstep_anim", empurrão "backstep_push"), com recarga própria.
     */
    public record Duel(float minDistance, float maxDistance, float strafeSpeed, int strafeTicksMin, int strafeTicksMax,
                       String strafeLeft, String strafeRight, String backstepAnim, int backstepTicks,
                       float backstepPush, int backstepAfterHits, int backstepWindowTicks, int backstepCooldownTicks) {
        public static final Codec<Duel> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                Codec.floatRange(0F, 32F).optionalFieldOf("min_distance", 3F).forGetter(Duel::minDistance),
                Codec.floatRange(0F, 32F).optionalFieldOf("max_distance", 5F).forGetter(Duel::maxDistance),
                Codec.floatRange(0.05F, 3F).optionalFieldOf("strafe_speed", 0.75F).forGetter(Duel::strafeSpeed),
                Codec.intRange(1, 400).optionalFieldOf("strafe_ticks_min", 25).forGetter(Duel::strafeTicksMin),
                Codec.intRange(1, 400).optionalFieldOf("strafe_ticks_max", 60).forGetter(Duel::strafeTicksMax),
                Codec.STRING.optionalFieldOf("strafe_left", "strafe_l").forGetter(Duel::strafeLeft),
                Codec.STRING.optionalFieldOf("strafe_right", "strafe_r").forGetter(Duel::strafeRight),
                Codec.STRING.optionalFieldOf("backstep_anim", "backstep").forGetter(Duel::backstepAnim),
                Codec.intRange(1, 100).optionalFieldOf("backstep_ticks", 10).forGetter(Duel::backstepTicks),
                Codec.floatRange(0F, 3F).optionalFieldOf("backstep_push", 0.7F).forGetter(Duel::backstepPush),
                Codec.intRange(1, 20).optionalFieldOf("backstep_after_hits", 2).forGetter(Duel::backstepAfterHits),
                Codec.intRange(1, 400).optionalFieldOf("backstep_window_ticks", 40).forGetter(Duel::backstepWindowTicks),
                Codec.intRange(0, 2000).optionalFieldOf("backstep_cooldown_ticks", 60)
                        .forGetter(Duel::backstepCooldownTicks)
        ).apply(instance, Duel::new));
    }

    /**
     * Uma fase: os mesmos campos de {@link MobPhases} (limiar, transição, textura, golpes que entram e saem, estouro)
     * e mais: "idle_anim" (a guarda parada desta fase em diante), "damage_mul" (multiplica o dano dos golpes) e
     * "restore_attacks" (golpes aposentados numa fase anterior que voltam nesta).
     */
    public record Phase(MobPhases base, Optional<String> idleAnim, float damageMul, List<String> restoreAttacks) {
        public static final Codec<Phase> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                MobPhases.MAP_CODEC.forGetter(Phase::base),
                Codec.STRING.optionalFieldOf("idle_anim").forGetter(Phase::idleAnim),
                Codec.floatRange(0.1F, 5F).optionalFieldOf("damage_mul", 1F).forGetter(Phase::damageMul),
                Codec.STRING.listOf().optionalFieldOf("restore_attacks", List.of()).forGetter(Phase::restoreAttacks)
        ).apply(instance, Phase::new));
    }

    /**
     * Extras de um golpe. "dash" (um) ou "dashes" (vários, em ordem) são passos-relâmpago ({@link Dash});
     * "line_hits" ferem ao longo da linha que um passo deixou, num tick posterior (o corte atrasado);
     * "line_marker" desenha a linha no chão antes (telegrafia); "sounds" tocam nos ticks deles.
     */
    public record Move(Optional<Dash> dash, List<Dash> dashes, List<LineHit> lineHits, Optional<LineMarker> lineMarker,
                       List<TimedSound> sounds) {
        public static final Codec<Move> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                Dash.CODEC.optionalFieldOf("dash").forGetter(Move::dash),
                Dash.CODEC.listOf().optionalFieldOf("dashes", List.of()).forGetter(Move::dashes),
                LineHit.CODEC.listOf().optionalFieldOf("line_hits", List.of()).forGetter(Move::lineHits),
                LineMarker.CODEC.optionalFieldOf("line_marker").forGetter(Move::lineMarker),
                TimedSound.CODEC.listOf().optionalFieldOf("sounds", List.of()).forGetter(Move::sounds)
        ).apply(instance, Move::new));

        /** "dash" e "dashes" juntos, na ordem. */
        public List<Dash> allDashes() {
            List<Dash> out = new ArrayList<>();
            dash.ifPresent(out::add);
            out.addAll(dashes);
            return out;
        }
    }

    /**
     * Passo-relâmpago: em "lock_tick" o destino trava (através do alvo, "overshoot" blocos além dele, no máximo
     * "distance" blocos de onde o mob está); de "start_tick" a "end_tick" o mob vai em linha reta até lá (para antes
     * de parede). "cross": o segundo passo de uma cruz (só muda a telemetria; a mira é a mesma).
     */
    public record Dash(int lockTick, int startTick, int endTick, float distance, float overshoot, boolean cross) {
        public static final Codec<Dash> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                Codec.intRange(0, 400).fieldOf("lock_tick").forGetter(Dash::lockTick),
                Codec.intRange(0, 400).fieldOf("start_tick").forGetter(Dash::startTick),
                Codec.intRange(1, 400).fieldOf("end_tick").forGetter(Dash::endTick),
                Codec.floatRange(0.5F, 32F).optionalFieldOf("distance", 9F).forGetter(Dash::distance),
                Codec.floatRange(0F, 8F).optionalFieldOf("overshoot", 2F).forGetter(Dash::overshoot),
                Codec.BOOL.optionalFieldOf("cross", false).forGetter(Dash::cross)
        ).apply(instance, Dash::new));
    }

    /**
     * Dano ao longo da linha do passo "dash" (índice), em "tick": todo jogador a até "width"/2 da linha (mais a
     * metade da largura dele) leva "damage" × o dano do mob e um empurrão para fora da linha.
     */
    public record LineHit(int tick, int dash, float width, float damage, float knockback, Optional<SoundSpec> sound,
                          List<Burst> particles) {
        public static final Codec<LineHit> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                Codec.intRange(0, 400).fieldOf("tick").forGetter(LineHit::tick),
                Codec.intRange(0, 8).optionalFieldOf("dash", 0).forGetter(LineHit::dash),
                Codec.floatRange(0.1F, 8F).optionalFieldOf("width", 0.8F).forGetter(LineHit::width),
                Codec.floatRange(0F, 10F).optionalFieldOf("damage", 1F).forGetter(LineHit::damage),
                Codec.floatRange(0F, 5F).optionalFieldOf("knockback", 0.3F).forGetter(LineHit::knockback),
                SoundSpec.CODEC.optionalFieldOf("sound").forGetter(LineHit::sound),
                Burst.CODEC.listOf().optionalFieldOf("particles", List.of()).forGetter(LineHit::particles)
        ).apply(instance, LineHit::new));
    }

    /**
     * A linha no chão, de "from_tick" a "to_tick": partículas a cada "spacing" blocos, renovadas a cada "every_ticks".
     * Antes do "lock_tick" do passo a linha segue o alvo; depois fica onde travou. Com vários passos, desenha todos os
     * que já travaram.
     */
    public record LineMarker(int fromTick, int toTick, ParticleOptions particle, float spacing, int everyTicks) {
        public static final Codec<LineMarker> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                Codec.intRange(0, 400).fieldOf("from_tick").forGetter(LineMarker::fromTick),
                Codec.intRange(0, 400).fieldOf("to_tick").forGetter(LineMarker::toTick),
                ParticleTypes.CODEC.fieldOf("particle").forGetter(LineMarker::particle),
                Codec.floatRange(0.1F, 4F).optionalFieldOf("spacing", 0.5F).forGetter(LineMarker::spacing),
                Codec.intRange(1, 40).optionalFieldOf("every_ticks", 2).forGetter(LineMarker::everyTicks)
        ).apply(instance, LineMarker::new));
    }

    /** Um som num tick do golpe: {@code {"tick": 12, "sound": "...", "volume": 1, "pitch": 1}}. */
    public record TimedSound(int tick, SoundSpec sound) {
        public static final Codec<TimedSound> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                Codec.intRange(0, 400).fieldOf("tick").forGetter(TimedSound::tick),
                SoundSpec.MAP_CODEC.forGetter(TimedSound::sound)
        ).apply(instance, TimedSound::new));
    }
}
