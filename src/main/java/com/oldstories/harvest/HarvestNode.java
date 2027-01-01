package com.oldstories.harvest;

import java.util.List;
import java.util.Optional;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import com.oldstories.OldStories;
import com.oldstories.data.DataDefinitions;

import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.tags.TagKey;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;

/**
 * Regras de coleta de um ponto, lidas de {@code data/oldstories/oldstories/harvest_node/<id>.json}
 * (FORJA_ITENS_V3 6.5, revista). O arquivo é escrito pela forja de blocos a partir de {@code META["harvest"]};
 * o bloco guarda só o próprio id e a regra é lida na hora, então {@code /reload} muda tudo sem reiniciar.
 *
 * <pre>
 * {"block": "oldstories:veil_druse", "tool": "#oldstories:harvest_tools/pickaxe", "tier": 1,
 *  "channel_ticks": 40, "loot_table": "oldstories:harvest/veil_druse", "xp": 2,
 *  "profession": "oldstories:mining", "profession_xp": 16,
 *  "gathering": {"min_level": 10, "yield": false,
 *                "extraction": {"chance_at_min": 0.35, "per_level": 0.04, "per_dex": 0.01, "max": 0.95,
 *                               "fail_loot_table": "oldstories:harvest/veil_druse_fail", "fail_xp_factor": 0.5,
 *                               "fail_sound": "minecraft:block.glass.break"}},
 *  "sound": "minecraft:block.amethyst_cluster.break", "fx": "oldstories:veil_druse_harvest",
 *  "grow": [],
 *  "respawn": {"radius": 10, "delay_min": 6000, "delay_max": 9000, "faces": ["floor", "wall", "ceiling"],
 *              "hosts": ["#minecraft:base_stone_overworld"], "hidden": true, "seen_range": 20,
 *              "vein": "oldstories:veil_vein_rock", "vein_radius": 6}}
 * </pre>
 *
 * Ciclo: colhido, o ponto some; renasce num lugar sorteado dentro de {@code radius} da âncora (a posição
 * original), depois de {@code delay_min..delay_max} ticks de jogo (o relógio corre com o chunk descarregado;
 * o ponto só nasce quando a área está carregada). {@code grow}: quanto dura cada estágio antes do maduro (vazio
 * = nasce maduro, como minério). {@code tool}: tag de item ({@code #...}) ou id; ausente = qualquer coisa na mão.
 * {@code hidden}/{@code seen_range}: não nasce onde um jogador a até {@code seen_range} blocos está olhando com a
 * vista livre (nem a menos de 4 blocos de alguém). {@code profession}: só quem tem essa profissão colhe, e ganha
 * {@code profession_xp} nela (docs/OFICIOS_FERRARIA.md 4.3); ausente = qualquer um colhe. {@code gathering}
 * (OFICIOS_FERRARIA.md seção 13): {@code min_level} na profissão para tentar; {@code yield} rola quantas vezes a tabela
 * cai (fórmula da profissão: nível, DES, SOR, ferramenta; de nada a vários); {@code extraction} é a chance de tirar inteiro, que sobe com o nível acima do
 * mínimo e com DES; na falha o ponto se estilhaça e rola {@code fail_loot_table}, com {@code fail_xp_factor} da XP. {@code tier}: nível mínimo; o nível da ferramenta é o maior {@code n} da tag {@code oldstories:harvest_tier/<n>}.
 */
