package com.oldstories.block;

import java.util.Locale;
import java.util.Set;

import org.jetbrains.annotations.Nullable;

import com.oldstories.registry.ModWorkshop;
import com.oldstories.smithing.WorkshopActions;

import net.minecraft.core.BlockPos;
import net.minecraft.util.StringRepresentable;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.ItemInteractionResult;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.EntityBlock;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.entity.BlockEntityTicker;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.EnumProperty;
import net.minecraft.world.phys.BlockHitResult;

/**
 * O barril de têmpera: peça solta com o meio ({@code medium}) no blockstate. Formas, modelos e o meio de quem é posto
 * no mundo ({@code state_default}) vêm do {@code oldstories_blocks.json}, escrito pela forja de blocos.
 *
 * <p>Enche com balde d'água, frasco de óleo ou sal na água; tempera a peça forjada na tenaz (segurar e soltar), com
 * vapor, chiado e fogo no óleo ({@link QuenchBarrelBlockEntity}, docs/OFICIOS_FERRARIA.md 8.4; os cliques em
 * {@link WorkshopActions}).
 */
public class QuenchBarrelBlock extends ShapeBlock implements EntityBlock {

    public enum Medium implements StringRepresentable {
        EMPTY, WATER, OIL, BRINE;

        @Override
        public String getSerializedName() {
            return name().toLowerCase(Locale.ROOT);
        }

        public static Medium of(String name) {
            return valueOf(name.toUpperCase(Locale.ROOT));
        }
    }

    public static final EnumProperty<Medium> MEDIUM = EnumProperty.create("medium", Medium.class);

    public QuenchBarrelBlock(Properties properties, PieceShapes shapes, boolean collision, Set<PieceParts.Mount> faces,
            Medium initial) {
        super(properties, shapes, collision, faces);
        registerDefaultState(defaultBlockState().setValue(MEDIUM, initial));
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        super.createBlockStateDefinition(builder);
        builder.add(MEDIUM);
    }

    @Override
    @Nullable
    public BlockEntity newBlockEntity(BlockPos pos, BlockState state) {
        return new QuenchBarrelBlockEntity(pos, state);
    }

    @Override
    @Nullable
    @SuppressWarnings("unchecked")
    public <T extends BlockEntity> BlockEntityTicker<T> getTicker(Level level, BlockState state,
            BlockEntityType<T> type) {
        if (level.isClientSide() || type != ModWorkshop.QUENCH_BARREL.get()) {
            return null;
        }
        return (BlockEntityTicker<T>) (BlockEntityTicker<QuenchBarrelBlockEntity>) QuenchBarrelBlockEntity::serverTick;
    }

    @Override
    protected ItemInteractionResult useItemOn(ItemStack stack, BlockState state, Level level, BlockPos pos,
            Player player, InteractionHand hand, BlockHitResult hit) {
        return WorkshopActions.barrelItem(stack, level, pos, player, hand);
    }

    @Override
    protected net.minecraft.world.InteractionResult useWithoutItem(BlockState state, Level level, BlockPos pos,
            Player player, BlockHitResult hit) {
        return WorkshopActions.barrelHand(level, pos, player);
    }
}
