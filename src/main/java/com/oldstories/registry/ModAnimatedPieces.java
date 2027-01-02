package com.oldstories.registry;

import com.oldstories.OldStories;
import com.oldstories.block.AnimatedPieceBlockEntity;
import com.oldstories.block.AnimatedShapeBlock;
import com.oldstories.block.EmitterShapeBlock;
import com.oldstories.block.SpinPieceBlockEntity;
import com.oldstories.block.SpinShapeBlock;
import com.oldstories.block.SwayShapeBlock;

import net.minecraft.core.registries.Registries;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;

/**
 * O tipo de BlockEntity das peças animadas. Os blocos que o usam são os que o {@link ModBlocks} registrou como
 * {@link AnimatedShapeBlock} (peça nova com {@code motion} no JSON não mexe aqui). A lista é montada quando o jogo
 * registra os BlockEntities, depois dos blocos.
 */
public final class ModAnimatedPieces {
    private ModAnimatedPieces() {}

    public static final DeferredRegister<BlockEntityType<?>> BLOCK_ENTITIES =
            DeferredRegister.create(Registries.BLOCK_ENTITY_TYPE, OldStories.MODID);

    public static final DeferredHolder<BlockEntityType<?>, BlockEntityType<AnimatedPieceBlockEntity>> BLOCK_ENTITY =
            BLOCK_ENTITIES.register("animated_piece", () -> BlockEntityType.Builder
                    .of(AnimatedPieceBlockEntity::new, ModBlocks.all().stream()
                            .map(holder -> (Block) holder.get())
                            .filter(block -> block instanceof AnimatedShapeBlock)
                            .toArray(Block[]::new))
                    .build(null));

    /** O das peças de giro a pedal ({@link SpinShapeBlock}). */
    public static final DeferredHolder<BlockEntityType<?>, BlockEntityType<SpinPieceBlockEntity>> SPIN_ENTITY =
            BLOCK_ENTITIES.register("spin_piece", () -> BlockEntityType.Builder
                    .of(SpinPieceBlockEntity::new, ModBlocks.all().stream()
                            .map(holder -> (Block) holder.get())
                            .filter(block -> block instanceof SpinShapeBlock)
                            .toArray(Block[]::new))
                    .build(null));

    /** O das peças penduradas que balançam ({@link SwayShapeBlock}). */
    public static final DeferredHolder<BlockEntityType<?>, BlockEntityType<SwayShapeBlock.SwayPieceBlockEntity>> SWAY_ENTITY =
            BLOCK_ENTITIES.register("sway_piece", () -> BlockEntityType.Builder
                    .of(SwayShapeBlock.SwayPieceBlockEntity::new, ModBlocks.all().stream()
                            .map(holder -> (Block) holder.get())
                            .filter(block -> block instanceof SwayShapeBlock)
                            .toArray(Block[]::new))
                    .build(null));

    /** O das peças que soltam fumaça, bruma ou vaga-lume ({@link EmitterShapeBlock}). Não tem desenho próprio. */
    public static final DeferredHolder<BlockEntityType<?>, BlockEntityType<EmitterShapeBlock.EmitterPieceBlockEntity>> EMITTER_ENTITY =
            BLOCK_ENTITIES.register("emitter_piece", () -> BlockEntityType.Builder
                    .of(EmitterShapeBlock.EmitterPieceBlockEntity::new, ModBlocks.all().stream()
                            .map(holder -> (Block) holder.get())
                            .filter(block -> block instanceof EmitterShapeBlock)
                            .toArray(Block[]::new))
                    .build(null));
}
