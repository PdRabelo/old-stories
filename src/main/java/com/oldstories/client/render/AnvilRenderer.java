package com.oldstories.client.render;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.math.Axis;
import com.oldstories.block.AnvilBlock;
import com.oldstories.block.AnvilBlockEntity;
import com.oldstories.block.AnvilSetup;
import com.oldstories.block.PieceShapes;
import com.oldstories.block.ShapeBlock;
import com.oldstories.client.OldStoriesClient;
import com.oldstories.smithing.Temperature;

import net.minecraft.client.renderer.LightTexture;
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
 * Desenha a peça deitada na mesa de uma {@link AnvilBlock}. O desenho é o modelo do próprio item, sem as poses de
 * exibição, posto no pouso do JSON: os itens da ferraria são desenhados na diagonal, e o giro os alinha com o
 * comprimento da bigorna.
 */
public class AnvilRenderer implements BlockEntityRenderer<AnvilBlockEntity> {
    private final ItemRenderer items;

    public AnvilRenderer(BlockEntityRendererProvider.Context context) {
        this.items = context.getItemRenderer();
    }

    @Override
    public void render(AnvilBlockEntity anvil, float partialTick, PoseStack pose, MultiBufferSource buffers, int light,
            int overlay) {
        ItemStack piece = anvil.piece();
        BlockState state = anvil.getBlockState();
        if (piece.isEmpty() || !(state.getBlock() instanceof AnvilBlock block)) {
            return;
        }
        AnvilSetup.Slot slot = block.setup().slot();
        pose.pushPose();
        pose.translate(0.5F, 0F, 0.5F);                       // o giro do blockstate: quartos de volta em Y
        pose.mulPose(Axis.YP.rotationDegrees(-90F * PieceShapes.stepsOf(state.getValue(ShapeBlock.FACING))));
        pose.translate(-0.5F, 0F, -0.5F);
        // o pouso; a peça 3D deita (ou fica em pé) pelo SmithPieceRender, o ícone chapado como antes
        ItemStack shown = SmithPieceRender.shown(piece);
        pose.translate(slot.x() / 16F, slot.y() / 16F, slot.z() / 16F);
        pose.mulPose(Axis.YP.rotationDegrees(slot.yaw()));
        SmithPieceRender.lay(pose, SmithPieceRender.pose(shown), slot.pitch(), slot.scale());
        int glow = Temperature.of(piece, anvil.getLevel()) > OldStoriesClient.HOT_GLOW ? LightTexture.FULL_BRIGHT
                : light;                                       // peça quente: a brasa aparece no escuro
        items.renderStatic(shown, ItemDisplayContext.NONE, glow, OverlayTexture.NO_OVERLAY, pose, buffers,
                anvil.getLevel(), (int) anvil.getBlockPos().asLong());
        pose.popPose();
    }

    /** A mesa e a peça passam do bloco: sem isto a peça some quando o bloco sai da tela. */
    @Override
    public AABB getRenderBoundingBox(AnvilBlockEntity anvil) {
        return new AABB(anvil.getBlockPos()).inflate(0.5);
    }
}
