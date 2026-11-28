package com.oldstories.story;

import java.util.Map;
import java.util.Set;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import com.oldstories.data.DataDefinitions;

import net.minecraft.resources.ResourceLocation;

/**
 * Uma facção, lida de data/&lt;namespace&gt;/oldstories/faction/&lt;id&gt;.json (gerada de historia/mundo.yaml).
 *
 *   { "name": "Guarda da Capital",
 *     "bands": { "-50": "te querem longe", "0": "não te conhecem", "20": "te respeitam" } }
 *
 * O diário mostra só a faixa em palavras, nunca o número (GDD 5): a faixa é a de maior limite que o valor alcança.
 * No JSON da história a facção é citada pelo caminho do id ("guarda_da_capital"), sem namespace.
 */
public record FactionDefinition(String name, Map<String, String> bands) {

    public static final Codec<FactionDefinition> CODEC = RecordCodecBuilder.create(instance -> instance.group(
            Codec.STRING.fieldOf("name").forGetter(FactionDefinition::name),
            Codec.unboundedMap(Codec.STRING, Codec.STRING).optionalFieldOf("bands", Map.of())
                    .forGetter(FactionDefinition::bands)
    ).apply(instance, FactionDefinition::new));

    public static final DataDefinitions<FactionDefinition> DEFINITIONS =
            new DataDefinitions<>("oldstories/faction", CODEC, "facção");

    /** Por id curto ("guarda") ou completo ("oldstories:guarda"). */
    public static FactionDefinition get(String id) {
        ResourceLocation rl = id.indexOf(':') < 0 ? ResourceLocation.fromNamespaceAndPath("oldstories", id)
                : ResourceLocation.tryParse(id);
        return rl == null ? null : DEFINITIONS.get(rl);
    }

    public static Set<ResourceLocation> ids() {
        return DEFINITIONS.ids();
    }

    /** A faixa em palavras para este valor (a de maior limite <= valor); vazio se nenhuma serve. */
    public String describe(int value) {
        String best = "";
        int bestLimit = Integer.MIN_VALUE;
        for (Map.Entry<String, String> band : bands.entrySet()) {
            int limit;
            try {
                limit = Integer.parseInt(band.getKey().trim());
            } catch (NumberFormatException e) {
                continue;
            }
            if (limit <= value && limit >= bestLimit) {
                bestLimit = limit;
                best = band.getValue();
            }
        }
        return best;
    }
}
