package com.oldstories.smithing;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;

import net.minecraft.core.HolderLookup;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.ListTag;
import net.minecraft.nbt.Tag;
import net.minecraft.server.MinecraftServer;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.saveddata.SavedData;

/**
 * As armas que saíram de uma bigorna com o dono fora do jogo ({@link Tempering}): esperam aqui, em {@code data/oldstories_anvil_keep.dat}, e
 * vão para a mochila dele quando voltar.
 */
final class AnvilKeep extends SavedData {
    private static final String NAME = "oldstories_anvil_keep";

    private final Map<UUID, List<ItemStack>> kept = new HashMap<>();

    static AnvilKeep get(MinecraftServer server) {
        return server.overworld().getDataStorage().computeIfAbsent(new SavedData.Factory<>(AnvilKeep::new, AnvilKeep::load), NAME);
    }

    void add(UUID owner, ItemStack stack) {
        kept.computeIfAbsent(owner, id -> new ArrayList<>()).add(stack);
        setDirty();
    }

    List<ItemStack> take(UUID owner) {
        List<ItemStack> stacks = kept.remove(owner);
        if (stacks == null) {
            return List.of();
        }
        setDirty();
        return stacks;
    }

    @Override
    public CompoundTag save(CompoundTag tag, HolderLookup.Provider registries) {
        kept.forEach((owner, stacks) -> {
            ListTag list = new ListTag();
            stacks.forEach(stack -> list.add(stack.save(registries)));
            tag.put(owner.toString(), list);
        });
        return tag;
    }

    private static AnvilKeep load(CompoundTag tag, HolderLookup.Provider registries) {
        AnvilKeep keep = new AnvilKeep();
        for (String owner : tag.getAllKeys()) {
            List<ItemStack> stacks = new ArrayList<>();
            for (Tag item : tag.getList(owner, Tag.TAG_COMPOUND)) {
                ItemStack.parse(registries, item).ifPresent(stacks::add);
            }
            keep.kept.put(UUID.fromString(owner), stacks);
        }
        return keep;
    }
}
