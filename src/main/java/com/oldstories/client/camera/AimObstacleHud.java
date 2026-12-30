package com.oldstories.client.camera;

import org.joml.Matrix4f;
import org.joml.Vector4f;

import com.oldstories.OldStories;

import net.minecraft.client.DeltaTracker;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.client.event.RenderLevelStageEvent;

/**
 * Um X onde o tiro ou o golpe bateria, quando algo fica entre os olhos do jogador e o que a {@link ShoulderCamera} mira (a
 * câmera vê por cima do canto, o personagem não).
 */
public final class AimObstacleHud {
    private AimObstacleHud() {}

    public static final ResourceLocation ID = ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "aim_obstacle");

    private static final int COLOR = 0xE6FF5A46;
    private static final int SHADOW = 0x90000000;

    private static final Matrix4f VIEW = new Matrix4f();
    private static Vec3 camera = Vec3.ZERO;

    /** Guarda a projeção do quadro, para achar o ponto na tela. */
    public static void onRenderLevel(RenderLevelStageEvent event) {
        if (event.getStage() == RenderLevelStageEvent.Stage.AFTER_LEVEL && ShoulderCamera.obstacle() != null) {
            VIEW.set(event.getProjectionMatrix()).mul(event.getModelViewMatrix());
            camera = event.getCamera().getPosition();
        }
    }

    public static void render(GuiGraphics g, DeltaTracker delta) {
        Vec3 at = ShoulderCamera.obstacle();
        if (at == null || Minecraft.getInstance().options.hideGui) {
            return;
        }
        Vector4f p = VIEW.transform(new Vector4f((float) (at.x - camera.x), (float) (at.y - camera.y),
                (float) (at.z - camera.z), 1F));
        if (p.w <= 0.05F) {
            return;
        }
        int x = Math.round((p.x / p.w * 0.5F + 0.5F) * g.guiWidth());
        int y = Math.round((0.5F - p.y / p.w * 0.5F) * g.guiHeight());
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
