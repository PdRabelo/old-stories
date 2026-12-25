package com.oldstories.client.hud;

import com.oldstories.OldStories;
import com.oldstories.client.ClientSkillState;

import net.minecraft.client.DeltaTracker;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.resources.ResourceLocation;

/**
 * A carga da skill que se segura ({@code spell.CastCharge}), sob a mira: enche até a marca do cheio; depois dela, o resto da
 * barra esvazia o tempo que ainda dá para segurar.
 */
public final class ChargeHud {
    private ChargeHud() {}

    public static final ResourceLocation ID = ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "skill_charge");

    private static final int WIDTH = 42;
    private static final int HOLD_WIDTH = 8;
    private static final int COLOR_BACK = 0x90101418;
    private static final int COLOR_FILL = 0xFFB9AE9A;
    private static final int COLOR_FULL = 0xFFF2E6C4;
    private static final int COLOR_MARK = 0xFFFFFFFF;

    public static void render(GuiGraphics graphics, DeltaTracker delta) {
        Minecraft mc = Minecraft.getInstance();
        if (mc.player == null || mc.options.hideGui || !ClientSkillState.isCharging()) {
            return;
        }
        int x = graphics.guiWidth() / 2 - WIDTH / 2;
        int y = graphics.guiHeight() / 2 + 14;
        int mark = WIDTH - HOLD_WIDTH;
        float charge = ClientSkillState.charge(delta.getGameTimeDeltaPartialTick(false));
        graphics.fill(x - 1, y - 1, x + WIDTH + 1, y + 4, COLOR_BACK);
        if (charge < 1F) {
            graphics.fill(x, y, x + Math.round(mark * charge), y + 3, COLOR_FILL);
        } else {
            float left = ClientSkillState.holdLeft(delta.getGameTimeDeltaPartialTick(false));
            graphics.fill(x, y, x + mark, y + 3, COLOR_FULL);
            graphics.fill(x + mark, y, x + mark + Math.round(HOLD_WIDTH * left), y + 3, COLOR_FILL);
        }
        graphics.fill(x + mark - 1, y - 2, x + mark, y + 5, COLOR_MARK);
    }
}
