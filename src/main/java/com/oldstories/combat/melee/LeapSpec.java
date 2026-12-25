package com.oldstories.combat.melee;

import java.util.List;
import java.util.Optional;

import com.mojang.serialization.Codec;
import com.mojang.serialization.DataResult;
import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;

import net.minecraft.resources.ResourceLocation;

/**
 * Salta até o ponto mirado no chão e cai batendo em volta: o evento {@code leap} (Salto Esmagador), no tick 0 da fase
 * {@code active}, sem conjuração, com {@code target.type} "ground". O caminho é uma tabela, um valor por tick; quem anda é o
 * corpo ({@link LeapMotion}: o cliente), quem bate é o {@link LeapServer}, onde ele cair. O impacto é o último tick da tabela.
 *
 * <pre>
 * {"type": "leap", "body": {"anim": "oldstories:leap_sword", "crouch": 3, "freeze": 4, "recover": 14},
 *  "height": [0, 0, 0, 0, 0.8, ..., 0], "path": [0, 0, 0, 0, 0.06, ..., 1], "again": 0,
 *  "strike": {"heavy": 1.5, "shape": {"type": "circle", "radius": 4, "offset": 0}, "max_targets": 16, "controls": [...]},
 *  "fx": {"mark": "oldstories:x_mark", "jump": "...", "air": "...", "land": "oldstories:x_impact"}}
 * </pre>
 *
 * @param height a altura dos pés acima da reta entre a saída e o alvo, em blocos
 * @param path   a fração do caminho até o alvo
 * @param strike o golpe da queda; o raio da forma é o da área
 * @param again  por quantos ticks depois da queda a skill sai de novo só pelo custo (0 = não sai)
 */
public record LeapSpec(Body body, List<Float> height, List<Float> path, SkillStrike strike, int again, Fxs fx) {

    /**
     * @param crouch  ticks agachado antes de sair do chão
     * @param freeze  ticks cravado depois do impacto
     * @param recover ticks do impacto até ficar livre
     */
    public record Body(ResourceLocation anim, int crouch, int freeze, int recover) {
        static final Codec<Body> CODEC = RecordCodecBuilder.create(i -> i.group(
                ResourceLocation.CODEC.fieldOf("anim").forGetter(Body::anim),
                Codec.intRange(0, 40).optionalFieldOf("crouch", 3).forGetter(Body::crouch),
                Codec.intRange(0, 100).optionalFieldOf("freeze", 4).forGetter(Body::freeze),
                Codec.intRange(1, 200).optionalFieldOf("recover", 14).forGetter(Body::recover)
        ).apply(i, Body::new));
    }

    /**
     * @param mark no ponto mirado, desde o começo, no raio da área; some se o salto é cortado
     * @param jump nos pés, quando sai do chão; {@code air}, preso ao jogador daí até cair
     * @param land onde ele caiu, no raio da área
     */
    public record Fxs(Optional<ResourceLocation> mark, Optional<ResourceLocation> jump, Optional<ResourceLocation> air,
                      Optional<ResourceLocation> land) {
        static final Fxs NONE = new Fxs(Optional.empty(), Optional.empty(), Optional.empty(), Optional.empty());
        static final Codec<Fxs> CODEC = RecordCodecBuilder.create(i -> i.group(
                ResourceLocation.CODEC.optionalFieldOf("mark").forGetter(Fxs::mark),
                ResourceLocation.CODEC.optionalFieldOf("jump").forGetter(Fxs::jump),
                ResourceLocation.CODEC.optionalFieldOf("air").forGetter(Fxs::air),
                ResourceLocation.CODEC.optionalFieldOf("land").forGetter(Fxs::land)
        ).apply(i, Fxs::new));
    }

    private static final Codec<List<Float>> TABLE = Codec.FLOAT.listOf(2, 200);

    public static final MapCodec<LeapSpec> MAP_CODEC = RecordCodecBuilder.<LeapSpec>mapCodec(i -> i.group(
            Body.CODEC.fieldOf("body").forGetter(LeapSpec::body),
            TABLE.fieldOf("height").forGetter(LeapSpec::height),
            TABLE.fieldOf("path").forGetter(LeapSpec::path),
            SkillStrike.CODEC.fieldOf("strike").forGetter(LeapSpec::strike),
            Codec.intRange(0, 1200).optionalFieldOf("again", 0).forGetter(LeapSpec::again),
            Fxs.CODEC.optionalFieldOf("fx", Fxs.NONE).forGetter(LeapSpec::fx)
    ).apply(i, LeapSpec::new)).validate(s -> s.height.size() != s.path.size()
            ? DataResult.error(() -> "leap: height e path têm de ter o mesmo tamanho")
            : s.body.crouch >= s.impact() ? DataResult.error(() -> "leap: crouch tem de ser antes do impacto")
            : s.height.get(s.impact()) != 0F || s.path.get(s.impact()) != 1F
            ? DataResult.error(() -> "leap: a tabela termina no chão do alvo (height 0, path 1)") : DataResult.success(s));

    /** O tick da tabela em que o corpo chega ao chão. */
    public int impact() {
        return height.size() - 1;
    }

    public float radius() {
        return strike.shape().reach();
    }
}
