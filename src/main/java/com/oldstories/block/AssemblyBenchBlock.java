package com.oldstories.block;

import java.util.ArrayList;
import java.util.List;
import java.util.Set;

import org.jetbrains.annotations.Nullable;

import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.oldstories.smithing.Assembling;

import net.minecraft.core.BlockPos;
import net.minecraft.world.Containers;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.ItemInteractionResult;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.EntityBlock;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.BlockHitResult;

/**
 * A bancada de montagem (docs/OFICIOS_FERRARIA.md 8.6): um {@link ShapeBlock} cuja manta segura a lâmina e as partes
 * da receita, desenhadas em cima ({@code AssemblyBenchRenderer}). Cada item vai para a casa dele; o martelo com tudo no
 * lugar monta a arma. Os pousos vêm do campo {@code bench} de {@code oldstories_blocks.json} (forja de blocos,
 * {@code META["bench"]}): uma lista de {@link AnvilSetup.Slot}, a primeira é a da lâmina.
 */
public class AssemblyBenchBlock extends ShapeBlock implements EntityBlock {
    private final List<AnvilSetup.Slot> slots;

    public AssemblyBenchBlock(Properties properties, PieceShapes shapes, boolean collision,
            Set<PieceParts.Mount> faces, List<AnvilSetup.Slot> slots) {
        super(properties, shapes, collision, faces);
        this.slots = List.copyOf(slots);
    }

    public List<AnvilSetup.Slot> slots() {
        return slots;
    }

    /** Lê o campo {@code bench}: {@code {"slots": [{x, y, z, pitch, yaw, scale}, ...]}} (px do bloco, frente norte). */
    public static List<AnvilSetup.Slot> read(JsonObject bench) {
        List<AnvilSetup.Slot> slots = new ArrayList<>();
        for (JsonElement e : bench.getAsJsonArray("slots")) {
            JsonObject s = e.getAsJsonObject();
            slots.add(new AnvilSetup.Slot(s.get("x").getAsFloat(), s.get("y").getAsFloat(), s.get("z").getAsFloat(),
                    s.get("pitch").getAsFloat(), s.get("yaw").getAsFloat(), s.get("scale").getAsFloat()));
        }
        return slots;
    }

    @Override
    @Nullable
    public BlockEntity newBlockEntity(BlockPos pos, BlockState state) {
        return new AssemblyBenchBlockEntity(pos, state);
    }

    @Override
    protected ItemInteractionResult useItemOn(ItemStack stack, BlockState state, Level level, BlockPos pos,
            Player player, InteractionHand hand, BlockHitResult hit) {
        return Assembling.item(stack, level, pos, player);
    }

    @Override
    protected InteractionResult useWithoutItem(BlockState state, Level level, BlockPos pos, Player player,
            BlockHitResult hit) {
        return Assembling.hand(level, pos, player);
    }

    @Override
    protected void onRemove(BlockState state, Level level, BlockPos pos, BlockState newState, boolean movedByPiston) {
        if (!state.is(newState.getBlock()) && level.getBlockEntity(pos) instanceof AssemblyBenchBlockEntity bench) {
            Containers.dropContents(level, pos, bench.items());
        }
        super.onRemove(state, level, pos, newState, movedByPiston);
    }
}
