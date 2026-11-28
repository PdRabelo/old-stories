package com.oldstories.block;

import java.util.EnumSet;
import java.util.Set;

import org.jetbrains.annotations.Nullable;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.BlockGetter;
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
 * Peça 3D solta (FORJA_ITENS_V3 5.7.2, {@code shape}): placa, lanterna, barril, caixote. Presa ao chão, à parede,
 * ao teto ou deitada no chão ({@code face}, só as que a forja desenhou) e virada para a {@code facing} (a frente da peça;
 * na parede o hospedeiro fica atrás). Modelos, formas e luz vêm da forja; aqui só a colocação e a forma.
 * Decorativa: não depende do hospedeiro (o mundo é imutável).
 */
public class ShapeBlock extends Block {
    public static final EnumProperty<PieceParts.Mount> FACE = EnumProperty.create("face", PieceParts.Mount.class);
    public static final DirectionProperty FACING = BlockStateProperties.HORIZONTAL_FACING;

    private final PieceShapes shapes;
    private final boolean collision;
    private final Set<PieceParts.Mount> faces;

    public ShapeBlock(Properties properties, PieceShapes shapes, boolean collision, Set<PieceParts.Mount> faces) {
        super(properties);
        this.shapes = shapes;
        this.collision = collision;
        this.faces = faces.isEmpty() ? EnumSet.of(PieceParts.Mount.FLOOR) : EnumSet.copyOf(faces);
        registerDefaultState(stateDefinition.any().setValue(FACE, this.faces.iterator().next())
                .setValue(FACING, Direction.NORTH));
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        builder.add(FACE, FACING);
    }

    /** Primeiro a face clicada; se ela não for permitida, as direções para onde o jogador olha. */
    @Override
    @Nullable
    public BlockState getStateForPlacement(BlockPlaceContext context) {
        BlockState s = attach(context, context.getClickedFace().getOpposite());
        if (s != null) {
            return s;
        }
        for (Direction d : context.getNearestLookingDirections()) {
            s = attach(context, d);
            if (s != null) {
                return s;
            }
        }
        return null;
    }

    /**
     * host: a direção, a partir da peça, de onde está o bloco que a segura. No chão: agachado (ou se a peça só
     * existe deitada) ela fica DEITADA ({@code lying}), senão em pé ({@code floor}).
     */
    @Nullable
    private BlockState attach(BlockPlaceContext context, Direction host) {
        PieceParts.Mount face;
        if (host == Direction.DOWN) {
            boolean crouch = context.getPlayer() != null && context.getPlayer().isSecondaryUseActive();
            boolean lying = faces.contains(PieceParts.Mount.LYING)
                    && (crouch || !faces.contains(PieceParts.Mount.FLOOR));
            face = lying ? PieceParts.Mount.LYING : PieceParts.Mount.FLOOR;
        } else {
            face = host == Direction.UP ? PieceParts.Mount.CEILING : PieceParts.Mount.WALL;
        }
        if (!faces.contains(face)) {
            return null;
        }
        Direction facing = face == PieceParts.Mount.WALL ? host.getOpposite()
                : context.getHorizontalDirection().getOpposite();
        return defaultBlockState().setValue(FACE, face).setValue(FACING, facing);
    }

    @Override
    protected VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext context) {
        return shapes.shape(state.getValue(FACE).getSerializedName(), PieceShapes.stepsOf(state.getValue(FACING)), pos);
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
        return state.rotate(mirror.getRotation(state.getValue(FACING)));
    }
}
