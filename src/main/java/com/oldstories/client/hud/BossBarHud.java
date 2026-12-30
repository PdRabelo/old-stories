package com.oldstories.client.hud;

import com.mojang.blaze3d.systems.RenderSystem;
import com.oldstories.OldStories;
import com.oldstories.client.ui.InterfaceArt;
import com.oldstories.client.ui.InterfaceArt.Align;
import com.oldstories.client.ui.InterfaceLayout;
import com.oldstories.entity.GeoRpgMob;

import net.minecraft.client.DeltaTracker;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.contents.TranslatableContents;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.Mth;
import net.minecraft.world.phys.AABB;

/**
 * A barra do chefe (kit de chefe, "boss.bar"; R7 da reforma do Campeão Caído): a espada dele deitada no alto da tela. A
 * lâmina é a vida e encolhe da ponta para o cabo; os dentes no gume são os pontos em que a luta muda. Cada fase tem a
 * sua lâmina (limpa, manchada, partida) e o nome dela embaixo, que chega grande e assenta. Textura:
 * {@code art/forge/gui/boss_bar.py}, com a mesma geometria.
 */
public final class BossBarHud {
    public static final ResourceLocation ID = ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "boss_bar");
    private static final ResourceLocation TEXTURE =
            ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "textures/gui/boss_bar.png");

    private static final int SHEET_W = 256, SHEET_H = 128, ROW = 16;
    private static final int SWORD_W = 240, SWORD_H = 15, BLADE_X = 34, BLADE_LEN = 194;
    private static final int SCALE = 2;
    private static final int NAME = 0xE8E0D0;
    private static final int[] PHASE_COLOR = {0xB9AF9C, 0xC98BE0, 0xF0E6FF};
    private static final int[] TRAIL_COLOR = {0xE85A46, 0xFFD2FF, 0xFFD2FF};
    /** Ticks: a barra entra, sai; o nome da fase fica grande; o rastro do dano espera e escorre. */
    private static final float ENTER = 14F, LEAVE = 30F, TITLE = 26F, TRAIL_WAIT = 14F, TRAIL_PER_TICK = 0.006F;

    private static int bossId = -1;
    private static String spec = "";
    private static String name = "";
    private static float shown, health, trail, trailWait;
    private static int phase = 1;
    private static double phaseSince, last;

    private BossBarHud() {}

    /** Há um chefe na tela. */
    static boolean isShown() {
        return shown > 0F;
    }

    public static void render(GuiGraphics graphics, DeltaTracker delta) {
        Minecraft mc = Minecraft.getInstance();
        if (mc.player == null || mc.level == null) {
            reset();
            return;
        }
        double now = mc.level.getGameTime() + delta.getGameTimeDeltaPartialTick(false);
        float dt = (float) Mth.clamp(now - last, 0, 4);
        last = now;
        GeoRpgMob boss = find(mc);
        if (boss == null) {
            shown = Math.max(0F, shown - dt / LEAVE);
        } else {
            follow(boss, now, dt);
        }
        if (shown <= 0F) {
            bossId = -1;
            return;
        }
        HudSheet.push(graphics, HudSheet.TOP);
        draw(graphics, now);
        graphics.pose().popPose();
    }

    /** Lê o chefe: vida, fase e o rastro do que ele acabou de perder. De joelhos a lâmina apaga e a barra se retira. */
    private static void follow(GeoRpgMob boss, double now, float dt) {
        float target = boss.isDefeated() ? 0F : Mth.clamp(boss.getHealth() / Math.max(1F, boss.getMaxHealth()), 0F, 1F);
        if (boss.getId() != bossId) {
            bossId = boss.getId();
            health = trail = target;
            phase = Math.max(1, boss.shownPhase());
            phaseSince = now;
            shown = 0F;
        }
        spec = boss.getBarSpec();
        name = nameOf(boss);
        int current = Math.max(1, boss.shownPhase());
        if (current != phase) {
            phase = current;
            phaseSince = now;
        }
        if (target < health - 1.0E-4F) {
            trailWait = trail <= health + 1.0E-4F ? TRAIL_WAIT : trailWait;
        }
        health = target > health ? Math.min(target, health + dt * 0.04F) : target;
        if (trailWait > 0F) {
            trailWait -= dt;
        } else {
            trail = Math.max(health, trail - dt * Math.max(TRAIL_PER_TICK, (trail - health) * 0.12F));
        }
        trail = Math.max(trail, health);
        shown = boss.isDefeated() && trail <= 0F ? Math.max(0F, shown - dt / LEAVE) : Math.min(1F, shown + dt / ENTER);
    }

    /** Só o nome: o nível e a vida da placa ({@code RpgMob.updateNameplate}) já estão em cima dele e na lâmina. */
    private static String nameOf(GeoRpgMob boss) {
        Component plate = boss.getCustomName();
        if (plate != null && plate.getContents() instanceof TranslatableContents contents && contents.getArgs().length > 0) {
            Object first = contents.getArgs()[0];
            return first instanceof Component c ? c.getString() : String.valueOf(first);
        }
        return boss.getDisplayName().getString();
    }

    private static void draw(GuiGraphics graphics, double now) {
        int skin = Mth.clamp(phase, 1, 3) - 1;
        float ease = 1F - (1F - shown) * (1F - shown);
        int[] at = InterfaceLayout.ints("luta.chefe");             // y do nome, da espada e do nome da fase
        int up = Math.round((1F - ease) * 20F);
        // a espada é desenhada no dobro do px da folha
        int x = HudSheet.CENTER / SCALE - SWORD_W / 2;
        int y = 0;
        graphics.pose().pushPose();
        graphics.pose().translate(0, at[1] - up, 0);
        graphics.pose().scale(SCALE, SCALE, 1F);
        int full = BLADE_X + Math.round(BLADE_LEN * health);
        int lost = BLADE_X + Math.round(BLADE_LEN * trail);
        if (health > 0F) {
            full = Math.max(full, BLADE_X + 1);
        }

        RenderSystem.enableBlend();
        graphics.setColor(1F, 1F, 1F, ease);
        strip(graphics, x, y, skin * 2, 0, SWORD_W);
        if (lost > full) {
            int c = TRAIL_COLOR[skin];
            graphics.setColor((c >> 16 & 255) / 255F, (c >> 8 & 255) / 255F, (c & 255) / 255F, ease);
            strip(graphics, x, y, skin == 2 ? 7 : 6, full, lost);
            graphics.setColor(1F, 1F, 1F, ease);
        }
        strip(graphics, x, y, skin * 2 + 1, BLADE_X, full);
        graphics.setColor(1F, 1F, 1F, 1F);
        graphics.pose().popPose();

        int alpha = Math.max(8, (int) (ease * 255));
        if (ease < 0.05F) {
            return;
        }
        InterfaceArt.outlinedSign(graphics, name, HudSheet.CENTER, at[0] - up, alpha << 24 | NAME, InterfaceArt.NIGHT, 1,
                Align.CENTER);

        String[] titles = spec.split("\\|", -1)[0].split(";");
        if (phase > titles.length || titles[phase - 1].isEmpty()) {
            return;
        }
        // o nome da fase chega grande e aceso, e assenta embaixo da espada
        String title = Component.translatable(titles[phase - 1]).getString();
        float t = Mth.clamp((float) (now - phaseSince) / TITLE, 0F, 1F);
        float settle = 1F - (1F - t) * (1F - t) * (1F - t);
        float scale = Mth.lerp(settle, 2.2F, 1F);
        int glow = blend(0xFFFFFF, PHASE_COLOR[skin], settle);
        int seen = Math.max(8, (int) (ease * Mth.clamp(t * 4F, 0F, 1F) * 255));
        graphics.pose().pushPose();
        graphics.pose().translate(HudSheet.CENTER, at[2] - up, 0);
        graphics.pose().scale(scale, scale, 1F);
        InterfaceArt.outlinedSign(graphics, title, 0, 0, seen << 24 | glow, InterfaceArt.NIGHT, 1, Align.CENTER);
        graphics.pose().popPose();
    }

    private static void strip(GuiGraphics graphics, int x, int y, int row, int from, int to) {
        if (to > from) {
            graphics.blit(TEXTURE, x + from, y, from, row * ROW, to - from, SWORD_H, SHEET_W, SHEET_H);
        }
    }

    private static int blend(int a, int b, float t) {
        int r = (int) Mth.lerp(t, a >> 16 & 255, b >> 16 & 255);
        int g = (int) Mth.lerp(t, a >> 8 & 255, b >> 8 & 255);
        return r << 16 | g << 8 | (int) Mth.lerp(t, a & 255, b & 255);
    }

    /** O chefe com barra mais perto, acordado, vivo e ao alcance dela (o que já está na tela tem preferência). */
    private static GeoRpgMob find(Minecraft mc) {
        GeoRpgMob best = null;
        double bestD = Double.MAX_VALUE;
        for (GeoRpgMob mob : mc.level.getEntitiesOfClass(GeoRpgMob.class, new AABB(mc.player.blockPosition()).inflate(64),
                m -> !m.getBarSpec().isEmpty() && m.isAlive() && !m.isDormantClient())) {
            double d = mob.distanceTo(mc.player);
            if (d > range(mob.getBarSpec()) || mob.isDefeated() && mob.getId() != bossId) {
                continue;                                     // o que já estava de joelhos não reabre a barra
            }
            if (mob.getId() == bossId) {
                return mob;
            }
            if (d < bestD) {
                best = mob;
                bestD = d;
            }
        }
        return best;
    }

    private static double range(String spec) {
        String[] parts = spec.split("\\|", -1);
        try {
            return parts.length > 2 ? Double.parseDouble(parts[2]) : 40;
        } catch (NumberFormatException e) {
            return 40;
        }
    }

    public static void reset() {
        bossId = -1;
        shown = 0F;
    }
}
