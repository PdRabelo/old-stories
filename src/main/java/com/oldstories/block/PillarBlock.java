package com.oldstories.block;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.LevelAccessor;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.EnumProperty;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.Shapes;
import net.minecraft.world.phys.shapes.VoxelShape;

/**
 * Coluna e tora vertical que emenda em cima e embaixo (FORJA_ITENS_V3 5.7.2, {@code pillar}): a {@code part}
 * (single, base, middle, top) sai dos vizinhos iguais acima e abaixo; cada parte tem o próprio desenho (o capitel
 * só no topo, o pé só na base).
 */
public class PillarBlock extends Block implements Connecting {
    public static final EnumProperty<PieceParts.Pillar> PART = EnumProperty.create("part", PieceParts.Pillar.class);

    private final PieceShapes shapes;
    private final boolean collision;

    public PillarBlock(Properties properties, PieceShapes shapes, boolean collision) {
        super(properties);
        this.shapes = shapes;
        this.collision = collision;
        registerDefaultState(stateDefinition.any().setValue(PART, PieceParts.Pillar.SINGLE));
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        builder.add(PART);
    }

    @Override
    public BlockState connectionState(LevelAccessor level, BlockPos pos, BlockState state) {
        boolean below = level.getBlockState(pos.below()).is(this);
        boolean above = level.getBlockState(pos.above()).is(this);
        return state.setValue(PART, PieceParts.Pillar.of(below, above));
    }

    @Override
    public BlockState getStateForPlacement(BlockPlaceContext context) {
        return connectionState(context.getLevel(), context.getClickedPos(), defaultBlockState());
    }

    @Override
    protected BlockState updateShape(BlockState state, Direction direction, BlockState neighborState, LevelAccessor level,
                                     BlockPos pos, BlockPos neighborPos) {
        return direction.getAxis() == Direction.Axis.Y ? connectionState(level, pos, state) : state;
    }

    @Override
    protected VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext context) {
        return shapes.shape(state.getValue(PART).getSerializedName(), 0, pos);
    }

    @Override
    protected VoxelShape getCollisionShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext context) {
        return collision ? getShape(state, level, pos, context) : Shapes.empty();
    }
}
