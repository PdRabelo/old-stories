package com.oldstories.player;

import java.util.List;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import com.oldstories.OldStories;
import com.oldstories.data.DataDefinitions;
import com.oldstories.skill.Element;

import net.minecraft.resources.ResourceLocation;

/**
 * Uma classe jogável, lida de data/&lt;namespace&gt;/oldstories/class/&lt;id&gt;.json.
 *
 *   {
 *     "name": "Elementalista",
 *     "skill_bar": ["oldstories:arcane_bolt", "oldstories:water_jet", ...],   (até 9; posição = tecla)
 *     "hand_elements": ["water", "earth"],      (opcional: partículas nas mãos no modo de combate)
 *     "terrain_affinity": true                  (opcional: o terreno muda forma e custo das skills V2; só
 *                                                o Elementalista, docs/FORJA_EFEITOS_V2.md 5.4)
 *   }
 *
 * Todo personagem começa como {@link #DEFAULT} (Mago). A evolução troca a classe por recompensa de quest.
 */
public record ClassDefinition(String name, List<ResourceLocation> skillBar, List<Element> handElements,
                              boolean terrainAffinity) {

    public static final int SKILL_BAR_SIZE = 9;
    public static final ResourceLocation DEFAULT = ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "mage");

    public static final Codec<ClassDefinition> CODEC = RecordCodecBuilder.create(instance -> instance.group(
            Codec.STRING.fieldOf("name").forGetter(ClassDefinition::name),
            ResourceLocation.CODEC.sizeLimitedListOf(SKILL_BAR_SIZE).optionalFieldOf("skill_bar", List.of())
                    .forGetter(ClassDefinition::skillBar),
            Element.CODEC.listOf().optionalFieldOf("hand_elements", List.of()).forGetter(ClassDefinition::handElements),
            Codec.BOOL.optionalFieldOf("terrain_affinity", false).forGetter(ClassDefinition::terrainAffinity)
    ).apply(instance, ClassDefinition::new));

    public static final DataDefinitions<ClassDefinition> CLASSES =
            new DataDefinitions<>("oldstories/class", CODEC, "classe");

    public static ClassDefinition get(ResourceLocation id) {
        return CLASSES.get(id);
    }

    /** Id da skill no slot (0 a 8), ou null se vazio. */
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
