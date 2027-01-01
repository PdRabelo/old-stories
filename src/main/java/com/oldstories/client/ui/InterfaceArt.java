package com.oldstories.client.ui;

import java.util.Locale;

import com.mojang.blaze3d.platform.Window;
import com.mojang.blaze3d.systems.RenderSystem;
import com.oldstories.OldStories;
import com.oldstories.equipment.EquipmentState;

import net.minecraft.client.KeyMapping;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.Font;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.renderer.texture.MissingTextureAtlasSprite;
import net.minecraft.client.renderer.texture.SpriteContents;
import net.minecraft.client.renderer.texture.TextureAtlasSprite;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.locale.Language;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.Style;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.FormattedCharSequence;
import net.minecraft.world.inventory.InventoryMenu;
import net.minecraft.world.item.ItemStack;

/**
 * O pincel das telas e da HUD: as peças da forja ({@code gui/sprites/caderno}, {@code luta}, {@code simbolo}), a letra própria e o
 * letreiro dos cartazes. Tudo na escala da folha ({@link #zoom}): um px daqui é um px do desenho.
 */
public final class InterfaceArt {
    private InterfaceArt() {}

    public static final int INK = 0xFF2B1C14;
    public static final int INK_SOFT = 0xFF543722;
    public static final int INK_PALE = 0xFF825F3C;
    public static final int RED = 0xFF8C2218;
    public static final int CREAM = 0xFFECDAB4;
    public static final int GREEN = 0xFF3E6234;
    public static final int OCHRE = 0xFF9E681E;
    public static final int GOLD = 0xFFF0C860;
    public static final int BLUE = 0xFF2F5478;
    public static final int PAPER = 0xFFEEE3C4;
    /** A cor do fundo do lugar, para apagar o que está nele. */
    public static final int PLACE = 0xFFD3C7A5;
    /** A silhueta do lugar vazio. */
    public static final int GHOST = 0xFFA2997F;
    /** O metal da luta: a letra, o latão, o vermelho e o escuro do contorno. */
    public static final int LIGHT = 0xFFF4F0E6;
    public static final int BRASS = 0xFFF0D084;
    public static final int HURT = 0xFFEE7054;
    public static final int NIGHT = 0xFF120E14;

    private static final ResourceLocation BODY = id("corpo");
    private static final ResourceLocation POSTER = id("poster");

    public enum Align { LEFT, CENTER, RIGHT }

    public static ResourceLocation id(String path) {
        return ResourceLocation.fromNamespaceAndPath(OldStories.MODID, path);
    }

    private static Font font() {
        return Minecraft.getInstance().font;
    }

    /** px de verdade por px do desenho: o maior inteiro em que {@code width}x{@code height} cabe na janela; menor que isso, fração. */
    public static double zoom(int width, int height) {
        Window window = Minecraft.getInstance().getWindow();
        double fit = Math.min(window.getWidth() / (double) width, window.getHeight() / (double) height);
        return fit >= 1 ? Math.floor(fit) : fit;
    }

    // --- Peças ---

    /** O jogo não liga a transparência sozinho para as peças, e o texto a desliga. */
    public static void blend() {
        RenderSystem.enableBlend();
        RenderSystem.defaultBlendFunc();
    }

    private static SpriteContents contents(String name) {
        return Minecraft.getInstance().getGuiSprites().getSprite(id(name)).contents();
    }

    /** A peça no tamanho dela. */
    public static void sprite(GuiGraphics g, String name, int x, int y) {
        SpriteContents c = contents(name);
        sprite(g, name, x, y, c.width(), c.height());
    }

    public static void sprite(GuiGraphics g, String name, int x, int y, int w, int h) {
        if (w > 0 && h > 0) {
            blend();
            g.blitSprite(id(name), x, y, w, h);
        }
    }

