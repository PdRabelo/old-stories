package com.oldstories.client.notebook;

import java.util.Locale;

import com.mojang.blaze3d.systems.RenderSystem;
import com.oldstories.OldStories;

import net.minecraft.client.KeyMapping;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.Font;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.renderer.texture.SpriteContents;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.Style;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.FormattedCharSequence;
import net.minecraft.world.item.ItemStack;

/**
 * O pincel do caderno: as peças da forja ({@code gui/sprites/caderno}, {@code luta}, {@code simbolo}), a letra própria e o letreiro
 * dos cartazes. Tudo na escala da folha ({@link NotebookScreen}): um px daqui é um px do desenho.
 */
final class NotebookArt {
    private NotebookArt() {}

    static final int INK = 0xFF2B1C14;
    static final int INK_SOFT = 0xFF543722;
    static final int INK_PALE = 0xFF825F3C;
    static final int RED = 0xFF8C2218;
    static final int CREAM = 0xFFECDAB4;
    static final int GREEN = 0xFF3E6234;
    static final int OCHRE = 0xFF9E681E;
    static final int GOLD = 0xFFF0C860;
    static final int BLUE = 0xFF2F5478;
    static final int PAPER = 0xFFEEE3C4;
    /** A cor do fundo do lugar, para apagar o que está nele. */
    static final int PLACE = 0xFFD3C7A5;
    /** A silhueta do lugar vazio. */
    static final int GHOST = 0xFFA2997F;

    private static final ResourceLocation BODY = id("corpo");
    private static final ResourceLocation POSTER = id("poster");

    enum Align { LEFT, CENTER, RIGHT }

    static ResourceLocation id(String path) {
        return ResourceLocation.fromNamespaceAndPath(OldStories.MODID, path);
    }

    private static Font font() {
        return Minecraft.getInstance().font;
    }

    // --- Peças ---

    /** O jogo não liga a transparência sozinho para as peças, e o texto a desliga. */
    static void blend() {
        RenderSystem.enableBlend();
        RenderSystem.defaultBlendFunc();
    }

    private static SpriteContents contents(String name) {
        return Minecraft.getInstance().getGuiSprites().getSprite(id(name)).contents();
    }

    /** A peça no tamanho dela. */
    static void sprite(GuiGraphics g, String name, int x, int y) {
        SpriteContents c = contents(name);
        sprite(g, name, x, y, c.width(), c.height());
    }

    static void sprite(GuiGraphics g, String name, int x, int y, int w, int h) {
        if (w > 0 && h > 0) {
            blend();
            g.blitSprite(id(name), x, y, w, h);
        }
    }

    /** Um símbolo (máscara branca) na cor pedida, centrado. */
    static void symbol(GuiGraphics g, String name, int cx, int cy, int color) {
        SpriteContents c = contents("simbolo/" + name);
        blend();
        g.setColor((color >> 16 & 255) / 255F, (color >> 8 & 255) / 255F, (color & 255) / 255F, (color >>> 24) / 255F);
        g.blitSprite(id("simbolo/" + name), cx - c.width() / 2, cy - c.height() / 2, c.width(), c.height());
        g.setColor(1F, 1F, 1F, 1F);
    }

    /** Um traço entre dois pontos, ponto a ponto. Muitos juntos: dentro de um {@code drawManaged}. */
    static void line(GuiGraphics g, int x0, int y0, int x1, int y1, int color) {
        int steps = Math.max(1, Math.max(Math.abs(x1 - x0), Math.abs(y1 - y0)));
        for (int i = 0; i <= steps; i++) {
            int x = Math.round(x0 + (x1 - x0) * (float) i / steps);
            int y = Math.round(y0 + (y1 - y0) * (float) i / steps);
            g.fill(x, y, x + 1, y + 1, color);
        }
    }

    /** Uma cor multiplicada, para o tom apagado do mesmo matiz. */
    static int dim(int color, float by) {
        return color & 0xFF000000 | (int) ((color >> 16 & 255) * by) << 16 | (int) ((color >> 8 & 255) * by) << 8
                | (int) ((color & 255) * by);
    }

    // --- Letra ---

    static Component body(Component text) {
        return Component.empty().append(text).withStyle(Style.EMPTY.withFont(BODY));
    }

    static Component bold(Component text) {
        return Component.empty().append(text).withStyle(Style.EMPTY.withFont(BODY).withBold(true));
    }

    static int width(Component styled) {
        return font().width(styled) - 1;
    }

    /** {@code y} é o topo da maiúscula. */
    static void text(GuiGraphics g, Component text, int x, int y, int color, Align align) {
        styled(g, body(text), x, y, color, align);
    }

    static void text(GuiGraphics g, Component text, int x, int y, int color) {
        styled(g, body(text), x, y, color, Align.LEFT);
    }

    static void text(GuiGraphics g, String text, int x, int y, int color, Align align) {
        styled(g, body(Component.literal(text)), x, y, color, align);
    }

