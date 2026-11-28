package com.oldstories.registry;

import com.oldstories.OldStories;
import com.oldstories.block.AnvilBlock;
import com.oldstories.block.AnvilBlockEntity;

import net.minecraft.core.registries.Registries;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;

/**
 * O tipo de BlockEntity das bigornas da ferraria. Os blocos que o usam são os que o {@link ModBlocks} registrou como
 * {@link AnvilBlock} (linha com {@code anvil} no JSON).
 */
public final class ModAnvils {
    private ModAnvils() {}

    public static final DeferredRegister<BlockEntityType<?>> BLOCK_ENTITIES =
            DeferredRegister.create(Registries.BLOCK_ENTITY_TYPE, OldStories.MODID);

    public static final DeferredHolder<BlockEntityType<?>, BlockEntityType<AnvilBlockEntity>> BLOCK_ENTITY =
            BLOCK_ENTITIES.register("anvil", () -> BlockEntityType.Builder
                    .of(AnvilBlockEntity::new, ModBlocks.all().stream()
                            .map(holder -> (Block) holder.get())
                            .filter(block -> block instanceof AnvilBlock)
                            .toArray(Block[]::new))
                    .build(null));
}
