package com.oldstories.combat.melee;

import java.util.List;
import java.util.Optional;

import com.mojang.serialization.Codec;
import com.mojang.serialization.DataResult;
import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;

import net.minecraft.resources.ResourceLocation;

/**
 * Uma corrida em linha reta com um golpe no fim: o evento {@code dash} das skills (Investida; depois Arrastão e Avanço
 * de Muralha). Quem anda é o corpo ({@link DashMotion}: o cliente, ou o jogador falso do laboratório); o servidor
 * ({@link DashServer}) manda começar, acerta quem está no caminho e dá o golpe quando o corpo avisa que chegou.
 *
 * <ul>
 * <li>{@code delay}: ticks do arranque, parado. {@code speed}: blocos por tick. {@code distance}: blocos (mirando o chão
 * mais perto que isso, para ali).
 * <li>{@code stop}: {@code target} para a {@code gap} blocos do primeiro mob; {@code behind} atravessa o primeiro mob e
 * para {@code behind} blocos depois dele; {@code none} não para em mob.
 * <li>{@code pass_width}: com mais que 0, quem está nessa largura do caminho leva o golpe na passagem (uma vez só).
 * <li>{@code strike_delay}: ticks da parada ao golpe. {@code recover}: ticks depois dele em que só a esquiva sai.
 * <li>{@code trail}: {@code blade} (o rastro da arma no golpe), {@code sound} (só o som dele, na corrida) ou
 * {@code none}.
 * <li>{@code carry}: leva os mobs na frente do corpo ({@link DashCarry.Spec}): largura, porte, golpe na passagem, prensa na
 * parede, bloqueio, sulco. Com ele, a mira no chão não encurta a corrida; use {@code stop: none}.
 * </ul>
 */
public record DashSpec(int delay, float speed, float distance, String stop, float gap, float behind, float passWidth,
                       Optional<ResourceLocation> fxRun, Optional<ResourceLocation> fxStop, SkillAnim runAnim,
                       SkillAnim strikeAnim, int strikeDelay, int recover, String trail, SkillStrike strike,
                       Optional<DashCarry.Spec> carry) {

    public static final List<String> STOPS = List.of("target", "behind", "none");
    public static final List<String> TRAILS = List.of("blade", "sound", "none");

    public static final MapCodec<DashSpec> MAP_CODEC = RecordCodecBuilder.<DashSpec>mapCodec(i -> i.group(
            Codec.intRange(0, 100).optionalFieldOf("delay", 0).forGetter(DashSpec::delay),
            Codec.floatRange(0.1F, 3F).fieldOf("speed").forGetter(DashSpec::speed),
            Codec.floatRange(0.5F, 32F).fieldOf("distance").forGetter(DashSpec::distance),
            Codec.STRING.optionalFieldOf("stop", "target").forGetter(DashSpec::stop),
            Codec.floatRange(0F, 8F).optionalFieldOf("gap", 1F).forGetter(DashSpec::gap),
            Codec.floatRange(0F, 8F).optionalFieldOf("behind", 2F).forGetter(DashSpec::behind),
            Codec.floatRange(0F, 8F).optionalFieldOf("pass_width", 0F).forGetter(DashSpec::passWidth),
            ResourceLocation.CODEC.optionalFieldOf("fx_run").forGetter(DashSpec::fxRun),
            ResourceLocation.CODEC.optionalFieldOf("fx_stop").forGetter(DashSpec::fxStop),
            SkillAnim.CODEC.fieldOf("run_anim").forGetter(DashSpec::runAnim),
            SkillAnim.CODEC.fieldOf("strike_anim").forGetter(DashSpec::strikeAnim),
            Codec.intRange(1, 40).optionalFieldOf("strike_delay", 1).forGetter(DashSpec::strikeDelay),
            Codec.intRange(0, 100).optionalFieldOf("recover", 0).forGetter(DashSpec::recover),
            Codec.STRING.optionalFieldOf("trail", "blade").forGetter(DashSpec::trail),
            SkillStrike.CODEC.fieldOf("strike").forGetter(DashSpec::strike),
            DashCarry.Spec.CODEC.optionalFieldOf("carry").forGetter(DashSpec::carry)
    ).apply(i, DashSpec::new)).validate(DashSpec::check);

    /** O bloqueio frontal da corrida usa o escudo da outra mão. */
    public boolean needsShield() {
        return carry.map(DashCarry.Spec::guard).orElse(false);
    }

    /** Segue o chão: buraco ou parede encerra. */
    public boolean grounded() {
        return carry.map(DashCarry.Spec::ground).orElse(false);
    }

    private static DataResult<DashSpec> check(DashSpec d) {
        if (!STOPS.contains(d.stop)) {
            return DataResult.error(() -> "dash.stop \"" + d.stop + "\" (use " + STOPS + ")");
        }
        if (!TRAILS.contains(d.trail)) {
            return DataResult.error(() -> "dash.trail \"" + d.trail + "\" (use " + TRAILS + ")");
        }
        return DataResult.success(d);
    }
}
