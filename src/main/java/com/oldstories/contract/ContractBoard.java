package com.oldstories.contract;

import java.util.List;
import java.util.Optional;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import com.oldstories.data.DataDefinitions;

import net.minecraft.resources.ResourceLocation;

/**
 * Um quadro de contratos da Guilda, lido de data/&lt;namespace&gt;/oldstories/board/&lt;id&gt;.json (gerado de
 * historia/&lt;regiao&gt;/quadros.yaml; HISTORIA_MODELO.md seção 13).
 *
 *   { "name": "Quadro da Guilda", "slots": 4, "hours": 6, "attendant": "oldstories:atendente_da_guilda",
 *     "contracts": ["oldstories:lobos_corrompidos", ...] }
 *
 * - "slots": quantas vagas (cartazes) o quadro tem; cada cartaz na parede aponta para uma (1..slots).
 * - "hours": a cada quantas horas reais o sorteio troca (0 h, 6 h, 12 h, 18 h do relógio do servidor com 6).
 * - "contracts": de onde sorteia, nesta ordem (a ordem entra no sorteio, igual ao Python).
 */
public record ContractBoard(String name, int slots, int hours, Optional<ResourceLocation> attendant,
                            List<ResourceLocation> contracts) {

    public static final Codec<ContractBoard> CODEC = RecordCodecBuilder.create(instance -> instance.group(
            Codec.STRING.fieldOf("name").forGetter(ContractBoard::name),
            Codec.intRange(1, 12).optionalFieldOf("slots", 4).forGetter(ContractBoard::slots),
            Codec.intRange(1, 24 * 7).optionalFieldOf("hours", 6).forGetter(ContractBoard::hours),
            ResourceLocation.CODEC.optionalFieldOf("attendant").forGetter(ContractBoard::attendant),
            ResourceLocation.CODEC.listOf().optionalFieldOf("contracts", List.of()).forGetter(ContractBoard::contracts)
    ).apply(instance, ContractBoard::new));

    public static final DataDefinitions<ContractBoard> BOARDS =
            new DataDefinitions<>("oldstories/board", CODEC, "board");
}
