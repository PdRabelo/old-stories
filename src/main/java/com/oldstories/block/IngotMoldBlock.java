package com.oldstories.block;

import java.util.HashMap;
import java.util.Locale;
import java.util.Map;
import java.util.Set;

import org.jetbrains.annotations.Nullable;

import com.google.gson.JsonObject;
import com.oldstories.registry.ModWorkshop;
import com.oldstories.smithing.WorkshopActions;

import net.minecraft.core.BlockPos;
import net.minecraft.util.StringRepresentable;
import net.minecraft.world.Containers;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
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
 * A lingoteira: peça solta com o metal ({@code metal}) e o ponto do lingote ({@code cast}) no blockstate. Formas,
 * modelos, o estado de quem é posto no mundo ({@code state_default}) e a luz de cada combinação ({@code state_light},
 * chave = "{metal}_{cast}") vêm do {@code oldstories_blocks.json}, escrito pela forja de blocos.
 *
 * <p>Recebe o metal do cadinho na tenaz, esfria sozinha e entrega o lingote ({@link IngotMoldBlockEntity},
 * docs/OFICIOS_FERRARIA.md 8.1; os cliques em {@link WorkshopActions}). Posta e nunca usada, fica como foi posta.
 */
public class IngotMoldBlock extends ShapeBlock implements EntityBlock {

    public enum Metal implements StringRepresentable {
        IRON, STEEL, VEILED;

        @Override
        public String getSerializedName() {
            return name().toLowerCase(Locale.ROOT);
        }
    }

    public enum Cast implements StringRepresentable {
        EMPTY, MOLTEN, ORANGE, RED, COLD;

        @Override
        public String getSerializedName() {
            return name().toLowerCase(Locale.ROOT);
        }
    }

    public static final EnumProperty<Metal> METAL = EnumProperty.create("metal", Metal.class);
    public static final EnumProperty<Cast> CAST = EnumProperty.create("cast", Cast.class);

    /** O estado inicial e a luz de cada combinação, lidos do JSON. */
    public static final class Looks {
        private final Metal defaultMetal;
        private final Cast defaultCast;
        private final Map<String, Integer> light = new HashMap<>();

        public Looks(JsonObject definition) {
            JsonObject start = definition.getAsJsonObject("state_default");
            defaultMetal = Metal.valueOf(start.get("metal").getAsString().toUpperCase(Locale.ROOT));
            defaultCast = Cast.valueOf(start.get("cast").getAsString().toUpperCase(Locale.ROOT));
            definition.getAsJsonObject("state_light").entrySet()
                    .forEach(e -> light.put(e.getKey(), e.getValue().getAsInt()));
        }

        public int light(BlockState state) {
            String key = state.getValue(METAL).getSerializedName() + "_" + state.getValue(CAST).getSerializedName();
            return light.getOrDefault(key, 0);
        }
    }

    public IngotMoldBlock(Properties properties, PieceShapes shapes, boolean collision, Set<PieceParts.Mount> faces,
            Looks looks) {
        super(properties, shapes, collision, faces);
        registerDefaultState(defaultBlockState().setValue(METAL, looks.defaultMetal).setValue(CAST, looks.defaultCast));
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        super.createBlockStateDefinition(builder);
        builder.add(METAL, CAST);
    }

    @Override
    @Nullable
    public BlockEntity newBlockEntity(BlockPos pos, BlockState state) {
        return new IngotMoldBlockEntity(pos, state);
    }

    @Override
    @Nullable
    @SuppressWarnings("unchecked")
    public <T extends BlockEntity> BlockEntityTicker<T> getTicker(Level level, BlockState state,
            BlockEntityType<T> type) {
        if (level.isClientSide() || type != ModWorkshop.INGOT_MOLD.get()) {
            return null;
        }
        return (BlockEntityTicker<T>) (BlockEntityTicker<IngotMoldBlockEntity>) IngotMoldBlockEntity::serverTick;
    }

    @Override
    protected ItemInteractionResult useItemOn(ItemStack stack, BlockState state, Level level, BlockPos pos,
            Player player, InteractionHand hand, BlockHitResult hit) {
        return WorkshopActions.moldItem(stack, level, pos, player);
    }

    @Override
    protected InteractionResult useWithoutItem(BlockState state, Level level, BlockPos pos, Player player,
            BlockHitResult hit) {
        return WorkshopActions.moldHand(level, pos, player);
    }

    @Override
    protected void onRemove(BlockState state, Level level, BlockPos pos, BlockState newState, boolean movedByPiston) {
        if (!state.is(newState.getBlock()) && level.getBlockEntity(pos) instanceof IngotMoldBlockEntity mold
                && !mold.isEmpty() && !mold.isLiquid()) {
            Containers.dropItemStack(level, pos.getX() + 0.5, pos.getY() + 0.5, pos.getZ() + 0.5, mold.take());
        }
        super.onRemove(state, level, pos, newState, movedByPiston);
    }
}
