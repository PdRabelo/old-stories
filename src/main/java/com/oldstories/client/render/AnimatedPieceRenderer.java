package com.oldstories.client.render;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import com.mojang.math.Axis;
import com.oldstories.block.AnimatedPieceBlockEntity;
import com.oldstories.block.AnimatedShapeBlock;
import com.oldstories.block.PieceMotion;
import com.oldstories.block.PieceShapes;
import com.oldstories.block.ShapeBlock;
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
import net.minecraft.util.Mth;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.state.BlockState;
import net.neoforged.neoforge.client.RenderTypeHelper;
import net.neoforged.neoforge.client.event.ModelEvent;
import net.neoforged.neoforge.client.model.data.ModelData;

/**
 * Desenha as partes móveis de uma {@link AnimatedShapeBlock}: cada parte é um modelo avulso, girado na charneira pela
 * fração dela do ângulo do momento. Usa o mesmo desenho de modelo de bloco do jogo (como o bloco empurrado pelo
 * pistão), então luz e sombra de face casam com o corpo parado, que está na malha do chunk.
 *
 * <p>Cada posição começa num ponto diferente do ciclo, para duas peças vizinhas não andarem juntas.
 */
public class AnimatedPieceRenderer implements BlockEntityRenderer<AnimatedPieceBlockEntity> {
    private final BlockRenderDispatcher blocks;

    public AnimatedPieceRenderer(BlockEntityRendererProvider.Context context) {
        this.blocks = context.getBlockRenderDispatcher();
    }

    /** Pede ao jogo que carregue os modelos das partes (eles não aparecem em nenhum blockstate). */
    public static void registerModels(ModelEvent.RegisterAdditional event) {
        ModBlocks.all().forEach(holder -> {
            if (holder.get() instanceof AnimatedShapeBlock block) {
                block.motion().parts().forEach(part -> event.register(ModelResourceLocation.standalone(part.model())));
            }
        });
    }

    @Override
    public void render(AnimatedPieceBlockEntity piece, float partialTick, PoseStack pose, MultiBufferSource buffers,
            int light, int overlay) {
        Level level = piece.getLevel();
        BlockState state = piece.getBlockState();
        if (level == null || !(state.getBlock() instanceof AnimatedShapeBlock block)) {
            return;
        }
        PieceMotion motion = block.motion();
        BlockPos pos = piece.getBlockPos();
        long offset = Math.floorMod(Mth.getSeed(pos), (long) motion.cycleTicks());
        float ticks = Math.floorMod(level.getGameTime() + offset, (long) motion.cycleTicks()) + partialTick;
        float angle = motion.angle(ticks);

        RenderType type = RenderType.cutout();
        VertexConsumer vertices = buffers.getBuffer(RenderTypeHelper.getMovingBlockRenderType(type));
        RandomSource random = RandomSource.create();

        pose.pushPose();
        pose.translate(0.5F, 0F, 0.5F);                       // o giro do blockstate: quartos de volta em Y
        pose.mulPose(Axis.YP.rotationDegrees(-90F * PieceShapes.stepsOf(state.getValue(ShapeBlock.FACING))));
        pose.translate(-0.5F, 0F, -0.5F);
        float px = motion.pivotX() / 16F, py = motion.pivotY() / 16F, pz = motion.pivotZ() / 16F;
        for (PieceMotion.Part part : motion.parts()) {
            BakedModel model = Minecraft.getInstance().getModelManager()
                    .getModel(ModelResourceLocation.standalone(part.model()));
            pose.pushPose();
            pose.translate(px, py, pz);
            pose.mulPose(Axis.XP.rotationDegrees(-angle * part.frac()));
            pose.translate(-px, -py, -pz);
            blocks.getModelRenderer().tesselateBlock(level, model, state, pos, pose, vertices, false, random,
                    state.getSeed(pos), overlay, ModelData.EMPTY, type);
            pose.popPose();
        }
        pose.popPose();
    }
}
