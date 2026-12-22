package com.oldstories.skill;

import java.util.List;
import java.util.Optional;

import com.mojang.serialization.Codec;
import com.mojang.serialization.DataResult;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import com.oldstories.data.DataDefinitions;

import net.minecraft.resources.ResourceLocation;

/**
 * Uma árvore de skills (docs/CLASSES_MAGO.md seção 6), lida de data/&lt;namespace&gt;/oldstories/skill_tree/&lt;id&gt;.json:
 * <pre>
 * {
 *   "name": "Mago",
 *   "nodes": [
 *     {"skill": "oldstories:arcane_bolt", "pos": [3, 0]},
 *     {"skill": "oldstories:arcane_blast", "pos": [1, 1], "requires": [{"skill": "oldstories:arcane_bolt", "rank": 2}]},
 *     {"skill": "oldstories:geyser", "pos": [5, 2], "flag": "marco:santuario_agua", "name": "Gêiser",
 *      "combos": ["Molhado + terra: Lamaçal"]}
 *   ]
 * }
 * </pre>
 * O rank máximo de cada nó é o da skill ({@code "ranks.max"} no JSON dela; 1 sem ranks). {@code pos} é coluna e linha
 * na tela da árvore. {@code requires_any}: basta um da lista, além de todos os de {@code requires} (o Salto Esmagador
 * pede o Arremesso ou o Arrastão). {@code flag}: o nó só abre com essa flag do jogador (quest, santuário). Nó cuja skill ainda não
 * existe fica "em construção": aparece trancado e não aceita ponto (a árvore pode ser escrita antes das skills); o
 * {@code name} do nó é o nome que ele mostra enquanto isso (com a skill pronta, vale o nome dela). {@code combos}: as
 * linhas "combina com" da dica.
 */
public record SkillTree(String name, List<Node> nodes) {

    public record Node(ResourceLocation skill, List<Integer> pos, List<SkillRequirement> requires,
                       List<SkillRequirement> requiresAny, Optional<String> flag, Optional<String> name,
                       List<String> combos) {
        public static final Codec<Node> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                ResourceLocation.CODEC.fieldOf("skill").forGetter(Node::skill),
                Codec.INT.listOf().optionalFieldOf("pos", List.of(0, 0)).forGetter(Node::pos),
                SkillRequirement.CODEC.listOf().optionalFieldOf("requires", List.of()).forGetter(Node::requires),
                SkillRequirement.CODEC.listOf().optionalFieldOf("requires_any", List.of()).forGetter(Node::requiresAny),
                Codec.STRING.optionalFieldOf("flag").forGetter(Node::flag),
                Codec.STRING.optionalFieldOf("name").forGetter(Node::name),
                Codec.STRING.listOf().optionalFieldOf("combos", List.of()).forGetter(Node::combos)
        ).apply(instance, Node::new));

        public int column() {
            return pos.isEmpty() ? 0 : pos.get(0);
        }

        public int row() {
            return pos.size() < 2 ? 0 : pos.get(1);
        }
    }

    private static final Codec<SkillTree> RAW = RecordCodecBuilder.create(instance -> instance.group(
            Codec.STRING.fieldOf("name").forGetter(SkillTree::name),
            Node.CODEC.listOf().fieldOf("nodes").forGetter(SkillTree::nodes)
    ).apply(instance, SkillTree::new));

    public static final Codec<SkillTree> CODEC = RAW.validate(tree -> {
        for (int i = 0; i < tree.nodes.size(); i++) {
            Node node = tree.nodes.get(i);
            for (int j = 0; j < i; j++) {
                if (tree.nodes.get(j).skill.equals(node.skill)) {
                    return DataResult.error(() -> "a skill " + node.skill + " aparece duas vezes na árvore");
                }
            }
            if (node.pos.size() != 2) {
                return DataResult.error(() -> "nó " + node.skill + ": \"pos\" é [coluna, linha]");
            }
        }
        return DataResult.success(tree);
    });

    public static final DataDefinitions<SkillTree> TREES =
            new DataDefinitions<>("oldstories/skill_tree", CODEC, "árvore de skills", true);

    public static SkillTree get(ResourceLocation id) {
        return TREES.get(id);
    }

    public Optional<Node> node(ResourceLocation skill) {
        return nodes.stream().filter(n -> n.skill.equals(skill)).findFirst();
    }
}
