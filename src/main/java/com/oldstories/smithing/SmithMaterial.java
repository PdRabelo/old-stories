package com.oldstories.smithing;

import java.util.List;
import java.util.Optional;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import com.oldstories.data.DataDefinitions;

import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;

/**
 * Um metal da ferraria, lido de {@code data/<namespace>/oldstories/smith_material/<id>.json}
 * (docs/OFICIOS_FERRARIA.md seções 5, 7, 8 e 15). Temperaturas na escala 0 a 100 do calor do braseiro.
 *
 * <pre>
 * {"items": ["oldstories:workpiece", "minecraft:iron_ingot"],
 *  "ores": ["minecraft:raw_iron", "oldstories:metal_scrap"], "ingot": "minecraft:iron_ingot",
 *  "scrap": "oldstories:metal_scrap", "mold_metal": "iron",
 *  "heat_per_second": 0.18, "cool_per_second": 0.035,
 *  "melt_heat": 70, "ores_per_ingot": 2, "default_purity": 40, "slag_step": 20, "slag_penalty": 6,
 *  "work": [45, 85], "burn_purity": 1, "strike_cool": 2.5, "anneal_per_second": 1.0,
 *  "quench": [40, 70], "crack_from": 60, "scrap_purity_loss": 15}
 * </pre>
 *
 * <ul>
 * <li>O nome vem da chave de idioma {@code oldstories.smith_material.<id>} (nada de texto no JSON).
 * <li>{@code items}: o que é feito deste metal e esquenta no ninho (a peça em obra ainda sem dono conta como o
 * primeiro metal que a lista). {@code ores}: o que entra no cadinho (o minério e a sucata). {@code ingot}: o lingote
 * que sai da lingoteira. {@code scrap}: o que sobra quando a peça racha. {@code mold_metal}: o estado {@code metal}
 * da lingoteira.
 * <li>{@code heat_per_second}: fração da distância ao calor do braseiro que a peça anda por segundo no ninho.
 * {@code cool_per_second}: fração da temperatura que ela perde por segundo fora do fogo.
 * <li>Fundir (8.1): o cadinho cheio ({@code ores_per_ingot} minérios) derrete a partir de {@code melt_heat}. A
 * escória é um raspão a cada {@code slag_step} pontos que faltam na pureza média; cada raspão não feito tira
 * {@code slag_penalty} da pureza do lingote. Sem pureza no minério vale {@code default_purity}.
 * <li>Martelar (8.2): a janela de trabalho {@code work} [mín, máx]. Golpe acima do máximo queima {@code burn_purity}
 * de pureza; cada golpe esfria a peça {@code strike_cool}. No ninho, dentro da janela, a tensão cai
 * {@code anneal_per_second} por segundo (o recozimento).
 * <li>Temperar (8.4): a janela de têmpera {@code quench} [mín, máx]. Trincas aparecem a partir da tensão
 * {@code crack_from}; em 100 a peça racha e vira sucata com {@code scrap_purity_loss} a menos de pureza.
 * </ul>
 */
