package com.oldstories.dialogue;

import com.mojang.serialization.Codec;
import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import com.oldstories.data.TypedRegistry;
import com.oldstories.entity.NpcEntity;
import com.oldstories.player.PlayerStatsManager;
import com.oldstories.profession.ProfessionManager;
import com.oldstories.registry.ModAttachments;
import com.oldstories.quest.QuestManager;
import com.oldstories.shop.ShopManager;
import com.oldstories.story.Factions;
import com.oldstories.story.RegionState;
import com.oldstories.story.WorldFacts;

import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;

/**
 * Tipos de ação de diálogo disponíveis no JSON.
 *
 *   { "type": "set_flag", "flag": "heard_about_bandits" }
 *   { "type": "clear_flag", "flag": "heard_about_bandits" }
 *   { "type": "give_item", "item": "minecraft:bread", "count": 2 }
 *   { "type": "give_xp", "amount": 50 }
 *   { "type": "give_money", "amount": 25 }
 *   { "type": "open_shop", "shop": "oldstories:merchant" }
 *   { "type": "start_quest", "quest": "oldstories:road_threat" }      (só se estiver disponível)
 *   { "type": "complete_quest", "quest": "oldstories:road_threat" }   (entrega, se estiver pronta)
 *
 * Do modelo de história (HISTORIA_MODELO.md seção 8):
 *   { "type": "faction_add", "faction": "guarda", "amount": 10 }      (negativo tira)
 *   { "type": "set_class", "class": "oldstories:elementalist" }
 *   { "type": "set_event", "event": "feira" }                         (fato global; "on": false desliga)
 *   { "type": "set_region_state", "region": "campina", "state": "ameacada" }
 *
 * Profissões (OFICIOS_FERRARIA.md seção 4):
 *   { "type": "learn_profession", "profession": "oldstories:smithing" }   (só com o slot do tipo livre)
 *
 * {@code npc} pode ser null quando a ação vem da recompensa de uma quest (rewards.actions).
 */
public final class DialogueActions {
    private DialogueActions() {}

    public static final TypedRegistry<DialogueAction> REGISTRY =
            new TypedRegistry<>("Ação de diálogo", DialogueAction::type);

    public record SetFlag(String flag) implements DialogueAction {
        static final MapCodec<SetFlag> CODEC = RecordCodecBuilder.mapCodec(instance -> instance.group(
                Codec.STRING.fieldOf("flag").forGetter(SetFlag::flag)
        ).apply(instance, SetFlag::new));

        @Override
        public String type() {
            return "set_flag";
        }

        @Override
        public void apply(ServerPlayer player, NpcEntity npc) {
            player.getData(ModAttachments.PLAYER_FLAGS).set(flag);
        }
    }

    public record ClearFlag(String flag) implements DialogueAction {
        static final MapCodec<ClearFlag> CODEC = RecordCodecBuilder.mapCodec(instance -> instance.group(
                Codec.STRING.fieldOf("flag").forGetter(ClearFlag::flag)
        ).apply(instance, ClearFlag::new));

        @Override
        public String type() {
            return "clear_flag";
        }

        @Override
        public void apply(ServerPlayer player, NpcEntity npc) {
            player.getData(ModAttachments.PLAYER_FLAGS).clear(flag);
        }
    }

    public record GiveItem(Item item, int count) implements DialogueAction {
        static final MapCodec<GiveItem> CODEC = RecordCodecBuilder.mapCodec(instance -> instance.group(
                BuiltInRegistries.ITEM.byNameCodec().fieldOf("item").forGetter(GiveItem::item),
                Codec.intRange(1, 64).optionalFieldOf("count", 1).forGetter(GiveItem::count)
        ).apply(instance, GiveItem::new));

        @Override
        public String type() {
            return "give_item";
        }

        /** Vai para o inventário; se não couber, cai no chão aos pés do jogador. */
        @Override
        public void apply(ServerPlayer player, NpcEntity npc) {
            ItemStack stack = new ItemStack(item, count);
            if (!player.getInventory().add(stack) && !stack.isEmpty()) {
                player.drop(stack, false);
            }
        }
    }

    public record GiveXp(int amount) implements DialogueAction {
        static final MapCodec<GiveXp> CODEC = RecordCodecBuilder.mapCodec(instance -> instance.group(
                Codec.intRange(1, Integer.MAX_VALUE).fieldOf("amount").forGetter(GiveXp::amount)
        ).apply(instance, GiveXp::new));

        @Override
        public String type() {
            return "give_xp";
        }

        @Override
        public void apply(ServerPlayer player, NpcEntity npc) {
            PlayerStatsManager.addXp(player, amount);
        }
    }

    public record GiveMoney(int amount) implements DialogueAction {
        static final MapCodec<GiveMoney> CODEC = RecordCodecBuilder.mapCodec(instance -> instance.group(
                Codec.intRange(1, Integer.MAX_VALUE).fieldOf("amount").forGetter(GiveMoney::amount)
        ).apply(instance, GiveMoney::new));

        @Override
        public String type() {
            return "give_money";
        }

        @Override
        public void apply(ServerPlayer player, NpcEntity npc) {
            PlayerStatsManager.addCoins(player, amount);
        }
    }

    /** Abre a loja (a conversa fecha em seguida). */
    public record OpenShop(ResourceLocation shop) implements DialogueAction {
        static final MapCodec<OpenShop> CODEC = RecordCodecBuilder.mapCodec(instance -> instance.group(
                ResourceLocation.CODEC.fieldOf("shop").forGetter(OpenShop::shop)
        ).apply(instance, OpenShop::new));

