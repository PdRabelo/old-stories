package com.oldstories.poster;

import java.util.LinkedHashSet;
import java.util.Set;

import com.oldstories.OldStories;
import com.oldstories.mob.MobDefinition;
import com.oldstories.mob.MobDefinitions;
import com.oldstories.npc.NpcDefinition;
import com.oldstories.quest.Quest;
import com.oldstories.quest.QuestObjective;
import com.oldstories.quest.QuestObjectives;

import net.minecraft.core.HolderLookup;
import net.minecraft.core.registries.Registries;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.chat.ComponentSerialization;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.MutableComponent;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.tags.TagKey;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;

/**
 * O que um cartaz mostra. O cliente não conhece os JSONs de quest, então o servidor monta isto e manda junto do
 * bloco. A escolha automática de tipo, imagem e nome segue a ficha dos cartazes; o primeiro objetivo manda.
 *
 * <p>{@code mob}: id do mob a retratar, ou vazio para o ícone do tipo (o cliente também cai no ícone se não houver
 * retrato daquele mob). A diferença entre mineração, colheita e coleta vem das tags de item
 * {@code oldstories:poster/mining} e {@code oldstories:poster/harvest}.
 */
public record PosterSummary(String kind, String mob, int count, Component name, Component fallbackName,
        Component reward, int seed) {

    private static final TagKey<Item> MINING = itemTag("poster/mining");
    private static final TagKey<Item> HARVEST = itemTag("poster/harvest");

    private static TagKey<Item> itemTag(String path) {
        return TagKey.create(Registries.ITEM, ResourceLocation.fromNamespaceAndPath(OldStories.MODID, path));
    }

    public static PosterSummary of(ResourceLocation questId, Quest quest) {
        Component questName = Component.literal(quest.name());
        String kind = "guilda";
        String mob = "";
        int count = 1;
        Component name = questName;
        QuestObjective first = quest.objectives().isEmpty() ? null : quest.objectives().get(0);
        if (first instanceof QuestObjectives.Kill kill) {
            Set<ResourceLocation> species = new LinkedHashSet<>();
            count = 0;
            for (QuestObjective objective : quest.objectives()) {
                if (objective instanceof QuestObjectives.Kill other) {
                    species.add(other.mob());
                    count += other.count();
                }
            }
            kind = count == 1 ? "procurado" : "exterminio";
            if (species.size() == 1) {           // várias espécies: um rosto só enganaria, fica o ícone
                mob = kill.mob().toString();
                MobDefinition definition = MobDefinitions.get(kill.mob());
                name = Component.literal(definition != null ? definition.name() : kill.mob().getPath());
            }
        } else if (first instanceof QuestObjectives.Collect collect) {
            ItemStack stack = new ItemStack(collect.item());
            kind = stack.is(MINING) ? "mineracao" : stack.is(HARVEST) ? "colheita" : "coleta";
            count = collect.count();
            name = collect.item().getDescription();
        } else if (first instanceof QuestObjectives.Deliver deliver) {
            kind = "entrega";
            count = deliver.count();
            name = Component.translatable("poster.oldstories.name.to", NpcDefinition.displayName(deliver.npc()));
        } else if (first instanceof QuestObjectives.Talk talk) {
            kind = "mensagem";
            name = Component.literal(NpcDefinition.displayName(talk.npc()));
        } else if (first instanceof QuestObjectives.Reach reach) {
            kind = "exploracao";
            if (!reach.name().isEmpty()) {
                name = Component.literal(reach.name());
            }
        }
        MutableComponent reward = quest.rewards().coins() > 0
                ? Component.translatable("poster.oldstories.reward.coins", quest.rewards().coins())
                : Component.translatable("poster.oldstories.reward.negotiable");
        return new PosterSummary(kind, mob, Math.min(count, 999), name, questName, reward,
                questId.toString().hashCode());
    }

    /** Para os pacotes (diário e tela do cartaz). */
    public void write(RegistryFriendlyByteBuf buf) {
        buf.writeUtf(kind);
        buf.writeUtf(mob);
        buf.writeVarInt(count);
        ComponentSerialization.TRUSTED_STREAM_CODEC.encode(buf, name);
        ComponentSerialization.TRUSTED_STREAM_CODEC.encode(buf, fallbackName);
        ComponentSerialization.TRUSTED_STREAM_CODEC.encode(buf, reward);
        buf.writeInt(seed);
    }

    public static PosterSummary read(RegistryFriendlyByteBuf buf) {
        return new PosterSummary(buf.readUtf(), buf.readUtf(), buf.readVarInt(),
                ComponentSerialization.TRUSTED_STREAM_CODEC.decode(buf),
                ComponentSerialization.TRUSTED_STREAM_CODEC.decode(buf),
                ComponentSerialization.TRUSTED_STREAM_CODEC.decode(buf), buf.readInt());
    }

    CompoundTag save(HolderLookup.Provider registries) {
        CompoundTag tag = new CompoundTag();
        tag.putString("kind", kind);
        tag.putString("mob", mob);
        tag.putInt("count", count);
        tag.putString("name", Component.Serializer.toJson(name, registries));
        tag.putString("fallback", Component.Serializer.toJson(fallbackName, registries));
        tag.putString("reward", Component.Serializer.toJson(reward, registries));
        tag.putInt("seed", seed);
        return tag;
    }

    static PosterSummary load(CompoundTag tag, HolderLookup.Provider registries) {
        return new PosterSummary(tag.getString("kind"), tag.getString("mob"), tag.getInt("count"),
                text(tag.getString("name"), registries), text(tag.getString("fallback"), registries),
                text(tag.getString("reward"), registries), tag.getInt("seed"));
    }

    private static Component text(String json, HolderLookup.Provider registries) {
        Component component = Component.Serializer.fromJson(json, registries);
        return component != null ? component : Component.empty();
    }
}
