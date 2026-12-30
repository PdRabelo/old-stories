package com.oldstories.client.render;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.math.Axis;
import com.oldstories.block.Sway;
import com.oldstories.block.SwayShapeBlock;
import com.oldstories.block.SwayShapeBlock.SwayPieceBlockEntity;

import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.block.BlockRenderDispatcher;
import net.minecraft.client.renderer.blockentity.BlockEntityRenderer;
import net.minecraft.client.renderer.blockentity.BlockEntityRendererProvider;
import net.minecraft.client.resources.model.BakedModel;
import net.minecraft.core.BlockPos;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.AABB;
import net.neoforged.neoforge.client.RenderTypeHelper;
import net.neoforged.neoforge.client.model.data.ModelData;

/** Desenha a peça pendurada ({@link SwayShapeBlock}) girada pelo vento em volta do ponto de onde ela pende. */
public class SwayPieceRenderer implements BlockEntityRenderer<SwayPieceBlockEntity> {
    /** O padrão do jogo (64 blocos) faria os achados sumirem da árvore vista da margem. */
    private static final int VIEW_DISTANCE = 160;

    private final BlockRenderDispatcher blocks;

    public SwayPieceRenderer(BlockEntityRendererProvider.Context context) {
        this.blocks = context.getBlockRenderDispatcher();
    }

    @Override
    public void render(SwayPieceBlockEntity piece, float partialTick, PoseStack pose, MultiBufferSource buffers,
            int light, int overlay) {
        Level level = piece.getLevel();
        BlockState state = piece.getBlockState();
        if (level == null || !(state.getBlock() instanceof SwayShapeBlock block)) {
            return;
        }
        BlockPos pos = piece.getBlockPos();
        Sway sway = block.sway();
        double[] angles = sway.angles(level, pos, partialTick);
        float py = sway.pivotY() / 16F;

        pose.pushPose();
        pose.translate(0.5F, py, 0.5F);
        pose.mulPose(Axis.XP.rotationDegrees((float) angles[0]));
        pose.mulPose(Axis.ZP.rotationDegrees((float) angles[1]));
        pose.translate(-0.5F, -py, -0.5F);
        BakedModel model = blocks.getBlockModel(state);
        long seed = state.getSeed(pos);
        for (RenderType type : model.getRenderTypes(state, RandomSource.create(seed), ModelData.EMPTY)) {
            blocks.getModelRenderer().tesselateBlock(level, model, state, pos, pose,
                    buffers.getBuffer(RenderTypeHelper.getMovingBlockRenderType(type)), false, RandomSource.create(),
                    seed, overlay, ModelData.EMPTY, type);
        }
        pose.popPose();
    }

    @Override
    public int getViewDistance() {
        return VIEW_DISTANCE;
    }

    /** A peça pode passar do bloco dela (até 2 blocos) e ainda inclina. */
    @Override
    public AABB getRenderBoundingBox(SwayPieceBlockEntity piece) {
        return new AABB(piece.getBlockPos()).inflate(1.5);
    }
}
