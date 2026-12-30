package com.oldstories.block;

import java.util.List;

import com.oldstories.entity.SeatEntity;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.LevelAccessor;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Mirror;
import net.minecraft.world.level.block.Rotation;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.block.state.properties.DirectionProperty;
import net.minecraft.world.level.block.state.properties.EnumProperty;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.Shapes;
import net.minecraft.world.phys.shapes.VoxelShape;

/**
 * Móvel e parapeito que emendam na horizontal (FORJA_ITENS_V3 5.7.2, {@code connected}): mesa, banco, balaústre.
 * A {@code facing} é a frente da peça; a {@code part} sai dos vizinhos iguais com a mesma facing nos dois lados
 * (esquerda = a ponta -X da autoria, cujo vizinho fica em {@code facing.getClockWise()}).
 *
 * <p>{@code seat}: clique direito com a mão vazia senta ({@link SeatEntity}, uma por bloco, na altura
 * {@code seat_height} do JSON).
 */
public class ConnectedBlock extends Block implements Connecting {
    public static final DirectionProperty FACING = BlockStateProperties.HORIZONTAL_FACING;
    public static final EnumProperty<PieceParts.Row> PART = EnumProperty.create("part", PieceParts.Row.class);

    private final PieceShapes shapes;
    private final boolean collision;
    private final boolean seat;
    private final double seatHeight;

    public ConnectedBlock(Properties properties, PieceShapes shapes, boolean collision, boolean seat, double seatHeight) {
        super(properties);
        this.shapes = shapes;
        this.collision = collision;
        this.seat = seat;
        this.seatHeight = seatHeight;
        registerDefaultState(stateDefinition.any().setValue(FACING, Direction.NORTH).setValue(PART, PieceParts.Row.SINGLE));
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        builder.add(FACING, PART);
    }

    private boolean same(LevelAccessor level, BlockPos pos, Direction facing) {
        BlockState s = level.getBlockState(pos);
        return s.is(this) && s.getValue(FACING) == facing;
    }

    @Override
    public BlockState connectionState(LevelAccessor level, BlockPos pos, BlockState state) {
        Direction facing = state.getValue(FACING);
        boolean positive = same(level, pos.relative(facing.getClockWise()), facing);
        boolean negative = same(level, pos.relative(facing.getCounterClockWise()), facing);
        return state.setValue(PART, PieceParts.Row.of(negative, positive));
    }

    @Override
    public BlockState getStateForPlacement(BlockPlaceContext context) {
        BlockState s = defaultBlockState().setValue(FACING, context.getHorizontalDirection().getOpposite());
        return connectionState(context.getLevel(), context.getClickedPos(), s);
    }

    @Override
    protected BlockState updateShape(BlockState state, Direction direction, BlockState neighborState, LevelAccessor level,
                                     BlockPos pos, BlockPos neighborPos) {
        return direction.getAxis().isHorizontal() ? connectionState(level, pos, state) : state;
    }

    @Override
    protected VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext context) {
        return shapes.shape(state.getValue(PART).getSerializedName(), PieceShapes.stepsOf(state.getValue(FACING)), pos);
    }

    @Override
    protected VoxelShape getCollisionShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext context) {
        return collision ? getShape(state, level, pos, context) : Shapes.empty();
    }

    // --- sentar

    public boolean isSeat() {
        return seat;
    }

    @Override
    protected InteractionResult useWithoutItem(BlockState state, Level level, BlockPos pos, Player player, BlockHitResult hit) {
        if (!seat || !com.oldstories.player.Places.handFree(player) || player.isPassenger() || player.isSecondaryUseActive()) {
            return InteractionResult.PASS;
        }
        if (level.isClientSide()) {
            return InteractionResult.SUCCESS;
        }
        List<SeatEntity> taken = level.getEntitiesOfClass(SeatEntity.class, new AABB(pos));
        if (!taken.isEmpty()) {
            return InteractionResult.CONSUME;            // alguém já está sentado aqui
        }
        SeatEntity s = SeatEntity.create(level, pos, seatHeight);
        level.addFreshEntity(s);
        player.startRiding(s);
        return InteractionResult.CONSUME;
    }

    @Override
    protected BlockState rotate(BlockState state, Rotation rotation) {
        return state.setValue(FACING, rotation.rotate(state.getValue(FACING)));
    }

    @Override
    protected BlockState mirror(BlockState state, Mirror mirror) {
        return state.rotate(mirror.getRotation(state.getValue(FACING)));
    }
}
