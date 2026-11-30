package com.oldstories.client.render;

import java.util.List;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.math.Axis;
import com.oldstories.block.AnvilSetup;
import com.oldstories.block.AssemblyBenchBlock;
import com.oldstories.block.AssemblyBenchBlockEntity;
import com.oldstories.block.PieceShapes;
import com.oldstories.block.ShapeBlock;

import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.blockentity.BlockEntityRenderer;
import net.minecraft.client.renderer.blockentity.BlockEntityRendererProvider;
import net.minecraft.client.renderer.entity.ItemRenderer;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.world.item.ItemDisplayContext;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.AABB;

/**
 * Desenha a lâmina e as partes deitadas na manta da bancada de montagem (docs/OFICIOS_FERRARIA.md 8.6), cada uma no
 * pouso do JSON, como a peça da bigorna ({@link AnvilRenderer}).
 */
public class AssemblyBenchRenderer implements BlockEntityRenderer<AssemblyBenchBlockEntity> {
    private final ItemRenderer items;

    public AssemblyBenchRenderer(BlockEntityRendererProvider.Context context) {
        this.items = context.getItemRenderer();
    }

    @Override
    public void render(AssemblyBenchBlockEntity bench, float partialTick, PoseStack pose, MultiBufferSource buffers,
            int light, int overlay) {
        BlockState state = bench.getBlockState();
        if (!(state.getBlock() instanceof AssemblyBenchBlock block)) {
            return;
        }
        List<AnvilSetup.Slot> slots = block.slots();
        for (int i = 0; i < AssemblyBenchBlockEntity.SLOTS && i < slots.size(); i++) {
            ItemStack stack = bench.get(i);
            if (stack.isEmpty()) {
                continue;
            }
            AnvilSetup.Slot slot = slots.get(i);
            pose.pushPose();
            pose.translate(0.5F, 0F, 0.5F);
            pose.mulPose(Axis.YP.rotationDegrees(-90F * PieceShapes.stepsOf(state.getValue(ShapeBlock.FACING))));
            pose.translate(-0.5F, 0F, -0.5F);
            ItemStack shown = SmithPieceRender.shown(stack);
            pose.translate(slot.x() / 16F, slot.y() / 16F, slot.z() / 16F);
            pose.mulPose(Axis.YP.rotationDegrees(slot.yaw()));
            SmithPieceRender.lay(pose, SmithPieceRender.pose(shown), slot.pitch(), slot.scale());
            items.renderStatic(shown, ItemDisplayContext.NONE, light, OverlayTexture.NO_OVERLAY, pose, buffers,
                    bench.getLevel(), (int) bench.getBlockPos().asLong() + i);
            pose.popPose();
        }
    }

    /** A manta passa para a segunda casa da bancada. */
    @Override
    public AABB getRenderBoundingBox(AssemblyBenchBlockEntity bench) {
        return new AABB(bench.getBlockPos()).inflate(1.5);
    }
}
