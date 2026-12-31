package com.oldstories.client.render;

import java.util.HashMap;
import java.util.Map;

import org.joml.Quaternionf;

import com.mojang.blaze3d.platform.Lighting;
import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.math.Axis;

import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.renderer.LightTexture;
import net.minecraft.client.renderer.block.model.BakedQuad;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.client.resources.model.BakedModel;
import net.minecraft.core.Direction;
import net.minecraft.util.RandomSource;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemDisplayContext;
import net.minecraft.world.item.ItemStack;

/**
 * O item em 3D posto em cena numa tela: o modelo que vai na mão, e não o ícone. A peça comprida deita com a ponta para a direita; a
 * que é quase quadrada (o escudo) fica em pé, de frente. O tamanho sai da caixa do próprio modelo, então serve a qualquer arma.
 */
public final class ItemStage {
    private ItemStage() {}

    private static final int FULL_BRIGHT = LightTexture.FULL_BRIGHT;
    /** A partir de quantas vezes o comprimento passa da largura a peça se deita. */
    private static final float LONG = 2F;

    /** O meio da caixa do modelo, o giro que a põe em cena e o tamanho dela assim (em blocos). */
    private record Shape(float x, float y, float z, Quaternionf turn, float width, float height, boolean lies) {}

    private static final Map<BakedModel, Shape> SHAPES = new HashMap<>();

    /** Os modelos são outros depois de recarregar os recursos: a tela limpa ao abrir. */
    public static void forget() {
        SHAPES.clear();
    }

    /**
     * @param sway o balanço em graus: a peça deitada rola no próprio comprimento, a que está em pé gira
     * @param tilt inclinação no plano da tela, em graus
     */
    public static void draw(GuiGraphics g, ItemStack stack, float cx, float cy, float maxW, float maxH, float sway, float tilt) {
        Minecraft mc = Minecraft.getInstance();
        BakedModel model = mc.getItemRenderer().getModel(stack, mc.level, null, 0);
        Shape shape = shape(stack, model);
        float scale = Math.min(maxW / shape.width, maxH / shape.height);
        g.flush();
        PoseStack pose = g.pose();
        pose.pushPose();
        pose.translate(cx, cy, 160);
        pose.scale(scale, -scale, scale);
        pose.mulPose(Axis.ZP.rotationDegrees(tilt));
        pose.mulPose(shape.lies ? Axis.XP.rotationDegrees(sway) : Axis.YP.rotationDegrees(sway));
        pose.mulPose(shape.turn);
        pose.translate(0.5F - shape.x, 0.5F - shape.y, 0.5F - shape.z);
        Lighting.setupFor3DItems();
        mc.getItemRenderer().render(stack, ItemDisplayContext.NONE, false, pose, g.bufferSource(), FULL_BRIGHT, OverlayTexture.NO_OVERLAY, model);
        g.flush();
        pose.popPose();
    }

    /** A altura que a peça ocupa na tela, para quem a corta em pedaços. */
    public static float height(ItemStack stack, float maxW, float maxH) {
        Minecraft mc = Minecraft.getInstance();
        Shape shape = shape(stack, mc.getItemRenderer().getModel(stack, mc.level, null, 0));
        return shape.height * Math.min(maxW / shape.width, maxH / shape.height);
    }

    private static Shape shape(ItemStack stack, BakedModel model) {
        return SHAPES.computeIfAbsent(model, key -> measure(stack, key));
    }

    private static Shape measure(ItemStack stack, BakedModel model) {
        BakedModel inScene = model.applyTransform(ItemDisplayContext.NONE, new PoseStack(), false);
        float[] low = {Float.MAX_VALUE, Float.MAX_VALUE, Float.MAX_VALUE}, high = {-Float.MAX_VALUE, -Float.MAX_VALUE, -Float.MAX_VALUE};
        RandomSource random = RandomSource.create(42);
        for (BakedModel pass : inScene.getRenderPasses(stack, true)) {
            for (int side = -1; side < 6; side++) {
                Direction direction = side < 0 ? null : Direction.from3DDataValue(side);
                for (BakedQuad quad : pass.getQuads(null, direction, random)) {
                    int[] data = quad.getVertices();
                    int stride = data.length / 4;
                    for (int v = 0; v < 4; v++) {
                        for (int axis = 0; axis < 3; axis++) {
                            float at = Float.intBitsToFloat(data[v * stride + axis]);
                            low[axis] = Math.min(low[axis], at);
                            high[axis] = Math.max(high[axis], at);
                        }
                    }
                }
            }
        }
        if (low[0] > high[0]) {
            return new Shape(0.5F, 0.5F, 0.5F, new Quaternionf(), 1F, 1F, false);
        }
        float w = Math.max(0.01F, high[0] - low[0]), h = Math.max(0.01F, high[1] - low[1]), d = Math.max(0.01F, high[2] - low[2]);
        // a face mais larga virada para quem olha, e só depois o comprimento deitado
        Quaternionf turn = new Quaternionf();
        float across = w;
        if (d > w) {
            turn = Axis.YP.rotationDegrees(90);
            across = d;
        }
        boolean lies = h > across * LONG;
        if (lies) {
            turn = Axis.ZP.rotationDegrees(-90).mul(turn);
        }
        return new Shape((low[0] + high[0]) / 2, (low[1] + high[1]) / 2, (low[2] + high[2]) / 2, turn, lies ? h : across, lies ? across : h, lies);
    }
}
