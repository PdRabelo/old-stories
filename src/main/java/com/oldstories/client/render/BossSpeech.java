package com.oldstories.client.render;

import java.util.ArrayList;
import java.util.Iterator;
import java.util.List;

import com.mojang.blaze3d.vertex.PoseStack;
import com.oldstories.network.BossLinePayload;

import net.minecraft.ChatFormatting;
import net.minecraft.client.Camera;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.Font;
import net.minecraft.client.renderer.LightTexture;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.locale.Language;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.Style;
import net.minecraft.util.FormattedCharSequence;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.client.event.ClientTickEvent;
import net.neoforged.neoforge.client.event.RenderLevelStageEvent;

/**
 * As falas do chefe no mundo (R7 da reforma do Campeão Caído), presas a quem fala e interpoladas com ele, uma palavra de
 * cada vez no ritmo que o servidor manda.
 *
 * <p>Duas vozes. A dele: branco-osso, cada palavra assenta no lugar e fica; quando acaba, some inteira. A da entidade:
 * violeta e itálica, sai da cabeça da sombra (osso do modelo), cada letra treme por conta própria e chega embaralhada
 * antes de virar letra; no fim, as letras se soltam e sobem. Uma fala que começa por {@code §k} é o grito: nunca vira
 * letra, só se abre e se desfaz.
 *
 * <p>Cada fala também entra no chat ({@link #chat}).
 *
 * <p>Perto do chefe a cabeça dele fica acima do que se enxerga: o alto da fala nunca passa de {@link #MAX_PITCH} acima dos
 * olhos de quem lê, o que também a deixa logo abaixo da barra do chefe. Longe, ela cresce para continuar legível.
 */
public final class BossSpeech {
    private static final float SCALE = 0.025F;
    private static final int WRAP = 150;
    private static final int ROW = 11;
    private static final double RANGE = 48;
    private static final double LIFT = 0.42;
    /** Tangente do quanto o alto da fala pode ficar acima dos olhos: 20° para ele, 22° para a sombra (que fala de mais alto). */
    private static final double MAX_PITCH = 0.364, MAX_PITCH_SHADE = 0.404;
    private static final float FADE = 10F, FADE_SHADE = 15F, SCRAMBLE = 4F;
    private static final int CUT_TICKS = 5, YIELD_TICKS = 12;

    private static final int BONE = 0xE8E0D0, BONE_DIM = 0xA89C86, BONE_INK = 0x17110D;
    private static final int VIOLET = 0xE9BEFA, VIOLET_DIM = 0xB878DC, VIOLET_INK = 0x12061A;
    private static final Style PLAIN = Style.EMPTY, ITALIC = Style.EMPTY.withItalic(true);
    private static final Style NOISE = Style.EMPTY.withItalic(true).withObfuscated(true);

    /** Uma letra (voz da entidade) ou uma palavra (voz dele), já no lugar: {@code at} é o tick em que chega. */
    private record Glyph(String text, float x, int row, float at, int seed) {}

    private static final class Said {
        final int entity;
        final boolean shade;
        final boolean scream;
        final String bone;
        final List<Glyph> glyphs = new ArrayList<>();
        int rows = 1;
        int age;
        int end;
        Vec3 last;

        Said(BossLinePayload p, boolean scream) {
            this.entity = p.entity();
            this.shade = p.shade();
            this.bone = p.bone();
            this.end = p.ticks();
            this.scream = scream;
        }
    }

    private static final List<Said> SAID = new ArrayList<>();

    private BossSpeech() {}

    public static void receive(BossLinePayload payload) {
        if (payload.key().isEmpty()) {
            SAID.forEach(s -> s.end = Math.min(s.end, s.age + CUT_TICKS));
            return;
        }
        for (Said s : SAID) {
            s.end = Math.min(s.end, s.age + (payload.cut() ? CUT_TICKS : YIELD_TICKS));
        }
        String text = Language.getInstance().getOrDefault(payload.key());
        boolean scream = text.startsWith("§k");
        Said said = new Said(payload, scream);
        layout(said, scream ? text.substring(2) : text, payload.wordTicks());
        SAID.add(said);
        chat(payload, scream ? text.substring(2) : text, scream);
    }