    /** Um pedaço da peça, do tamanho dela, sem esticar. */
    public static void region(GuiGraphics g, String name, int u, int v, int w, int h, int x, int y) {
        if (w > 0 && h > 0) {
            SpriteContents c = contents(name);
            blend();
            g.blitSprite(id(name), c.width(), c.height(), u, v, x, y, w, h);
        }
    }

    /** Um símbolo (máscara branca) na cor pedida, centrado. */
    public static void symbol(GuiGraphics g, String name, int cx, int cy, int color) {
        SpriteContents c = contents("simbolo/" + name);
        blend();
        g.setColor((color >> 16 & 255) / 255F, (color >> 8 & 255) / 255F, (color & 255) / 255F, (color >>> 24) / 255F);
        g.blitSprite(id("simbolo/" + name), cx - c.width() / 2, cy - c.height() / 2, c.width(), c.height());
        g.setColor(1F, 1F, 1F, 1F);
    }

    /** Um traço entre dois pontos, ponto a ponto. Muitos juntos: dentro de um {@code drawManaged}. */
    public static void line(GuiGraphics g, int x0, int y0, int x1, int y1, int color) {
        int steps = Math.max(1, Math.max(Math.abs(x1 - x0), Math.abs(y1 - y0)));
        for (int i = 0; i <= steps; i++) {
            int x = Math.round(x0 + (x1 - x0) * (float) i / steps);
            int y = Math.round(y0 + (y1 - y0) * (float) i / steps);
            g.fill(x, y, x + 1, y + 1, color);
        }
    }

    /** Uma cor multiplicada, para o tom apagado do mesmo matiz. */
    public static int dim(int color, float by) {
        return color & 0xFF000000 | (int) ((color >> 16 & 255) * by) << 16 | (int) ((color >> 8 & 255) * by) << 8
                | (int) ((color & 255) * by);
    }

    // --- Letra ---

    public static Component body(Component text) {
        return Component.empty().append(text).withStyle(Style.EMPTY.withFont(BODY));
    }

    public static Component bold(Component text) {
        return Component.empty().append(text).withStyle(Style.EMPTY.withFont(BODY).withBold(true));
    }

    public static int width(Component styled) {
        return font().width(styled) - 1;
    }

    /** {@code y} é o topo da maiúscula. */
    public static void text(GuiGraphics g, Component text, int x, int y, int color, Align align) {
        styled(g, body(text), x, y, color, align);
    }

    public static void text(GuiGraphics g, Component text, int x, int y, int color) {
        styled(g, body(text), x, y, color, Align.LEFT);
    }

    public static void text(GuiGraphics g, String text, int x, int y, int color, Align align) {
        styled(g, body(Component.literal(text)), x, y, color, align);
    }

    public static void styled(GuiGraphics g, Component styled, int x, int y, int color, Align align) {
        int left = switch (align) {
            case LEFT -> x;
            case CENTER -> x - width(styled) / 2;
            case RIGHT -> x - width(styled);
        };
        g.drawString(font(), styled, left, y, color, false);
    }

    /** Uma linha cortada em {@code max}. */
    public static void fitted(GuiGraphics g, Component text, int x, int y, int max, int color) {
        g.drawString(font(), Language.getInstance().getVisualOrder(font().substrByWidth(body(text), max)), x, y, color, false);
    }

    /** Texto em cima do mundo: com contorno escuro, para se ler no céu e na caverna. */
    public static void outlined(GuiGraphics g, Component styled, int x, int y, int color, Align align) {
        int night = color & 0xFF000000 | NIGHT & 0xFFFFFF;
        styled(g, styled, x - 1, y, night, align);
        styled(g, styled, x + 1, y, night, align);
        styled(g, styled, x, y - 1, night, align);
        styled(g, styled, x, y + 1, night, align);
        styled(g, styled, x, y, color, align);
    }

    public static void sequence(GuiGraphics g, FormattedCharSequence line, int x, int y, int color) {
        g.drawString(font(), line, x, y, color, false);
    }

