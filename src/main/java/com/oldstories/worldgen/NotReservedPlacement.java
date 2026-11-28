package com.oldstories.worldgen;

import com.mojang.serialization.MapCodec;

import net.minecraft.core.BlockPos;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.levelgen.placement.PlacementContext;
import net.minecraft.world.level.levelgen.placement.PlacementFilter;
import net.minecraft.world.level.levelgen.placement.PlacementModifierType;

/** Filtro de placed feature: não deixa árvore, pedra solta etc. nascer em rua, lote, rio ou construção. */
public final class NotReservedPlacement extends PlacementFilter {
    public static final NotReservedPlacement INSTANCE = new NotReservedPlacement();
    public static final MapCodec<NotReservedPlacement> CODEC = MapCodec.unit(() -> INSTANCE);

    private NotReservedPlacement() {}

    @Override
    protected boolean shouldPlace(PlacementContext context, RandomSource random, BlockPos pos) {
        return !WorldData.get().isReserved(pos.getX(), pos.getZ());
    }

    @Override
    public PlacementModifierType<?> type() {
        return WorldgenRegistries.NOT_RESERVED.get();
    }
}