    /**
     * A mesma fala no chat, para quem não estava olhando: o nome apagado e a frase na cor da voz (branco-osso a dele,
     * violeta e itálica a da entidade). O grito entra embaralhado, como no mundo.
     */
    private static void chat(BossLinePayload payload, String text, boolean scream) {
        Minecraft mc = Minecraft.getInstance();
        String speaker = payload.key().substring(0, payload.key().lastIndexOf('.') + 1)
                + (payload.shade() ? "voice_entity" : "voice_champion");
        Entity entity = mc.level == null ? null : mc.level.getEntity(payload.entity());
        Component name = Language.getInstance().has(speaker) ? Component.translatable(speaker)
                : entity == null ? Component.empty() : entity.getName();
        int color = payload.shade() ? VIOLET : BONE;
        mc.gui.getChat().addMessage(Component.empty()
                .append(name.copy().withStyle(Style.EMPTY.withColor(payload.shade() ? VIOLET_DIM : BONE_DIM)))
                .append(Component.literal(": ").withStyle(ChatFormatting.DARK_GRAY))
                .append(Component.literal(text).withStyle(Style.EMPTY.withColor(color).withItalic(payload.shade())
                        .withObfuscated(scream))));
    }

    /** Quebra em linhas, centraliza cada uma e marca a hora de cada palavra (com pausa na pontuação). */
    private static void layout(Said said, String text, float wordTicks) {
        Font font = Minecraft.getInstance().font;
        Style style = said.shade ? ITALIC : PLAIN;
        float space = width(font, " ", style);
        List<List<String>> rows = new ArrayList<>();
        List<String> row = new ArrayList<>();
        float used = 0;
        for (String word : text.split(" ")) {
            float w = width(font, word, style);
            if (!row.isEmpty() && used + space + w > WRAP) {
                rows.add(row);
                row = new ArrayList<>();
                used = 0;
            }
            used += (row.isEmpty() ? 0 : space) + w;
            row.add(word);
        }
        rows.add(row);
        said.rows = rows.size();
        float at = 0;
        int seed = 0;
        for (int r = 0; r < rows.size(); r++) {
            float total = -space;
            for (String word : rows.get(r)) {
                total += space + width(font, word, style);
            }
            float x = -total / 2F;
            for (String word : rows.get(r)) {
                float w = width(font, word, style);
                if (said.shade) {
                    float cx = x;
                    for (int i = 0; i < word.length(); i++) {
                        String c = word.substring(i, i + 1);
                        said.glyphs.add(new Glyph(c, cx, r, at + (said.scream ? 0 : i * 0.35F), seed++));
                        cx += width(font, c, style);
                    }
                } else {
                    said.glyphs.add(new Glyph(word, x, r, at, seed++));
                }
                x += w + space;
                char last = word.charAt(word.length() - 1);
                at += wordTicks * (last == '.' || last == '?' || last == '!' ? 3F : last == ',' ? 2F : 1F);
            }
        }
    }

    private static float width(Font font, String text, Style style) {
        return font.getSplitter().stringWidth(FormattedCharSequence.forward(text, style));
    }

    public static void onClientTick(ClientTickEvent.Post event) {
        Minecraft mc = Minecraft.getInstance();
        if (mc.level == null) {
            SAID.clear();
            return;
        }
        if (mc.isPaused()) {
            return;
        }
        for (Iterator<Said> it = SAID.iterator(); it.hasNext(); ) {
            Said s = it.next();
            if (++s.age >= s.end) {
                it.remove();
            }
        }
    }

    public static void reset() {
        SAID.clear();
    }

    public static void onRenderLevel(RenderLevelStageEvent event) {
        if (event.getStage() != RenderLevelStageEvent.Stage.AFTER_PARTICLES || SAID.isEmpty()) {
            return;
        }
        Minecraft mc = Minecraft.getInstance();
        if (mc.level == null) {
            return;
        }
        Camera camera = event.getCamera();
        Vec3 eye = camera.getPosition();
        MultiBufferSource.BufferSource buffers = mc.renderBuffers().bufferSource();
        PoseStack pose = new PoseStack();
        for (Said s : SAID) {
            float partial = event.getPartialTick().getGameTimeDeltaPartialTick(false);
            Entity entity = mc.level.getEntity(s.entity);
            Vec3 at = entity == null ? s.last : mouth(s, entity, partial);      // quem falava sumiu: fica onde estava
            if (at == null) {
                continue;
            }
            s.last = at;
            double flat = Math.max(1.0, Math.hypot(at.x - eye.x, at.z - eye.z));
            float scale = SCALE * (float) Mth.clamp(at.distanceTo(eye) / 6.0, 1.0, 2.4);
            double top = eye.y + flat * (s.shade ? MAX_PITCH_SHADE : MAX_PITCH) - s.rows * ROW * scale;
            if (at.y > top) {
                at = new Vec3(at.x, top, at.z);
            }
            double d = at.distanceTo(eye);
            if (d > RANGE) {
                continue;
            }
            // um passo para perto da câmera, sem mudar de tamanho na tela: os braços da sombra não passam na frente
            double near = Math.min(0.9, d * 0.3);
            Vec3 rel = at.subtract(eye).scale((d - near) / d);
            scale *= (float) ((d - near) / d);

            pose.pushPose();
            pose.translate(rel.x, rel.y, rel.z);
            pose.mulPose(camera.rotation());
            pose.scale(scale, -scale, scale);
            float age = s.age + partial;
            draw(s, age, mc.font, pose, buffers, true);
            buffers.endBatch();
            draw(s, age, mc.font, pose, buffers, false);
            buffers.endBatch();
            pose.popPose();
        }
    }

