package com.oldstories.dialogue;

import java.util.List;

import com.mojang.serialization.Codec;
import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import com.oldstories.data.TypedRegistry;
import com.oldstories.player.ClassDefinition;
import com.oldstories.player.PlayerStatsManager;
import com.oldstories.profession.ProfessionDefinition;
import com.oldstories.profession.ProfessionManager;
import com.oldstories.quest.QuestManager;
import com.oldstories.registry.ModAttachments;
import com.oldstories.story.Factions;
import com.oldstories.story.RegionState;
import com.oldstories.story.WorldFacts;

import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.MinecraftServer;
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
 *
 * Do modelo de história (HISTORIA_MODELO.md seção 8):
 *   { "type": "not", "conditions": [ ... ] }       nem todas valem
 *   { "type": "any_of", "conditions": [ ... ] }    pelo menos uma vale
 *   { "type": "all_of", "conditions": [ ... ] }    todas valem
 *   { "type": "faction_at_least", "faction": "guarda", "value": 20 }
 *   { "type": "faction_below", "faction": "guarda", "value": 0 }
 *   { "type": "global_event", "event": "feira" }                       fato global (WorldFacts)
 *   { "type": "region_state", "region": "campina", "op": ">=", "state": "ameacada" }
 *
 * Profissões (OFICIOS_FERRARIA.md seção 4):
 *   { "type": "has_profession", "profession": "oldstories:mining" }
 *   { "type": "profession_level_at_least", "profession": "oldstories:mining", "level": 10 }
 *   { "type": "profession_slot_free", "kind": "craft" }          (gathering ou craft)
 *
 * Aluguel de oficina (OFICIOS_FERRARIA.md seção 10), com o id do NPC que aluga:
 *   { "type": "forge_renting", "rental": "oldstories:ferreiro" }   tem contrato ativo com ele
 *   { "type": "forge_pawned", "rental": "oldstories:ferreiro" }    ele guarda peças do jogador no penhor
 */
public final class DialogueConditions {
    private DialogueConditions() {}

    public static final TypedRegistry<DialogueCondition> REGISTRY =
            new TypedRegistry<>("Condição de diálogo", DialogueCondition::type);

    /** Para condições que contêm condições (not, any_of, all_of). */
    private static final Codec<DialogueCondition> NESTED = REGISTRY.lazyCodec();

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

    // --- Combinações ---

    /** Valor de mundo de uma lista (todas valem): null se alguma depende de jogador. */
    private static Boolean allWorld(List<DialogueCondition> conditions, MinecraftServer server) {
        boolean all = true;
        for (DialogueCondition condition : conditions) {
            Boolean value = condition.testWorld(server);
            if (value == null) {
                return null;
            }
            all &= value;
        }
        return all;
    }

    public record Not(List<DialogueCondition> conditions) implements DialogueCondition {
        static final MapCodec<Not> CODEC = RecordCodecBuilder.mapCodec(instance -> instance.group(
                NESTED.listOf().fieldOf("conditions").forGetter(Not::conditions)
        ).apply(instance, Not::new));

        @Override
        public String type() {
            return "not";
        }

        @Override
        public boolean test(ServerPlayer player) {
            return !DialogueCondition.all(conditions, player);
        }

        @Override
        public Boolean testWorld(MinecraftServer server) {
            Boolean all = allWorld(conditions, server);
            return all == null ? null : !all;
        }
    }

    public record AllOf(List<DialogueCondition> conditions) implements DialogueCondition {
        static final MapCodec<AllOf> CODEC = RecordCodecBuilder.mapCodec(instance -> instance.group(
                NESTED.listOf().fieldOf("conditions").forGetter(AllOf::conditions)
        ).apply(instance, AllOf::new));

        @Override
        public String type() {
            return "all_of";
        }

        @Override
        public boolean test(ServerPlayer player) {
            return DialogueCondition.all(conditions, player);
        }

        @Override
        public Boolean testWorld(MinecraftServer server) {
            return allWorld(conditions, server);
        }
    }

