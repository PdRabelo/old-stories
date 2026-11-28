package com.oldstories.harvest;

import org.jetbrains.annotations.Nullable;

import net.minecraft.core.BlockPos;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.item.Item;
import net.minecraft.world.phys.Vec3;

/**
 * A coleta em andamento de um jogador (anexo {@code HARVEST_SESSION}, sem serialização: sessão é volátil e
 * zera ao relogar). Vazia quando {@link #active()} é falso.
 */
public final class HarvestSession {
    @Nullable
    BlockPos pos;
    @Nullable
    ResourceLocation block;
    Vec3 start = Vec3.ZERO;
    int slot;
    @Nullable
    Item item;
    int ticks;
    int total;

    public boolean active() {
        return pos != null;
    }

    void clear() {
        pos = null;
        block = null;
        item = null;
        ticks = 0;
        total = 0;
    }
}
