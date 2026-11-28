package com.oldstories.client.render;

import java.util.ArrayList;
import java.util.List;
import java.util.Locale;

import org.jetbrains.annotations.Nullable;
import org.joml.Matrix4f;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import com.mojang.math.Axis;
import com.oldstories.OldStories;
import com.oldstories.block.PosterBlock;
import com.oldstories.poster.PosterBlockEntity;
import com.oldstories.poster.PosterSummary;

import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.Font;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.blockentity.BlockEntityRenderer;
import net.minecraft.client.renderer.blockentity.BlockEntityRendererProvider;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;

/**
 * Desenha o cartaz de quest em camadas, na mesma ordem de {@code art/forge/poster/compose.py}: papel, título, imagem,
 * rabisco, selo, carimbo de quantidade, nome e recompensa. Desenha em px de cartaz (1/96 de bloco), com x para a
 * direita de quem olha e y para baixo, como o texto de uma placa.
 *
 * <p>As texturas usam o render type de texto (translúcido, com luz do mundo e sem sombreamento de face); o
 * sombreamento por direção entra na cor do vértice, para o papel escurecer como os blocos em volta.
 */
public class PosterRenderer implements BlockEntityRenderer<PosterBlockEntity> {
    private static final ResourceLocation FONT = ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "poster");

    private static final float PIXEL = 1F / 96F;
    /** Distância do papel à parede, em blocos. */
    private static final float SURFACE = 0.006F;
    /** Distância entre camadas, em px de cartaz (0,002 bloco: invisível, mas sem tremer de longe). */
    private static final float LAYER = 0.192F;
    /** Além disto (em blocos) só o papel é desenhado. */
    private static final double DETAIL_DISTANCE = 32.0;

    /** Altura, em px de cartaz, da tira de papel que fica no prego quando o contrato foi levado. */
    private static final int TORN_STRIP = 14;

    private static final int INK = 0x2B1C14;
    private static final int RED = 0x8C2218;
    private static final int CREAM = 0xECDAB4;

    private final Font font;

    public PosterRenderer(BlockEntityRendererProvider.Context context) {
        this.font = context.getFont();
    }

    @Override
    public int getViewDistance() {
        return 64;
    }

    @Override
    public AABB getRenderBoundingBox(PosterBlockEntity poster) {
        BlockPos pos = poster.getBlockPos();
        return new AABB(pos).expandTowards(0, 1, 0).inflate(0.5);
    }

    @Override
    public void render(PosterBlockEntity poster, float partialTick, PoseStack pose, MultiBufferSource buffers,
            int light, int overlay) {
        BlockState state = poster.getBlockState();
        PosterLayout layout = PosterLayout.get();
        if (layout == null || poster.getLevel() == null || !(state.getBlock() instanceof PosterBlock block)) {
            return;
        }
        String size = block.large() ? "large" : "small";
        Direction facing = state.getValue(PosterBlock.FACING);
        int width = layout.paperWidth(size);
        int height = layout.paperHeight(size);
        int blocks = block.large() ? 2 : 1;
        float top = blocks - (96 * blocks - height) / 2F * PIXEL;
        float gap = state.getValue(PosterBlock.OFFSET) * 2F / 16F;

        pose.pushPose();
        pose.translate(0.5F, 0F, 0.5F);
        pose.mulPose(Axis.YP.rotationDegrees(-facing.toYRot()));       // +Z local = a frente do cartaz
        pose.translate(-width / 2F * PIXEL, top, -0.5F - gap + SURFACE);
        pose.scale(PIXEL, -PIXEL, PIXEL);
        Canvas canvas = new Canvas(pose, buffers, light, poster.getLevel().getShade(facing, true));

        PosterSummary summary = poster.summary();
        PosterLayout.Kind kind = summary == null ? null : layout.kind(summary.kind());
        if (poster.taken()) {
            // alguém arrancou o contrato: fica o prego e uma tira do papel
            canvas.quad(texture("paper/blank_" + size), 0, 0, width, TORN_STRIP, 0, 0F, 0F, 1F,
                    TORN_STRIP / (float) height);
        } else if (summary == null || kind == null) {
            canvas.quad(texture("paper/blank_" + size), 0, 0, width, height, 0);
        } else {
            canvas.quad(texture("paper/" + summary.kind() + "_" + size), 0, 0, width, height, 0);
            Vec3 camera = Minecraft.getInstance().gameRenderer.getMainCamera().getPosition();
            if (camera.distanceToSqr(Vec3.atCenterOf(poster.getBlockPos())) <= DETAIL_DISTANCE * DETAIL_DISTANCE) {
                content(canvas, layout, summary, kind, size, width);
            }
        }
        pose.popPose();
    }

    private void content(Canvas canvas, PosterLayout layout, PosterSummary summary, PosterLayout.Kind kind,
            String size, int width) {
        int center = width / 2;
        int titleY = layout.number(size, kind.band() ? "title_y_band" : "title_y");
        text(canvas, letters(Component.translatable("poster.oldstories.kind." + summary.kind())), center, titleY,
                kind.band() ? CREAM : kind.accent(), 1);

        canvas.quad(picture(summary, kind, size), layout.number(size, "image", 0), layout.number(size, "image", 1),
                layout.number(size, "image", 2), layout.number(size, "image", 3), 1);

        boolean badge = summary.count() > 1;
        boolean small = size.equals("small");
        boolean shortScribble = small ? kind.seal() || badge : kind.seal();
        String box = shortScribble ? "scribble_short" : "scribble";
        int index = Math.floorMod(summary.seed(), layout.scribbles());
        canvas.quad(texture("scribble/" + size + (shortScribble ? "_short_" : "_") + index),
                layout.number(size, box, 0), layout.number(size, box, 1),
                layout.number(size, box, 2), layout.number(size, box, 3), 1);

        // no cartaz pequeno o selo e o carimbo disputam o mesmo canto: o carimbo (informação) vence
        if (kind.seal() && !(small && badge)) {
            canvas.quad(texture("seal"), layout.number(size, "seal", 0), layout.number(size, "seal", 1), 18, 24, 2);
        }
        if (badge) {
            String count = "×" + summary.count();
            int plate = count.length() * 7 + 6;
            int x = layout.number(size, "badge", 0);
            int y = layout.number(size, "badge", 1);
            canvas.quad(texture("badge_" + count.length()), x - plate / 2, y - 7, plate, 15, 3);
            text(canvas, count, x + 1, y - 4, CREAM, 4);
        }

        if (!small) {
            List<String> lines = name(summary, layout.number(size, "name_width"));
            for (int i = 0; i < lines.size(); i++) {
                int y = lines.size() == 1 ? layout.number(size, "name_y_single")
                        : layout.number(size, "name_y") + i * layout.number(size, "name_step");
                text(canvas, lines.get(i), center, y, INK, 1);
            }
            text(canvas, letters(summary.reward()), center, layout.number(size, "reward_y"), RED, 1);
        }
    }

    /** O retrato do mob, se a forja gerou um; senão o ícone do tipo. */
    private static ResourceLocation picture(PosterSummary summary, PosterLayout.Kind kind, String size) {
        ResourceLocation mob = summary.mob().isEmpty() ? null : ResourceLocation.tryParse(summary.mob());
        if (mob != null) {
            ResourceLocation portrait = texture("mob/" + mob.getPath() + "_" + size);
            if (PosterLayout.exists(portrait)) {
                return portrait;
            }
        }
        return texture("icon/" + kind.icon() + "_" + size);
    }

    private static ResourceLocation texture(String path) {
        return ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "textures/poster/" + path + ".png");
    }

    // --- texto

    private static String letters(Component component) {
        return component.getString().toUpperCase(Locale.ROOT);       // a fonte do letreiro só tem maiúsculas
    }

    private static Component styled(String text) {
        return Component.literal(text).withStyle(style -> style.withFont(FONT));
    }

    private int textWidth(String text) {
        return font.width(styled(text)) - 1;                          // o jogo conta o vão depois da última letra
    }

    private void text(Canvas canvas, String text, int center, int y, int color, int layer) {
        Component component = styled(text);
        canvas.pose.pushPose();
        canvas.pose.translate(0F, 0F, layer * LAYER);
        font.drawInBatch(component, center - textWidth(text) / 2, y, 0xFF000000 | canvas.shaded(color), false,
                canvas.pose.last().pose(), canvas.buffers, Font.DisplayMode.POLYGON_OFFSET, 0, canvas.light);
        canvas.pose.popPose();
    }

    /** Nome do alvo em até 2 linhas; se não couber, o título da quest; se nem ele, o que couber. */
    private List<String> name(PosterSummary summary, int width) {
        List<String> lines = wrap(letters(summary.name()), width);
        if (lines == null) {
            lines = wrap(letters(summary.fallbackName()), width);
        }
        return lines != null ? lines : truncate(letters(summary.fallbackName()), width);
    }

    /** A mesma regra de {@code compose.wrap_name}; null se não couber. */
    @Nullable
    private List<String> wrap(String text, int width) {
        String[] words = text.trim().split("\\s+");
        int full = textWidth(text);
        if (full <= width && words.length < 3 && (words.length == 1 || full <= width - 14)) {
            return List.of(text);
        }
        List<String> best = null;
        int bestWidth = Integer.MAX_VALUE;
        for (int cut = 1; cut < words.length; cut++) {
            String first = String.join(" ", java.util.Arrays.copyOfRange(words, 0, cut));
            String second = String.join(" ", java.util.Arrays.copyOfRange(words, cut, words.length));
            int widest = Math.max(textWidth(first), textWidth(second));
            if (widest <= width && widest < bestWidth) {
                best = List.of(first, second);
                bestWidth = widest;
            }
        }
        if (best != null) {
            return best;
        }
        return full <= width ? List.of(text) : null;
    }

    private List<String> truncate(String text, int width) {
        List<String> lines = new ArrayList<>();
        String rest = text.trim();
        while (!rest.isEmpty() && lines.size() < 2) {
            int end = rest.length();
            while (end > 1 && textWidth(rest.substring(0, end)) > width) {
                end--;
            }
            lines.add(rest.substring(0, end).trim());
            rest = rest.substring(end).trim();
        }
        return lines;
    }

    /** Onde as camadas são desenhadas. */
    private record Canvas(PoseStack pose, MultiBufferSource buffers, int light, float shade) {
        int shaded(int color) {
            int r = (int) ((color >> 16 & 0xFF) * shade);
            int g = (int) ((color >> 8 & 0xFF) * shade);
            int b = (int) ((color & 0xFF) * shade);
            return r << 16 | g << 8 | b;
        }

        /** Textura inteira no retângulo (x, y, w, h), na camada dada. A ordem dos vértices é a das letras do jogo. */
        void quad(ResourceLocation texture, float x, float y, float w, float h, int layer) {
            quad(texture, x, y, w, h, layer, 0F, 0F, 1F, 1F);
        }

        /** Só o pedaço (u0, v0)-(u1, v1) da textura. */
        void quad(ResourceLocation texture, float x, float y, float w, float h, int layer, float u0, float v0,
                float u1, float v1) {
            VertexConsumer vertices = buffers.getBuffer(RenderType.text(texture));
            Matrix4f matrix = pose.last().pose();
            float z = layer * LAYER;
            int tone = (int) (255 * shade);
            vertex(vertices, matrix, x, y, z, u0, v0, tone);
            vertex(vertices, matrix, x, y + h, z, u0, v1, tone);
            vertex(vertices, matrix, x + w, y + h, z, u1, v1, tone);
            vertex(vertices, matrix, x + w, y, z, u1, v0, tone);
        }

        private void vertex(VertexConsumer vertices, Matrix4f matrix, float x, float y, float z, float u, float v,
                int tone) {
            vertices.addVertex(matrix, x, y, z).setColor(tone, tone, tone, 255).setUv(u, v).setLight(light);
        }
    }
}
