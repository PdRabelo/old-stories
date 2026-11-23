package com.oldstories.client;

import com.oldstories.OldStories;

import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.resources.ResourceLocation;

/** Ícone da moeda de ouro (textures/gui/coin.png, 16x16), em qualquer tamanho. */
public final class CoinIcon {
    private CoinIcon() {}

    private static final ResourceLocation TEXTURE =
            ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "textures/gui/coin.png");
    private static final int TEXTURE_SIZE = 16;

    public static void draw(GuiGraphics graphics, int x, int y, int size) {
        graphics.blit(TEXTURE, x, y, size, size, 0, 0, TEXTURE_SIZE, TEXTURE_SIZE, TEXTURE_SIZE, TEXTURE_SIZE);
    }
}