    static void styled(GuiGraphics g, Component styled, int x, int y, int color, Align align) {
        int left = switch (align) {
            case LEFT -> x;
            case CENTER -> x - width(styled) / 2;
            case RIGHT -> x - width(styled);
        };
        g.drawString(font(), styled, left, y, color, false);
    }

    static void sequence(GuiGraphics g, FormattedCharSequence line, int x, int y, int color) {
        g.drawString(font(), line, x, y, color, false);
    }

    private static Component sign(String text) {
        return Component.literal(text.toUpperCase(Locale.ROOT)).withStyle(Style.EMPTY.withFont(POSTER));
    }

    static int signWidth(String text) {
        return width(sign(text));
    }

    /** O letreiro dos cartazes, na escala inteira {@code scale}. */
    static void sign(GuiGraphics g, String text, int x, int y, int color, int scale, Align align) {
        int w = signWidth(text) * scale;
        int left = align == Align.LEFT ? x : align == Align.CENTER ? x - w / 2 : x - w;
        g.pose().pushPose();
        g.pose().translate(left, y, 0);
        g.pose().scale(scale, scale, 1F);
        g.drawString(font(), sign(text), 0, 0, color, false);
        g.pose().popPose();
    }

    /** O título de uma página, encolhido se não couber em {@code max}. */
    static void title(GuiGraphics g, Component text, int cx, int y, int max) {
        String s = text.getString();
        boolean big = signWidth(s) * 2 <= max;
        sign(g, s, cx, big ? y : y + 5, INK, big ? 2 : 1, Align.CENTER);
    }

    // --- Conjuntos ---

    /** A régua: um traço dos dois lados de um losango, ou de um nome. */
    static void rule(GuiGraphics g, int x0, int x1, int y, String name) {
        int gap = (name == null ? 11 : signWidth(name)) / 2 + 8;
        int c = (x0 + x1) / 2;
        sprite(g, "caderno/regua", x0, y, c - gap - x0, 3);
        sprite(g, "caderno/regua", c + gap, y, x1 - c - gap, 3);
        if (name == null) {
            sprite(g, "caderno/regua_ponta", c - 5, y - 4);
        } else {
            sign(g, name, c, y - 3, INK, 1, Align.CENTER);
        }
    }

    /** O nome curto da tecla: a letra, M4, ALT. */
    static String keyName(KeyMapping key) {
        if (key.isUnbound()) {
            return "";
        }
        if (key.getKey().getType() == com.mojang.blaze3d.platform.InputConstants.Type.MOUSE) {
            return "M" + (key.getKey().getValue() + 1);
        }
        return key.getTranslatedKeyMessage().getString();
    }

    /** A chapinha com a letra da tecla, centrada em {@code cx}. */
    static void key(GuiGraphics g, KeyMapping key, int cx, int y) {
        boolean mouse = key.getKey().getType() == com.mojang.blaze3d.platform.InputConstants.Type.MOUSE;
        if (mouse && key.getKey().getValue() <= 2 && !key.isUnbound()) {
            symbol(g, new String[] {"mouse_esquerdo", "mouse_direito", "mouse_roda"}[key.getKey().getValue()], cx, y + 8, INK);
            return;
        }
        String name = keyName(key);
        if (!name.isEmpty()) {
            chip(g, name, cx, y);
        }
    }

    static void chip(GuiGraphics g, String name, int cx, int y) {
        int w = Math.max(15, signWidth(name) + 8);
        sprite(g, "caderno/tecla", cx - w / 2, y, w, 14);
        sign(g, name, cx, y + 2, CREAM, 1, Align.CENTER);
    }

    /** O item em 32 px no meio de um lugar de lado {@code size}, com a barra de desgaste e a quantidade. */
    static void item(GuiGraphics g, ItemStack stack, int x, int y, int size) {
        icon(g, stack, x + (size - 32) / 2, y + (size - 32) / 2, 32, true);
        if (stack.getCount() > 1) {
            count(g, stack.getCount(), x + size - 4, y + size - 4);
        }
    }

    static void icon(GuiGraphics g, ItemStack stack, int x, int y, int size, boolean decorated) {
        g.pose().pushPose();
        g.pose().translate(x, y, 0);
        float scale = size / 16F;
        g.pose().scale(scale, scale, 1F);
        g.renderItem(stack, 0, 0);
        if (decorated) {
            g.renderItemDecorations(font(), stack, 0, 0, "");
        }
        g.pose().popPose();
    }

    /** A quantidade, no canto de baixo à direita, com contorno para não sumir no desenho. */
    static void count(GuiGraphics g, int count, int right, int bottom) {
        String s = String.valueOf(count);
        g.pose().pushPose();
        g.pose().translate(0, 0, 200);
        for (int dx = -1; dx <= 1; dx++) {
            for (int dy = -1; dy <= 1; dy++) {
                if (dx != 0 || dy != 0) {
                    sign(g, s, right + dx, bottom - 9 + dy, PAPER, 1, Align.RIGHT);
                }
            }
        }
        g.pose().translate(0, 0, 1);
        sign(g, s, right, bottom - 9, INK, 1, Align.RIGHT);
        g.pose().popPose();
    }
}
