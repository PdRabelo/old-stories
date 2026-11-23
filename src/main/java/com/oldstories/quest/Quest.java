package com.oldstories.quest;

import java.util.List;
import java.util.Optional;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import com.oldstories.data.ModCodecs;

import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.item.ItemStack;

/**
 * Uma quest, lida de data/&lt;namespace&gt;/oldstories/quest/&lt;id&gt;.json.
 *
 *   {
 *     "name": "Ameaça na estrada",
 *     "description": "Texto do diário.",
 *     "requires": { "level": 1, "quests": ["oldstories:outra_quest"], "class": "oldstories:mage" },
 *     "objectives": [ { "type": "kill", "mob": "oldstories:bandit", "count": 4 } ],
 *     "turn_in": "oldstories:guard_captain",
 *     "rewards": { "xp": 80, "coins": 20, "items": [ { "item": "minecraft:bread", "count": 3 } ],
 *                  "flags": ["algum_marcador"], "class": "oldstories:elementalist" }
 *   }
 *
 * - Todos os objetivos correm ao mesmo tempo; com todos cumpridos, a quest fica "pronta".
 * - "turn_in": NPC a quem entregar (pela ação de diálogo complete_quest). Sem ele, a quest
 *   se completa sozinha assim que fica pronta.
 * - Para uma cadeia, use "requires.quests" e conte a história pelos diálogos.
 */
public record Quest(String name, String description, Requirements requires, List<QuestObjective> objectives,
                    Optional<ResourceLocation> turnIn, Rewards rewards) {

    public static final Codec<Quest> CODEC = RecordCodecBuilder.create(instance -> instance.group(
            Codec.STRING.fieldOf("name").forGetter(Quest::name),
            Codec.STRING.optionalFieldOf("description", "").forGetter(Quest::description),
            Requirements.CODEC.optionalFieldOf("requires", Requirements.NONE).forGetter(Quest::requires),
            QuestObjectives.CODEC.listOf().fieldOf("objectives").forGetter(Quest::objectives),
            ResourceLocation.CODEC.optionalFieldOf("turn_in").forGetter(Quest::turnIn),
            Rewards.CODEC.optionalFieldOf("rewards", Rewards.NONE).forGetter(Quest::rewards)
    ).apply(instance, Quest::new));

    /** O que precisa para começar: nível mínimo, quests já concluídas e (opcional) a classe atual. */
    public record Requirements(int level, List<ResourceLocation> quests, Optional<ResourceLocation> playerClass) {
        public static final Requirements NONE = new Requirements(1, List.of(), Optional.empty());
        public static final Codec<Requirements> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                Codec.intRange(1, 1000).optionalFieldOf("level", 1).forGetter(Requirements::level),
                ResourceLocation.CODEC.listOf().optionalFieldOf("quests", List.of()).forGetter(Requirements::quests),
                ResourceLocation.CODEC.optionalFieldOf("class").forGetter(Requirements::playerClass)
        ).apply(instance, Requirements::new));
    }

    /** "class": troca a classe do jogador ao entregar (é assim que a evolução acontece). */
    public record Rewards(int xp, int coins, List<ItemReward> items, List<String> flags,
                          Optional<ResourceLocation> playerClass) {
        public static final Rewards NONE = new Rewards(0, 0, List.of(), List.of(), Optional.empty());
        public static final Codec<Rewards> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                Codec.intRange(0, 1_000_000).optionalFieldOf("xp", 0).forGetter(Rewards::xp),
                Codec.intRange(0, 1_000_000).optionalFieldOf("coins", 0).forGetter(Rewards::coins),
                ItemReward.CODEC.listOf().optionalFieldOf("items", List.of()).forGetter(Rewards::items),
                Codec.STRING.listOf().optionalFieldOf("flags", List.of()).forGetter(Rewards::flags),
                ResourceLocation.CODEC.optionalFieldOf("class").forGetter(Rewards::playerClass)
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
