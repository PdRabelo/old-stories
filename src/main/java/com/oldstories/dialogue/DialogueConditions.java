package com.oldstories.dialogue;

import com.mojang.serialization.Codec;
import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import com.oldstories.data.TypedRegistry;
import com.oldstories.player.PlayerStatsManager;
import com.oldstories.registry.ModAttachments;

import net.minecraft.server.level.ServerPlayer;

/**
 * Tipos de condição de diálogo disponíveis no JSON.
 *
 *   { "type": "level_at_least", "level": 5 }
 *   { "type": "class", "class": "mage" }
 *   { "type": "has_flag", "flag": "heard_about_bandits" }
 *   { "type": "not_flag", "flag": "heard_about_bandits" }
 *   { "type": "money_at_least", "amount": 50 }
 *
 * (No M7 entra "quest_stage".)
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
            return PlayerStatsManager.get(player).getPlayerClass().id().equals(playerClass);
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

    static {
        REGISTRY.register("money_at_least", MoneyAtLeast.CODEC);
        REGISTRY.register("level_at_least", LevelAtLeast.CODEC);
        REGISTRY.register("class", IsClass.CODEC);
        REGISTRY.register("has_flag", HasFlag.CODEC);
        REGISTRY.register("not_flag", NotFlag.CODEC);
    }

    public static final Codec<DialogueCondition> CODEC = REGISTRY.codec();
}