    private static Component sign(String text) {
        return Component.literal(text.toUpperCase(Locale.ROOT)).withStyle(Style.EMPTY.withFont(POSTER));
    }

    public static int signWidth(String text) {
        return width(sign(text));
    }

    /** O letreiro dos cartazes, na escala inteira {@code scale}. */
    public static void sign(GuiGraphics g, String text, int x, int y, int color, int scale, Align align) {
        int w = signWidth(text) * scale;
        int left = align == Align.LEFT ? x : align == Align.CENTER ? x - w / 2 : x - w;
        g.pose().pushPose();
        g.pose().translate(left, y, 0);
        g.pose().scale(scale, scale, 1F);
        g.drawString(font(), sign(text), 0, 0, color, false);
        g.pose().popPose();
    }

    /** O letreiro com contorno, para número em cima de ícone ou do mundo. */
    public static void outlinedSign(GuiGraphics g, String text, int x, int y, int color, int outline, int scale, Align align) {
        int dark = color & 0xFF000000 | outline & 0xFFFFFF;
        for (int dx = -1; dx <= 1; dx++) {
            for (int dy = -1; dy <= 1; dy++) {
                if (dx != 0 || dy != 0) {
                    sign(g, text, x + dx * scale, y + dy * scale, dark, scale, align);
                }
            }
        }
        sign(g, text, x, y, color, scale, align);
    }

    /** O título de uma página, encolhido se não couber em {@code max}. */
    public static void title(GuiGraphics g, Component text, int cx, int y, int max) {
        String s = text.getString();
        boolean big = signWidth(s) * 2 <= max;
        sign(g, s, cx, big ? y : y + 5, INK, big ? 2 : 1, Align.CENTER);
    }

    // --- Conjuntos ---

