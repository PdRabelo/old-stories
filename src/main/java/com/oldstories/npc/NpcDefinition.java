package com.oldstories.npc;

import java.util.Optional;
import java.util.Set;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import com.oldstories.data.DataDefinitions;

import net.minecraft.resources.ResourceLocation;

/**
 * Definição de um NPC, lida de data/&lt;namespace&gt;/oldstories/npc/&lt;id&gt;.json.
 * O NPC em si é colocado no mundo por um GM (/oldstories npc spawn) e fica salvo no mundo;
 * nome, aparência e diálogo vêm sempre daqui, então editar o JSON + /reload atualiza o NPC.
 */
public record NpcDefinition(String name, Optional<String> title, ResourceLocation texture,
                            Optional<ResourceLocation> dialogue) {

    public static final Codec<NpcDefinition> CODEC = RecordCodecBuilder.create(instance -> instance.group(
            Codec.STRING.fieldOf("name").forGetter(NpcDefinition::name),
            Codec.STRING.optionalFieldOf("title").forGetter(NpcDefinition::title),
            ResourceLocation.CODEC.fieldOf("texture").forGetter(NpcDefinition::texture),
            ResourceLocation.CODEC.optionalFieldOf("dialogue").forGetter(NpcDefinition::dialogue)
    ).apply(instance, NpcDefinition::new));

    public static final DataDefinitions<NpcDefinition> DEFINITIONS =
            new DataDefinitions<>("oldstories/npc", CODEC, "NPC");

    public static NpcDefinition get(ResourceLocation id) {
        return DEFINITIONS.get(id);
    }

    /** Nome do NPC para textos (ex.: "Aldric"); o id, se a definição não existir. */
    public static String displayName(ResourceLocation id) {
        NpcDefinition definition = get(id);
        return definition != null ? definition.name() : String.valueOf(id);
    }

    public static Set<ResourceLocation> ids() {
        return DEFINITIONS.ids();
    }
}
