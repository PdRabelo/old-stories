package com.oldstories.registry;

import com.oldstories.OldStories;
import com.oldstories.block.AssemblyBenchBlock;
import com.oldstories.block.AssemblyBenchBlockEntity;
import com.oldstories.block.ForgeHearthBlock;
import com.oldstories.block.ForgeHearthBlockEntity;
import com.oldstories.block.IngotMoldBlock;
import com.oldstories.block.IngotMoldBlockEntity;
import com.oldstories.block.QuenchBarrelBlock;
import com.oldstories.block.QuenchBarrelBlockEntity;

import net.minecraft.core.registries.Registries;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;

/**
 * O tipo de BlockEntity do núcleo da oficina, o braseiro (docs/OFICIOS_FERRARIA.md 6.1). Os blocos que o usam são os
 * que o {@link ModBlocks} registrou como {@link ForgeHearthBlock}.
 */
public final class ModWorkshop {
    private ModWorkshop() {}

    public static final DeferredRegister<BlockEntityType<?>> BLOCK_ENTITIES =
            DeferredRegister.create(Registries.BLOCK_ENTITY_TYPE, OldStories.MODID);

    public static final DeferredHolder<BlockEntityType<?>, BlockEntityType<ForgeHearthBlockEntity>> HEARTH =
            BLOCK_ENTITIES.register("forge_hearth", () -> BlockEntityType.Builder
                    .of(ForgeHearthBlockEntity::new, ModBlocks.all().stream()
                            .map(holder -> (Block) holder.get())
                            .filter(block -> block instanceof ForgeHearthBlock)
                            .toArray(Block[]::new))
                    .build(null));

    /** A lingoteira: o lingote esfriando (8.1). */
    public static final DeferredHolder<BlockEntityType<?>, BlockEntityType<IngotMoldBlockEntity>> INGOT_MOLD =
            BLOCK_ENTITIES.register("ingot_mold", () -> BlockEntityType.Builder
                    .of(IngotMoldBlockEntity::new, ModBlocks.all().stream()
                            .map(holder -> (Block) holder.get())
                            .filter(block -> block instanceof IngotMoldBlock)
                            .toArray(Block[]::new))
                    .build(null));

    /** O barril de têmpera: usos do enchimento e o fogo do óleo (8.4). */
    public static final DeferredHolder<BlockEntityType<?>, BlockEntityType<QuenchBarrelBlockEntity>> QUENCH_BARREL =
            BLOCK_ENTITIES.register("quench_barrel", () -> BlockEntityType.Builder
                    .of(QuenchBarrelBlockEntity::new, ModBlocks.all().stream()
                            .map(holder -> (Block) holder.get())
                            .filter(block -> block instanceof QuenchBarrelBlock)
                            .toArray(Block[]::new))
                    .build(null));

    /** A bancada de montagem: lâmina e partes na manta (8.6). */
    public static final DeferredHolder<BlockEntityType<?>, BlockEntityType<AssemblyBenchBlockEntity>> BENCH =
            BLOCK_ENTITIES.register("assembly_bench", () -> BlockEntityType.Builder
                    .of(AssemblyBenchBlockEntity::new, ModBlocks.all().stream()
                            .map(holder -> (Block) holder.get())
                            .filter(block -> block instanceof AssemblyBenchBlock)
                            .toArray(Block[]::new))
                    .build(null));
}
