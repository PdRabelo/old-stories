package com.oldstories.mob;

import java.util.List;
import java.util.Optional;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;

/**
 * Ritmo da luta no chão ("spacing" no JSON do mob). Depois de um golpe de "after", em vez de voltar a grudar no
 * alvo, o mob abre distância (e pode circular) e então solta o golpe "next".
 * - after: nomes ("anim") dos golpes que podem abrir distância.
 * - chance: chance de abrir distância depois de um deles.
 * - distance: distância desejada, em blocos entre as bordas das hitboxes.
 * - min_ticks / max_ticks: duração mínima (cobre a recarga do golpe) e máxima (alvo colado ou beco).
 * - circle_degrees: quanto o destino gira em volta do alvo (0 = recua em linha reta).
 * - speed: modificador de velocidade enquanto se reposiciona.
 * - next: golpe tentado no fim.
 * - needs_next: só abre distância se o "next" já estiver fora da recarga própria dele.
 */
public record Spacing(List<String> after, float chance, float distance, int minTicks, int maxTicks,
                      float circleDegrees, float speed, Optional<String> next, boolean needsNext) {
    public static final Codec<Spacing> CODEC = RecordCodecBuilder.create(instance -> instance.group(
            Codec.STRING.listOf().fieldOf("after").forGetter(Spacing::after),
            Codec.floatRange(0F, 1F).optionalFieldOf("chance", 1F).forGetter(Spacing::chance),
            Codec.floatRange(0.5F, 16F).optionalFieldOf("distance", 3F).forGetter(Spacing::distance),
            Codec.intRange(0, 400).optionalFieldOf("min_ticks", 20).forGetter(Spacing::minTicks),
            Codec.intRange(1, 400).optionalFieldOf("max_ticks", 40).forGetter(Spacing::maxTicks),
            Codec.floatRange(0F, 120F).optionalFieldOf("circle_degrees", 0F).forGetter(Spacing::circleDegrees),
            Codec.floatRange(0.05F, 5F).optionalFieldOf("speed", 1.15F).forGetter(Spacing::speed),
            Codec.STRING.optionalFieldOf("next").forGetter(Spacing::next),
            Codec.BOOL.optionalFieldOf("needs_next", false).forGetter(Spacing::needsNext)
    ).apply(instance, Spacing::new));
}
