package com.oldstories.dialogue;

import java.util.List;
import java.util.Map;
import java.util.Optional;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;

import net.minecraft.server.level.ServerPlayer;

/**
 * Uma árvore de diálogo, lida de data/&lt;namespace&gt;/oldstories/dialogue/&lt;id&gt;.json.
 *
 * - "nodes": cada fala do NPC (texto + opções de resposta). Uma opção sem "next" encerra a conversa.
 * - "start": o nó inicial padrão.
 * - "entry_points" (opcional): nós iniciais alternativos, testados em ordem antes do "start".
 *   Ex.: cumprimentar diferente quem já conversou antes.
 *
 * Nos textos, %player% vira o nome do jogador e %npc% o nome do NPC. O aluguel de oficina acrescenta %rent_price%,
 * %rent_minutes%, %rent_free%, %rent_wait%, %rent_left%, %extend_price%, %extend_minutes%, %pawn_fee% e
 * %pawn_count% (ver {@code Rentals.placeholders}).
 */
public record Dialogue(String start, List<EntryPoint> entryPoints, Map<String, Node> nodes) {

    public static final Codec<Dialogue> CODEC = RecordCodecBuilder.create(instance -> instance.group(
            Codec.STRING.fieldOf("start").forGetter(Dialogue::start),
            EntryPoint.CODEC.listOf().optionalFieldOf("entry_points", List.of()).forGetter(Dialogue::entryPoints),
            Codec.unboundedMap(Codec.STRING, Node.CODEC).fieldOf("nodes").forGetter(Dialogue::nodes)
    ).apply(instance, Dialogue::new));

    /** O primeiro ponto de entrada cujas condições o jogador cumpre; senão, "start". */
    public String entryNode(ServerPlayer player) {
        for (EntryPoint entry : entryPoints) {
            if (DialogueCondition.all(entry.conditions(), player)) {
                return entry.node();
            }
        }
        return start;
    }

    public record EntryPoint(String node, List<DialogueCondition> conditions) {
        public static final Codec<EntryPoint> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                Codec.STRING.fieldOf("node").forGetter(EntryPoint::node),
                DialogueConditions.CODEC.listOf().optionalFieldOf("conditions", List.of()).forGetter(EntryPoint::conditions)
        ).apply(instance, EntryPoint::new));
    }

    /**
     * Uma fala do NPC e as respostas possíveis. {@code gesture} é o que o corpo dele faz (assets/oldstories/interface/gestures.json) e
     * {@code shot} o plano da câmera: close, medium (padrão) ou wide. Os dois são só do cliente (docs/CONVERSA.md).
     */
    public record Node(String text, List<Option> options, String gesture, String shot) {
        public static final Codec<Node> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                Codec.STRING.fieldOf("text").forGetter(Node::text),
                Option.CODEC.listOf().optionalFieldOf("options", List.of()).forGetter(Node::options),
                Codec.STRING.optionalFieldOf("gesture", "").forGetter(Node::gesture),
                Codec.STRING.optionalFieldOf("shot", "medium").forGetter(Node::shot)
        ).apply(instance, Node::new));
    }

    /**
     * Uma resposta do jogador. Só aparece se as condições forem cumpridas.
     * Ao escolher, as ações rodam e a conversa vai para "next" (ou termina, se não houver).
     */
    public record Option(String text, Optional<String> next, List<DialogueCondition> conditions,
                         List<DialogueAction> actions) {
        public static final Codec<Option> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                Codec.STRING.fieldOf("text").forGetter(Option::text),
                Codec.STRING.optionalFieldOf("next").forGetter(Option::next),
                DialogueConditions.CODEC.listOf().optionalFieldOf("conditions", List.of()).forGetter(Option::conditions),
                DialogueActions.CODEC.listOf().optionalFieldOf("actions", List.of()).forGetter(Option::actions)
        ).apply(instance, Option::new));
    }
}
