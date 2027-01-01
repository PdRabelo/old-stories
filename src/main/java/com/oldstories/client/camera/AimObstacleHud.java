package com.oldstories.client.camera;

import com.oldstories.OldStories;

import net.minecraft.client.DeltaTracker;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.phys.Vec3;

/**
 * Um X onde o tiro ou o golpe bateria, quando algo fica entre os olhos do jogador e o que a {@link ShoulderCamera} mira (a
 * câmera vê por cima do canto, o personagem não).
 */
public final class AimObstacleHud {
    private AimObstacleHud() {}

    public static final ResourceLocation ID = ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "aim_obstacle");

    private static final int COLOR = 0xE6FF5A46;
    private static final int SHADOW = 0x90000000;

    public static void render(GuiGraphics g, DeltaTracker delta) {
        Vec3 at = ShoulderCamera.obstacle();
        if (at == null || Minecraft.getInstance().options.hideGui) {
            return;
        }
        WorldToScreen.Spot p = WorldToScreen.of(at);
        if (!p.ahead()) {
            return;
        }
        int x = Math.round((p.x() * 0.5F + 0.5F) * g.guiWidth());
        int y = Math.round((0.5F - p.y() * 0.5F) * g.guiHeight());
        cross(g, x + 1, y + 1, SHADOW);
        cross(g, x, y, COLOR);
    }

    private static void cross(GuiGraphics g, int x, int y, int color) {
        for (int i = -3; i <= 3; i++) {
            g.fill(x + i, y + i, x + i + 1, y + i + 1, color);
            if (i != 0) {
                g.fill(x + i, y - i, x + i + 1, y - i + 1, color);
            }
        }
    }
}
