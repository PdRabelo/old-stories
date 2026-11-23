package com.oldstories.dialogue;

import com.mojang.serialization.Codec;
import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import com.oldstories.data.TypedRegistry;
import com.oldstories.player.ClassDefinition;
import com.oldstories.player.PlayerStatsManager;
import com.oldstories.quest.QuestManager;
import com.oldstories.registry.ModAttachments;

import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.util.StringRepresentable;

/**
 * Tipos de condição de diálogo disponíveis no JSON.
 *
 *   { "type": "level_at_least", "level": 5 }
 *   { "type": "level_below", "level": 5 }          (nível menor que 5)
 *   { "type": "class", "class": "mage" }
 *   { "type": "has_flag", "flag": "heard_about_bandits" }
 *   { "type": "not_flag", "flag": "heard_about_bandits" }
 *   { "type": "money_at_least", "amount": 50 }
 *   { "type": "quest_state", "quest": "oldstories:road_threat", "state": "active" }
 *       estados: not_started, active (começou e não concluiu, inclusive pronta), ready (objetivos
 *       cumpridos, falta entregar), completed
 *   { "type": "quest_available", "quest": "oldstories:road_threat" }
 *       não começou e cumpre os requisitos (nível e quests anteriores)
 */
public final class DialogueConditions {
    private DialogueConditions() {}

    public static final TypedRegistry<DialogueCondition> REGISTRY =
            new TypedRegistry<>("Condição de diálogo", DialogueCondition::type);

    public record LevelAtLeast(int level) implements DialogueCondition {
        static final MapCodec<LevelAtLeast> CODEC = RecordCodecBuilder.mapCodec(instance -> instance.group(
                Codec.INT.fieldOf("level").forGetter(LevelAtLeast::level)
        ).apply(instance, LevelAtLeast::new));

        @Override
        public String type() {
            return "level_at_least";
        }

        @Override
        public boolean test(ServerPlayer player) {
            return PlayerStatsManager.get(player).getLevel() >= level;
        }
    }

    public record LevelBelow(int level) implements DialogueCondition {
        static final MapCodec<LevelBelow> CODEC = RecordCodecBuilder.mapCodec(instance -> instance.group(
                Codec.INT.fieldOf("level").forGetter(LevelBelow::level)
        ).apply(instance, LevelBelow::new));

        @Override
        public String type() {
            return "level_below";
        }

        @Override
        public boolean test(ServerPlayer player) {
            return PlayerStatsManager.get(player).getLevel() < level;
        }
    }

    public record IsClass(String playerClass) implements DialogueCondition {
        static final MapCodec<IsClass> CODEC = RecordCodecBuilder.mapCodec(instance -> instance.group(
                Codec.STRING.fieldOf("class").forGetter(IsClass::playerClass)
        ).apply(instance, IsClass::new));

        @Override
        public String type() {
            return "class";
        }

        @Override
        public boolean test(ServerPlayer player) {
            return PlayerStatsManager.get(player).getClassId().equals(ClassDefinition.normalizeId(playerClass));
        }
    }

    public record HasFlag(String flag) implements DialogueCondition {
        static final MapCodec<HasFlag> CODEC = RecordCodecBuilder.mapCodec(instance -> instance.group(
                Codec.STRING.fieldOf("flag").forGetter(HasFlag::flag)
        ).apply(instance, HasFlag::new));

        @Override
        public String type() {
            return "has_flag";
        }

        @Override
        public boolean test(ServerPlayer player) {
            return player.getData(ModAttachments.PLAYER_FLAGS).has(flag);
        }
    }

    public record NotFlag(String flag) implements DialogueCondition {
        static final MapCodec<NotFlag> CODEC = RecordCodecBuilder.mapCodec(instance -> instance.group(
                Codec.STRING.fieldOf("flag").forGetter(NotFlag::flag)
        ).apply(instance, NotFlag::new));

        @Override
        public String type() {
            return "not_flag";
        }

        @Override
        public boolean test(ServerPlayer player) {
            return !player.getData(ModAttachments.PLAYER_FLAGS).has(flag);
        }
    }

    public record MoneyAtLeast(int amount) implements DialogueCondition {
        static final MapCodec<MoneyAtLeast> CODEC = RecordCodecBuilder.mapCodec(instance -> instance.group(
                Codec.INT.fieldOf("amount").forGetter(MoneyAtLeast::amount)
        ).apply(instance, MoneyAtLeast::new));

        @Override
        public String type() {
            return "money_at_least";
        }

        @Override
        public boolean test(ServerPlayer player) {
            return PlayerStatsManager.get(player).getCoins() >= amount;
        }
    }

    public enum QuestStateName implements StringRepresentable {
        NOT_STARTED("not_started"), ACTIVE("active"), READY("ready"), COMPLETED("completed");

        public static final Codec<QuestStateName> CODEC = StringRepresentable.fromEnum(QuestStateName::values);
        private final String name;

        QuestStateName(String name) {
            this.name = name;
        }

        @Override
        public String getSerializedName() {
            return name;
        }

        boolean matches(QuestManager.State state) {
            return switch (this) {
                case NOT_STARTED -> state == QuestManager.State.NOT_STARTED;
                case ACTIVE -> state == QuestManager.State.ACTIVE || state == QuestManager.State.READY;
                case READY -> state == QuestManager.State.READY;
                case COMPLETED -> state == QuestManager.State.COMPLETED;
            };
        }
    }

    public record QuestState(ResourceLocation quest, QuestStateName state) implements DialogueCondition {
        static final MapCodec<QuestState> CODEC = RecordCodecBuilder.mapCodec(instance -> instance.group(
                ResourceLocation.CODEC.fieldOf("quest").forGetter(QuestState::quest),
                QuestStateName.CODEC.fieldOf("state").forGetter(QuestState::state)
        ).apply(instance, QuestState::new));

        @Override
        public String type() {
            return "quest_state";
        }

        @Override
        public boolean test(ServerPlayer player) {
            return state.matches(QuestManager.state(player, quest));
        }
    }

    public record QuestAvailable(ResourceLocation quest) implements DialogueCondition {
        static final MapCodec<QuestAvailable> CODEC = RecordCodecBuilder.mapCodec(instance -> instance.group(
                ResourceLocation.CODEC.fieldOf("quest").forGetter(QuestAvailable::quest)
        ).apply(instance, QuestAvailable::new));

        @Override
        public String type() {
            return "quest_available";
        }

        @Override
        public boolean test(ServerPlayer player) {
            return QuestManager.isAvailable(player, quest);
        }
    }

    static {
        REGISTRY.register("quest_state", QuestState.CODEC);
        REGISTRY.register("quest_available", QuestAvailable.CODEC);
        REGISTRY.register("money_at_least", MoneyAtLeast.CODEC);
        REGISTRY.register("level_at_least", LevelAtLeast.CODEC);
        REGISTRY.register("level_below", LevelBelow.CODEC);
        REGISTRY.register("class", IsClass.CODEC);
        REGISTRY.register("has_flag", HasFlag.CODEC);
        REGISTRY.register("not_flag", NotFlag.CODEC);
    }

    public static final Codec<DialogueCondition> CODEC = REGISTRY.codec();
}