    public record AnyOf(List<DialogueCondition> conditions) implements DialogueCondition {
        static final MapCodec<AnyOf> CODEC = RecordCodecBuilder.mapCodec(instance -> instance.group(
                NESTED.listOf().fieldOf("conditions").forGetter(AnyOf::conditions)
        ).apply(instance, AnyOf::new));

        @Override
        public String type() {
            return "any_of";
        }

        @Override
        public boolean test(ServerPlayer player) {
            for (DialogueCondition condition : conditions) {
                if (condition.test(player)) {
                    return true;
                }
            }
            return false;
        }

        @Override
        public Boolean testWorld(MinecraftServer server) {
            boolean any = false;
            for (DialogueCondition condition : conditions) {
                Boolean value = condition.testWorld(server);
                if (value == null) {
                    return null;
                }
                any |= value;
            }
            return any;
        }
    }

    // --- Facções e fatos globais ---

    public record FactionAtLeast(String faction, int value) implements DialogueCondition {
        static final MapCodec<FactionAtLeast> CODEC = RecordCodecBuilder.mapCodec(instance -> instance.group(
                Codec.STRING.fieldOf("faction").forGetter(FactionAtLeast::faction),
                Codec.INT.fieldOf("value").forGetter(FactionAtLeast::value)
        ).apply(instance, FactionAtLeast::new));

        @Override
        public String type() {
            return "faction_at_least";
        }

        @Override
        public boolean test(ServerPlayer player) {
            return Factions.get(player, faction) >= value;
        }
    }

    public record FactionBelow(String faction, int value) implements DialogueCondition {
        static final MapCodec<FactionBelow> CODEC = RecordCodecBuilder.mapCodec(instance -> instance.group(
                Codec.STRING.fieldOf("faction").forGetter(FactionBelow::faction),
                Codec.INT.fieldOf("value").forGetter(FactionBelow::value)
        ).apply(instance, FactionBelow::new));

        @Override
        public String type() {
            return "faction_below";
        }

        @Override
        public boolean test(ServerPlayer player) {
            return Factions.get(player, faction) < value;
        }
    }

    public record GlobalEvent(String event) implements DialogueCondition {
        static final MapCodec<GlobalEvent> CODEC = RecordCodecBuilder.mapCodec(instance -> instance.group(
                Codec.STRING.fieldOf("event").forGetter(GlobalEvent::event)
        ).apply(instance, GlobalEvent::new));

        @Override
        public String type() {
            return "global_event";
        }

        @Override
        public boolean test(ServerPlayer player) {
            return testWorld(player.server);
        }

        @Override
        public Boolean testWorld(MinecraftServer server) {
            return WorldFacts.get(server).hasEvent(event);
        }
    }

    public record RegionStateIs(String region, String op, RegionState state) implements DialogueCondition {
        static final MapCodec<RegionStateIs> CODEC = RecordCodecBuilder.mapCodec(instance -> instance.group(
                Codec.STRING.fieldOf("region").forGetter(RegionStateIs::region),
                Codec.STRING.optionalFieldOf("op", "==").forGetter(RegionStateIs::op),
                RegionState.CODEC.fieldOf("state").forGetter(RegionStateIs::state)
        ).apply(instance, RegionStateIs::new));

        @Override
        public String type() {
            return "region_state";
        }

        @Override
        public boolean test(ServerPlayer player) {
            return testWorld(player.server);
        }

        @Override
        public Boolean testWorld(MinecraftServer server) {
            int current = WorldFacts.get(server).region(region).ordinal();
            int target = state.ordinal();
            return switch (op) {
                case ">=" -> current >= target;
                case "<=" -> current <= target;
                default -> current == target;
            };
        }
    }

    public record HasProfession(ResourceLocation profession) implements DialogueCondition {
        static final MapCodec<HasProfession> CODEC = RecordCodecBuilder.mapCodec(instance -> instance.group(
                ResourceLocation.CODEC.fieldOf("profession").forGetter(HasProfession::profession)
        ).apply(instance, HasProfession::new));

        @Override
        public String type() {
            return "has_profession";
        }

