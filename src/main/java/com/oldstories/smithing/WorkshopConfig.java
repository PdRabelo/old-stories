package com.oldstories.smithing;

import java.util.List;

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
 * {"profession": "oldstories:smithing", "link_radius": 8, "enter_radius": 3, "exit_radius": 10,
 *  "heat": {"ignite": 18, "pump": 18.0, "pump_exponent": 2, "decay_base": 0.08, "decay_per_heat": 0.005,
 *           "decay_without_coal": 3.0, "ember_from": 1, "hot_from": 35, "white_from": 75},
 *  "coal": {"per_item": 4.0, "max": 16.0, "per_pump": 0.25, "per_minute_lit": 0.6, "low_below": 6.0},
 *  "piece": {"hot_above": 25, "burn_damage": 2.0}}
 * </pre>
 *
 * <p>Calor e temperatura vão de 0 a 100 na mesma escala: a peça no ninho se aproxima do calor do braseiro.
 * {@code ignite}: o calor de um fogo recém-aceso (abaixo de "vivo": só o fole leva além da brasa). {@code pump}: o
 * quanto sobe uma bombeada cheia (3 a 4 levam do acender ao branco); uma curta sobe pelo quadrado do quanto o fole
 * estava aberto ({@code pump_exponent}), então bombear afobado rende pouco (revisão O5b, seção 19). O calor cai sozinho {@code decay_base + decay_per_heat × calor} por segundo, e
 * {@code decay_without_coal} vezes isso sem carvão. Os limiares {@code *_from} escolhem o estado do fogo.
 */
