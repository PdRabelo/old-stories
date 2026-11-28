package com.oldstories.block;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.LevelAccessor;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Mirror;
import net.minecraft.world.level.block.Rotation;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.block.state.properties.DirectionProperty;
import net.minecraft.world.level.block.state.properties.EnumProperty;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.Shapes;
import net.minecraft.world.phys.shapes.VoxelShape;

/**
 * Balcão que emenda em fileira e dobra em L ({@code connected} com {@code "corner": true}). A {@code facing} é a
 * frente (o lado do freguês). O canto sai dos vizinhos, como na escada: um balcão ATRÁS virado de lado faz o canto
 * por fora (o freguês dá a volta); um balcão NA FRENTE virado de lado faz o canto por dentro (o freguês fica no vão).
 * Sem canto, vale a fileira: sozinha, esquerda, meio, direita.
 *
 * <p>No canto, {@code left}/{@code right} diz para que lado ele dobra. A forja desenha só o modelo {@code left}; o
 * {@code right} é ele girado (por fora +90°, por dentro -90°), igual no blockstate e na forma.
 */
public class CounterBlock extends Block implements Connecting {
    public static final DirectionProperty FACING = BlockStateProperties.HORIZONTAL_FACING;
    public static final EnumProperty<PieceParts.Counter> PART = EnumProperty.create("part", PieceParts.Counter.class);

    private final PieceShapes shapes;
    private final boolean collision;

    public CounterBlock(Properties properties, PieceShapes shapes, boolean collision) {
        super(properties);
        this.shapes = shapes;
        this.collision = collision;
        registerDefaultState(stateDefinition.any().setValue(FACING, Direction.NORTH)
                .setValue(PART, PieceParts.Counter.SINGLE));
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        builder.add(FACING, PART);
    }

    @Override
    public BlockState connectionState(LevelAccessor level, BlockPos pos, BlockState state) {
        Direction facing = state.getValue(FACING);
        // o canto depende só da facing dos vizinhos, nunca da parte deles (senão a ordem de colocação mudaria tudo)
        Direction back = sideways(level, pos.relative(facing.getOpposite()), facing);
        if (back != null && !same(level, pos.relative(back), facing)) {
            return state.setValue(PART, back == facing.getCounterClockWise()
                    ? PieceParts.Counter.CORNER_OUT_LEFT : PieceParts.Counter.CORNER_OUT_RIGHT);
        }
        Direction front = sideways(level, pos.relative(facing), facing);
        if (front != null && !same(level, pos.relative(front.getOpposite()), facing)) {
            return state.setValue(PART, front == facing.getClockWise()
                    ? PieceParts.Counter.CORNER_IN_LEFT : PieceParts.Counter.CORNER_IN_RIGHT);
        }
        boolean positive = reaches(level, pos.relative(facing.getClockWise()), facing.getCounterClockWise(), facing);
        boolean negative = reaches(level, pos.relative(facing.getCounterClockWise()), facing.getClockWise(), facing);
        return state.setValue(PART, PieceParts.Counter.row(negative, positive));
    }

    /** A facing do balcão em {@code pos} se ela está de lado em relação a {@code facing}; senão, null. */
    private Direction sideways(LevelAccessor level, BlockPos pos, Direction facing) {
        BlockState s = level.getBlockState(pos);
        if (!s.is(this)) {
            return null;
        }
        Direction other = s.getValue(FACING);
        return other.getAxis() == facing.getAxis() ? null : other;
    }

    private boolean same(LevelAccessor level, BlockPos pos, Direction facing) {
        BlockState s = level.getBlockState(pos);
        return s.is(this) && s.getValue(FACING) == facing;
    }

    /** O balcão em {@code pos} tem um braço para o lado {@code toMe} com a frente em {@code front}? */
    private boolean reaches(LevelAccessor level, BlockPos pos, Direction toMe, Direction front) {
        BlockState s = level.getBlockState(pos);
        if (!s.is(this)) {
            return false;
        }
        Direction f = s.getValue(FACING);
        Direction cw = f.getClockWise();
        Direction ccw = f.getCounterClockWise();
        return switch (s.getValue(PART)) {
            case CORNER_OUT_LEFT -> arm(toMe, front, cw, f) || arm(toMe, front, f.getOpposite(), ccw);
            case CORNER_OUT_RIGHT -> arm(toMe, front, ccw, f) || arm(toMe, front, f.getOpposite(), cw);
            case CORNER_IN_LEFT -> arm(toMe, front, cw, f) || arm(toMe, front, f, cw);
            case CORNER_IN_RIGHT -> arm(toMe, front, ccw, f) || arm(toMe, front, f, ccw);
            default -> f == front && toMe.getAxis() != f.getAxis();
        };
    }

    private static boolean arm(Direction toMe, Direction front, Direction side, Direction armFront) {
        return toMe == side && front == armFront;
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
        PieceParts.Counter part = state.getValue(PART);
        Direction facing = state.getValue(FACING);
        Direction drawn = switch (part) {
            case CORNER_OUT_RIGHT -> facing.getClockWise();
            case CORNER_IN_RIGHT -> facing.getCounterClockWise();
            default -> facing;
        };
        return shapes.shape(part.shapeKey(), PieceShapes.stepsOf(drawn), pos);
    }

    @Override
    protected VoxelShape getCollisionShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext context) {
        return collision ? getShape(state, level, pos, context) : Shapes.empty();
    }

    @Override
    protected BlockState rotate(BlockState state, Rotation rotation) {
        return state.setValue(FACING, rotation.rotate(state.getValue(FACING)));
    }

    @Override
    protected BlockState mirror(BlockState state, Mirror mirror) {
        if (mirror == Mirror.NONE) {
            return state;
        }
        return state.rotate(mirror.getRotation(state.getValue(FACING))).setValue(PART, state.getValue(PART).mirrored());
    }
}
