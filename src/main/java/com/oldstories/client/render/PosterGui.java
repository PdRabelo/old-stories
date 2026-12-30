package com.oldstories.client.render;

import java.util.Locale;

import com.mojang.math.Axis;
import com.oldstories.OldStories;
import com.oldstories.poster.PosterSummary;

import net.minecraft.client.gui.Font;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;

/**
 * O cartaz 1x1 desenhado na interface (diário e tela do cartaz), com as mesmas camadas do {@link PosterRenderer}:
 * papel, título, imagem, rabisco, selo e carimbo de quantidade. 1 px de cartaz = 1 px de interface (90 x 93).
 */
public final class PosterGui {
    private PosterGui() {}

    public static final int WIDTH = 90;
    public static final int HEIGHT = 93;

    private static final ResourceLocation FONT = ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "poster");
    private static final int INK = 0xFF2B1C14;
    private static final int RED = 0xFF8C2218;
    private static final int CREAM = 0xFFECDAB4;
    private static final String SIZE = "small";

    /** A sombra do papel, com os rasgos dele. */
    public static void shadow(GuiGraphics graphics, PosterSummary summary, int x, int y) {
        PosterLayout layout = PosterLayout.get();
        boolean known = layout != null && layout.kind(summary.kind()) != null;
        graphics.setColor(0F, 0F, 0F, 0.35F);
        quad(graphics, texture("paper/" + (known ? summary.kind() : "blank") + "_" + SIZE), x, y, WIDTH, HEIGHT);
        graphics.setColor(1F, 1F, 1F, 1F);
    }

    /** O cartaz inteiro com o canto de cima à esquerda em (x, y). */
    public static void draw(GuiGraphics graphics, Font font, PosterSummary summary, int x, int y) {
        PosterLayout layout = PosterLayout.get();
        PosterLayout.Kind kind = layout == null ? null : layout.kind(summary.kind());
        if (kind == null) {
            quad(graphics, texture("paper/blank_" + SIZE), x, y, WIDTH, HEIGHT);
            return;
        }
        quad(graphics, texture("paper/" + summary.kind() + "_" + SIZE), x, y, WIDTH, HEIGHT);
        int titleY = layout.number(SIZE, kind.band() ? "title_y_band" : "title_y");
        String title = Component.translatable("poster.oldstories.kind." + summary.kind()).getString()
                .toUpperCase(Locale.ROOT);
        text(graphics, font, title, x + WIDTH / 2, y + titleY, kind.band() ? CREAM : 0xFF000000 | kind.accent());

        quad(graphics, picture(summary, kind), x + layout.number(SIZE, "image", 0), y + layout.number(SIZE, "image", 1),
                layout.number(SIZE, "image", 2), layout.number(SIZE, "image", 3));

        boolean badge = summary.count() > 1;
        boolean shortScribble = kind.seal() || badge;
        String box = shortScribble ? "scribble_short" : "scribble";
        int index = Math.floorMod(summary.seed(), layout.scribbles());
        quad(graphics, texture("scribble/" + SIZE + (shortScribble ? "_short_" : "_") + index),
                x + layout.number(SIZE, box, 0), y + layout.number(SIZE, box, 1),
                layout.number(SIZE, box, 2), layout.number(SIZE, box, 3));
        if (kind.seal() && !badge) {
            quad(graphics, texture("seal"), x + layout.number(SIZE, "seal", 0), y + layout.number(SIZE, "seal", 1),
                    18, 24);
        }
        if (badge) {
            String count = "×" + summary.count();
            int plate = count.length() * 7 + 6;
            int bx = x + layout.number(SIZE, "badge", 0);
            int by = y + layout.number(SIZE, "badge", 1);
            quad(graphics, texture("badge_" + count.length()), bx - plate / 2, by - 7, plate, 15);
            text(graphics, font, count, bx + 1, by - 4, CREAM);
        }
    }

    /** Carimbo de tinta girado ("CUMPRIDO", "ACEITO"), centrado em (cx, cy). */
    public static void stamp(GuiGraphics graphics, Font font, String word, int cx, int cy, int color) {
        String letters = word.toUpperCase(Locale.ROOT);
        int w = width(font, letters) + 10;
        int h = 18;
        graphics.pose().pushPose();
        graphics.pose().translate(cx, cy, 50);
        graphics.pose().mulPose(Axis.ZP.rotationDegrees(-16F));
        graphics.renderOutline(-w / 2, -h / 2, w, h, color);
        graphics.renderOutline(-w / 2 + 2, -h / 2 + 2, w - 4, h - 4, (color & 0x00FFFFFF) | 0x90000000);
        text(graphics, font, letters, 0, -4, color);
        graphics.pose().popPose();
    }

    /** Texto no letreiro do cartaz, centrado em {@code center}. */
    public static void text(GuiGraphics graphics, Font font, String text, int center, int y, int color) {
        graphics.drawString(font, styled(text), center - width(font, text) / 2, y, color, false);
    }

    public static int width(Font font, String text) {
        return font.width(styled(text)) - 1;
    }

    private static Component styled(String text) {
        return Component.literal(text).withStyle(style -> style.withFont(FONT));
    }

    /** A textura inteira esticada no retângulo. */
    private static void quad(GuiGraphics graphics, ResourceLocation texture, int x, int y, int w, int h) {
        graphics.blit(texture, x, y, 0F, 0F, w, h, w, h);
    }

    private static ResourceLocation picture(PosterSummary summary, PosterLayout.Kind kind) {
        ResourceLocation mob = summary.mob().isEmpty() ? null : ResourceLocation.tryParse(summary.mob());
        if (mob != null) {
            ResourceLocation portrait = texture("mob/" + mob.getPath() + "_" + SIZE);
            if (PosterLayout.exists(portrait)) {
                return portrait;
            }
        }
        return texture("icon/" + kind.icon() + "_" + SIZE);
    }

    private static ResourceLocation texture(String path) {
        return ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "textures/poster/" + path + ".png");
    }
}
