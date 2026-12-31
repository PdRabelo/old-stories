package com.oldstories.npc;

import java.util.List;
import java.util.Optional;
import java.util.Set;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import com.oldstories.data.DataDefinitions;
import com.oldstories.dialogue.DialogueCondition;
import com.oldstories.dialogue.DialogueConditions;

import net.minecraft.resources.ResourceLocation;

/**
 * Definição de um NPC, lida de data/&lt;namespace&gt;/oldstories/npc/&lt;id&gt;.json (gerada de historia/ por
 * `python -m historia compilar --instalar`).
 *
 *   { "name": "Aldric", "title": "Capitão da Guarda", "texture": "...", "dialogue": "oldstories:guard_captain",
 *     "faction": "guarda", "occupant": "campina/capitao",
 *     "position": { "x": 10.5, "y": 64, "z": -3.5, "yaw": 90, "dimension": "minecraft:overworld" },
 *     "visible_when": [ { "type": "global_event", "event": "feira" } ], "retired": false }
 *
 * - Sem "position": o NPC é colocado por um GM (/oldstories npc spawn) e fica salvo no mundo.
 * - Com "position": o servidor garante sozinho que ele existe uma vez ali ({@link NpcManager}), enquanto
 *   "visible_when" valer (só condições de mundo: evento global, estado de região) e ele não estiver "retired".
 * - Nome, aparência e diálogo vêm sempre daqui, então editar o JSON + /reload atualiza o NPC.
 */
public record NpcDefinition(String name, Optional<String> title, ResourceLocation texture,
                            Optional<ResourceLocation> dialogue, Optional<String> faction, Optional<String> occupant,
                            Optional<Position> position, List<DialogueCondition> visibleWhen, boolean retired,
                            Optional<CameraHint> camera) {

    /**
     * O enquadramento da conversa, para o NPC que pede um fundo certo (o ferreiro com a forja atrás). {@code yaw}: para onde a câmera
     * olha, o número do F3 de quem está no lugar dela; {@code distance} multiplica a distância; {@code height} soma em blocos.
     */
    public record CameraHint(Optional<Float> yaw, float distance, float height) {
        public static final Codec<CameraHint> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                Codec.FLOAT.optionalFieldOf("yaw").forGetter(CameraHint::yaw),
                Codec.FLOAT.optionalFieldOf("distance", 1F).forGetter(CameraHint::distance),
                Codec.FLOAT.optionalFieldOf("height", 0F).forGetter(CameraHint::height)
        ).apply(instance, CameraHint::new));

        public static final CameraHint NONE = new CameraHint(Optional.empty(), 1F, 0F);
    }

    /** Onde o NPC fica (centro do bloco é .5), para onde olha e em qual dimensão. */
    public record Position(double x, double y, double z, float yaw, ResourceLocation dimension) {
        public static final Codec<Position> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                Codec.DOUBLE.fieldOf("x").forGetter(Position::x),
                Codec.DOUBLE.fieldOf("y").forGetter(Position::y),
                Codec.DOUBLE.fieldOf("z").forGetter(Position::z),
                Codec.FLOAT.optionalFieldOf("yaw", 0F).forGetter(Position::yaw),
                ResourceLocation.CODEC.optionalFieldOf("dimension", ResourceLocation.withDefaultNamespace("overworld"))
                        .forGetter(Position::dimension)
        ).apply(instance, Position::new));
    }

    public static final Codec<NpcDefinition> CODEC = RecordCodecBuilder.create(instance -> instance.group(
            Codec.STRING.fieldOf("name").forGetter(NpcDefinition::name),
            Codec.STRING.optionalFieldOf("title").forGetter(NpcDefinition::title),
            ResourceLocation.CODEC.fieldOf("texture").forGetter(NpcDefinition::texture),
            ResourceLocation.CODEC.optionalFieldOf("dialogue").forGetter(NpcDefinition::dialogue),
            Codec.STRING.optionalFieldOf("faction").forGetter(NpcDefinition::faction),
            Codec.STRING.optionalFieldOf("occupant").forGetter(NpcDefinition::occupant),
            Position.CODEC.optionalFieldOf("position").forGetter(NpcDefinition::position),
            DialogueConditions.CODEC.listOf().optionalFieldOf("visible_when", List.of())
                    .forGetter(NpcDefinition::visibleWhen),
            Codec.BOOL.optionalFieldOf("retired", false).forGetter(NpcDefinition::retired),
            CameraHint.CODEC.optionalFieldOf("camera").forGetter(NpcDefinition::camera)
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
