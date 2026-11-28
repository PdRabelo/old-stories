package com.oldstories.registry;

import com.oldstories.OldStories;
import com.oldstories.block.PosterBlock;
import com.oldstories.poster.PosterBlockEntity;

import net.minecraft.core.registries.Registries;
import net.minecraft.world.item.BlockItem;
import net.minecraft.world.item.Item;
import net.minecraft.world.level.block.SoundType;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.material.PushReaction;
import net.neoforged.neoforge.registries.DeferredBlock;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;

/**
 * Cartazes de quest. Ficam fora de {@code oldstories_blocks.json} porque têm BlockEntity e desenho próprio; os
 * recursos deles vêm de {@code python -m forge.poster install}.
 */
public final class ModPosters {
    private ModPosters() {}

    public static final DeferredBlock<PosterBlock> SMALL =
            ModBlocks.BLOCKS.register("quest_poster", () -> new PosterBlock(properties()));
    public static final DeferredBlock<PosterBlock.Large> LARGE =
            ModBlocks.BLOCKS.register("quest_poster_large", () -> new PosterBlock.Large(properties()));

    static {
        ModItems.ITEMS.register("quest_poster", () -> new BlockItem(SMALL.get(), new Item.Properties()));
        ModItems.ITEMS.register("quest_poster_large", () -> new BlockItem(LARGE.get(), new Item.Properties()));
    }

    public static final DeferredRegister<BlockEntityType<?>> BLOCK_ENTITIES =
            DeferredRegister.create(Registries.BLOCK_ENTITY_TYPE, OldStories.MODID);

    public static final DeferredHolder<BlockEntityType<?>, BlockEntityType<PosterBlockEntity>> BLOCK_ENTITY =
            BLOCK_ENTITIES.register("quest_poster", () -> BlockEntityType.Builder
                    .of(PosterBlockEntity::new, SMALL.get(), LARGE.get()).build(null));

    private static BlockBehaviour.Properties properties() {
        return BlockBehaviour.Properties.of()
                .sound(SoundType.WOOL)
                .strength(0.5F, 6.0F)
                .noCollission()
                .noOcclusion()
                .pushReaction(PushReaction.BLOCK);
    }
}
