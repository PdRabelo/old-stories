package com.oldstories.player;

import java.util.List;
import java.util.Map;
import java.util.Optional;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import com.oldstories.OldStories;
import com.oldstories.data.DataDefinitions;
import com.oldstories.skill.Element;
import com.oldstories.skill.SkillRequirement;

import net.minecraft.resources.ResourceLocation;

/**
 * Uma classe jogável, lida de data/&lt;namespace&gt;/oldstories/class/&lt;id&gt;.json.
 *
 *   {
 *     "name": "Mago",
 *     "trees": ["oldstories:mage"],             (árvores de skill da classe, docs/CLASSES_MAGO.md; a evolução
 *                                                lista a da classe base e a sua)
 *     "evolutions": [                           (para onde a classe evolui e o que pede)
 *       {"class": "oldstories:elementalist", "level": 20,
 *        "any_of": [[{"skill": "oldstories:tremor"}], [{"skill": "oldstories:whirlwind"}]]}
 *     ],
 *     "skill_bar": [...],                       (até 9; posição = tecla)
 *     "hand_elements": ["water", "earth"],      (opcional: partículas nas mãos no modo de combate)
 *     "terrain_affinity": true                  (opcional: o terreno muda forma e custo das skills V2; só
 *                                                o Elementalista, docs/FORJA_EFEITOS_V2.md 5.4)
 *     "stats": {"can_dodge": 1}                 (opcional: o que a classe soma nos números do personagem,
 *                                                {@link CharacterStats}; sem can_dodge a tecla de esquiva não faz nada)
 *   }
 *
 * <p>Classe <b>com</b> "trees": o jogador aprende as skills com pontos e monta a própria barra; o "skill_bar" é só a
 * barra sugerida. Classe <b>sem</b> "trees" (as do laboratório de combate): a barra é o "skill_bar", fixa, com todas
 * as skills no rank 1, como antes da árvore.
 *
 * <p>Todo personagem novo começa como {@link #DEFAULT} (Aprendiz, sem skill). A classe base e a evolução vêm por
 * recompensa de quest.
 */
public record ClassDefinition(String name, List<ResourceLocation> skillBar, List<Element> handElements,
                              boolean terrainAffinity, List<ResourceLocation> trees, List<Evolution> evolutions,
                              Map<String, Float> stats) {

    /**
     * Uma evolução: a classe, o nível mínimo e os pré-requisitos (basta um grupo de {@code any_of} estar completo;
     * lista vazia = nenhum). Também pede todos os pontos de skill gastos (docs/CLASSES_MAGO.md seção 2).
     */
    public record Evolution(ResourceLocation target, int level, List<List<SkillRequirement>> anyOf) {
        public static final Codec<Evolution> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                ResourceLocation.CODEC.fieldOf("class").forGetter(Evolution::target),
                Codec.intRange(1, StatFormulas.MAX_LEVEL).optionalFieldOf("level", 1).forGetter(Evolution::level),
                SkillRequirement.CODEC.listOf().listOf().optionalFieldOf("any_of", List.of())
                        .forGetter(Evolution::anyOf)
        ).apply(instance, Evolution::new));
    }

    /** As teclas de skill. */
    public static final int SKILL_BAR_SIZE = 10;
    /**
     * Os lugares da barra: 0 a 8 são a primeira skill de cada tecla e 9 a 17 a segunda (docs/INTERFACE_COMBATE.md 3.2), na
     * mesma ordem. O pedido de skill leva o lugar, e assim diz qual das duas o jogador viu.
     */
    public static final int SKILL_PLACES = SKILL_BAR_SIZE * 2;
    /** A classe de todo personagem novo: o Aprendiz, sem skill (docs/CLASSES_MAGO.md seção 2). */
    public static final ResourceLocation DEFAULT = ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "novice");
    /** Save sem classe gravada é de antes do Aprendiz, quando todos eram Mago. */
    public static final ResourceLocation LEGACY_DEFAULT = ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "mage");

    public static final Codec<ClassDefinition> CODEC = RecordCodecBuilder.create(instance -> instance.group(
            Codec.STRING.fieldOf("name").forGetter(ClassDefinition::name),
            ResourceLocation.CODEC.sizeLimitedListOf(SKILL_BAR_SIZE).optionalFieldOf("skill_bar", List.of())
                    .forGetter(ClassDefinition::skillBar),
            Element.CODEC.listOf().optionalFieldOf("hand_elements", List.of()).forGetter(ClassDefinition::handElements),
            Codec.BOOL.optionalFieldOf("terrain_affinity", false).forGetter(ClassDefinition::terrainAffinity),
            ResourceLocation.CODEC.listOf().optionalFieldOf("trees", List.of()).forGetter(ClassDefinition::trees),
            Evolution.CODEC.listOf().optionalFieldOf("evolutions", List.of()).forGetter(ClassDefinition::evolutions),
            Codec.unboundedMap(Codec.STRING, Codec.FLOAT).optionalFieldOf("stats", Map.of()).forGetter(ClassDefinition::stats)
    ).apply(instance, ClassDefinition::new));

    public static final DataDefinitions<ClassDefinition> CLASSES =
            new DataDefinitions<>("oldstories/class", CODEC, "classe");

    public static ClassDefinition get(ResourceLocation id) {
        return CLASSES.get(id);
    }

    /** A classe usa árvore de skills (pontos, ranks, barra do jogador)? */
    public boolean hasTree() {
        return !trees.isEmpty();
    }

    /** A evolução para essa classe, se esta classe evolui para ela. */
    public Optional<Evolution> evolutionTo(ResourceLocation target) {
        return evolutions.stream().filter(e -> e.target().equals(target)).findFirst();
    }

    /** Id da skill no slot (0 a 8) da barra fixa ou sugerida, ou null se vazio. */
    public ResourceLocation skillInSlot(int slot) {
        return slot >= 0 && slot < skillBar.size() ? skillBar.get(slot) : null;
    }

    /** "mage" vira "oldstories:mage" (saves antigos e diálogos escritos sem namespace). */
    public static ResourceLocation normalizeId(String id) {
        if (id == null || id.isEmpty()) {
            return DEFAULT;
        }
        ResourceLocation parsed = id.contains(":") ? ResourceLocation.tryParse(id)
                : ResourceLocation.tryBuild(OldStories.MODID, id);
        return parsed != null ? parsed : DEFAULT;
    }
}
