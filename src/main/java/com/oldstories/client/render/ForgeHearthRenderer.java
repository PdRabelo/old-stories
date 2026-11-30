package com.oldstories.client.render;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.math.Axis;
import com.oldstories.block.ConnectedBlock;
import com.oldstories.block.ForgeHearthBlock;
import com.oldstories.block.ForgeHearthBlockEntity;
import com.oldstories.block.PieceShapes;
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
 * Desenha a peça (ou o cadinho) deitada no ninho do braseiro (docs/OFICIOS_FERRARIA.md 6.1): cada bloco da fileira
 * tem o seu ninho (revisão O5b), no centro do bloco, em cima do carvão (y = 8 px; 7 sem carvão, ficha do braseiro), ao comprido da fileira. Peça quente sai com
 * luz cheia, para a brasa dela aparecer mesmo à noite. O brilho por cor da temperatura é da O5.
 */
public class ForgeHearthRenderer implements BlockEntityRenderer<ForgeHearthBlockEntity> {
    private static final float SCALE = 0.42F;
    /** As peças 3D deitadas (a lâmina tem 17,5 px de ponta a ponta): cabem no ninho de 7 px. */
    private static final float SCALE_3D = 0.45F;

    private final ItemRenderer items;

    public ForgeHearthRenderer(BlockEntityRendererProvider.Context context) {
        this.items = context.getItemRenderer();
    }

    @Override
    public void render(ForgeHearthBlockEntity hearth, float partialTick, PoseStack pose, MultiBufferSource buffers,
            int light, int overlay) {
        ItemStack piece = hearth.nest();
        BlockState state = hearth.getBlockState();
        if (piece.isEmpty() || !(state.getBlock() instanceof ForgeHearthBlock)) {
            return;
        }
        boolean empty = state.getValue(ForgeHearthBlock.COAL) == ForgeHearthBlock.Coal.EMPTY;
        int glow = Temperature.of(piece, hearth.getLevel()) > OldStoriesClient.HOT_GLOW ? LightTexture.FULL_BRIGHT
                : light;
        ItemStack shown = SmithPieceRender.shown(piece);
        pose.pushPose();
        pose.translate(0.5F, 0F, 0.5F);
        pose.mulPose(Axis.YP.rotationDegrees(-90F * PieceShapes.stepsOf(state.getValue(ConnectedBlock.FACING))));
        float floor = (empty ? 7F : 8F) / 16F;
        switch (SmithPieceRender.pose(shown)) {
            case FLAT -> {                                     // o ícone chapado, deitado na diagonal (como antes)
                pose.translate(0F, floor + SCALE / 32F, 0F);
                pose.mulPose(Axis.XP.rotationDegrees(90F));
                pose.mulPose(Axis.ZP.rotationDegrees(45F));
                pose.scale(SCALE, SCALE, SCALE);
            }
            case LYING -> {                                    // a peça 3D, autorada em pé: só deita
                pose.translate(0F, floor + SCALE_3D / 16F, 0F);
                pose.mulPose(Axis.XP.rotationDegrees(90F));
                pose.scale(SCALE_3D, SCALE_3D, SCALE_3D);
            }
            case UPRIGHT -> {                                  // o cadinho em pé, a base no carvão
                float s = SCALE * SmithPieceRender.UPRIGHT_SCALE;
                pose.translate(0F, floor + s * 3.25F / 16F, 0F);
                pose.scale(s, s, s);
            }
        }
        items.renderStatic(shown, ItemDisplayContext.NONE, glow, OverlayTexture.NO_OVERLAY, pose, buffers,
                hearth.getLevel(), (int) hearth.getBlockPos().asLong());
        pose.popPose();
    }

    @Override
    public AABB getRenderBoundingBox(ForgeHearthBlockEntity hearth) {
        return new AABB(hearth.getBlockPos()).inflate(0.5);
    }
}
