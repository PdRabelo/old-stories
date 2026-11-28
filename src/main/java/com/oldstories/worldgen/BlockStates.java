package com.oldstories.worldgen;

import java.util.List;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;

import com.mojang.brigadier.exceptions.CommandSyntaxException;
import com.oldstories.OldStories;

import net.minecraft.commands.arguments.blocks.BlockStateParser;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.util.Mth;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;

/** Converte "minecraft:spruce_fence[east=true]" em BlockState, com cache, e sorteia listas com peso. */
final class BlockStates {
    private BlockStates() {}

    private static final Map<String, BlockState> CACHE = new ConcurrentHashMap<>();

    static BlockState parse(String s) {
        return CACHE.computeIfAbsent(s, key -> {
            try {
                return BlockStateParser.parseForBlock(BuiltInRegistries.BLOCK.asLookup(), key, false).blockState();
            } catch (CommandSyntaxException e) {
                OldStories.LOGGER.error("Bloco inválido no pacote de mundo: '{}' ({})", key, e.getMessage());
                return Blocks.STONE.defaultBlockState();
            }
        });
    }

    /** Escolha determinística pela posição: o mesmo bloco sai sempre no mesmo lugar. */
    static BlockState pick(List<RegionVectors.Weighted> list, int x, int z, int salt) {
        if (list.isEmpty()) return Blocks.STONE.defaultBlockState();
        int total = 0;
        for (RegionVectors.Weighted w : list) total += Math.max(w.weight(), 0);
        if (total <= 0) return parse(list.get(0).state());
        long seed = Mth.getSeed(x, salt, z);
        int r = (int) Math.floorMod(seed ^ (seed >>> 29), (long) total);
        for (RegionVectors.Weighted w : list) {
            r -= Math.max(w.weight(), 0);
            if (r < 0) return parse(w.state());
        }
        return parse(list.get(list.size() - 1).state());
    }
}