        @Override
        public String type() {
            return "open_shop";
        }

        @Override
        public void apply(ServerPlayer player, NpcEntity npc) {
            ShopManager.open(player, shop, npc);
        }
    }

    public record StartQuest(ResourceLocation quest) implements DialogueAction {
        static final MapCodec<StartQuest> CODEC = RecordCodecBuilder.mapCodec(instance -> instance.group(
                ResourceLocation.CODEC.fieldOf("quest").forGetter(StartQuest::quest)
        ).apply(instance, StartQuest::new));

        @Override
        public String type() {
            return "start_quest";
        }

        @Override
        public boolean canApply(ServerPlayer player) {
            return QuestManager.isAvailable(player, quest);
        }

        @Override
        public void apply(ServerPlayer player, NpcEntity npc) {
            QuestManager.start(player, quest, false);
        }
    }

    public record CompleteQuest(ResourceLocation quest) implements DialogueAction {
        static final MapCodec<CompleteQuest> CODEC = RecordCodecBuilder.mapCodec(instance -> instance.group(
                ResourceLocation.CODEC.fieldOf("quest").forGetter(CompleteQuest::quest)
        ).apply(instance, CompleteQuest::new));

        @Override
        public String type() {
            return "complete_quest";
        }

        @Override
        public boolean canApply(ServerPlayer player) {
            return QuestManager.state(player, quest) == QuestManager.State.READY;
        }

        @Override
        public void apply(ServerPlayer player, NpcEntity npc) {
            QuestManager.complete(player, quest, false);
        }
    }

    public record FactionAdd(String faction, int amount) implements DialogueAction {
        static final MapCodec<FactionAdd> CODEC = RecordCodecBuilder.mapCodec(instance -> instance.group(
                Codec.STRING.fieldOf("faction").forGetter(FactionAdd::faction),
                Codec.INT.fieldOf("amount").forGetter(FactionAdd::amount)
        ).apply(instance, FactionAdd::new));

        @Override
        public String type() {
            return "faction_add";
        }

        @Override
        public void apply(ServerPlayer player, NpcEntity npc) {
            Factions.add(player, faction, amount);
        }
    }

    public record SetClass(ResourceLocation playerClass) implements DialogueAction {
        static final MapCodec<SetClass> CODEC = RecordCodecBuilder.mapCodec(instance -> instance.group(
                ResourceLocation.CODEC.fieldOf("class").forGetter(SetClass::playerClass)
        ).apply(instance, SetClass::new));

        @Override
        public String type() {
            return "set_class";
        }

        @Override
        public void apply(ServerPlayer player, NpcEntity npc) {
            PlayerStatsManager.setClass(player, playerClass);
        }
    }

    public record SetEvent(String event, boolean on) implements DialogueAction {
        static final MapCodec<SetEvent> CODEC = RecordCodecBuilder.mapCodec(instance -> instance.group(
                Codec.STRING.fieldOf("event").forGetter(SetEvent::event),
                Codec.BOOL.optionalFieldOf("on", true).forGetter(SetEvent::on)
        ).apply(instance, SetEvent::new));

        @Override
        public String type() {
            return "set_event";
        }

        @Override
        public void apply(ServerPlayer player, NpcEntity npc) {
            WorldFacts.get(player.server).setEvent(event, on);
        }
    }

    public record SetRegionState(String region, RegionState state) implements DialogueAction {
        static final MapCodec<SetRegionState> CODEC = RecordCodecBuilder.mapCodec(instance -> instance.group(
                Codec.STRING.fieldOf("region").forGetter(SetRegionState::region),
                RegionState.CODEC.fieldOf("state").forGetter(SetRegionState::state)
        ).apply(instance, SetRegionState::new));

        @Override
        public String type() {
            return "set_region_state";
        }

        @Override
        public void apply(ServerPlayer player, NpcEntity npc) {
            WorldFacts.get(player.server).setRegion(region, state);
        }
    }

    public record LearnProfession(ResourceLocation profession) implements DialogueAction {
        static final MapCodec<LearnProfession> CODEC = RecordCodecBuilder.mapCodec(instance -> instance.group(
                ResourceLocation.CODEC.fieldOf("profession").forGetter(LearnProfession::profession)
        ).apply(instance, LearnProfession::new));

        @Override
        public String type() {
            return "learn_profession";
        }

        @Override
        public boolean canApply(ServerPlayer player) {
            return ProfessionManager.check(player, profession) == ProfessionManager.LearnResult.LEARNED;
        }

        @Override
        public void apply(ServerPlayer player, NpcEntity npc) {
            ProfessionManager.learn(player, profession);
        }
    }

    static {
        REGISTRY.register("learn_profession", LearnProfession.CODEC);
        REGISTRY.register("give_money", GiveMoney.CODEC);
        REGISTRY.register("open_shop", OpenShop.CODEC);
        REGISTRY.register("start_quest", StartQuest.CODEC);
        REGISTRY.register("complete_quest", CompleteQuest.CODEC);
        REGISTRY.register("set_flag", SetFlag.CODEC);
        REGISTRY.register("clear_flag", ClearFlag.CODEC);
        REGISTRY.register("give_item", GiveItem.CODEC);
        REGISTRY.register("give_xp", GiveXp.CODEC);
        REGISTRY.register("faction_add", FactionAdd.CODEC);
        REGISTRY.register("set_class", SetClass.CODEC);
        REGISTRY.register("set_event", SetEvent.CODEC);
        REGISTRY.register("set_region_state", SetRegionState.CODEC);
    }

    public static final Codec<DialogueAction> CODEC = REGISTRY.codec();
}
