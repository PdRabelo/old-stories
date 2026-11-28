package com.oldstories.block;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.LevelAccessor;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Rotation;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.block.state.properties.EnumProperty;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.Shapes;
import net.minecraft.world.phys.shapes.VoxelShape;

/**
 * Viga e tora horizontal (FORJA_ITENS_V3 5.7.2, {@code beam}): {@code axis} X ou Z e a {@code part} pelos
 * vizinhos iguais no mesmo eixo. end_a é a ponta do lado negativo (oeste no X, norte no Z: a forja desenha em X e o
 * blockstate gira y=90 para o Z), com a ponta redonda à mostra; o meio é só casca.
 */
public class BeamBlock extends Block implements Connecting {
    public static final EnumProperty<Direction.Axis> AXIS = BlockStateProperties.HORIZONTAL_AXIS;
    public static final EnumProperty<PieceParts.Beam> PART = EnumProperty.create("part", PieceParts.Beam.class);

    private final PieceShapes shapes;
    private final boolean collision;

    public BeamBlock(Properties properties, PieceShapes shapes, boolean collision) {
        super(properties);
        this.shapes = shapes;
        this.collision = collision;
        registerDefaultState(stateDefinition.any().setValue(AXIS, Direction.Axis.X).setValue(PART, PieceParts.Beam.SINGLE));
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        builder.add(AXIS, PART);
    }

    private boolean same(LevelAccessor level, BlockPos pos, Direction.Axis axis) {
        BlockState s = level.getBlockState(pos);
        return s.is(this) && s.getValue(AXIS) == axis;
    }

    @Override
    public BlockState connectionState(LevelAccessor level, BlockPos pos, BlockState state) {
        Direction.Axis axis = state.getValue(AXIS);
        Direction neg = Direction.fromAxisAndDirection(axis, Direction.AxisDirection.NEGATIVE);
        boolean n = same(level, pos.relative(neg), axis);
        boolean p = same(level, pos.relative(neg.getOpposite()), axis);
        return state.setValue(PART, PieceParts.Beam.of(n, p));
    }

    /** Clicando na lateral de um bloco, a viga sai dele; no chão ou no teto, segue o olhar do jogador. */
    @Override
    public BlockState getStateForPlacement(BlockPlaceContext context) {
        Direction clicked = context.getClickedFace();
        Direction.Axis axis = clicked.getAxis().isHorizontal() ? clicked.getAxis()
                : context.getHorizontalDirection().getAxis();
        return connectionState(context.getLevel(), context.getClickedPos(), defaultBlockState().setValue(AXIS, axis));
    }

    @Override
    protected BlockState updateShape(BlockState state, Direction direction, BlockState neighborState, LevelAccessor level,
                                     BlockPos pos, BlockPos neighborPos) {
        return direction.getAxis() == state.getValue(AXIS) ? connectionState(level, pos, state) : state;
    }

    @Override
    protected VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext context) {
        return shapes.shape(state.getValue(PART).getSerializedName(), state.getValue(AXIS) == Direction.Axis.Z ? 1 : 0, pos);
    }

    @Override
    protected VoxelShape getCollisionShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext context) {
        return collision ? getShape(state, level, pos, context) : Shapes.empty();
    }

    @Override
    protected BlockState rotate(BlockState state, Rotation rotation) {
        if (rotation == Rotation.CLOCKWISE_90 || rotation == Rotation.COUNTERCLOCKWISE_90) {
            return state.setValue(AXIS, state.getValue(AXIS) == Direction.Axis.X ? Direction.Axis.Z : Direction.Axis.X);
        }
        return state;
    }
}
