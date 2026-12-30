package com.oldstories.block;

import java.util.EnumSet;
import java.util.List;
import java.util.Set;

import org.jetbrains.annotations.Nullable;

import com.oldstories.entity.SeatEntity;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.Level;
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
 * Peça 3D solta (FORJA_ITENS_V3 5.7.2, {@code shape}): placa, lanterna, barril, caixote. Presa ao chão, à parede,
 * ao teto ou deitada no chão ({@code face}, só as que a forja desenhou) e virada para a {@code facing} (a frente da peça;
 * na parede o hospedeiro fica atrás). Modelos, formas e luz vêm da forja; aqui só a colocação e a forma.
 * Decorativa: não depende do hospedeiro (o mundo é imutável).
 *
 * <p>{@code seat}: clique direito com a mão vazia senta ({@link SeatEntity}, uma por bloco, na altura
 * {@code seat_height} do JSON), como no {@link ConnectedBlock}, mas sem emendar com o vizinho (banqueta, tamborete).
 */
public class ShapeBlock extends Block {
    public static final EnumProperty<PieceParts.Mount> FACE = EnumProperty.create("face", PieceParts.Mount.class);
    public static final DirectionProperty FACING = BlockStateProperties.HORIZONTAL_FACING;

    private final PieceShapes shapes;
    private final boolean collision;
    private final Set<PieceParts.Mount> faces;
    private final boolean seat;
    private final double seatHeight;

    public ShapeBlock(Properties properties, PieceShapes shapes, boolean collision, Set<PieceParts.Mount> faces) {
        this(properties, shapes, collision, faces, false, 0.45);
    }

    public ShapeBlock(Properties properties, PieceShapes shapes, boolean collision, Set<PieceParts.Mount> faces,
            boolean seat, double seatHeight) {
        super(properties);
        this.seat = seat;
        this.seatHeight = seatHeight;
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
            face = host == Direction.UP ? PieceParts.Mount.CEILING : wallMount(context, host);
        }
        if (!faces.contains(face)) {
            return null;
        }
        Direction facing = face.isWall() ? host.getOpposite()
                : context.getHorizontalDirection().getOpposite();
        return defaultBlockState().setValue(FACE, face).setValue(FACING, facing);
    }

    /**
     * Parede lisa ou parede de hospedeiro fino: mede quantos px a face do bloco de trás fica depois do limite
     * deste bloco (cerca 6, muro 4, tora de 12 px 2, bloco cheio 0) e escolhe a variante mais próxima entre as
     * que a peça tem. Sem variante de poste, é sempre a parede lisa.
     */
    private PieceParts.Mount wallMount(BlockPlaceContext context, Direction host) {
        if (!faces.contains(PieceParts.Mount.WALL)) {
            return PieceParts.Mount.WALL;
        }
        Level level = context.getLevel();
        BlockPos hostPos = context.getClickedPos().relative(host);
        BlockState hostState = level.getBlockState(hostPos);
        VoxelShape hs = hostState.getCollisionShape(level, hostPos);
        if (hs.isEmpty()) {
            hs = hostState.getShape(level, hostPos);
        }
        if (hs.isEmpty()) {
            return PieceParts.Mount.WALL;
        }
        Direction.Axis axis = host.getAxis();
        double gap = host.getAxisDirection() == Direction.AxisDirection.POSITIVE ? hs.min(axis) : 1.0 - hs.max(axis);
        double px = Math.max(0.0, gap) * 16.0;
        PieceParts.Mount best = PieceParts.Mount.WALL;
        double bestDiff = px;
        for (PieceParts.Mount m : PieceParts.Mount.values()) {
            if (m.isWall() && faces.contains(m) && Math.abs(m.gapPx() - px) < bestDiff) {
                best = m;
                bestDiff = Math.abs(m.gapPx() - px);
            }
        }
        return best;
    }

    @Override
    protected VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext context) {
        return shapes.shape(state.getValue(FACE).getSerializedName(), PieceShapes.stepsOf(state.getValue(FACING)), pos);
    }

    @Override
    protected VoxelShape getCollisionShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext context) {
        return collision ? getShape(state, level, pos, context) : Shapes.empty();
    }

    // --- sentar

    public boolean isSeat(BlockState state) {
        return seat && state.getValue(FACE) == PieceParts.Mount.FLOOR;
    }

    @Override
    protected InteractionResult useWithoutItem(BlockState state, Level level, BlockPos pos, Player player, BlockHitResult hit) {
        if (!isSeat(state) || !com.oldstories.player.Places.handFree(player)
                || player.isPassenger() || player.isSecondaryUseActive()) {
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
