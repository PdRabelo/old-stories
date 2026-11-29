package com.oldstories.smithing;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import com.oldstories.OldStories;
import com.oldstories.data.DataDefinitions;

import net.minecraft.resources.ResourceLocation;

/**
 * Os números da oficina (docs/OFICIOS_FERRARIA.md seção 6), lidos de
 * {@code data/<namespace>/oldstories/forge_workshop/default.json}. Sem o arquivo, valem os padrões daqui.
 *
 * <pre>
 * {"profession": "oldstories:smithing", "link_radius": 4, "enter_radius": 3, "exit_radius": 6,
 *  "heat": {"ignite": 18, "pump": 7.0, "short_pump_min": 0.25, "decay_base": 0.15, "decay_per_heat": 0.012,
 *           "decay_without_coal": 3.0, "ember_from": 1, "hot_from": 35, "white_from": 75},
 *  "coal": {"per_item": 4.0, "max": 16.0, "per_pump": 0.25, "per_minute_lit": 0.6, "low_below": 6.0},
 *  "piece": {"hot_above": 25, "burn_damage": 2.0}}
 * </pre>
 *
 * <p>Calor e temperatura vão de 0 a 100 na mesma escala: a peça no ninho se aproxima do calor do braseiro.
 * {@code ignite}: o calor de um fogo recém-aceso (abaixo de "vivo": só o fole leva além da brasa). {@code pump}: o
 * quanto sobe uma bombeada cheia; uma curta sobe proporcional ao quanto o fole estava aberto, mas nunca menos que
 * {@code short_pump_min} da cheia. O calor cai sozinho {@code decay_base + decay_per_heat × calor} por segundo, e
 * {@code decay_without_coal} vezes isso sem carvão. Os limiares {@code *_from} escolhem o estado do fogo.
 */
public record WorkshopConfig(ResourceLocation profession, int linkRadius, int enterRadius, int exitRadius,
                             Heat heat, Coal coal, Piece piece) {

    public record Heat(float ignite, float pump, float shortPumpMin, float decayBase, float decayPerHeat,
                       float decayWithoutCoal, float emberFrom, float hotFrom, float whiteFrom) {
        static final Heat DEFAULT = new Heat(18F, 7F, 0.25F, 0.15F, 0.012F, 3F, 1F, 35F, 75F);
        static final Codec<Heat> CODEC = RecordCodecBuilder.create(i -> i.group(
                Codec.floatRange(0F, 100F).optionalFieldOf("ignite", DEFAULT.ignite).forGetter(Heat::ignite),
                Codec.floatRange(0F, 100F).optionalFieldOf("pump", DEFAULT.pump).forGetter(Heat::pump),
                Codec.floatRange(0F, 1F).optionalFieldOf("short_pump_min", DEFAULT.shortPumpMin)
                        .forGetter(Heat::shortPumpMin),
                Codec.floatRange(0F, 100F).optionalFieldOf("decay_base", DEFAULT.decayBase).forGetter(Heat::decayBase),
                Codec.floatRange(0F, 1F).optionalFieldOf("decay_per_heat", DEFAULT.decayPerHeat)
                        .forGetter(Heat::decayPerHeat),
                Codec.floatRange(1F, 100F).optionalFieldOf("decay_without_coal", DEFAULT.decayWithoutCoal)
                        .forGetter(Heat::decayWithoutCoal),
                Codec.floatRange(0F, 100F).optionalFieldOf("ember_from", DEFAULT.emberFrom).forGetter(Heat::emberFrom),
                Codec.floatRange(0F, 100F).optionalFieldOf("hot_from", DEFAULT.hotFrom).forGetter(Heat::hotFrom),
                Codec.floatRange(0F, 100F).optionalFieldOf("white_from", DEFAULT.whiteFrom).forGetter(Heat::whiteFrom)
        ).apply(i, Heat::new));
    }

    /** Carvão em unidades: cada item de carvão vale {@code per_item}; o braseiro guarda até {@code max}. */
    public record Coal(float perItem, float max, float perPump, float perMinuteLit, float lowBelow) {
        static final Coal DEFAULT = new Coal(4F, 16F, 0.25F, 0.6F, 6F);
        static final Codec<Coal> CODEC = RecordCodecBuilder.create(i -> i.group(
                Codec.floatRange(0.1F, 1000F).optionalFieldOf("per_item", DEFAULT.perItem).forGetter(Coal::perItem),
                Codec.floatRange(1F, 1000F).optionalFieldOf("max", DEFAULT.max).forGetter(Coal::max),
                Codec.floatRange(0F, 100F).optionalFieldOf("per_pump", DEFAULT.perPump).forGetter(Coal::perPump),
                Codec.floatRange(0F, 100F).optionalFieldOf("per_minute_lit", DEFAULT.perMinuteLit)
                        .forGetter(Coal::perMinuteLit),
                Codec.floatRange(0F, 1000F).optionalFieldOf("low_below", DEFAULT.lowBelow).forGetter(Coal::lowBelow)
        ).apply(i, Coal::new));
    }

    /** Acima de {@code hot_above} a peça só anda na tenaz; pegar com a mão queima {@code burn_damage}. */
    public record Piece(float hotAbove, float burnDamage) {
        static final Piece DEFAULT = new Piece(25F, 2F);
        static final Codec<Piece> CODEC = RecordCodecBuilder.create(i -> i.group(
                Codec.floatRange(0F, 100F).optionalFieldOf("hot_above", DEFAULT.hotAbove).forGetter(Piece::hotAbove),
                Codec.floatRange(0F, 100F).optionalFieldOf("burn_damage", DEFAULT.burnDamage)
                        .forGetter(Piece::burnDamage)
        ).apply(i, Piece::new));
    }

    private static final ResourceLocation SMITHING = ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "smithing");

    public static final WorkshopConfig DEFAULT = new WorkshopConfig(SMITHING, 4, 3, 6, Heat.DEFAULT, Coal.DEFAULT,
            Piece.DEFAULT);

    public static final Codec<WorkshopConfig> CODEC = RecordCodecBuilder.create(i -> i.group(
            ResourceLocation.CODEC.optionalFieldOf("profession", SMITHING).forGetter(WorkshopConfig::profession),
            Codec.intRange(1, 8).optionalFieldOf("link_radius", 4).forGetter(WorkshopConfig::linkRadius),
            Codec.intRange(1, 8).optionalFieldOf("enter_radius", 3).forGetter(WorkshopConfig::enterRadius),
            Codec.intRange(2, 16).optionalFieldOf("exit_radius", 6).forGetter(WorkshopConfig::exitRadius),
            Heat.CODEC.optionalFieldOf("heat", Heat.DEFAULT).forGetter(WorkshopConfig::heat),
            Coal.CODEC.optionalFieldOf("coal", Coal.DEFAULT).forGetter(WorkshopConfig::coal),
            Piece.CODEC.optionalFieldOf("piece", Piece.DEFAULT).forGetter(WorkshopConfig::piece)
    ).apply(i, WorkshopConfig::new));

    public static final DataDefinitions<WorkshopConfig> CONFIGS =
            new DataDefinitions<>("oldstories/forge_workshop", CODEC, "oficina");

    private static final ResourceLocation DEFAULT_ID = ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "default");

    /** A configuração em vigor. */
    public static WorkshopConfig get() {
        WorkshopConfig config = CONFIGS.get(DEFAULT_ID);
        return config == null ? DEFAULT : config;
    }
}