public record WorkshopConfig(ResourceLocation profession, int linkRadius, int enterRadius, int exitRadius,
                             Heat heat, Coal coal, Piece piece, Smithing smithing, Quality quality) {

    /**
     * A qualidade da arma montada (O6, docs/OFICIOS_FERRARIA.md seções 9 e 20): a nota da técnica é a média dos golpes,
     * da têmpera e do fio pelos pesos de {@code weights}, menos {@code tension_penalty × tensão/100}. A nota escolhe o
     * degrau mais alto de {@code tiers} cujo {@code from} ela alcança; o degrau grava na peça o multiplicador dos
     * números ({@code stats}) e da durabilidade ({@code durability}).
     */
    public record Quality(Weights weights, float tensionPenalty, List<Tier> tiers) {
        public record Weights(float strikes, float quench, float sharpen) {
            static final Weights DEFAULT = new Weights(0.5F, 0.25F, 0.25F);
            static final Codec<Weights> CODEC = RecordCodecBuilder.create(i -> i.group(
                    Codec.floatRange(0F, 10F).optionalFieldOf("strikes", 0.5F).forGetter(Weights::strikes),
                    Codec.floatRange(0F, 10F).optionalFieldOf("quench", 0.25F).forGetter(Weights::quench),
                    Codec.floatRange(0F, 10F).optionalFieldOf("sharpen", 0.25F).forGetter(Weights::sharpen)
            ).apply(i, Weights::new));
        }

        public record Tier(String id, float from, float stats, float durability) {
            static final Codec<Tier> CODEC = RecordCodecBuilder.create(i -> i.group(
                    Codec.STRING.fieldOf("id").forGetter(Tier::id),
                    Codec.floatRange(0F, 1F).fieldOf("from").forGetter(Tier::from),
                    Codec.floatRange(0.1F, 10F).optionalFieldOf("stats", 1F).forGetter(Tier::stats),
                    Codec.floatRange(0.1F, 10F).optionalFieldOf("durability", 1F).forGetter(Tier::durability)
            ).apply(i, Tier::new));
        }

        static final Quality DEFAULT = new Quality(Weights.DEFAULT, 0.3F, List.of(
                new Tier("common", 0F, 1F, 1F), new Tier("fine", 0.6F, 1.08F, 1.15F),
                new Tier("excellent", 0.8F, 1.16F, 1.3F), new Tier("masterwork", 0.93F, 1.25F, 1.5F)));
        static final Codec<Quality> CODEC = RecordCodecBuilder.create(i -> i.group(
                Weights.CODEC.optionalFieldOf("weights", Weights.DEFAULT).forGetter(Quality::weights),
                Codec.floatRange(0F, 1F).optionalFieldOf("tension_penalty", 0.3F).forGetter(Quality::tensionPenalty),
                Tier.CODEC.listOf().optionalFieldOf("tiers", DEFAULT.tiers).forGetter(Quality::tiers)
        ).apply(i, Quality::new));

        /** A nota (0 a 1) das notas da peça e da tensão final. */
        public float score(Workpiece.Execution e, float tension) {
            float total = weights.strikes + weights.quench + weights.sharpen;
            float raw = total <= 0F ? 0F : (weights.strikes * e.strikeScore() + weights.quench * e.quenchScore()
                    + weights.sharpen * e.sharpenScore()) / total;
            return Math.max(0F, Math.min(1F, raw - tensionPenalty * tension / 100F));
        }

        /** O degrau da nota (o mais alto alcançado; sem degraus, comum). */
        public Tier tierFor(float score) {
            Tier best = new Tier("common", 0F, 1F, 1F);
            for (Tier t : tiers) {
                if (score >= t.from && t.from >= best.from) {
                    best = t;
                }
            }
            return best;
        }
    }

    /**
     * O ciclo da O5 que não é de metal nem de receita: a lingoteira esfria {@code mold_cool_factor} vezes mais depressa
     * que a peça no ar, e o cadinho {@code crucible_cool_factor} vezes (o barro guarda calor); {@code smelt_xp} por
     * lingote; a amolação, o que
     * o rebolo mói e os sons.
     */
    public record Smithing(float moldCoolFactor, float crucibleCoolFactor, int smeltXp,
                           Sharpen sharpen, List<Grind> grind, Sounds sounds) {
        static final Smithing DEFAULT = new Smithing(2.5F, 0.4F, 8, Sharpen.DEFAULT,
                List.of(new Grind(ResourceLocation.fromNamespaceAndPath("oldstories", "veil_druse_fragment"),
                        ResourceLocation.fromNamespaceAndPath("oldstories", "veil_dust"), 1, 6)),
                Sounds.DEFAULT);
        static final Codec<Smithing> CODEC = RecordCodecBuilder.create(i -> i.group(
                Codec.floatRange(0.1F, 100F).optionalFieldOf("mold_cool_factor", DEFAULT.moldCoolFactor)
                        .forGetter(Smithing::moldCoolFactor),
                Codec.floatRange(0.01F, 100F).optionalFieldOf("crucible_cool_factor", DEFAULT.crucibleCoolFactor)
                        .forGetter(Smithing::crucibleCoolFactor),
                Codec.intRange(0, 10000).optionalFieldOf("smelt_xp", DEFAULT.smeltXp).forGetter(Smithing::smeltXp),
                Sharpen.CODEC.optionalFieldOf("sharpen", Sharpen.DEFAULT).forGetter(Smithing::sharpen),
                Grind.CODEC.listOf().optionalFieldOf("grind", DEFAULT.grind).forGetter(Smithing::grind),
                Sounds.CODEC.optionalFieldOf("sounds", Sounds.DEFAULT).forGetter(Smithing::sounds)
        ).apply(i, Smithing::new));
    }

    /**
     * Amolar (8.5): dura {@code ticks}; a faixa tem meia largura {@code band} (de 1, a altura do marcador), mais
     * {@code dex_band} por ponto de DES; o marcador deriva {@code drift} por tick e o mouse o move {@code sensitivity}
     * por grau. Ficar dentro menos que {@code form_loss_below} do tempo tira {@code form_loss} de forma. A roda leva
     * uma pedalada a cada {@code pedal_every} ticks enquanto se amola.
     */
    public record Sharpen(int ticks, float band, float dexBand, float drift, float sensitivity, float formLossBelow,
                          float formLoss, int pedalEvery) {
        static final Sharpen DEFAULT = new Sharpen(100, 0.22F, 0.004F, 0.035F, 0.03F, 0.5F, 3F, 8);
        static final Codec<Sharpen> CODEC = RecordCodecBuilder.create(i -> i.group(
                Codec.intRange(20, 2000).optionalFieldOf("ticks", DEFAULT.ticks).forGetter(Sharpen::ticks),
                Codec.floatRange(0.02F, 1F).optionalFieldOf("band", DEFAULT.band).forGetter(Sharpen::band),
                Codec.floatRange(0F, 0.1F).optionalFieldOf("dex_band", DEFAULT.dexBand).forGetter(Sharpen::dexBand),
                Codec.floatRange(0F, 1F).optionalFieldOf("drift", DEFAULT.drift).forGetter(Sharpen::drift),
                Codec.floatRange(0F, 1F).optionalFieldOf("sensitivity", DEFAULT.sensitivity)
                        .forGetter(Sharpen::sensitivity),
                Codec.floatRange(0F, 1F).optionalFieldOf("form_loss_below", DEFAULT.formLossBelow)
                        .forGetter(Sharpen::formLossBelow),
                Codec.floatRange(0F, 100F).optionalFieldOf("form_loss", DEFAULT.formLoss).forGetter(Sharpen::formLoss),
                Codec.intRange(1, 100).optionalFieldOf("pedal_every", DEFAULT.pedalEvery).forGetter(Sharpen::pedalEvery)
        ).apply(i, Sharpen::new));
    }

    /** O rebolo mói {@code input} em {@code count} de {@code output} a cada {@code pedals} pedaladas, sem mini-jogo. */
    public record Grind(ResourceLocation input, ResourceLocation output, int count, int pedals) {
        static final Codec<Grind> CODEC = RecordCodecBuilder.create(i -> i.group(
                ResourceLocation.CODEC.fieldOf("input").forGetter(Grind::input),
                ResourceLocation.CODEC.fieldOf("output").forGetter(Grind::output),
                Codec.intRange(1, 64).optionalFieldOf("count", 1).forGetter(Grind::count),
                Codec.intRange(1, 200).optionalFieldOf("pedals", 6).forGetter(Grind::pedals)
        ).apply(i, Grind::new));
    }

    /** Os sons do ciclo (vanilla provisório até a forja de sons fazer os da ferraria). */
    public record Sounds(ResourceLocation tink, ResourceLocation sizzle, ResourceLocation crack, ResourceLocation creak,
                         ResourceLocation pour, ResourceLocation grind) {
        static final Sounds DEFAULT = new Sounds(
                ResourceLocation.withDefaultNamespace("block.anvil.land"),
                ResourceLocation.withDefaultNamespace("block.lava.extinguish"),
                ResourceLocation.withDefaultNamespace("entity.item.break"),
                ResourceLocation.withDefaultNamespace("block.chain.step"),
                ResourceLocation.withDefaultNamespace("item.bucket.empty_lava"),
                ResourceLocation.withDefaultNamespace("block.grindstone.use"));
        static final Codec<Sounds> CODEC = RecordCodecBuilder.create(i -> i.group(
                ResourceLocation.CODEC.optionalFieldOf("tink", DEFAULT.tink).forGetter(Sounds::tink),
                ResourceLocation.CODEC.optionalFieldOf("sizzle", DEFAULT.sizzle).forGetter(Sounds::sizzle),
                ResourceLocation.CODEC.optionalFieldOf("crack", DEFAULT.crack).forGetter(Sounds::crack),
                ResourceLocation.CODEC.optionalFieldOf("creak", DEFAULT.creak).forGetter(Sounds::creak),
                ResourceLocation.CODEC.optionalFieldOf("pour", DEFAULT.pour).forGetter(Sounds::pour),
                ResourceLocation.CODEC.optionalFieldOf("grind", DEFAULT.grind).forGetter(Sounds::grind)
        ).apply(i, Sounds::new));

        public static net.minecraft.sounds.SoundEvent event(ResourceLocation id) {
            return net.minecraft.sounds.SoundEvent.createVariableRangeEvent(id);
        }
    }

    public record Heat(float ignite, float pump, float pumpExponent, float decayBase, float decayPerHeat,
                       float decayWithoutCoal, float emberFrom, float hotFrom, float whiteFrom) {
        static final Heat DEFAULT = new Heat(18F, 18F, 2F, 0.08F, 0.005F, 3F, 1F, 35F, 75F);
        static final Codec<Heat> CODEC = RecordCodecBuilder.create(i -> i.group(
                Codec.floatRange(0F, 100F).optionalFieldOf("ignite", DEFAULT.ignite).forGetter(Heat::ignite),
                Codec.floatRange(0F, 100F).optionalFieldOf("pump", DEFAULT.pump).forGetter(Heat::pump),
                Codec.floatRange(1F, 4F).optionalFieldOf("pump_exponent", DEFAULT.pumpExponent)
                        .forGetter(Heat::pumpExponent),
                Codec.floatRange(0F, 100F).optionalFieldOf("decay_base", DEFAULT.decayBase).forGetter(Heat::decayBase),
                Codec.floatRange(0F, 1F).optionalFieldOf("decay_per_heat", DEFAULT.decayPerHeat)
                        .forGetter(Heat::decayPerHeat),
                Codec.floatRange(1F, 100F).optionalFieldOf("decay_without_coal", DEFAULT.decayWithoutCoal)
                        .forGetter(Heat::decayWithoutCoal),
                Codec.floatRange(0F, 100F).optionalFieldOf("ember_from", DEFAULT.emberFrom).forGetter(Heat::emberFrom),
                Codec.floatRange(0F, 100F).optionalFieldOf("hot_from", DEFAULT.hotFrom).forGetter(Heat::hotFrom),
                Codec.floatRange(0F, 100F).optionalFieldOf("white_from", DEFAULT.whiteFrom).forGetter(Heat::whiteFrom)
        ).apply(i, Heat::new));

        /** O quanto sobe uma bombeada com o fole aberto {@code openness} (0 a 1): {@code pump × openness^expoente}. */
        public float push(float openness) {
            return (float) Math.pow(Math.max(0F, Math.min(1F, openness)), pumpExponent);
        }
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

    public static final WorkshopConfig DEFAULT = new WorkshopConfig(SMITHING, 8, 3, 10, Heat.DEFAULT, Coal.DEFAULT,
            Piece.DEFAULT, Smithing.DEFAULT, Quality.DEFAULT);

    public static final Codec<WorkshopConfig> CODEC = RecordCodecBuilder.create(i -> i.group(
            ResourceLocation.CODEC.optionalFieldOf("profession", SMITHING).forGetter(WorkshopConfig::profession),
            Codec.intRange(1, 16).optionalFieldOf("link_radius", 8).forGetter(WorkshopConfig::linkRadius),
            Codec.intRange(1, 16).optionalFieldOf("enter_radius", 3).forGetter(WorkshopConfig::enterRadius),
            Codec.intRange(2, 32).optionalFieldOf("exit_radius", 10).forGetter(WorkshopConfig::exitRadius),
            Heat.CODEC.optionalFieldOf("heat", Heat.DEFAULT).forGetter(WorkshopConfig::heat),
            Coal.CODEC.optionalFieldOf("coal", Coal.DEFAULT).forGetter(WorkshopConfig::coal),
            Piece.CODEC.optionalFieldOf("piece", Piece.DEFAULT).forGetter(WorkshopConfig::piece),
            Smithing.CODEC.optionalFieldOf("smithing", Smithing.DEFAULT).forGetter(WorkshopConfig::smithing),
            Quality.CODEC.optionalFieldOf("quality", Quality.DEFAULT).forGetter(WorkshopConfig::quality)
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
