package com.oldstories.smithing;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import com.oldstories.data.DataDefinitions;

import net.minecraft.resources.ResourceLocation;

/**
 * O aluguel de oficina de um NPC (docs/OFICIOS_FERRARIA.md seção 10), em {@code data/<ns>/oldstories/forge_rental/}.
 * O id do arquivo é o id do NPC que aluga ({@code forge_rental/ferreiro.json} = NPC {@code oldstories:ferreiro}); as
 * oficinas dele são ligadas pelo GM com {@code /oldstories workshop rental <npc>}.
 *
 * <pre>
 * {
 *   "seconds": 900,             // tempo do contrato, em segundos de relógio (não de tick)
 *   "price": 40,                // preço com todas as oficinas livres
 *   "occupancy": 1.0,           // +100% do preço quando só sobra uma livre (proporcional às ocupadas)
 *   "extend_seconds": 300,      // cada prorrogação
 *   "extend_price": 15,         // a primeira prorrogação
 *   "extend_step": 10,          // quanto cada prorrogação seguinte custa a mais
 *   "pawn_fee": 20,             // tirar do penhor sem alugar de novo
 *   "warnings": [120, 30],      // avisos na tela (segundos que faltam)
 *   "bell_at": 60,              // o sino do último minuto
 *   "house_tools": ["oldstories:smith_tongs", "oldstories:smith_hammer"]   // emprestadas a quem não tem
 * }
 * </pre>
 */
public record RentalDefinition(int seconds, int price, float occupancy, int extendSeconds, int extendPrice,
                               int extendStep, int pawnFee, java.util.List<Integer> warnings, int bellAt,
                               java.util.List<ResourceLocation> houseTools) {

    public static final Codec<RentalDefinition> CODEC = RecordCodecBuilder.create(i -> i.group(
            Codec.intRange(10, 86_400).optionalFieldOf("seconds", 900).forGetter(RentalDefinition::seconds),
            Codec.intRange(0, Integer.MAX_VALUE).optionalFieldOf("price", 40).forGetter(RentalDefinition::price),
            Codec.floatRange(0F, 10F).optionalFieldOf("occupancy", 1F).forGetter(RentalDefinition::occupancy),
            Codec.intRange(10, 86_400).optionalFieldOf("extend_seconds", 300).forGetter(RentalDefinition::extendSeconds),
            Codec.intRange(0, Integer.MAX_VALUE).optionalFieldOf("extend_price", 15).forGetter(RentalDefinition::extendPrice),
            Codec.intRange(0, Integer.MAX_VALUE).optionalFieldOf("extend_step", 10).forGetter(RentalDefinition::extendStep),
            Codec.intRange(0, Integer.MAX_VALUE).optionalFieldOf("pawn_fee", 20).forGetter(RentalDefinition::pawnFee),
            Codec.INT.listOf().optionalFieldOf("warnings", java.util.List.of(120, 30)).forGetter(RentalDefinition::warnings),
            Codec.INT.optionalFieldOf("bell_at", 60).forGetter(RentalDefinition::bellAt),
            ResourceLocation.CODEC.listOf().optionalFieldOf("house_tools", java.util.List.of(
                    ResourceLocation.parse("oldstories:smith_tongs"), ResourceLocation.parse("oldstories:smith_hammer")))
                    .forGetter(RentalDefinition::houseTools)
    ).apply(i, RentalDefinition::new));

    public static final DataDefinitions<RentalDefinition> RENTALS =
            new DataDefinitions<>("oldstories/forge_rental", CODEC, "aluguel de oficina");

    public static RentalDefinition get(ResourceLocation npc) {
        return RENTALS.get(npc);
    }

    /** O preço do aluguel com {@code busy} de {@code total} oficinas ocupadas. */
    public int priceWith(int busy, int total) {
        if (total <= 1) {
            return price;
        }
        float fraction = Math.min(1F, busy / (float) (total - 1));
        return Math.round(price * (1F + occupancy * fraction));
    }

    /** O preço da prorrogação número {@code n} (a primeira é 0). */
    public int extendPriceAt(int n) {
        return extendPrice + extendStep * Math.max(0, n);
    }
}
