package com.oldstories.magic;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import com.oldstories.data.DataDefinitions;
import com.oldstories.skill.Element;

import net.minecraft.core.Holder;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.effect.MobEffect;

/**
 * Reação de elemento (docs/FORJA_EFEITOS_V2.md, 5.3), em {@code data/oldstories/oldstories/reaction/<id>.json}.
 * Generaliza o antigo {@code combo/mud.json}: um golpe do elemento {@code element} num alvo com o status
 * {@code status} conjura a skill V2 {@code cast} no lugar do alvo, com o autor do golpe como conjurador (sem custo,
 * sem conjuração). O que a reação faz é a linha do tempo dessa skill.
 *
 * <pre>
 * {
 *   "when": { "status": "oldstories:wet", "element": "earth" },
 *   "consume": true,          tira o status do alvo (padrão true)
 *   "cast": "oldstories:mud_pool",
 *   "merge_distance": 1.5     se já houver esta skill acontecendo com o alvo a menos disto, não conjura outra
 *   "priority": 0             com mais de uma no mesmo golpe, todas acontecem, da maior para a menor
 * }
 * </pre>
 * Vale o que o alvo tinha antes do golpe: o Tremor deixa No ar e é terra, mas não esmaga quem ele mesmo ergueu. A skill da reação
 * alcança o alvo dela com a forma {@code subject}.
 *
 * A mecânica de classe do Elementalista (combinar ou reagir) continua em aberto: isto é só o formato.
 */
public record Reaction(When when, boolean consume, ResourceLocation cast, float mergeDistance, int priority) {

    public record When(Holder<MobEffect> status, Element element) {
        static final Codec<When> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                BuiltInRegistries.MOB_EFFECT.holderByNameCodec().fieldOf("status").forGetter(When::status),
                Element.CODEC.fieldOf("element").forGetter(When::element)
        ).apply(instance, When::new));
    }

    public static final Codec<Reaction> CODEC = RecordCodecBuilder.create(instance -> instance.group(
            When.CODEC.fieldOf("when").forGetter(Reaction::when),
            Codec.BOOL.optionalFieldOf("consume", true).forGetter(Reaction::consume),
            ResourceLocation.CODEC.fieldOf("cast").forGetter(Reaction::cast),
            Codec.floatRange(0F, 64F).optionalFieldOf("merge_distance", 0F).forGetter(Reaction::mergeDistance),
            Codec.INT.optionalFieldOf("priority", 0).forGetter(Reaction::priority)
    ).apply(instance, Reaction::new));

    public static final DataDefinitions<Reaction> REACTIONS =
            new DataDefinitions<>("oldstories/reaction", CODEC, "reação");
}
