package com.oldstories.block;

import org.jetbrains.annotations.Nullable;

import com.oldstories.poster.PosterBlockEntity;
import com.oldstories.poster.PosterViews;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.LevelAccessor;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.EntityBlock;
import net.minecraft.world.level.block.Mirror;
import net.minecraft.world.level.block.RenderShape;
import net.minecraft.world.level.block.Rotation;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.block.state.properties.DirectionProperty;
import net.minecraft.world.level.block.state.properties.DoubleBlockHalf;
import net.minecraft.world.level.block.state.properties.EnumProperty;
import net.minecraft.world.level.block.state.properties.IntegerProperty;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.VoxelShape;

/**
 * Cartaz de quest (art/forge/fichas/item_quest_poster.md): folha na parede, sem colisão. Todo o desenho é do
 * renderer do cliente ({@code client/render/PosterRenderer}); o bloco não tem modelo.
 *
 * <p>{@code offset}: quantas vezes 2 px a face do bloco de trás fica depois do limite deste bloco (parede lisa 0,
 * tora de 12 px 1, muro 2, cerca 3), para o papel encostar no poste.
 *
 * <p>O cartaz grande ocupa dois blocos, como uma porta ({@link Large}); o {@link PosterBlockEntity} fica só na
 * metade de baixo.
 */
public class PosterBlock extends Block implements EntityBlock {
    public static final DirectionProperty FACING = BlockStateProperties.HORIZONTAL_FACING;
    public static final IntegerProperty OFFSET = IntegerProperty.create("offset", 0, 3);

    // contorno de 1 px encostado no limite do bloco, do lado da parede (a parede fica ATRÁS da facing)
    private static final double SIDE = 0.5;

    public PosterBlock(Properties properties) {
        super(properties);
        registerDefaultState(stateDefinition.any().setValue(FACING, Direction.NORTH).setValue(OFFSET, 0));
    }

    public boolean large() {
        return false;
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        builder.add(FACING, OFFSET);
    }

    @Override
    @Nullable
    public BlockState getStateForPlacement(BlockPlaceContext context) {
        Direction facing = null;
        if (context.getClickedFace().getAxis().isHorizontal()) {
            facing = context.getClickedFace();
        } else {
            for (Direction d : context.getNearestLookingDirections()) {
                if (d.getAxis().isHorizontal()) {
                    facing = d.getOpposite();
                    break;
                }
            }
        }
        if (facing == null) {
            return null;
        }
        return defaultBlockState().setValue(FACING, facing)
                .setValue(OFFSET, offset(context.getLevel(), context.getClickedPos(), facing.getOpposite()));
    }

    /** host: a direção, a partir do cartaz, do bloco que o segura. */
    private static int offset(Level level, BlockPos pos, Direction host) {
        BlockPos hostPos = pos.relative(host);
        BlockState hostState = level.getBlockState(hostPos);
        VoxelShape shape = hostState.getCollisionShape(level, hostPos);
        if (shape.isEmpty()) {
            shape = hostState.getShape(level, hostPos);
        }
        if (shape.isEmpty()) {
            return 0;
        }
        Direction.Axis axis = host.getAxis();
        double gap = host.getAxisDirection() == Direction.AxisDirection.POSITIVE
                ? shape.min(axis) : 1.0 - shape.max(axis);
        return (int) Math.max(0, Math.min(3, Math.round(gap * 16.0 / 2.0)));
    }

