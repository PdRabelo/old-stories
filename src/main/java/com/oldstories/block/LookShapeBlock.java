package com.oldstories.block;

import java.util.Set;

import org.jetbrains.annotations.Nullable;

import net.minecraft.core.BlockPos;
import net.minecraft.util.Mth;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.IntegerProperty;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.VoxelShape;

/**
 * {@link ShapeBlock} com vários desenhos à escolha ({@code META["looks"]} na forja): a propriedade {@code look} diz
 * qual, em vez do sorteio por posição das variantes. Posto à mão, o desenho sai da posição; no criativo, clicar com
 * a mão vazia passa para o próximo (agachado, volta). A propriedade vai sempre até 7: o blockstate da forja repete
 * os desenhos nos números que sobram.
 */
public class LookShapeBlock extends ShapeBlock {
    public static final int MAX_LOOKS = 8;
    public static final IntegerProperty LOOK = IntegerProperty.create("look", 0, MAX_LOOKS - 1);

    private final PieceShapes shapes;
    private final int looks;

    public LookShapeBlock(Properties properties, PieceShapes shapes, boolean collision, Set<PieceParts.Mount> faces,
            int looks) {
        super(properties, shapes, collision, faces);
        this.shapes = shapes;
        this.looks = Mth.clamp(looks, 1, MAX_LOOKS);
        registerDefaultState(defaultBlockState().setValue(LOOK, 0));
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        super.createBlockStateDefinition(builder);
        builder.add(LOOK);
    }

    @Override
    @Nullable
    public BlockState getStateForPlacement(BlockPlaceContext context) {
        BlockState state = super.getStateForPlacement(context);
        return state == null ? null
                : state.setValue(LOOK, (int) Math.floorMod(Mth.getSeed(context.getClickedPos()) >> 16, (long) looks));
    }

    @Override
    protected VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext context) {
        return shapes.shape(state.getValue(FACE).getSerializedName() + "_" + state.getValue(LOOK) % looks,
                PieceShapes.stepsOf(state.getValue(FACING)), pos);
    }

    @Override
    protected InteractionResult useWithoutItem(BlockState state, Level level, BlockPos pos, Player player,
            BlockHitResult hit) {
        if (looks < 2 || !player.isCreative() || !player.getMainHandItem().isEmpty()) {
            return super.useWithoutItem(state, level, pos, player, hit);
        }
        if (!level.isClientSide()) {
            int step = player.isSecondaryUseActive() ? looks - 1 : 1;
            level.setBlock(pos, state.setValue(LOOK, (state.getValue(LOOK) + step) % looks), Block.UPDATE_CLIENTS);
        }
        return InteractionResult.sidedSuccess(level.isClientSide());
    }
}
