package com.oldstories.client.hud;

import javax.annotation.Nullable;

import com.oldstories.block.ConnectedBlock;
import com.oldstories.block.HarvestNodeBlock;
import com.oldstories.block.HarvestPartBlock;
import com.oldstories.block.PosterBlock;
import com.oldstories.block.ShapeBlock;
import com.oldstories.entity.NpcEntity;
import com.oldstories.smithing.Station;

import net.minecraft.client.Minecraft;
import net.minecraft.core.BlockPos;
import net.minecraft.tags.BlockTags;
import net.minecraft.world.entity.npc.AbstractVillager;
import net.minecraft.world.level.block.BedBlock;
import net.minecraft.world.level.block.ButtonBlock;
import net.minecraft.world.level.block.DoorBlock;
import net.minecraft.world.level.block.FenceGateBlock;
import net.minecraft.world.level.block.LeverBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.EntityHitResult;
import net.minecraft.world.phys.HitResult;

/** O que a tecla de usar faz no que está na mira: o verbo que aparece ao lado dela, ou nada. */
final class UsePrompt {
    private UsePrompt() {}

    /** O nome do verbo ({@code hud.oldstories.use.<verbo>}), ou null. */
    @Nullable
    static String verb(Minecraft mc) {
        if (mc.hitResult instanceof EntityHitResult hit) {
            return hit.getEntity() instanceof NpcEntity || hit.getEntity() instanceof AbstractVillager ? "talk" : null;
        }
        if (!(mc.hitResult instanceof BlockHitResult hit) || hit.getType() == HitResult.Type.MISS || mc.level == null) {
            return null;
        }
        return verb(mc, mc.level.getBlockState(hit.getBlockPos()), hit.getBlockPos());
    }

    @Nullable
    private static String verb(Minecraft mc, BlockState state, BlockPos pos) {
        if (state.getBlock() instanceof HarvestPartBlock) {
            state = HarvestPartBlock.core(mc.level, state, pos);
            if (state == null) {
                return null;
            }
        }
        if (state.getBlock() instanceof HarvestNodeBlock node) {
            return state.getValue(HarvestNodeBlock.STAGE) >= node.mature() ? "harvest" : null;
        }
        if (state.getBlock() instanceof PosterBlock) {
            return "read";
        }
        if (Station.of(state) != null || state.getBlock() instanceof ButtonBlock || state.getBlock() instanceof LeverBlock) {
            return "use";
        }
        boolean seat = state.getBlock() instanceof ShapeBlock shape && shape.isSeat(state)
                || state.getBlock() instanceof ConnectedBlock connected && connected.isSeat();
        if (seat) {
            return mc.player.isPassenger() ? null : "sit";
        }
        if (state.getBlock() instanceof BedBlock) {
            return "sleep";
        }
        boolean opens = state.getBlock() instanceof DoorBlock door && door.type().canOpenByHand()
                || state.is(BlockTags.WOODEN_TRAPDOORS) || state.getBlock() instanceof FenceGateBlock;
        if (opens) {
            return state.getValue(BlockStateProperties.OPEN) ? "close" : "open";
        }
        return state.getMenuProvider(mc.level, pos) != null ? "open" : null;
    }
}