    /** De onde a fala sai: o osso pedido, se já foi desenhado, ou acima da cabeça. */
    private static Vec3 mouth(Said s, Entity entity, float partial) {
        if (!s.bone.isEmpty()) {
            Vec3 bone = BoneAnchors.world(entity, s.bone, Vec3.ZERO, partial);
            if (bone != null) {
                return bone.add(0, 0.75, 0);
            }
        }
        return entity.getPosition(partial).add(0, entity.getBbHeight() + LIFT, 0);
    }

    /** {@code through}: a passada fraca que atravessa parede e corpo; a outra, com contorno, respeita a profundidade. */
    private static void draw(Said s, float age, Font font, PoseStack pose, MultiBufferSource buffers, boolean through) {
        for (Glyph g : s.glyphs) {
            float t = age - g.at();
            if (t < 0) {
                continue;
            }
            float y = (g.row() - s.rows) * ROW;
            if (s.shade) {
                letter(s, g, t, age, y, font, pose, buffers, through);
            } else {
                float in = Mth.clamp(t / 4F, 0F, 1F);
                float alpha = in * Mth.clamp((s.end - age) / FADE, 0F, 1F);
                put(g.text(), PLAIN, g.x(), y + (1 - in) * (1 - in) * 4F, BONE, BONE_INK, alpha, font, pose, buffers, through);
            }
        }
    }

    private static void letter(Said s, Glyph g, float t, float age, float y, Font font, PoseStack pose,
                               MultiBufferSource buffers, boolean through) {
        float in = Mth.clamp(t / 3F, 0F, 1F);
        float out = Mth.clamp((age - (s.end - FADE_SHADE) - noise(g.seed(), 7) * 4F) / (FADE_SHADE - 4F), 0F, 1F);
        float alpha = in * (1 - out);
        // cada letra no seu passo: treme mais ao chegar e ao ir embora
        int step = Mth.floor(age * 0.7F + noise(g.seed(), 1) * 3F);
        float shake = 0.35F + 1.6F * (1 - in) + (s.scream ? 1.4F : 0F);
        float dx = (noise(step, g.seed()) - 0.5F) * 2F * shake;
        float dy = (noise(g.seed(), step + 31) - 0.5F) * 2F * shake;
        // no fim solta-se e sobe; o grito abre para os lados desde o começo
        float drift = out * out;
        dx += (noise(g.seed(), 3) - 0.5F) * 26F * drift + (s.scream ? g.x() * 0.022F * age : 0F);
        dy -= (6F + noise(g.seed(), 5) * 16F) * drift;
        boolean scrambled = s.scream || t < SCRAMBLE || out > 0.35F;
        int color = noise(step, g.seed() + 11) < 0.22F ? VIOLET_DIM : VIOLET;
        put(g.text(), scrambled ? NOISE : ITALIC, g.x() + dx, y + dy, color, VIOLET_INK, alpha, font, pose, buffers, through);
    }

    private static void put(String text, Style style, float x, float y, int color, int ink, float alpha, Font font,
                            PoseStack pose, MultiBufferSource buffers, boolean through) {
        int a = (int) (alpha * (through ? 120 : 255));
        if (a < 8) {
            return;
        }
        FormattedCharSequence chars = FormattedCharSequence.forward(text, style);
        if (through) {
            font.drawInBatch(chars, x, y, a << 24 | color, false, pose.last().pose(), buffers,
                    Font.DisplayMode.SEE_THROUGH, 0, LightTexture.FULL_BRIGHT);
        } else {
            font.drawInBatch8xOutline(chars, x, y, a << 24 | color, a << 24 | ink, pose.last().pose(), buffers,
                    LightTexture.FULL_BRIGHT);
        }
    }

    /** Ruído estável de 0 a 1 a partir de dois inteiros. */
    private static float noise(int a, int b) {
        int h = a * 374761393 + b * 668265263;
        h = (h ^ h >>> 13) * 1274126177;
        return ((h ^ h >>> 16) & 0xFFFF) / 65535F;
    }
}
