package com.oldstories.client.render;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.math.Axis;
import com.oldstories.block.LookShapeBlock;
import com.oldstories.block.PieceShapes;
import com.oldstories.block.Sag;
import com.oldstories.block.ShapeBlock;
import com.oldstories.block.Sway;
import com.oldstories.block.SwayShapeBlock;
import com.oldstories.block.SwayShapeBlock.SwayPieceBlockEntity;
import com.oldstories.registry.ModBlocks;

import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.block.BlockRenderDispatcher;
import net.minecraft.client.renderer.blockentity.BlockEntityRenderer;
import net.minecraft.client.renderer.blockentity.BlockEntityRendererProvider;
import net.minecraft.client.Minecraft;
import net.minecraft.client.resources.model.BakedModel;
import net.minecraft.client.resources.model.ModelResourceLocation;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.AABB;
import net.neoforged.neoforge.client.RenderTypeHelper;
import net.neoforged.neoforge.client.event.ModelEvent;
import net.neoforged.neoforge.client.model.data.ModelData;
import org.joml.Matrix4f;

/**
 * Desenha a peça pendurada ({@link SwayShapeBlock}) girada pelo vento em volta do ponto de onde ela pende. O varal
 * ({@link Sag}) é desenhado em partes: a corda cisalhada pela barriga do vão, parada, e o pano balançando nela.
 */
public class SwayPieceRenderer implements BlockEntityRenderer<SwayPieceBlockEntity> {
    /** O padrão do jogo (64 blocos) faria os achados sumirem da árvore vista da margem. */
    private static final int VIEW_DISTANCE = 160;

    private final BlockRenderDispatcher blocks;

    public SwayPieceRenderer(BlockEntityRendererProvider.Context context) {
        this.blocks = context.getBlockRenderDispatcher();
    }

    /** Pede ao jogo que carregue as partes do varal (não aparecem em nenhum blockstate). */
    public static void registerModels(ModelEvent.RegisterAdditional event) {
        ModBlocks.all().forEach(holder -> {
            if (holder.get() instanceof SwayShapeBlock block && block.sag() != null) {
                Sag sag = block.sag();
                event.register(ModelResourceLocation.standalone(sag.rope()));
                event.register(ModelResourceLocation.standalone(sag.tie()));
                sag.cloth().forEach(model -> event.register(ModelResourceLocation.standalone(model)));
            }
        });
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
        if (block.sag() != null) {
            renderLine(level, state, block, pos, partialTick, pose, buffers, overlay);
            return;
        }
        Sway sway = block.sway();
        double[] angles = sway.angles(level, pos, partialTick);
        float py = sway.pivotY() / 16F;

        pose.pushPose();
        pose.translate(0.5F, py, 0.5F);
        pose.mulPose(Axis.XP.rotationDegrees((float) angles[0]));
        pose.mulPose(Axis.ZP.rotationDegrees((float) angles[1]));
        pose.translate(-0.5F, -py, -0.5F);
        draw(level, blocks.getBlockModel(state), state, pos, pose, buffers, overlay);
        pose.popPose();
    }

    private void draw(Level level, BakedModel model, BlockState state, BlockPos pos, PoseStack pose,
            MultiBufferSource buffers, int overlay) {
        long seed = state.getSeed(pos);
        for (RenderType type : model.getRenderTypes(state, RandomSource.create(seed), ModelData.EMPTY)) {
            blocks.getModelRenderer().tesselateBlock(level, model, state, pos, pose,
                    buffers.getBuffer(RenderTypeHelper.getMovingBlockRenderType(type)), false, RandomSource.create(),
                    seed, overlay, ModelData.EMPTY, type);
        }
    }