    @Override
    protected VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext context) {
        return slab(state.getValue(FACING), 0.25, 15.75);
    }

    protected static VoxelShape slab(Direction facing, double bottom, double top) {
        return switch (facing) {
            case NORTH -> Block.box(SIDE, bottom, 15, 16 - SIDE, top, 16);
            case SOUTH -> Block.box(SIDE, bottom, 0, 16 - SIDE, top, 1);
            case WEST -> Block.box(15, bottom, SIDE, 16, top, 16 - SIDE);
            default -> Block.box(0, bottom, SIDE, 1, top, 16 - SIDE);
        };
    }

    /** Clique direito: abre o cartaz ampliado com o texto da quest (e Aceitar, se der). */
    @Override
    protected InteractionResult useWithoutItem(BlockState state, Level level, BlockPos pos, Player player,
            BlockHitResult hit) {
        if (this instanceof Large && state.getValue(Large.HALF) == DoubleBlockHalf.UPPER) {
            pos = pos.below();
        }
        if (!level.isClientSide() && player instanceof ServerPlayer serverPlayer
                && level.getBlockEntity(pos) instanceof PosterBlockEntity poster) {
            PosterViews.open(serverPlayer, poster);
        }
        return InteractionResult.sidedSuccess(level.isClientSide());
    }

    @Override
    protected RenderShape getRenderShape(BlockState state) {
        return RenderShape.INVISIBLE;
    }

    @Override
    @Nullable
    public BlockEntity newBlockEntity(BlockPos pos, BlockState state) {
        return new PosterBlockEntity(pos, state);
    }

    @Override
    protected BlockState rotate(BlockState state, Rotation rotation) {
        return state.setValue(FACING, rotation.rotate(state.getValue(FACING)));
    }

    @Override
    protected BlockState mirror(BlockState state, Mirror mirror) {
        return state.rotate(mirror.getRotation(state.getValue(FACING)));
    }

    /** Cartaz de 1 de largura por 2 de altura. */
    public static class Large extends PosterBlock {
        public static final EnumProperty<DoubleBlockHalf> HALF = BlockStateProperties.DOUBLE_BLOCK_HALF;

        public Large(Properties properties) {
            super(properties);
            registerDefaultState(defaultBlockState().setValue(HALF, DoubleBlockHalf.LOWER));
        }

        @Override
        public boolean large() {
            return true;
        }

        @Override
        protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
            super.createBlockStateDefinition(builder);
            builder.add(HALF);
        }

        @Override
        @Nullable
        public BlockState getStateForPlacement(BlockPlaceContext context) {
            BlockPos above = context.getClickedPos().above();
            Level level = context.getLevel();
            if (above.getY() >= level.getMaxBuildHeight() || !level.getBlockState(above).canBeReplaced(context)) {
                return null;
            }
            return super.getStateForPlacement(context);
        }

        @Override
        public void setPlacedBy(Level level, BlockPos pos, BlockState state, @Nullable LivingEntity placer,
                ItemStack stack) {
            level.setBlock(pos.above(), state.setValue(HALF, DoubleBlockHalf.UPPER), Block.UPDATE_ALL);
        }

        @Override
        protected VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext context) {
            boolean lower = state.getValue(HALF) == DoubleBlockHalf.LOWER;
            return slab(state.getValue(FACING), lower ? 0.25 : 0, lower ? 16 : 15.75);
        }

        /** Sem a outra metade, esta some junto. */
        @Override
        protected BlockState updateShape(BlockState state, Direction direction, BlockState neighbor,
                LevelAccessor level, BlockPos pos, BlockPos neighborPos) {
            DoubleBlockHalf half = state.getValue(HALF);
            if (direction == (half == DoubleBlockHalf.LOWER ? Direction.UP : Direction.DOWN)
                    && !(neighbor.is(this) && neighbor.getValue(HALF) != half)) {
                return Blocks.AIR.defaultBlockState();
            }
            return state;
        }

        /** No criativo, quebrar a metade de cima não pode soltar o item da de baixo. */
        @Override
        public BlockState playerWillDestroy(Level level, BlockPos pos, BlockState state, Player player) {
            if (!level.isClientSide() && player.isCreative() && state.getValue(HALF) == DoubleBlockHalf.UPPER) {
                BlockPos below = pos.below();
                BlockState lower = level.getBlockState(below);
                if (lower.is(this) && lower.getValue(HALF) == DoubleBlockHalf.LOWER) {
                    level.setBlock(below, Blocks.AIR.defaultBlockState(), Block.UPDATE_ALL | Block.UPDATE_SUPPRESS_DROPS);
                    level.levelEvent(player, 2001, below, Block.getId(lower));
                }
            }
            return super.playerWillDestroy(level, pos, state, player);
        }

        @Override
        @Nullable
        public BlockEntity newBlockEntity(BlockPos pos, BlockState state) {
            return state.getValue(HALF) == DoubleBlockHalf.LOWER ? new PosterBlockEntity(pos, state) : null;
        }
    }
}
