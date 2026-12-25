package com.oldstories.combat.melee;

import java.util.List;
import java.util.Optional;

import com.mojang.serialization.Codec;
import com.mojang.serialization.DataResult;
import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;

import net.minecraft.resources.ResourceLocation;

/**
 * Agarra o mob da frente, ergue e joga onde a mira estiver: o evento {@code hurl} (Arremesso), no tick 0 da fase
 * {@code active}, sem conjuração. Quem conta é o {@link HurlServer}. Sem ninguém ao alcance a skill não sai nem cobra.
 *
 * <pre>
 * {"type": "hurl", "body": {"anim": "oldstories:hurl_one", "hold": [[1.15, 0.95, 0.16, 0], ...]}, "grab": 3, "up": 6, "throw": 12, "recover": 8, "reach": 3.5, "gap": 1.3,
 *  "max_size": "medium", "distance": 6, "speed": 0.9, "arc": 0.55, "wall_stun": 0,
 *  "thrown": {"power": 120, "body": true, "controls": [{"stun": 10}]},
 *  "struck": {"power": 80, "body": true, "controls": [{"stun": 10}], "hit_fx": "oldstories:hurl_hit"},
 *  "shoulder": {"anim": "oldstories:hurl_shoulder", "at": 4, "recover": 16, "fx": "...", "strike": {...}},
 *  "fx": {"grab": "...", "aim": "...", "throw": "...", "flight": "...", "land": "...", "wall": "..."}}
 * </pre>
 *
 * @param grab      o tick em que a mão fecha; {@code up}, em que o corpo chega ao alto; {@code release} ({@code throw}), em
 *                  que sai da mão; {@code recover}, os ticks daí até ficar livre
 * @param gap       o passo do agarrão para a esta distância do mob (blocos, de centro a centro)
 * @param maxSize   o maior porte que ele agarra; maior que isso, ou chefe, leva a ombrada
 * @param speed     blocos por tick na horizontal; {@code arc}: a altura do arco acima da reta
 * @param thrown    o golpe em quem voou, onde ele bater; {@code struck}, em quem ele atinge (as formas não contam)
 * @param wallStun  ticks atordoado se bateu numa parede (0 = só o do {@code thrown})
 */