    /** A régua: um traço dos dois lados de um losango, ou de um nome. */
    public static void rule(GuiGraphics g, int x0, int x1, int y, String name) {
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
    public static String keyName(KeyMapping key) {
        if (key.isUnbound()) {
            return "";
        }
        if (key.getKey().getType() == com.mojang.blaze3d.platform.InputConstants.Type.MOUSE) {
            return "M" + (key.getKey().getValue() + 1);
        }
        return key.getTranslatedKeyMessage().getString();
    }

    /** O nome que cabe numa chapinha: as teclas compridas têm apelido, e o resto é cortado. */
    private static String shortName(KeyMapping key) {
        String id = key.getKey().getName();
        for (String name : new String[] {"alt", "shift", "control", "win"}) {
            if (id.endsWith("." + name)) {
                return name.equals("control") ? "ctrl" : name;
            }
        }
        String name = keyName(key);
        return name.substring(0, Math.min(name.length(), 5));
    }

    /** A chapinha com a letra da tecla, centrada em {@code cx}. */
    public static void key(GuiGraphics g, KeyMapping key, int cx, int y) {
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

    /** A tecla na luta: a chapinha de latão, com a letra ou com o mouse. {@code mouseY} é o topo da chapinha do mouse, mais alta. */
    public static void metalKey(GuiGraphics g, KeyMapping key, int cx, int y, int mouseY) {
        if (key.isUnbound()) {
            return;
        }
        boolean mouse = key.getKey().getType() == com.mojang.blaze3d.platform.InputConstants.Type.MOUSE;
        if (mouse && key.getKey().getValue() <= 2) {
            sprite(g, "luta/tecla", cx - 8, mouseY, 17, 21);
            symbol(g, new String[] {"mouse_esquerdo", "mouse_direito", "mouse_roda"}[key.getKey().getValue()], cx + 1, mouseY + 11, BRASS);
            return;
        }
        String name = shortName(key);
        int w = Math.max(15, signWidth(name) + 8);
        sprite(g, "luta/tecla", cx - w / 2, y, w, 15);
        sign(g, name, cx, y + 3, BRASS, 1, Align.CENTER);
    }

    public static void chip(GuiGraphics g, String name, int cx, int y) {
        int w = Math.max(15, signWidth(name) + 8);
        sprite(g, "caderno/tecla", cx - w / 2, y, w, 14);
        sign(g, name, cx, y + 2, CREAM, 1, Align.CENTER);
    }

    /** O item em 32 px no meio de um lugar de lado {@code size}, com a barra de desgaste, a quantidade e o refino. */
    public static void item(GuiGraphics g, ItemStack stack, int x, int y, int size) {
        corners(g, stack, x, y, size);
        icon(g, stack, x + (size - 32) / 2, y + (size - 32) / 2, 32, true);
        if (stack.getCount() > 1) {
            count(g, stack.getCount(), x + size - 4, y + size - 4);
        }
        int refine = EquipmentState.of(stack).refine();
        if (refine > 0) {
            g.pose().pushPose();
            g.pose().translate(0, 0, 200);
            outlinedSign(g, "+" + refine, x + 5, y + 4, INK, PAPER, 1, Align.LEFT);
            g.pose().popPose();
        }
    }

    /** As cantoneiras na cor da qualidade: a peça boa se acha na mochila sem abrir a ficha. */
    public static void corners(GuiGraphics g, ItemStack stack, int x, int y, int size) {
        int color = switch (EquipmentState.of(stack).quality()) {
            case "fine" -> GREEN;
            case "excellent" -> BLUE;
            case "masterwork" -> OCHRE;
            default -> 0;
        };
        if (color == 0) {
            return;
        }
        int a = 3, arm = 8, far = size - a;
        for (int[] c : new int[][] {{a, a, 1, 1}, {far, a, -1, 1}, {a, far, 1, -1}, {far, far, -1, -1}}) {
            int cx = x + c[0], cy = y + c[1];
            g.fill(Math.min(cx, cx + c[2] * arm), Math.min(cy, cy + c[3] * 2), Math.max(cx, cx + c[2] * arm), Math.max(cy, cy + c[3] * 2), color);
            g.fill(Math.min(cx, cx + c[2] * 2), Math.min(cy, cy + c[3] * arm), Math.max(cx, cx + c[2] * 2), Math.max(cy, cy + c[3] * arm), color);
        }
    }

    public static void icon(GuiGraphics g, ItemStack stack, int x, int y, int size, boolean decorated) {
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

    /** O item numa cor: com transparência é o vulto do que falta, em vermelho é o que não dá. */
    public static void tinted(GuiGraphics g, ItemStack stack, int x, int y, int size, int argb) {
        g.flush();
        blend();
        RenderSystem.setShaderColor((argb >> 16 & 255) / 255F, (argb >> 8 & 255) / 255F, (argb & 255) / 255F, (argb >>> 24) / 255F);
        icon(g, stack, x, y, size, false);
        g.flush();
        RenderSystem.setShaderColor(1F, 1F, 1F, 1F);
    }

    /** O desenho da skill sem a moldura do item: na luta quem emoldura é a casa. */
    public static void skill(GuiGraphics g, ResourceLocation icon, int x, int y, int size) {
        TextureAtlasSprite sprite = Minecraft.getInstance().getTextureAtlas(InventoryMenu.BLOCK_ATLAS).apply(icon.withPrefix("item/"));
        if (sprite.contents().name().equals(MissingTextureAtlasSprite.getLocation())) {
            icon(g, new ItemStack(BuiltInRegistries.ITEM.get(icon)), x, y, size, false);
        } else {
            blend();
            g.blit(x, y, 0, size, size, sprite);
        }
    }

    /** A quantidade, no canto de baixo à direita, com contorno para não sumir no desenho. */
    public static void count(GuiGraphics g, int count, int right, int bottom) {
        g.pose().pushPose();
        g.pose().translate(0, 0, 200);
        outlinedSign(g, String.valueOf(count), right, bottom - 9, INK, PAPER, 1, Align.RIGHT);
        g.pose().popPose();
    }
}
