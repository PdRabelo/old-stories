package com.oldstories.client.render;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.math.Axis;
import com.oldstories.OldStories;
import com.oldstories.smithing.Smithing;

import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.tags.TagKey;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;

/**
 * Como a peça da ferraria pousa no braseiro, na bigorna e na bancada (revisão O5b-5, docs/OFICIOS_FERRARIA.md seção
 * 19). As peças da forja têm modelo 3D ({@code held3d}: o 3D sai no contexto {@code NONE} que os renderizadores
 * usam); cada uma pousa de um jeito, pelas tags de item:
 *
 * <ul>
 * <li>{@code oldstories:smith_upright}: em pé (o cadinho), com a base no apoio.
 * <li>{@code oldstories:smith_lying_3d}: deitada (a peça em obra, o lingote velado). O 3D é autorado em pé (+Y), então
 * deita e gira 45° para correr na mesma diagonal que o ícone chapado corria.
 * <li>{@code oldstories:smith_bar_stand_in}: lingote sem 3D próprio: desenha a barra 3D da peça em obra no lugar
 * dele (vazia desde a O8-6, quando o ferro do mod ganhou 3D próprio).
 * <li>O resto: o ícone chapado, deitado, como antes.
 * </ul>
 */
public final class SmithPieceRender {
    private SmithPieceRender() {}

    public enum Pose { FLAT, LYING, UPRIGHT }

    public static final TagKey<Item> UPRIGHT = tag("smith_upright");
    public static final TagKey<Item> LYING_3D = tag("smith_lying_3d");
    public static final TagKey<Item> BAR_STAND_IN = tag("smith_bar_stand_in");

    /** Meia altura do cadinho em px do modelo (a pega dele fica no meio). */
    private static final float UPRIGHT_HALF = 3.25F;
    /** Meia espessura das peças deitadas, em px do modelo. */
    private static final float LYING_HALF = 1.0F;
    /** O cadinho é pequeno no modelo (6 px): no apoio, desenha maior que o ícone desenharia. */
    public static final float UPRIGHT_SCALE = 2.0F;

    private static TagKey<Item> tag(String name) {
        return TagKey.create(Registries.ITEM, ResourceLocation.fromNamespaceAndPath(OldStories.MODID, name));
    }

    /** O que desenhar no lugar da peça (o lingote de ferro vira a barra 3D da peça em obra). */
    public static ItemStack shown(ItemStack stack) {
        return stack.is(BAR_STAND_IN) ? new ItemStack(Smithing.item("workpiece")) : stack;
    }

    public static Pose pose(ItemStack shown) {
        return shown.is(UPRIGHT) ? Pose.UPRIGHT : shown.is(LYING_3D) ? Pose.LYING : Pose.FLAT;
    }

    /**
     * No apoio da bigorna e da bancada, depois do giro do bloco, da posição e do {@code yaw} do pouso: ergue meia
     * espessura, deita ({@code pitch}) e escala. A peça 3D deitada gira −45° em torno do próprio eixo, para cair na
     * diagonal do ícone; o cadinho fica em pé.
     */
    public static void lay(PoseStack pose, Pose kind, float pitch, float scale) {
        switch (kind) {
            case FLAT -> {
                pose.translate(0F, scale / 32F, 0F);
                pose.mulPose(Axis.XP.rotationDegrees(pitch));
                pose.scale(scale, scale, scale);
            }
            case LYING -> {
                pose.translate(0F, scale * LYING_HALF / 16F, 0F);
                pose.mulPose(Axis.XP.rotationDegrees(pitch));
                pose.scale(scale, scale, scale);
                pose.mulPose(Axis.ZP.rotationDegrees(-45F));
            }
            case UPRIGHT -> {
                float s = scale * UPRIGHT_SCALE;
                pose.translate(0F, s * UPRIGHT_HALF / 16F, 0F);
                pose.scale(s, s, s);
            }
        }
    }
}