public record HurlSpec(Body body, int grab, int up, int release, int recover, float reach, float gap,
                       String maxSize, float distance, float speed, float arc, SkillStrike thrown, SkillStrike struck,
                       int wallStun, Shoulder shoulder, Fxs fx) {

    /**
     * O corpo: a animação e onde o mob fica na mão.
     *
     * @param hold uma linha por tick, da mão fechar até jogar: o meio do corpo dele em relação aos pés de quem segura (blocos à
     *             frente, para cima, à direita), a arfagem (0 = em pé, de frente para quem segura; −90 = de bruços sobre a mão)
     *             e, se quiser, a guinada a mais, em graus; para um mob de {@link HurlPath#MODEL_HEIGHT} de altura
     */
    public record Body(ResourceLocation anim, List<List<Float>> hold) {
        static final Codec<Body> CODEC = RecordCodecBuilder.<Body>create(i -> i.group(
                ResourceLocation.CODEC.fieldOf("anim").forGetter(Body::anim),
                Codec.FLOAT.listOf(4, 5).listOf(1, 64).optionalFieldOf("hold", HurlPath.OVERHEAD).forGetter(Body::hold)
        ).apply(i, Body::new));
    }

    /**
     * A ombrada, em quem não dá para erguer.
     *
     * @param at o tick da pancada
     * @param fx no chão, encostado no mob, virado para ele
     */
    public record Shoulder(ResourceLocation anim, int at, int recover, SkillStrike strike, Optional<ResourceLocation> fx) {
        static final Codec<Shoulder> CODEC = RecordCodecBuilder.create(i -> i.group(
                ResourceLocation.CODEC.fieldOf("anim").forGetter(Shoulder::anim),
                Codec.intRange(1, 60).optionalFieldOf("at", 4).forGetter(Shoulder::at),
                Codec.intRange(1, 100).optionalFieldOf("recover", 16).forGetter(Shoulder::recover),
                SkillStrike.CODEC.fieldOf("strike").forGetter(Shoulder::strike),
                ResourceLocation.CODEC.optionalFieldOf("fx").forGetter(Shoulder::fx)
        ).apply(i, Shoulder::new));
    }

    /**
     * @param grab    nos pés, quando a mão fecha
     * @param aim     no ponto da queda, virado para a mira, só para quem joga (laço; o cliente o move)
     * @param release ({@code throw}) nos pés, quando joga
     * @param flight  preso a quem voa (laço; o servidor solta)
     * @param land    no chão onde cai, frente = o rumo do voo
     * @param wall    no ponto da parede, frente = para fora dela
     */
    public record Fxs(Optional<ResourceLocation> grab, Optional<ResourceLocation> aim, Optional<ResourceLocation> release,
                      Optional<ResourceLocation> flight, Optional<ResourceLocation> land, Optional<ResourceLocation> wall) {
        static final Fxs NONE = new Fxs(Optional.empty(), Optional.empty(), Optional.empty(), Optional.empty(),
                Optional.empty(), Optional.empty());
        static final Codec<Fxs> CODEC = RecordCodecBuilder.create(i -> i.group(
                ResourceLocation.CODEC.optionalFieldOf("grab").forGetter(Fxs::grab),
                ResourceLocation.CODEC.optionalFieldOf("aim").forGetter(Fxs::aim),
                ResourceLocation.CODEC.optionalFieldOf("throw").forGetter(Fxs::release),
                ResourceLocation.CODEC.optionalFieldOf("flight").forGetter(Fxs::flight),
                ResourceLocation.CODEC.optionalFieldOf("land").forGetter(Fxs::land),
                ResourceLocation.CODEC.optionalFieldOf("wall").forGetter(Fxs::wall)
        ).apply(i, Fxs::new));
    }

    public static final MapCodec<HurlSpec> MAP_CODEC = RecordCodecBuilder.<HurlSpec>mapCodec(i -> i.group(
            Body.CODEC.fieldOf("body").forGetter(HurlSpec::body),
            Codec.intRange(1, 60).optionalFieldOf("grab", 3).forGetter(HurlSpec::grab),
            Codec.intRange(1, 60).optionalFieldOf("up", 6).forGetter(HurlSpec::up),
            Codec.intRange(2, 200).optionalFieldOf("throw", 12).forGetter(HurlSpec::release),
            Codec.intRange(1, 100).optionalFieldOf("recover", 8).forGetter(HurlSpec::recover),
            Codec.floatRange(0.5F, 8F).optionalFieldOf("reach", 3.5F).forGetter(HurlSpec::reach),
            Codec.floatRange(0F, 4F).optionalFieldOf("gap", 1.3F).forGetter(HurlSpec::gap),
            Codec.STRING.optionalFieldOf("max_size", "medium").forGetter(HurlSpec::maxSize),
            Codec.floatRange(1F, 32F).fieldOf("distance").forGetter(HurlSpec::distance),
            Codec.floatRange(0.1F, 3F).optionalFieldOf("speed", 0.9F).forGetter(HurlSpec::speed),
            Codec.floatRange(0F, 6F).optionalFieldOf("arc", 0.5F).forGetter(HurlSpec::arc),
            SkillStrike.CODEC.fieldOf("thrown").forGetter(HurlSpec::thrown),
            SkillStrike.CODEC.fieldOf("struck").forGetter(HurlSpec::struck),
            Codec.intRange(0, 200).optionalFieldOf("wall_stun", 0).forGetter(HurlSpec::wallStun),
            Shoulder.CODEC.fieldOf("shoulder").forGetter(HurlSpec::shoulder),
            Fxs.CODEC.optionalFieldOf("fx", Fxs.NONE).forGetter(HurlSpec::fx)
    ).apply(i, HurlSpec::new)).validate(h -> !WeaponEffects.SIZES.contains(h.maxSize)
            ? DataResult.error(() -> "max_size \"" + h.maxSize + "\" (use " + WeaponEffects.SIZES + ")")
            : h.grab >= h.up || h.up >= h.release
            ? DataResult.error(() -> "hurl: a ordem é grab < up < throw") : DataResult.success(h));
}
