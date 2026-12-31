package com.oldstories.equipment;

import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import com.oldstories.data.DataDefinitions;

import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.StringRepresentable;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;

/**
 * As regras do refino de um grupo de equipamentos (docs/REFINO.md), de {@code data/<ns>/oldstories/refine/<grupo>.json}:
 *
 * <pre>
 * {"min_tier": 0, "max_tier": 3, "ore": "oldstories:corisco",
 *  "stats": ["physical_attack", "magic_power", "block", "defense", "resistance"],
 *  "protection": {"item": "oldstories:empire_fragment", "from": 8},
 *  "steps": [{"chance": 100, "fail": "keep", "ore": 1, "coins": 5, "gain": 3}, ...]}
 * </pre>
 *
 * <ul>
 * <li>{@code steps}: o passo n leva de +(n-1) a +n: a chance em %, o que a falha faz ({@code keep} nada, {@code drop} desce um nível,
 * {@code break} parte a peça), o minério, as moedas e quanto os números de {@code stats} somam, em % do que a peça tem no +0.
 * <li>{@code protection}: o item que se põe junto do passo {@code from} em diante: é gasto sempre e, na falha, a peça fica como estava.
 * </ul>
 */
public record RefineRules(int minTier, int maxTier, ResourceLocation ore, List<String> stats, Optional<Protection> protection,
                          List<Step> steps) {

    /** O que a falha faz. */
    public enum Fail implements StringRepresentable {
        KEEP("keep"), DROP("drop"), BREAK("break");

        static final Codec<Fail> CODEC = StringRepresentable.fromEnum(Fail::values);
        private final String id;

        Fail(String id) {
            this.id = id;
        }

        @Override
        public String getSerializedName() {
            return id;
        }
    }

    public record Step(float chance, Fail fail, int ore, int coins, float gain) {
        static final Codec<Step> CODEC = RecordCodecBuilder.create(i -> i.group(
                Codec.floatRange(0F, 100F).fieldOf("chance").forGetter(Step::chance),
                Fail.CODEC.optionalFieldOf("fail", Fail.KEEP).forGetter(Step::fail),
                Codec.intRange(0, 999).fieldOf("ore").forGetter(Step::ore),
                Codec.intRange(0, 1000000).fieldOf("coins").forGetter(Step::coins),
                Codec.floatRange(0F, 100F).fieldOf("gain").forGetter(Step::gain)
        ).apply(i, Step::new));
    }

    public record Protection(ResourceLocation item, int from) {
        static final Codec<Protection> CODEC = RecordCodecBuilder.create(i -> i.group(
                ResourceLocation.CODEC.fieldOf("item").forGetter(Protection::item),
                Codec.intRange(1, 100).fieldOf("from").forGetter(Protection::from)
        ).apply(i, Protection::new));
    }

    public static final Codec<RefineRules> CODEC = RecordCodecBuilder.create(i -> i.group(
            Codec.intRange(0, 100).optionalFieldOf("min_tier", 0).forGetter(RefineRules::minTier),
            Codec.intRange(0, 100).fieldOf("max_tier").forGetter(RefineRules::maxTier),
            ResourceLocation.CODEC.fieldOf("ore").forGetter(RefineRules::ore),
            Codec.STRING.listOf().fieldOf("stats").forGetter(RefineRules::stats),
            Protection.CODEC.optionalFieldOf("protection").forGetter(RefineRules::protection),
            Step.CODEC.listOf().fieldOf("steps").forGetter(RefineRules::steps)
    ).apply(i, RefineRules::new));

    public static final Codec<Map<ResourceLocation, RefineRules>> MAP_CODEC = Codec.unboundedMap(ResourceLocation.CODEC, CODEC);

    /** Um arquivo com erro é recusado inteiro: regra pela metade cobraria errado. */
    public static final DataDefinitions<RefineRules> DEFINITIONS = new DataDefinitions<>("oldstories/refine", CODEC, "refino", true);

    /** O que o cliente recebeu do servidor. */
    private static volatile Map<ResourceLocation, RefineRules> client = Map.of();

    public static void setClient(Map<ResourceLocation, RefineRules> rules) {
        client = Map.copyOf(rules);
    }

    public static Map<ResourceLocation, RefineRules> all() {
        if (DEFINITIONS.ids().isEmpty()) {
            return client;
        }
        Map<ResourceLocation, RefineRules> map = new HashMap<>();
        for (ResourceLocation id : DEFINITIONS.ids()) {
            map.put(id, DEFINITIONS.get(id));
        }
        return map;
    }

    /** As regras que valem para o equipamento, ou null se ele não se refina. */
    public static RefineRules of(EquipmentDefinition def) {
        if (def == null) {
            return null;
        }
        for (RefineRules rules : DEFINITIONS.ids().isEmpty() ? client.values() : DEFINITIONS.all()) {
            if (def.tier() >= rules.minTier && def.tier() <= rules.maxTier && rules.stats.stream().anyMatch(def.stats()::containsKey)) {
                return rules;
            }
        }
        return null;
    }

    public static RefineRules of(ItemStack stack) {
        return of(EquipmentDefinition.of(stack));
    }

    /** O passo que leva a peça de {@code level} para o nível seguinte, ou null no fim. */
    public Step next(int level) {
        return level >= 0 && level < steps.size() ? steps.get(level) : null;
    }

    /** Por quanto o refino multiplica os números que crescem. */
    public float growth(int level) {
        float sum = 0F;
        for (int i = 0; i < Math.min(level, steps.size()); i++) {
            sum += steps.get(i).gain;
        }
        return 1F + sum / 100F;
    }

    /** O item de proteção que vale no passo para {@code target}, ou null. */
    public Item protectionFor(int target) {
        return protection.filter(p -> target >= p.from).map(p -> BuiltInRegistries.ITEM.get(p.item)).orElse(null);
    }

    public Item oreItem() {
        return BuiltInRegistries.ITEM.get(ore);
    }
}
