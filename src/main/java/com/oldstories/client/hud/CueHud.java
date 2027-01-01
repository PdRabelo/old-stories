package com.oldstories.client.hud;

import javax.annotation.Nullable;

import com.oldstories.OldStories;
import com.oldstories.client.ClientSmithing;
import com.oldstories.client.ClientWorkshop;
import com.oldstories.client.ui.InterfaceArt;
import com.oldstories.client.ui.InterfaceArt.Align;
import com.oldstories.client.ui.InterfaceLayout;
import com.oldstories.network.CuePayload;

import net.minecraft.client.DeltaTracker;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.core.BlockPos;
import net.minecraft.resources.ResourceLocation;

/**
 * As respostas em desenho ({@link com.oldstories.player.Cues}): o que faltava treme em vermelho em cima do bloco clicado, e o
 * que ficou pronto aparece embaixo da mira com a barra da nota. Também é daqui que sai o próximo passo da oficina
 * ({@link WorkshopMarker}), para os dois não ficarem um em cima do outro.
 */
public final class CueHud {
    private CueHud() {}

    public static final ResourceLocation ID = ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "cue");

    private static final int BOX = 44, DONE_ICON = 48;
    private static final long REFUSED_MS = 1100, DONE_MS = 2600;
    private static final int RED = 0xFFFF6A55;

    @Nullable
    private static CuePayload refused, done;
    private static long refusedAt, doneAt;

    public static void show(CuePayload payload) {
        if (payload.done()) {
            done = payload;
            doneAt = System.currentTimeMillis();
        } else {
            refused = payload;
            refusedAt = System.currentTimeMillis();
        }
    }

    /** Um resultado está na tela: o "Usar" da mira espera, porque os dois moram no mesmo lugar. */
    static boolean busy() {
        return done != null && System.currentTimeMillis() - doneAt < DONE_MS;
    }

    public static void reset() {
        refused = done = null;
    }

    public static void render(GuiGraphics g, DeltaTracker delta) {
        Minecraft mc = Minecraft.getInstance();
        if (mc.player == null || mc.level == null || mc.options.hideGui || mc.player.isSpectator()) {
            return;
        }
        long now = System.currentTimeMillis();
        if (refused != null && now - refusedAt > REFUSED_MS) {
            refused = null;
        }
        if (done != null && now - doneAt > DONE_MS) {
            done = null;
        }
        HudSheet.push(g, HudSheet.HALF);
        if (ClientWorkshop.isActive() && !ClientSmithing.isActive() && !WorkshopMarker.hidden()) {
            BlockPos hidden = refused == null ? null : refused.at().orElse(null);
            WorkshopMarker.render(g, hidden);
        }
        if (refused != null) {
            refused(g, refused, now - refusedAt);
        }
        if (done != null && !ClientSmithing.isActive()) {
            done(g, done, now - doneAt);
        }
        g.pose().popPose();
    }

    private static void refused(GuiGraphics g, CuePayload cue, long age) {
        int[] free = InterfaceLayout.ints("luta.recusa");               // sem bloco: perto da mira
        WorkshopMarker.Place at = cue.at().map(p -> WorkshopMarker.place(WorkshopMarker.above(p)))
                .orElse(new WorkshopMarker.Place(free[0], free[1], 0));
        float left = 1F - age / (float) REFUSED_MS;
        g.pose().pushPose();
        g.pose().translate(HudSheet.snap(at.x() + Math.sin(age / 22.0) * 7F * Math.max(0F, left - 0.45F) * 2F), HudSheet.snap(at.y()), 0);
        int x = -BOX / 2, y = -BOX - 14;
        InterfaceArt.sprite(g, "luta/casa", x, y, BOX, BOX);
        g.renderOutline(x - 1, y - 1, BOX + 2, BOX + 2, InterfaceArt.HURT);
        g.renderOutline(x, y, BOX, BOX, InterfaceArt.HURT);
        if (cue.shown().isEmpty()) {
            InterfaceArt.symbol(g, "miudo_cadeado", x + BOX / 2, y + BOX / 2, InterfaceArt.HURT);
        } else {
            InterfaceArt.tinted(g, cue.shown(), x + 6, y + 6, 32, RED);
        }
        if (!cue.label().getString().isEmpty()) {
            InterfaceArt.outlined(g, InterfaceArt.body(cue.label()), x + BOX / 2, y + BOX + 4, InterfaceArt.HURT, Align.CENTER);
        }
        g.pose().popPose();
    }

    /** O item cresce ao chegar, a barra enche até a nota, e a cor dos dois é a da nota. */
    private static void done(GuiGraphics g, CuePayload cue, long age) {
        int[] at = InterfaceLayout.ints("luta.pronto");                  // centro, y, largura e altura da barra
        float in = Math.min(1F, age / 180F), out = Math.min(1F, (DONE_MS - age) / 300F);
        int alpha = Math.max(8, Math.round(255 * Math.min(in, out)));
        int color = score(cue.score());
        int cx = at[0], cy = at[1];
        float burst = Math.min(1F, age / 420F);
        if (burst < 1F) {
            SmithingHud.ring(g, cx, cy, 20 + 34 * burst, Math.round(255 * (1F - burst)) << 24 | color & 0xFFFFFF);
        }
        g.pose().pushPose();
        g.pose().translate(cx, cy, 0);
        float scale = 1F + 0.35F * (1F - in);
        g.pose().scale(scale, scale, 1F);
        InterfaceArt.tinted(g, cue.shown(), -DONE_ICON / 2, -DONE_ICON / 2, DONE_ICON, alpha << 24 | 0xFFFFFF);
        g.pose().popPose();
        int y = cy + DONE_ICON / 2 + 8;
        if (cue.score() >= 0F) {
            float fill = cue.score() * Math.min(1F, Math.max(0F, age - 150) / 450F);
            int x = cx - at[2] / 2;
            g.fill(x - 2, y - 2, x + at[2] + 2, y + at[3] + 2, alpha << 24 | InterfaceArt.NIGHT & 0xFFFFFF);
            g.fill(x, y, x + Math.round(at[2] * fill), y + at[3], alpha << 24 | color & 0xFFFFFF);
            y += at[3] + 8;
        }
        if (!cue.label().getString().isEmpty()) {
            InterfaceArt.outlined(g, InterfaceArt.bold(cue.label()), cx, y, alpha << 24 | color & 0xFFFFFF, Align.CENTER);
        }
    }

    static int score(float score) {
        return score < 0F || score >= 0.9F ? InterfaceArt.GOLD : score >= 0.6F ? 0xFF9BE07A : score >= 0.35F ? 0xFFE0A050 : InterfaceArt.HURT;
    }
}
