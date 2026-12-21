package com.oldstories.client.melee;

import com.oldstories.OldStories;
import com.oldstories.combat.melee.MeleeLunge;
import com.oldstories.combat.melee.MeleeMachine;
import com.oldstories.combat.melee.MeleeStrike;
import com.oldstories.combat.melee.WeaponFamilies;
import com.oldstories.combat.melee.WeaponFamily;

import net.minecraft.client.DeltaTracker;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.Mth;
import net.neoforged.neoforge.client.event.ClientTickEvent;

/**
 * O aviso de alcance na mira (docs/COMBATE_CORPO_A_CORPO.md 15.5): com arma de corpo a corpo na mão, quatro cantos em
 * volta da mira dizem se o próximo golpe acerta alguém agora.
 * <ul>
 *   <li><b>Cheios, claros:</b> há um mob dentro da forma do próximo golpe (a mesma conta do servidor, mirando agora).
 *   <li><b>Finos, apagados:</b> nenhum dentro, mas o puxão leva até um (o golpe ainda chega).
 *   <li><b>Nada:</b> o golpe sai no vazio.
 * </ul>
 * O próximo golpe é o da sequência, ou o pesado quando a carga encheu (aí os cantos ficam mais abertos).
 */
public final class MeleeReachHud {
    private MeleeReachHud() {}

    public static final ResourceLocation ID = ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "melee_reach");

    private static final int NONE = 0;
    private static final int LUNGE = 1;
    private static final int IN = 2;

    private static int state = NONE;
    private static boolean heavy;
    /** Fade de entrada (0..1), para o aviso não piscar. */
    private static float shown;
    private static float shownO;

    /** Uma vez por tick: a conta é a do servidor, não precisa ser por quadro. */
    public static void onClientTick(ClientTickEvent.Post event) {
        Minecraft mc = Minecraft.getInstance();
        LocalPlayer player = mc.player;
        shownO = shown;
        state = NONE;
        if (player != null && mc.level != null && WeaponFamilies.holdsMelee(player)) {
            WeaponFamily family = WeaponFamilies.get(WeaponFamilies.current(player));
            MeleeMachine m = ClientMelee.MACHINE;
            int next = m.peekNext();
            WeaponFamily.Move move = family == null ? null : family.move(next);
            if (move != null) {
                heavy = next < 0;
                if (MeleeStrike.anyInShape(player, move.shape())) {
                    state = IN;
                } else if (MeleeLunge.offset(player, move) != net.minecraft.world.phys.Vec3.ZERO) {
                    state = LUNGE;
                }
            }
        }
        shown = Mth.clamp(shown + (state == NONE ? -0.34F : 0.5F), 0F, 1F);
    }

    public static void render(GuiGraphics g, DeltaTracker delta) {
        Minecraft mc = Minecraft.getInstance();
        if (mc.options.hideGui || mc.player == null) {
            return;
        }
        float a = Mth.lerp(delta.getGameTimeDeltaPartialTick(false), shownO, shown);
        if (a <= 0.01F) {
            return;
        }
        int cx = g.guiWidth() / 2;
        int cy = g.guiHeight() / 2;
        boolean in = state == IN;
        int r = (heavy ? 9 : 7) + (in ? 0 : 2);
        int len = in ? 4 : 3;
        int alpha = (int) (a * (in ? 235 : 120));
        int rgb = in ? (heavy ? 0xFFB040 : 0xFF5A46) : 0xE8E8E8;
        int color = (alpha << 24) | rgb;
        int t = in ? 2 : 1;
        // quatro cantos em "L" em volta da mira
        for (int sx = -1; sx <= 1; sx += 2) {
            for (int sy = -1; sy <= 1; sy += 2) {
                int x = cx + sx * r;
                int y = cy + sy * r;
                int x2 = x - sx * len;
                int y2 = y - sy * len;
                g.fill(Math.min(x, x2), y - (sy > 0 ? t - 1 : 0), Math.max(x, x2) + 1, y + (sy > 0 ? 1 : t), color);
                g.fill(x - (sx > 0 ? t - 1 : 0), Math.min(y, y2), x + (sx > 0 ? 1 : t), Math.max(y, y2) + 1, color);
            }
        }
    }
}
