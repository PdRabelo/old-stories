package com.oldstories.block;

import java.util.HashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;

import org.jetbrains.annotations.Nullable;

import com.google.gson.JsonObject;
import com.oldstories.registry.ModWorkshop;
import com.oldstories.smithing.WorkshopActions;

import net.minecraft.core.BlockPos;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.RandomSource;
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
 * O braseiro de forja: peça que emenda com o fogo ({@code heat}) e o carvão ({@code coal}) no blockstate. Modelos,
 * luz, partículas e o estado de quem é posto no mundo vêm do {@code oldstories_blocks.json}, escrito pela forja de
 * blocos ({@code state_default}, {@code state_light}, {@code state_particles}; chave = "{heat}_{coal}").
 *
 * <p>É o núcleo da oficina (docs/OFICIOS_FERRARIA.md 6.1 e 6.3): o {@link ForgeHearthBlockEntity} da cabeça da
 * fileira guarda o calor, o carvão e a peça no ninho, e manda no estado da fileira inteira. Posto e nunca usado, ele
 * fica no estado em que foi posto (decorativo). Os cliques estão em {@link WorkshopActions}.
 */
public class ForgeHearthBlock extends ConnectedBlock implements EntityBlock {

    public enum Heat implements StringRepresentable {
        OFF, EMBER, HOT, WHITE;

        @Override
        public String getSerializedName() {
            return name().toLowerCase(Locale.ROOT);
        }
    }

    public enum Coal implements StringRepresentable {
        EMPTY, LOW, FULL;

        @Override
        public String getSerializedName() {
            return name().toLowerCase(Locale.ROOT);
        }
    }

    public static final EnumProperty<Heat> HEAT = EnumProperty.create("heat", Heat.class);
    public static final EnumProperty<Coal> COAL = EnumProperty.create("coal", Coal.class);

    /** A luz e as partículas de cada combinação, lidas do JSON. */
    public static final class Looks {
        private final Heat defaultHeat;
        private final Coal defaultCoal;
        private final Map<String, Integer> light = new HashMap<>();
        private final Map<String, List<ParticleConnectedBlock.Emitter>> particles = new HashMap<>();

        public Looks(JsonObject definition) {
            JsonObject start = definition.getAsJsonObject("state_default");
            defaultHeat = Heat.valueOf(start.get("heat").getAsString().toUpperCase(Locale.ROOT));
            defaultCoal = Coal.valueOf(start.get("coal").getAsString().toUpperCase(Locale.ROOT));
            definition.getAsJsonObject("state_light").entrySet()
                    .forEach(e -> light.put(e.getKey(), e.getValue().getAsInt()));
            definition.getAsJsonObject("state_particles").entrySet().forEach(
                    e -> particles.put(e.getKey(), ParticleConnectedBlock.emitters(e.getValue().getAsJsonArray())));
        }

        private static String key(BlockState state) {
            return state.getValue(HEAT).getSerializedName() + "_" + state.getValue(COAL).getSerializedName();
        }

        public int light(BlockState state) {
            return light.getOrDefault(key(state), 0);
        }
    }

    private final Looks looks;

    public ForgeHearthBlock(Properties properties, PieceShapes shapes, boolean collision, Looks looks) {
        super(properties, shapes, collision, false, 0.0);
        this.looks = looks;
        registerDefaultState(defaultBlockState().setValue(HEAT, looks.defaultHeat).setValue(COAL, looks.defaultCoal));
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        super.createBlockStateDefinition(builder);
        builder.add(HEAT, COAL);
    }

    @Override
    @Nullable
    public BlockEntity newBlockEntity(BlockPos pos, BlockState state) {
        return new ForgeHearthBlockEntity(pos, state);
    }

    @Override
    @Nullable
    @SuppressWarnings("unchecked")
    public <T extends BlockEntity> BlockEntityTicker<T> getTicker(Level level, BlockState state,
            BlockEntityType<T> type) {
        if (level.isClientSide() || type != ModWorkshop.HEARTH.get()) {
            return null;
        }
        return (BlockEntityTicker<T>) (BlockEntityTicker<ForgeHearthBlockEntity>) ForgeHearthBlockEntity::serverTick;
    }

    @Override
    protected ItemInteractionResult useItemOn(ItemStack stack, BlockState state, Level level, BlockPos pos,
            Player player, InteractionHand hand, BlockHitResult hit) {
        return WorkshopActions.hearthItem(stack, level, pos, player, hand);
    }

    @Override
    protected InteractionResult useWithoutItem(BlockState state, Level level, BlockPos pos, Player player,
            BlockHitResult hit) {
        return WorkshopActions.hearthHand(level, pos, player);
    }

    @Override
    protected void onRemove(BlockState state, Level level, BlockPos pos, BlockState newState, boolean movedByPiston) {
        if (!state.is(newState.getBlock()) && level.getBlockEntity(pos) instanceof ForgeHearthBlockEntity hearth) {
            Containers.dropItemStack(level, pos.getX() + 0.5, pos.getY() + 1.0, pos.getZ() + 0.5, hearth.nest());
        }
        super.onRemove(state, level, pos, newState, movedByPiston);
    }

    @Override
    public void animateTick(BlockState state, Level level, BlockPos pos, RandomSource random) {
        ParticleConnectedBlock.emit(looks.particles.getOrDefault(Looks.key(state), List.of()), level, pos, random);
        Heat heat = state.getValue(HEAT);                       // o crepitar sobe com o fogo (O5; som vanilla)
        int every = heat == Heat.WHITE ? 5 : heat == Heat.HOT ? 10 : heat == Heat.EMBER ? 40 : 0;
        if (every > 0 && random.nextInt(every) == 0) {
            level.playLocalSound(pos.getX() + 0.5, pos.getY() + 0.5, pos.getZ() + 0.5, SoundEvents.CAMPFIRE_CRACKLE,
                    SoundSource.BLOCKS, heat == Heat.EMBER ? 0.3F : 0.6F, 0.9F + random.nextFloat() * 0.2F, false);
        }
    }
}
