package com.oldstories.dialogue;

import com.mojang.serialization.Codec;
import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import com.oldstories.data.TypedRegistry;
import com.oldstories.entity.NpcEntity;
import com.oldstories.player.PlayerStatsManager;
import com.oldstories.registry.ModAttachments;

import net.minecraft.core.registries.BuiltInRegistries;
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
 *
 * (No M6 entram "give_money" e "open_shop"; no M7, "start_quest" e "complete_quest".)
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

    static {
        REGISTRY.register("set_flag", SetFlag.CODEC);
        REGISTRY.register("clear_flag", ClearFlag.CODEC);
        REGISTRY.register("give_item", GiveItem.CODEC);
        REGISTRY.register("give_xp", GiveXp.CODEC);
    }

    public static final Codec<DialogueAction> CODEC = REGISTRY.codec();
}