    /** Um bloco do varal. No referencial do modelo a corda corre em +X (o giro do blockstate é feito aqui). */
    private void renderLine(Level level, BlockState state, SwayShapeBlock block, BlockPos pos, float partialTick,
            PoseStack pose, MultiBufferSource buffers, int overlay) {
        Sag sag = block.sag();
        Direction along = state.getValue(ShapeBlock.FACING).getClockWise();           // para onde o +X do modelo aponta
        int before = count(level, state, pos, along.getOpposite());
        int after = count(level, state, pos, along);
        int blocksInSpan = before + 1 + after;
        float a = sag.drop((float) before / blocksInSpan, blocksInSpan) / 16F;
        float b = sag.drop((float) (before + 1) / blocksInSpan, blocksInSpan) / 16F;
        int look = state.getValue(LookShapeBlock.LOOK) % (sag.cloth().size() + 1);
        float load = look > 0 ? sag.load() / 16F : 0F;
        float mid = (a + b) / 2F + load;

        pose.pushPose();
        pose.translate(0.5F, 0F, 0.5F);
        pose.mulPose(Axis.YP.rotationDegrees(-90F * PieceShapes.stepsOf(state.getValue(ShapeBlock.FACING))));
        pose.translate(-0.5F, 0F, -0.5F);

        part(level, sag.rope(), state, pos, pose, buffers, overlay, 0F, a, (mid - a) / 0.5F);
        part(level, sag.rope(), state, pos, pose, buffers, overlay, 0.5F, mid, (b - mid) / 0.5F);
        if (before == 0) {
            part(level, sag.tie(), state, pos, pose, buffers, overlay, 0F, a, (mid - a) / 0.5F);
        }
        if (after == 0) {                                   // a mesma amarração, virada para a outra ponta
            pose.pushPose();
            pose.translate(1F, -b, 0F);
            pose.mulPose(new Matrix4f().m01(-(b - mid) / 0.5F));
            pose.translate(0F, 0F, 0.5F);
            pose.mulPose(Axis.YP.rotationDegrees(180F));
            pose.translate(0F, 0F, -0.5F);
            draw(level, model(sag.tie()), state, pos, pose, buffers, overlay);
            pose.popPose();
        }
        if (look > 0) {
            Sway sway = block.sway();
            double[] angles = sway.angles(level, pos, partialTick);
            float py = sway.pivotY() / 16F;
            pose.pushPose();
            pose.translate(0F, -(a + load), 0F);
            pose.mulPose(new Matrix4f().m01(-(b - a)));     // o alto do pano segue a corda; os fios ficam na vertical
            pose.translate(0.5F, py, 0.5F);
            pose.mulPose(Axis.XP.rotationDegrees((float) angles[0]));
            pose.mulPose(Axis.ZP.rotationDegrees((float) angles[1] * 0.25F));   // preso em dois pontos: quase não gira de lado
            pose.translate(-0.5F, -py, -0.5F);
            draw(level, model(sag.cloth().get(look - 1)), state, pos, pose, buffers, overlay);
            pose.popPose();
        }
        pose.popPose();
    }

    /** Desenha a parte começando em {@code x}, descida de {@code drop} e descendo mais {@code slope} por bloco. */
    private void part(Level level, ResourceLocation id, BlockState state, BlockPos pos, PoseStack pose,
            MultiBufferSource buffers, int overlay, float x, float drop, float slope) {
        pose.pushPose();
        pose.translate(x, -drop, 0F);
        pose.mulPose(new Matrix4f().m01(-slope));            // cisalhamento: y' = y - slope * x
        draw(level, model(id), state, pos, pose, buffers, overlay);
        pose.popPose();
    }

    private static BakedModel model(ResourceLocation id) {
        return Minecraft.getInstance().getModelManager().getModel(ModelResourceLocation.standalone(id));
    }

    /** Quantos blocos deste varal seguem na direção dada. */
    private static int count(Level level, BlockState state, BlockPos pos, Direction dir) {
        BlockPos.MutableBlockPos next = pos.mutable();
        for (int i = 0; i < Sag.REACH; i++) {
            BlockState other = level.getBlockState(next.move(dir));
            if (!other.is(state.getBlock())
                    || other.getValue(ShapeBlock.FACING).getAxis() != state.getValue(ShapeBlock.FACING).getAxis()) {
                return i;
            }
        }
        return Sag.REACH;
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
