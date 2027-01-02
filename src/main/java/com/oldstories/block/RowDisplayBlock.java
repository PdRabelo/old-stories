package com.oldstories.block;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.LevelAccessor;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.IntegerProperty;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.VoxelShape;

/** Ao mover uma ponta, recalcular inclusive o centro da fileira. */
public final class RowDisplayBlock extends ConnectedBlock {
    private static final IntegerProperty LAYOUT = IntegerProperty.create("layout", 0, 5);
    private final boolean centered;
    private final PieceShapes displayShapes;

    public RowDisplayBlock(Properties properties, PieceShapes shapes, boolean collision, boolean centered) {
        super(properties, shapes, collision, false, 0);
        this.centered = centered;
        this.displayShapes = shapes;
        registerDefaultState(defaultBlockState().setValue(LAYOUT, 0));
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        super.createBlockStateDefinition(builder);
        builder.add(LAYOUT);
    }

    static int layout(boolean centered, int left, int right) {
        if (!centered) return left % 6;
        // Livro inteiro ou metades esquerda/direita. Demais lugares recebem grupos de velas.
        int delta = right - left;
        if (delta == 0) return 0;
        if (delta == 1) return 1;
        if (delta == -1) return 2;
        return 3 + Math.min(left, right) % 3;
    }

    private int count(LevelAccessor level, BlockPos pos, Direction facing, Direction step) {
        int n = 0;
        BlockPos.MutableBlockPos cursor = pos.mutable();
        while (level.hasChunkAt(cursor.move(step))) {
            BlockState next = level.getBlockState(cursor);
            if (!next.is(this) || next.getValue(FACING) != facing) break;
            n++;
        }
        return n;
    }

    @Override
    public BlockState connectionState(LevelAccessor level, BlockPos pos, BlockState state) {
        Direction facing = state.getValue(FACING);
        int left = count(level, pos, facing, facing.getCounterClockWise());
        int right = count(level, pos, facing, facing.getClockWise());
        return state.setValue(PART, PieceParts.Row.of(left > 0, right > 0))
                .setValue(LAYOUT, layout(centered, left, right));
    }

    @Override
    protected void onPlace(BlockState state, Level level, BlockPos pos, BlockState old, boolean moved) {
        super.onPlace(state, level, pos, old, moved);
        if (!level.isClientSide() && (!old.is(this) || old.getValue(FACING) != state.getValue(FACING))) {
            level.scheduleTick(pos, this, 1);
        }
    }

    @Override
    protected BlockState updateShape(BlockState state, Direction direction, BlockState neighbor,
                                     LevelAccessor level, BlockPos pos, BlockPos neighborPos) {
        if (direction.getAxis() != state.getValue(FACING).getClockWise().getAxis()) return state;
        BlockState next = connectionState(level, pos, state);
        if (next.getValue(PART) != state.getValue(PART) && !level.isClientSide()) {
            level.scheduleTick(pos, this, 1);
        }
        return next;
    }

    @Override
    protected void tick(BlockState state, ServerLevel level, BlockPos pos, RandomSource random) {
        Direction facing = state.getValue(FACING);
        Direction step = facing.getClockWise();
        int left = count(level, pos, facing, step.getOpposite());
        int last = left + count(level, pos, facing, step);
        for (int i = 0; i <= last; i++) {
            BlockPos at = pos.relative(step, i - left);
            BlockState next = state.setValue(PART, PieceParts.Row.of(i > 0, i < last))
                    .setValue(LAYOUT, layout(centered, i, last - i));
            if (level.getBlockState(at) != next) {
                level.setBlock(at, next, Block.UPDATE_CLIENTS | Block.UPDATE_KNOWN_SHAPE);
            }
        }
    }

    @Override
    protected VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext context) {
        int index = state.getValue(LAYOUT);
        String key = state.getValue(PART).getSerializedName() + (index == 0 ? "" : "_" + index);
        return displayShapes.shape(key, PieceShapes.stepsOf(state.getValue(FACING)), pos);
    }
}
