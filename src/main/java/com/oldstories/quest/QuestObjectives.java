package com.oldstories.quest;

import com.mojang.serialization.Codec;
import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import com.oldstories.data.TypedRegistry;
import com.oldstories.mob.MobDefinition;
import com.oldstories.mob.MobDefinitions;
import com.oldstories.npc.NpcDefinition;
import com.oldstories.player.MainInventory;

import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.item.Item;

/**
 * Tipos de objetivo disponíveis no JSON.
 *
 *   { "type": "kill", "mob": "oldstories:bandit", "count": 5 }
 *   { "type": "collect", "item": "minecraft:leather", "count": 3 }          (tira os itens ao entregar)
 *   { "type": "collect", "item": "minecraft:leather", "count": 3, "consume": false }
 *   { "type": "talk", "npc": "oldstories:merchant" }                        (conta ao abrir a conversa)
 *   { "type": "reach", "place": "lugar:acampamento", "label": "Acampamento", "x": 10, "z": -40, "radius": 16 }
 *       (chegar perto: círculo no plano; "dimension" opcional, padrão a dimensão principal)
 *   { "type": "deliver", "item": "minecraft:leather", "count": 3, "npc": "oldstories:merchant" }
 *       (entregar: os itens saem do inventário ao abrir a conversa com o NPC)
 */
public final class QuestObjectives {
    private QuestObjectives() {}

    public static final TypedRegistry<QuestObjective> REGISTRY =
            new TypedRegistry<>("Objetivo de quest", QuestObjective::type);

    public record Kill(ResourceLocation mob, int count) implements QuestObjective {
        static final MapCodec<Kill> CODEC = RecordCodecBuilder.mapCodec(instance -> instance.group(
                ResourceLocation.CODEC.fieldOf("mob").forGetter(Kill::mob),
                Codec.intRange(1, 10_000).optionalFieldOf("count", 1).forGetter(Kill::count)
        ).apply(instance, Kill::new));

        @Override
        public String type() {
            return "kill";
        }

        @Override
        public int required() {
            return count;
        }

        @Override
        public Component label() {
            MobDefinition definition = MobDefinitions.get(mob);
            String name = definition != null ? definition.name() : mob.toString();
            return Component.translatable("quest.oldstories.objective.kill", name);
        }

        @Override
        public boolean countsKill(ResourceLocation mobId) {
            return mob.equals(mobId);
        }
    }

    public record Collect(Item item, int count, boolean consume) implements QuestObjective {
        static final MapCodec<Collect> CODEC = RecordCodecBuilder.mapCodec(instance -> instance.group(
                BuiltInRegistries.ITEM.byNameCodec().fieldOf("item").forGetter(Collect::item),
                Codec.intRange(1, 10_000).optionalFieldOf("count", 1).forGetter(Collect::count),
                Codec.BOOL.optionalFieldOf("consume", true).forGetter(Collect::consume)
        ).apply(instance, Collect::new));

        @Override
        public String type() {
            return "collect";
        }

        @Override
        public int required() {
            return count;
        }

        @Override
        public Component label() {
            return Component.translatable("quest.oldstories.objective.collect", item.getDescription());
        }

        @Override
        public int inventoryProgress(ServerPlayer player) {
            return Math.min(count, MainInventory.count(player.getInventory(), item));
        }

        @Override
        public void onTurnIn(ServerPlayer player) {
            if (consume) {
                MainInventory.remove(player.getInventory(), item, count);
            }
        }
    }

    public record Talk(ResourceLocation npc) implements QuestObjective {
        static final MapCodec<Talk> CODEC = RecordCodecBuilder.mapCodec(instance -> instance.group(
                ResourceLocation.CODEC.fieldOf("npc").forGetter(Talk::npc)
        ).apply(instance, Talk::new));

        @Override
        public String type() {
            return "talk";
        }

        @Override
        public int required() {
            return 1;
        }

        @Override
        public Component label() {
            return Component.translatable("quest.oldstories.objective.talk", NpcDefinition.displayName(npc));
        }

        @Override
        public boolean countsTalk(ResourceLocation npcId) {
            return npc.equals(npcId);
        }
    }

    public record Reach(String place, String name, ResourceLocation dimension, double x, double z, double radius)
            implements QuestObjective {
        static final MapCodec<Reach> CODEC = RecordCodecBuilder.mapCodec(instance -> instance.group(
                Codec.STRING.optionalFieldOf("place", "").forGetter(Reach::place),
                Codec.STRING.optionalFieldOf("label", "").forGetter(Reach::name),
                ResourceLocation.CODEC.optionalFieldOf("dimension", ResourceLocation.withDefaultNamespace("overworld"))
                        .forGetter(Reach::dimension),
                Codec.DOUBLE.fieldOf("x").forGetter(Reach::x),
                Codec.DOUBLE.fieldOf("z").forGetter(Reach::z),
                Codec.doubleRange(1, 10_000).optionalFieldOf("radius", 16.0).forGetter(Reach::radius)
        ).apply(instance, Reach::new));

        @Override
        public String type() {
            return "reach";
        }

        @Override
        public int required() {
            return 1;
        }

        @Override
        public Component label() {
            return Component.translatable("quest.oldstories.objective.reach", name.isEmpty() ? place : name);
        }

        @Override
        public boolean countsPosition(ServerPlayer player) {
            if (!player.level().dimension().location().equals(dimension)) {
                return false;
            }
            double dx = player.getX() - x;
            double dz = player.getZ() - z;
            return dx * dx + dz * dz <= radius * radius;
        }
    }

    public record Deliver(Item item, int count, ResourceLocation npc) implements QuestObjective {
        static final MapCodec<Deliver> CODEC = RecordCodecBuilder.mapCodec(instance -> instance.group(
                BuiltInRegistries.ITEM.byNameCodec().fieldOf("item").forGetter(Deliver::item),
                Codec.intRange(1, 10_000).optionalFieldOf("count", 1).forGetter(Deliver::count),
                ResourceLocation.CODEC.fieldOf("npc").forGetter(Deliver::npc)
        ).apply(instance, Deliver::new));

        @Override
        public String type() {
            return "deliver";
        }

        @Override
        public int required() {
            return count;
        }

        @Override
        public Component label() {
            return Component.translatable("quest.oldstories.objective.deliver", item.getDescription(),
                    NpcDefinition.displayName(npc));
        }

        @Override
        public boolean deliversTo(ResourceLocation npcId) {
            return npc.equals(npcId);
        }

        @Override
        public boolean tryDeliver(ServerPlayer player) {
            if (MainInventory.count(player.getInventory(), item) < count) {
                return false;
            }
            MainInventory.remove(player.getInventory(), item, count);
            return true;
        }
    }

    static {
        REGISTRY.register("kill", Kill.CODEC);
        REGISTRY.register("collect", Collect.CODEC);
        REGISTRY.register("talk", Talk.CODEC);
        REGISTRY.register("reach", Reach.CODEC);
        REGISTRY.register("deliver", Deliver.CODEC);
    }

    public static final Codec<QuestObjective> CODEC = REGISTRY.codec();
}