public record SmithMaterial(List<ResourceLocation> items, List<ResourceLocation> ores,
                            Optional<ResourceLocation> ingot, Optional<ResourceLocation> scrap, String moldMetal,
                            float heatPerSecond, float coolPerSecond, Smelt smelt, Work work) {

    /** Fundir: calor de fusão, carga do cadinho e escória. */
    public record Smelt(float meltHeat, int oresPerIngot, int defaultPurity, int slagStep, int slagPenalty) {
        static final Smelt DEFAULT = new Smelt(70F, 2, 40, 20, 6);
        static final com.mojang.serialization.MapCodec<Smelt> CODEC = RecordCodecBuilder.mapCodec(i -> i.group(
                Codec.floatRange(1F, 100F).optionalFieldOf("melt_heat", DEFAULT.meltHeat).forGetter(Smelt::meltHeat),
                Codec.intRange(1, 16).optionalFieldOf("ores_per_ingot", DEFAULT.oresPerIngot)
                        .forGetter(Smelt::oresPerIngot),
                Codec.intRange(1, 100).optionalFieldOf("default_purity", DEFAULT.defaultPurity)
                        .forGetter(Smelt::defaultPurity),
                Codec.intRange(1, 100).optionalFieldOf("slag_step", DEFAULT.slagStep).forGetter(Smelt::slagStep),
                Codec.intRange(0, 100).optionalFieldOf("slag_penalty", DEFAULT.slagPenalty)
                        .forGetter(Smelt::slagPenalty)
        ).apply(i, Smelt::new));
    }

    /** Martelar e temperar: janelas, queima, esfriamento por golpe, recozimento, trinca e sucata. */
    public record Work(List<Float> window, float burnPurity, float strikeCool, float annealPerSecond,
                       List<Float> quench, float crackFrom, int scrapPurityLoss) {
        static final Work DEFAULT = new Work(List.of(45F, 85F), 1F, 2.5F, 1F, List.of(40F, 70F), 60F, 15);
        static final com.mojang.serialization.MapCodec<Work> CODEC = RecordCodecBuilder.mapCodec(i -> i.group(
                Codec.FLOAT.listOf().optionalFieldOf("work", DEFAULT.window).forGetter(Work::window),
                Codec.floatRange(0F, 100F).optionalFieldOf("burn_purity", DEFAULT.burnPurity)
                        .forGetter(Work::burnPurity),
                Codec.floatRange(0F, 100F).optionalFieldOf("strike_cool", DEFAULT.strikeCool)
                        .forGetter(Work::strikeCool),
                Codec.floatRange(0F, 100F).optionalFieldOf("anneal_per_second", DEFAULT.annealPerSecond)
                        .forGetter(Work::annealPerSecond),
                Codec.FLOAT.listOf().optionalFieldOf("quench", DEFAULT.quench).forGetter(Work::quench),
                Codec.floatRange(0F, 100F).optionalFieldOf("crack_from", DEFAULT.crackFrom).forGetter(Work::crackFrom),
                Codec.intRange(0, 100).optionalFieldOf("scrap_purity_loss", DEFAULT.scrapPurityLoss)
                        .forGetter(Work::scrapPurityLoss)
        ).apply(i, Work::new));

        private static float at(List<Float> pair, int i, List<Float> fallback) {
            return pair.size() == 2 ? pair.get(i) : fallback.get(i);
        }

        public float workMin() {
            return at(window, 0, DEFAULT.window);
        }

        public float workMax() {
            return at(window, 1, DEFAULT.window);
        }

        public float quenchMin() {
            return at(quench, 0, DEFAULT.quench);
        }

        public float quenchMax() {
            return at(quench, 1, DEFAULT.quench);
        }
    }

    public static final Codec<SmithMaterial> CODEC = RecordCodecBuilder.create(i -> i.group(
            ResourceLocation.CODEC.listOf().optionalFieldOf("items", List.of()).forGetter(SmithMaterial::items),
            ResourceLocation.CODEC.listOf().optionalFieldOf("ores", List.of()).forGetter(SmithMaterial::ores),
            ResourceLocation.CODEC.optionalFieldOf("ingot").forGetter(SmithMaterial::ingot),
            ResourceLocation.CODEC.optionalFieldOf("scrap").forGetter(SmithMaterial::scrap),
            Codec.STRING.optionalFieldOf("mold_metal", "iron").forGetter(SmithMaterial::moldMetal),
            Codec.floatRange(0.001F, 10F).optionalFieldOf("heat_per_second", 0.18F)
                    .forGetter(SmithMaterial::heatPerSecond),
            Codec.floatRange(0.001F, 10F).optionalFieldOf("cool_per_second", 0.035F)
                    .forGetter(SmithMaterial::coolPerSecond),
            Smelt.CODEC.forGetter(SmithMaterial::smelt),
            Work.CODEC.forGetter(SmithMaterial::work)
    ).apply(i, SmithMaterial::new));

    public static final DataDefinitions<SmithMaterial> MATERIALS =
            new DataDefinitions<>("oldstories/smith_material", CODEC, "metal da ferraria");

    public static SmithMaterial get(ResourceLocation id) {
        return MATERIALS.get(id);
    }

    /** O id deste metal (o nome do arquivo). */
    public ResourceLocation id() {
        for (ResourceLocation id : MATERIALS.ids()) {
            if (MATERIALS.get(id) == this) {
                return id;
            }
        }
        return null;
    }

    /**
     * O metal de que o item é feito, ou null se ele não for metal da ferraria (não esquenta). A peça em obra diz o
     * dela no componente; o cadinho, pelo que tem dentro.
     */
    public static SmithMaterial of(ItemStack stack) {
        if (stack.isEmpty()) {
            return null;
        }
        Workpiece piece = Workpiece.of(stack);
        if (piece != null) {
            SmithMaterial own = get(piece.material());
            if (own != null) {
                return own;
            }
        }
        CrucibleContents crucible = CrucibleContents.of(stack);
        if (crucible != null && crucible.material().isPresent()) {
            return get(crucible.material().get());
        }
        ResourceLocation id = BuiltInRegistries.ITEM.getKey(stack.getItem());
        for (SmithMaterial material : MATERIALS.all()) {
            if (material.items.contains(id)) {
                return material;
            }
        }
        return null;
    }

    /** O metal de que o minério (ou a sucata) é, ou null. */
    public static SmithMaterial ofOre(ItemStack stack) {
        ResourceLocation id = BuiltInRegistries.ITEM.getKey(stack.getItem());
        for (SmithMaterial material : MATERIALS.all()) {
            if (material.ores.contains(id)) {
                return material;
            }
        }
        return null;
    }

    /** O metal cujo lingote é este item, ou null. */
    public static SmithMaterial ofIngot(ItemStack stack) {
        ResourceLocation id = BuiltInRegistries.ITEM.getKey(stack.getItem());
        for (SmithMaterial material : MATERIALS.all()) {
            if (material.ingot.isPresent() && material.ingot.get().equals(id)) {
                return material;
            }
        }
        return null;
    }

    /** O nome do metal pela chave de idioma: {@code oldstories.smith_material.<caminho do id>}. */
    public static net.minecraft.network.chat.Component nameOf(ResourceLocation id) {
        return net.minecraft.network.chat.Component.translatable("oldstories.smith_material." + id.getPath());
    }

    public static Item item(ResourceLocation id) {
        return BuiltInRegistries.ITEM.get(id);
    }
}
