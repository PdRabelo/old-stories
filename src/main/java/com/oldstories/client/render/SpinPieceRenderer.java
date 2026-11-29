package com.oldstories.client.render;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import com.mojang.math.Axis;
import com.oldstories.block.PieceShapes;
import com.oldstories.block.ShapeBlock;
import com.oldstories.block.SpinMotion;
import com.oldstories.block.SpinPieceBlockEntity;
import com.oldstories.block.SpinShapeBlock;
import com.oldstories.registry.ModBlocks;

import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.block.BlockRenderDispatcher;
import net.minecraft.client.renderer.blockentity.BlockEntityRenderer;
import net.minecraft.client.renderer.blockentity.BlockEntityRendererProvider;
import net.minecraft.client.resources.model.BakedModel;
import net.minecraft.client.resources.model.ModelResourceLocation;
import net.minecraft.core.BlockPos;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.state.BlockState;
import net.neoforged.neoforge.client.RenderTypeHelper;
import net.neoforged.neoforge.client.event.ModelEvent;
import net.neoforged.neoforge.client.model.data.ModelData;

/**
 * Desenha a roda, a biela e o pedal de uma {@link SpinShapeBlock} na pose do momento. Mesmo caminho do
 * {@link AnimatedPieceRenderer}; as transformações são as de {@code motion.spin_matrix} na forja.
 */
public class SpinPieceRenderer implements BlockEntityRenderer<SpinPieceBlockEntity> {
    private final BlockRenderDispatcher blocks;

    public SpinPieceRenderer(BlockEntityRendererProvider.Context context) {
        this.blocks = context.getBlockRenderDispatcher();
    }

    /** Pede ao jogo que carregue os modelos das partes (eles não aparecem em nenhum blockstate). */
    public static void registerModels(ModelEvent.RegisterAdditional event) {
        ModBlocks.all().forEach(holder -> {
            if (holder.get() instanceof SpinShapeBlock block) {
                block.motion().parts().forEach(part -> event.register(ModelResourceLocation.standalone(part.model())));
            }
        });
    }

    @Override
    public void render(SpinPieceBlockEntity piece, float partialTick, PoseStack pose, MultiBufferSource buffers,
            int light, int overlay) {
        Level level = piece.getLevel();
        BlockState state = piece.getBlockState();
        if (level == null || !(state.getBlock() instanceof SpinShapeBlock block)) {
            return;
        }
        SpinMotion motion = block.motion();
        BlockPos pos = piece.getBlockPos();
        float angle = piece.wheel(motion, partialTick).angle();
        SpinMotion.Pose linkage = motion.pose(angle);

        RenderType type = RenderType.cutout();
        VertexConsumer vertices = buffers.getBuffer(RenderTypeHelper.getMovingBlockRenderType(type));
        RandomSource random = RandomSource.create();

        pose.pushPose();
        pose.translate(0.5F, 0F, 0.5F);                       // o giro do blockstate: quartos de volta em Y
        pose.mulPose(Axis.YP.rotationDegrees(-90F * PieceShapes.stepsOf(state.getValue(ShapeBlock.FACING))));
        pose.translate(-0.5F, 0F, -0.5F);
        for (SpinMotion.Part part : motion.parts()) {
            BakedModel model = Minecraft.getInstance().getModelManager()
                    .getModel(ModelResourceLocation.standalone(part.model()));
            pose.pushPose();
            switch (part.follow()) {
                case WHEEL -> turn(pose, motion.axleY(), motion.axleZ(), -angle);
                case PEDAL -> turn(pose, motion.hingeY(), motion.hingeZ(), (float) Math.toDegrees(linkage.pedal()));
                case ROD -> {
                    // a biela foi desenhada em pé, com o pino de baixo em (axleY - rod, axleZ)
                    float drawnY = motion.axleY() - motion.rod();
                    pose.translate(0F, linkage.pinY() / 16F, linkage.pinZ() / 16F);
                    pose.mulPose(Axis.XP.rotationDegrees((float) -Math.toDegrees(linkage.rod())));
                    pose.translate(0F, -drawnY / 16F, -motion.axleZ() / 16F);
                }
            }
            blocks.getModelRenderer().tesselateBlock(level, model, state, pos, pose, vertices, false, random,
                    state.getSeed(pos), overlay, ModelData.EMPTY, type);
            pose.popPose();
        }
        pose.popPose();
    }

    /** Gira em volta de um eixo X que passa por (y, z), em px do bloco. */
    private static void turn(PoseStack pose, float y, float z, float degrees) {
        pose.translate(0F, y / 16F, z / 16F);
        pose.mulPose(Axis.XP.rotationDegrees(degrees));
        pose.translate(0F, -y / 16F, -z / 16F);
    }
}