public record HarvestNode(ResourceLocation block, Optional<String> tool, int tier, int channelTicks,
                          Optional<ResourceLocation> lootTable, int xp, Optional<ResourceLocation> profession,
                          int professionXp, Optional<ResourceLocation> sound,
                          Optional<ResourceLocation> fx, List<Integer> grow, Respawn respawn, String harvest,
                          Gathering gathering, Optional<Sky> sky) {

    /** Chance de extrair inteiro (OFICIOS_FERRARIA.md 13.2). */
    public record Extraction(double chanceAtMin, double perLevel, double perDex, double max,
                             Optional<ResourceLocation> failLootTable, double failXpFactor,
                             Optional<ResourceLocation> failSound) {
        static final Codec<Extraction> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                Codec.doubleRange(0.0, 1.0).optionalFieldOf("chance_at_min", 0.35).forGetter(Extraction::chanceAtMin),
                Codec.DOUBLE.optionalFieldOf("per_level", 0.04).forGetter(Extraction::perLevel),
                Codec.DOUBLE.optionalFieldOf("per_dex", 0.01).forGetter(Extraction::perDex),
                Codec.doubleRange(0.0, 1.0).optionalFieldOf("max", 0.95).forGetter(Extraction::max),
                ResourceLocation.CODEC.optionalFieldOf("fail_loot_table").forGetter(Extraction::failLootTable),
                Codec.doubleRange(0.0, 1.0).optionalFieldOf("fail_xp_factor", 0.5).forGetter(Extraction::failXpFactor),
                ResourceLocation.CODEC.optionalFieldOf("fail_sound").forGetter(Extraction::failSound)
        ).apply(instance, Extraction::new));

        /** Chance (0..max) para quem está {@code levelsAbove} níveis acima do mínimo, com DES {@code dexterity}. */
        public double chance(int levelsAbove, int dexterity) {
            double c = chanceAtMin + perLevel * Math.max(0, levelsAbove) + perDex * Math.max(0, dexterity - 1);
            return Math.max(0.0, Math.min(max, c));
        }
    }

    /** O que o nível da profissão muda na coleta deste ponto. */
    public record Gathering(int minLevel, boolean yieldRoll, Optional<Extraction> extraction) {
        static final Codec<Gathering> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                Codec.intRange(0, 1000).optionalFieldOf("min_level", 0).forGetter(Gathering::minLevel),
                Codec.BOOL.optionalFieldOf("yield", false).forGetter(Gathering::yieldRoll),
                Extraction.CODEC.optionalFieldOf("extraction").forGetter(Gathering::extraction)
        ).apply(instance, Gathering::new));

        static final Gathering NONE = new Gathering(0, false, Optional.empty());
    }


    /**
     * O ponto nasce sozinho no mapa, onde cai raio ({@link HarvestSky}). {@code chance}: a de um cume ter um; {@code strike}: a de um raio de
     * tempestade deixar um; {@code spacing}: distância mínima entre dois; cume = pelo menos {@code drop} blocos acima de quase tudo a {@code radius}.
     */
    public record Sky(double chance, double strike, int spacing, int radius, int drop) {
        static final Codec<Sky> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                Codec.doubleRange(0.0, 1.0).fieldOf("chance").forGetter(Sky::chance),
                Codec.doubleRange(0.0, 1.0).optionalFieldOf("strike", 0.0).forGetter(Sky::strike),
                Codec.intRange(1, 1024).optionalFieldOf("spacing", 48).forGetter(Sky::spacing),
                Codec.intRange(2, 15).optionalFieldOf("radius", 12).forGetter(Sky::radius),
                Codec.intRange(1, 64).optionalFieldOf("drop", 4).forGetter(Sky::drop)
        ).apply(instance, Sky::new));
    }

    /** Onde e quando o ponto renasce. {@code hosts}: ids ou tags ({@code #...}) de bloco hospedeiro. */
    public record Respawn(int radius, int delayMin, int delayMax, List<String> faces, List<String> hosts,
                          boolean hidden, int seenRange, Optional<ResourceLocation> vein, int veinRadius) {
        static final Codec<Respawn> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                Codec.intRange(1, 64).optionalFieldOf("radius", 10).forGetter(Respawn::radius),
                Codec.intRange(1, Integer.MAX_VALUE).optionalFieldOf("delay_min", 6000).forGetter(Respawn::delayMin),
                Codec.intRange(1, Integer.MAX_VALUE).optionalFieldOf("delay_max", 9000).forGetter(Respawn::delayMax),
                Codec.STRING.listOf().optionalFieldOf("faces", List.of("floor")).forGetter(Respawn::faces),
                Codec.STRING.listOf().optionalFieldOf("hosts", List.of()).forGetter(Respawn::hosts),
                Codec.BOOL.optionalFieldOf("hidden", true).forGetter(Respawn::hidden),
                Codec.intRange(4, 128).optionalFieldOf("seen_range", 20).forGetter(Respawn::seenRange),
                ResourceLocation.CODEC.optionalFieldOf("vein").forGetter(Respawn::vein),
                Codec.intRange(1, 16).optionalFieldOf("vein_radius", 6).forGetter(Respawn::veinRadius)
        ).apply(instance, Respawn::new));

        static final Respawn DEFAULT = new Respawn(10, 6000, 9000, List.of("floor"), List.of(), true, 20, Optional.empty(), 6);

        /** O bloco serve de hospedeiro (lista vazia = qualquer bloco com face cheia). */
        public boolean acceptsHost(BlockState state) {
            if (hosts.isEmpty()) {
                return true;
            }
            for (String h : hosts) {
                if (h.startsWith("#")) {
                    ResourceLocation tag = ResourceLocation.tryParse(h.substring(1));
                    if (tag != null && state.is(TagKey.create(Registries.BLOCK, tag))) {
                        return true;
                    }
                } else {
                    ResourceLocation id = ResourceLocation.tryParse(h);
                    if (id != null && BuiltInRegistries.BLOCK.getKey(state.getBlock()).equals(id)) {
                        return true;
                    }
                }
            }
            return false;
        }
    }

    public static final Codec<HarvestNode> CODEC = RecordCodecBuilder.create(instance -> instance.group(
            ResourceLocation.CODEC.fieldOf("block").forGetter(HarvestNode::block),
            Codec.STRING.optionalFieldOf("tool").forGetter(HarvestNode::tool),
            Codec.intRange(0, 9).optionalFieldOf("tier", 0).forGetter(HarvestNode::tier),
            Codec.intRange(1, 20 * 60).optionalFieldOf("channel_ticks", 40).forGetter(HarvestNode::channelTicks),
            ResourceLocation.CODEC.optionalFieldOf("loot_table").forGetter(HarvestNode::lootTable),
            Codec.intRange(0, Integer.MAX_VALUE).optionalFieldOf("xp", 0).forGetter(HarvestNode::xp),
            ResourceLocation.CODEC.optionalFieldOf("profession").forGetter(HarvestNode::profession),
            Codec.intRange(0, Integer.MAX_VALUE).optionalFieldOf("profession_xp", 0).forGetter(HarvestNode::professionXp),
            ResourceLocation.CODEC.optionalFieldOf("sound").forGetter(HarvestNode::sound),
            ResourceLocation.CODEC.optionalFieldOf("fx").forGetter(HarvestNode::fx),
            Codec.intRange(1, Integer.MAX_VALUE).listOf().optionalFieldOf("grow", List.of()).forGetter(HarvestNode::grow),
            Respawn.CODEC.optionalFieldOf("respawn", Respawn.DEFAULT).forGetter(HarvestNode::respawn),
            Codec.STRING.optionalFieldOf("harvest", "shared").forGetter(HarvestNode::harvest),
            Gathering.CODEC.optionalFieldOf("gathering", Gathering.NONE).forGetter(HarvestNode::gathering),
            Sky.CODEC.optionalFieldOf("sky").forGetter(HarvestNode::sky)
    ).apply(instance, HarvestNode::new));

    public static final DataDefinitions<HarvestNode> DEFINITIONS =
            new DataDefinitions<>("oldstories/harvest_node", CODEC, "ponto de coleta");

    /** Tags de nível de ferramenta: {@code oldstories:harvest_tier/1} .. {@code /9}. */
    private static final List<TagKey<Item>> TIERS = java.util.stream.IntStream.rangeClosed(1, 9)
            .mapToObj(n -> TagKey.create(Registries.ITEM, ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "harvest_tier/" + n)))
            .toList();

    /** A regra do bloco, ou null (sem arquivo: o ponto não se colhe e o log avisa no clique). */
    public static HarvestNode forBlock(Block block) {
        ResourceLocation id = BuiltInRegistries.BLOCK.getKey(block);
        for (HarvestNode node : DEFINITIONS.all()) {
            if (node.block().equals(id)) {
                return node;
            }
        }
        return null;
    }

    /** Nível da ferramenta (0 = não é ferramenta de coleta). */
    public static int tierOf(ItemStack stack) {
        for (int n = TIERS.size(); n >= 1; n--) {
            if (stack.is(TIERS.get(n - 1))) {
                return n;
            }
        }
        return 0;
    }

    /** A ferramenta na mão serve para este ponto (sem {@code tool}: qualquer coisa, inclusive a mão vazia). */
    public boolean acceptsTool(ItemStack stack) {
        if (tool.isEmpty() || tool.get().isBlank()) {
            return true;
        }
        String t = tool.get();
        if (t.startsWith("#")) {
            ResourceLocation tag = ResourceLocation.tryParse(t.substring(1));
            return tag != null && stack.is(TagKey.create(Registries.ITEM, tag));
        }
        ResourceLocation id = ResourceLocation.tryParse(t);
        return id != null && BuiltInRegistries.ITEM.getKey(stack.getItem()).equals(id);
    }

    /** A ferramenta que o ponto pede, para mostrar quando falta: o item, ou o primeiro da tag. */
    public ItemStack toolIcon() {
        String t = tool.orElse("");
        ResourceLocation id = ResourceLocation.tryParse(t.startsWith("#") ? t.substring(1) : t);
        if (t.isBlank() || id == null) {
            return ItemStack.EMPTY;
        }
        if (!t.startsWith("#")) {
            return new ItemStack(BuiltInRegistries.ITEM.get(id));
        }
        for (var holder : BuiltInRegistries.ITEM.getTagOrEmpty(TagKey.create(Registries.ITEM, id))) {
            return new ItemStack(holder);
        }
        return ItemStack.EMPTY;
    }

    /** Quanto dura o estágio de crescimento {@code stage} (-1 se ele já é o maduro). */
    public int growTicks(int stage) {
        return stage >= 0 && stage < grow.size() ? grow.get(stage) : -1;
    }
}
