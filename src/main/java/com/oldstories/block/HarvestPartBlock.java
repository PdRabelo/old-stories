package com.oldstories.block;

import org.jetbrains.annotations.Nullable;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Vec3i;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.RandomSource;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.ItemInteractionResult;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.LevelReader;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.RenderShape;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.IntegerProperty;
import net.minecraft.world.level.pathfinder.PathComputationType;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.Shapes;
import net.minecraft.world.phys.shapes.VoxelShape;

/**
 * Parte invisível de um ponto de coleta grande (drusa grande e colossal): ocupa uma casa vizinha do centro para
 * que o contorno, a colisão e o clique acompanhem o desenho. Não tem regra própria: tudo vem do centro.
 *
 * <p>{@code dx}, {@code dy}, {@code dz} (0..2) são o deslocamento da parte em relação ao centro, mais 1.
 * Clicar numa parte é clicar na drusa; o centro some e leva as partes; tirar uma parte tira a drusa inteira.
 * Parte órfã (sem centro) some no tick aleatório.
 */
public class HarvestPartBlock extends Block {
    public static final IntegerProperty DX = IntegerProperty.create("dx", 0, 2);
    public static final IntegerProperty DY = IntegerProperty.create("dy", 0, 2);
    public static final IntegerProperty DZ = IntegerProperty.create("dz", 0, 2);

    public HarvestPartBlock(Properties properties) {
        super(properties);
        registerDefaultState(stateDefinition.any().setValue(DX, 1).setValue(DY, 1).setValue(DZ, 1));
    }

    /** O estado da parte que fica em {@code offset} (cada eixo de -1 a 1) a partir do centro. */
    public BlockState at(Vec3i offset) {
        return defaultBlockState().setValue(DX, offset.getX() + 1).setValue(DY, offset.getY() + 1)
                .setValue(DZ, offset.getZ() + 1);
    }

    private static Vec3i offset(BlockState state) {
        return new Vec3i(state.getValue(DX) - 1, state.getValue(DY) - 1, state.getValue(DZ) - 1);
    }

    private static BlockPos corePos(BlockState state, BlockPos pos) {
        return pos.offset(1 - state.getValue(DX), 1 - state.getValue(DY), 1 - state.getValue(DZ));
    }

    /** A posição do centro se {@code pos} é uma parte; senão a própria {@code pos}. */
    public static BlockPos coreOf(BlockGetter level, BlockPos pos) {
        BlockState state = level.getBlockState(pos);
        return state.getBlock() instanceof HarvestPartBlock ? corePos(state, pos) : pos;
    }

    /** Esta parte pertence ao centro em {@code core}? */
    public static boolean belongsTo(BlockState state, BlockPos pos, BlockPos core) {
        return state.getBlock() instanceof HarvestPartBlock && corePos(state, pos).equals(core);
    }

    /** O estado do centro desta parte, ou null se ele não está lá. */
    @Nullable
    private static BlockState core(BlockGetter level, BlockState state, BlockPos pos) {
        BlockState core = level.getBlockState(corePos(state, pos));
        return core.getBlock() instanceof HarvestNodeBlock node && node.multiblock() ? core : null;
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        builder.add(DX, DY, DZ);
    }

    @Override
    protected RenderShape getRenderShape(BlockState state) {
        return RenderShape.INVISIBLE;
    }

    @Override
    protected VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext context) {
        BlockState core = core(level, state, pos);
        return core == null ? Shapes.empty()
                : ((HarvestNodeBlock) core.getBlock()).partShape(core, corePos(state, pos), offset(state));
    }

    @Override
    protected VoxelShape getCollisionShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext context) {
        BlockState core = core(level, state, pos);
        return core != null && ((HarvestNodeBlock) core.getBlock()).solid()
                ? getShape(state, level, pos, context) : Shapes.empty();
    }

    @Override
    protected ItemInteractionResult useItemOn(ItemStack stack, BlockState state, Level level, BlockPos pos, Player player,
                                              InteractionHand hand, BlockHitResult hit) {
        BlockState core = core(level, state, pos);
        if (core == null) {
            return ItemInteractionResult.PASS_TO_DEFAULT_BLOCK_INTERACTION;
        }
        return ((HarvestNodeBlock) core.getBlock()).interact(stack, core, level, corePos(state, pos), player, hand);
    }

    /**
     * Parte tirada por fora (criativo, comando): a drusa inteira vai junto. Só vale para uma parte que o centro
     * ainda usa: a que SOBROU (o desenho ou a direção mudou) é limpada pelo próprio centro e não o derruba.
     */
    @Override
    protected void onRemove(BlockState state, Level level, BlockPos pos, BlockState newState, boolean movedByPiston) {
        super.onRemove(state, level, pos, newState, movedByPiston);
        if (newState.is(this) || !(level instanceof ServerLevel server)) {
            return;
        }
        BlockState core = core(server, state, pos);
        BlockPos corePos = corePos(state, pos);
        if (core != null && ((HarvestNodeBlock) core.getBlock()).partPositions(corePos, core).contains(pos)) {
            server.removeBlock(corePos, false);
        }
    }

    @Override
    protected void randomTick(BlockState state, ServerLevel level, BlockPos pos, RandomSource random) {
        if (level.isLoaded(corePos(state, pos)) && core(level, state, pos) == null) {
            level.removeBlock(pos, false);
        }
    }

    @Override
    public ItemStack getCloneItemStack(LevelReader level, BlockPos pos, BlockState state) {
        BlockState core = core(level, state, pos);
        return core == null ? ItemStack.EMPTY : new ItemStack(core.getBlock());
    }

    @Override
    protected boolean propagatesSkylightDown(BlockState state, BlockGetter level, BlockPos pos) {
        return true;
    }

    @Override
    protected float getShadeBrightness(BlockState state, BlockGetter level, BlockPos pos) {
        return 1.0F;
    }

    @Override
    protected boolean isPathfindable(BlockState state, PathComputationType type) {
        return false;
    }
}
