package com.oldstories.client.hud;

import com.oldstories.OldStories;
import com.oldstories.client.ClientKeys;
import com.oldstories.client.ClientQuickUse;
import com.oldstories.client.ClientSkillState;
import com.oldstories.client.ClientSmithing;
import com.oldstories.client.ClientStatsCache;
import com.oldstories.client.FightKeys;
import com.oldstories.client.ui.InterfaceArt;
import com.oldstories.client.ui.InterfaceArt.Align;
import com.oldstories.client.ui.InterfaceLayout;
import com.oldstories.player.CombatRules;

import net.minecraft.client.DeltaTracker;
import net.minecraft.client.KeyMapping;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.Mth;

/**
 * O que se lê sem tirar o olho do alvo, embaixo da mira: o arco do fôlego, só quando ele não está cheio; a barra do que está em
 * curso (conjurar, segurar, beber); e a tecla de usar, com o que ela faz.
 */
public final class AimHud {
    private AimHud() {}

    public static final ResourceLocation ID = ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "aim");

    /** Abaixo dos cantos do aviso de alcance ({@code MeleeReachHud}), que são px da interface do Minecraft. */
    private static final int UNDER_REACH = 12;
    /** O desenho do arco: o centro, o raio e de onde a onde ele vai, em graus ({@code art/forge/gui/pecas/metal.py}). */
    private static final double ARC_X = 31.5, ARC_RADIUS = 27, ARC_FROM = 147.5, ARC_SPAN = 115;
    /** Quem não esquiva fica sem marca certa: vermelho abaixo desta fração. */
    private static final float LOW_STAMINA = 0.2F;
    /** O arco some este tanto por tick depois de encher. */
    private static final float ARC_IN = 0.34F, ARC_OUT = 0.09F;
    /** A parte da barra de segurar que mostra quanto ainda dá para segurar, depois da marca do cheio. */
    private static final float HOLD_PART = 0.2F;

    private static float arc, stamina = 1F;
    private static double last;

    public static void render(GuiGraphics g, DeltaTracker delta) {
        Minecraft mc = Minecraft.getInstance();
        if (mc.level == null || !StatsHud.isShown(mc)) {
            return;
        }
        float partial = delta.getGameTimeDeltaPartialTick(false);
        double now = mc.level.getGameTime() + partial;
        float dt = (float) Mth.clamp(now - last, 0, 4);
        last = now;
        int[] at = InterfaceLayout.ints("luta.arco");
        int lower = Math.max(0, HudSheet.MIDDLE + HudSheet.fromGui(UNDER_REACH) - at[1]);
        HudSheet.push(g, HudSheet.HALF);
        g.pose().translate(0, lower, 0);
        arc(g, at, dt);
        boolean busy = progress(g, mc.player, partial);
        if (!busy && mc.screen == null && !ClientSmithing.isActive()) {
            prompt(g, mc);
        }
        g.pose().popPose();
    }

    private static void arc(GuiGraphics g, int[] at, float dt) {
        float now = StatsHud.staminaRatio();
        stamina += (now - stamina) * Math.min(1F, dt * 0.5F);
        boolean wanted = now < 0.995F && ClientStatsCache.maxStamina() > 0;
        arc = Mth.clamp(arc + (wanted ? ARC_IN : -ARC_OUT) * dt, 0F, 1F);
        if (arc <= 0.02F) {
            return;
        }
        int cut = (int) Math.round(ARC_X + ARC_RADIUS * Math.cos(Math.toRadians(ARC_FROM - ARC_SPAN * stamina)));
        g.setColor(1F, 1F, 1F, arc);
        InterfaceArt.sprite(g, "luta/arco", at[0], at[1]);
        if (stamina > 0.01F) {
            InterfaceArt.region(g, isShort(now) ? "luta/arco_pouco" : "luta/arco_cheio", 0, 0, cut, 24, at[0], at[1]);
        }
        g.setColor(1F, 1F, 1F, 1F);
    }

    /** Não dá para esquivar; em quem não esquiva, está no fim. */
    private static boolean isShort(float ratio) {
        return FightKeys.canDodge() ? ClientStatsCache.stamina() < CombatRules.rules().dodge().costFor(
                ClientStatsCache.stat("dodge_cost_reduction")) : ratio < LOW_STAMINA;
    }

    /** O que está em curso, numa barra só. Devolve se havia algo. */
    private static boolean progress(GuiGraphics g, LocalPlayer player, float partial) {
        int[] at = InterfaceLayout.ints("luta.conjuro");
        if (ClientSkillState.isCharging()) {
            // de segurar: enche até a marca; depois dela, o resto esvazia o tempo que ainda dá para segurar
            float charge = ClientSkillState.charge(partial);
            boolean full = charge >= 1F;
            StatsHud.bar(g, at[0], at[1], at[2], at[3], (1F - HOLD_PART) * charge
                    + (full ? HOLD_PART * ClientSkillState.holdLeft(partial) : 0F), full ? "folego" : "conjuro", false);
            int mark = at[0] + 3 + Math.round((at[2] - 6) * (1F - HOLD_PART));
            g.fill(mark, at[1] - 2, mark + 2, at[1] + at[3] + 2, InterfaceArt.LIGHT);
            return true;
        }
        if (ClientSkillState.isCasting()) {
            StatsHud.bar(g, at[0], at[1], at[2], at[3], ClientSkillState.castProgress(), "conjuro", false);
            return true;
        }
        if (ClientQuickUse.isHolding() && player.isUsingItem()) {
            int total = player.getUseItem().getUseDuration(player);
            StatsHud.bar(g, at[0], at[1], at[2], at[3], 1F - (player.getUseItemRemainingTicks() - partial) / Math.max(1, total), "escudo",
                    false);
            return true;
        }
        float jump = player.getJumpRidingScale();
        if (player.jumpableVehicle() != null && jump > 0F) {
            StatsHud.bar(g, at[0], at[1], at[2], at[3], jump, "escudo", false);
            return true;
        }
        return false;
    }

    private static void prompt(GuiGraphics g, Minecraft mc) {
        String verb = UsePrompt.verb(mc);
        KeyMapping key = ClientKeys.isCombatMode() ? FightKeys.USE : mc.options.keyUse;
        if (verb == null || key.isUnbound() || CueHud.busy()) {
            return;
        }
        Component text = InterfaceArt.body(Component.translatable("hud.oldstories.use." + verb));
        int y = InterfaceLayout.number("luta.usar_y");
        int width = InterfaceArt.width(text);
        int x = HudSheet.CENTER - (width + 24) / 2;
        InterfaceArt.metalKey(g, key, x + 8, y - 3, y - 6);
        InterfaceArt.outlined(g, text, x + 24, y, InterfaceArt.LIGHT, Align.LEFT);
    }

    /** Para o laboratório: o verbo que está na tela. */
    public static String shownVerb(Minecraft mc) {
        String verb = UsePrompt.verb(mc);
        return verb == null ? "" : verb;
    }

    public static void reset() {
        arc = 0F;
    }
}
