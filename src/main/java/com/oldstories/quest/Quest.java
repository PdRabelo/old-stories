package com.oldstories.quest;

import java.util.List;
import java.util.Map;
import java.util.Optional;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import com.oldstories.data.ModCodecs;
import com.oldstories.dialogue.DialogueAction;
import com.oldstories.dialogue.DialogueActions;
import com.oldstories.dialogue.DialogueCondition;
import com.oldstories.dialogue.DialogueConditions;

import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.item.ItemStack;

/**
 * Uma quest, lida de data/&lt;namespace&gt;/oldstories/quest/&lt;id&gt;.json.
 *
 *   {
 *     "name": "Ameaça na estrada",
 *     "description": "Texto do diário.",
 *     "requires": { "level": 1, "quests": ["oldstories:outra_quest"], "class": "oldstories:mage",
 *                   "conditions": [ { "type": "faction_at_least", "faction": "guarda", "value": 20 } ] },
 *     "objectives": [ { "type": "kill", "mob": "oldstories:bandit", "count": 4 } ],
 *     "turn_in": "oldstories:guard_captain",
 *     "giver": "oldstories:guard_captain",
 *     "rewards": { "xp": 80, "coins": 20, "items": [ { "item": "minecraft:bread", "count": 3 } ],
 *                  "flags": ["marco:algum_marcador"], "class": "oldstories:elementalist",
 *                  "factions": { "guarda": 10 }, "actions": [ { "type": "start_quest", "quest": "..." } ] },
 *     "retired": false,
 *     "contract": { "weight": 3, "when": [ { "type": "global_event", "event": "feira" } ] },
 *     "on_accept": [ { "type": "give_item", "item": "minecraft:bread" } ]
 *   }
 *
 * - Todos os objetivos correm ao mesmo tempo; com todos cumpridos, a quest fica "pronta".
 * - "turn_in": NPC a quem entregar (pela ação de diálogo complete_quest). Sem ele, a quest
 *   se completa sozinha assim que fica pronta.
 * - "giver": quem oferece (só informativo hoje).
 * - "retired": aposentada (HISTORIA_MODELO.md seção 5): nunca mais fica disponível; quem já está nela termina.
 * - "contract": contrato da Guilda (HISTORIA_MODELO.md seção 13). Só se pega num quadro ({@code ContractBoards});
 *   ao entregar não vai para as concluídas: conta quantas vezes foi feito e pode voltar. "weight" é a chance no
 *   sorteio e "when" são condições do mundo (as que não precisam de jogador) para entrar no sorteio.
 * - "on_accept": ações de quando a quest é aceita fora do diálogo (no cartaz). No diálogo, elas já estão na opção
 *   de aceitar, gerada pelo compilador.
 * - Este JSON é gerado de historia/ por `python -m historia compilar --instalar`; não edite à mão.
 */
public record Quest(String name, String description, Requirements requires, List<QuestObjective> objectives,
                    Optional<ResourceLocation> turnIn, Optional<ResourceLocation> giver, Rewards rewards,
                    boolean retired, Optional<Contract> contract, List<DialogueAction> onAccept) {

    public static final Codec<Quest> CODEC = RecordCodecBuilder.create(instance -> instance.group(
            Codec.STRING.fieldOf("name").forGetter(Quest::name),
            Codec.STRING.optionalFieldOf("description", "").forGetter(Quest::description),
            Requirements.CODEC.optionalFieldOf("requires", Requirements.NONE).forGetter(Quest::requires),
            QuestObjectives.CODEC.listOf().fieldOf("objectives").forGetter(Quest::objectives),
            ResourceLocation.CODEC.optionalFieldOf("turn_in").forGetter(Quest::turnIn),
            ResourceLocation.CODEC.optionalFieldOf("giver").forGetter(Quest::giver),
            Rewards.CODEC.optionalFieldOf("rewards", Rewards.NONE).forGetter(Quest::rewards),
            Codec.BOOL.optionalFieldOf("retired", false).forGetter(Quest::retired),
            Contract.CODEC.optionalFieldOf("contract").forGetter(Quest::contract),
            DialogueActions.CODEC.listOf().optionalFieldOf("on_accept", List.of()).forGetter(Quest::onAccept)
    ).apply(instance, Quest::new));

    public boolean isContract() {
        return contract.isPresent();
    }

    /** Contrato da Guilda: chance no sorteio do quadro e condições do mundo para entrar nele. */
    public record Contract(int weight, List<DialogueCondition> when) {
        public static final Codec<Contract> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                Codec.intRange(1, 1000).optionalFieldOf("weight", 1).forGetter(Contract::weight),
                DialogueConditions.CODEC.listOf().optionalFieldOf("when", List.of()).forGetter(Contract::when)
        ).apply(instance, Contract::new));
    }

    /**
     * O que precisa para começar: nível mínimo, quests já concluídas, (opcional) a classe atual e qualquer outra
     * condição de diálogo (facção, marco, evento global...).
     */
    public record Requirements(int level, List<ResourceLocation> quests, Optional<ResourceLocation> playerClass,
                               List<DialogueCondition> conditions) {
        public static final Requirements NONE = new Requirements(1, List.of(), Optional.empty(), List.of());

        public static final Codec<Requirements> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                Codec.intRange(1, 1000).optionalFieldOf("level", 1).forGetter(Requirements::level),
                ResourceLocation.CODEC.listOf().optionalFieldOf("quests", List.of()).forGetter(Requirements::quests),
                ResourceLocation.CODEC.optionalFieldOf("class").forGetter(Requirements::playerClass),
                DialogueConditions.CODEC.listOf().optionalFieldOf("conditions", List.of())
                        .forGetter(Requirements::conditions)
        ).apply(instance, Requirements::new));
    }

    /**
     * "class": troca a classe do jogador ao entregar (é assim que a evolução acontece).
     * "factions": reputação ganha (ou perdida) por facção. "actions": ações de diálogo extras (sem NPC).
     */
    public record Rewards(int xp, int coins, List<ItemReward> items, List<String> flags,
                          Optional<ResourceLocation> playerClass, Map<String, Integer> factions,
                          List<DialogueAction> actions) {
        public static final Rewards NONE = new Rewards(0, 0, List.of(), List.of(), Optional.empty(), Map.of(),
                List.of());

        public static final Codec<Rewards> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                Codec.intRange(0, 1_000_000).optionalFieldOf("xp", 0).forGetter(Rewards::xp),
                Codec.intRange(0, 1_000_000).optionalFieldOf("coins", 0).forGetter(Rewards::coins),
                ItemReward.CODEC.listOf().optionalFieldOf("items", List.of()).forGetter(Rewards::items),
                Codec.STRING.listOf().optionalFieldOf("flags", List.of()).forGetter(Rewards::flags),
                ResourceLocation.CODEC.optionalFieldOf("class").forGetter(Rewards::playerClass),
                Codec.unboundedMap(Codec.STRING, Codec.INT).optionalFieldOf("factions", Map.of())
                        .forGetter(Rewards::factions),
                DialogueActions.CODEC.listOf().optionalFieldOf("actions", List.of()).forGetter(Rewards::actions)
        ).apply(instance, Rewards::new));
    }

    /** Item de recompensa; "item" aceita id ou objeto com componentes, "count" multiplica o pacote. */
    public record ItemReward(ItemStack item, int count) {
        public static final Codec<ItemReward> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                ModCodecs.ITEM_STACK.fieldOf("item").forGetter(ItemReward::item),
                Codec.intRange(1, 10_000).optionalFieldOf("count", 1).forGetter(ItemReward::count)
        ).apply(instance, ItemReward::new));
    }
}