        @Override
        public boolean test(ServerPlayer player) {
            return ProfessionManager.has(player, profession);
        }
    }

    public record ProfessionLevelAtLeast(ResourceLocation profession, int level) implements DialogueCondition {
        static final MapCodec<ProfessionLevelAtLeast> CODEC = RecordCodecBuilder.mapCodec(instance -> instance.group(
                ResourceLocation.CODEC.fieldOf("profession").forGetter(ProfessionLevelAtLeast::profession),
                Codec.INT.fieldOf("level").forGetter(ProfessionLevelAtLeast::level)
        ).apply(instance, ProfessionLevelAtLeast::new));

        @Override
        public String type() {
            return "profession_level_at_least";
        }

        @Override
        public boolean test(ServerPlayer player) {
            return ProfessionManager.level(player, profession) >= level;
        }
    }

    public record ProfessionSlotFree(ProfessionDefinition.Kind kind) implements DialogueCondition {
        static final MapCodec<ProfessionSlotFree> CODEC = RecordCodecBuilder.mapCodec(instance -> instance.group(
                ProfessionDefinition.Kind.CODEC.fieldOf("kind").forGetter(ProfessionSlotFree::kind)
        ).apply(instance, ProfessionSlotFree::new));

        @Override
        public String type() {
            return "profession_slot_free";
        }

        @Override
        public boolean test(ServerPlayer player) {
            return ProfessionManager.slotFree(player, kind);
        }
    }

    public record ForgeRenting(ResourceLocation rental) implements DialogueCondition {
        static final MapCodec<ForgeRenting> CODEC = RecordCodecBuilder.mapCodec(instance -> instance.group(
                ResourceLocation.CODEC.fieldOf("rental").forGetter(ForgeRenting::rental)
        ).apply(instance, ForgeRenting::new));

        @Override
        public String type() {
            return "forge_renting";
        }

        @Override
        public boolean test(ServerPlayer player) {
            return com.oldstories.smithing.Rentals.hasContract(player, rental);
        }
    }

    public record ForgePawned(ResourceLocation rental) implements DialogueCondition {
        static final MapCodec<ForgePawned> CODEC = RecordCodecBuilder.mapCodec(instance -> instance.group(
                ResourceLocation.CODEC.fieldOf("rental").forGetter(ForgePawned::rental)
        ).apply(instance, ForgePawned::new));

        @Override
        public String type() {
            return "forge_pawned";
        }

        @Override
        public boolean test(ServerPlayer player) {
            return com.oldstories.smithing.Rentals.hasPawn(player, rental);
        }
    }

    static {
        REGISTRY.register("forge_renting", ForgeRenting.CODEC);
        REGISTRY.register("forge_pawned", ForgePawned.CODEC);
        REGISTRY.register("has_profession", HasProfession.CODEC);
        REGISTRY.register("profession_level_at_least", ProfessionLevelAtLeast.CODEC);
        REGISTRY.register("profession_slot_free", ProfessionSlotFree.CODEC);
        REGISTRY.register("quest_state", QuestState.CODEC);
        REGISTRY.register("quest_available", QuestAvailable.CODEC);
        REGISTRY.register("money_at_least", MoneyAtLeast.CODEC);
        REGISTRY.register("level_at_least", LevelAtLeast.CODEC);
        REGISTRY.register("level_below", LevelBelow.CODEC);
        REGISTRY.register("class", IsClass.CODEC);
        REGISTRY.register("has_flag", HasFlag.CODEC);
        REGISTRY.register("not_flag", NotFlag.CODEC);
        REGISTRY.register("not", Not.CODEC);
        REGISTRY.register("all_of", AllOf.CODEC);
        REGISTRY.register("any_of", AnyOf.CODEC);
        REGISTRY.register("faction_at_least", FactionAtLeast.CODEC);
        REGISTRY.register("faction_below", FactionBelow.CODEC);
        REGISTRY.register("global_event", GlobalEvent.CODEC);
        REGISTRY.register("region_state", RegionStateIs.CODEC);
    }

    public static final Codec<DialogueCondition> CODEC = REGISTRY.codec();
}
