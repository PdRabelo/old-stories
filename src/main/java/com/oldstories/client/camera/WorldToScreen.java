package com.oldstories.client.camera;

import org.joml.Matrix4f;
import org.joml.Vector4f;

import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.client.event.RenderLevelStageEvent;

/** Onde um ponto do mundo cai na tela, pela projeção do último quadro. */
public final class WorldToScreen {
    private WorldToScreen() {}

    /** De -1 a 1, com x para a direita e y para cima; {@code ahead}: está na frente da câmera (atrás dela, só x vale: o sinal é o lado, e perto de 0
     * o ponto está bem nas costas). */
    public record Spot(float x, float y, boolean ahead) {}

    private static final Matrix4f VIEW = new Matrix4f();
    private static Vec3 camera = Vec3.ZERO;

    public static void onRenderLevel(RenderLevelStageEvent event) {
        if (event.getStage() == RenderLevelStageEvent.Stage.AFTER_LEVEL) {
            VIEW.set(event.getProjectionMatrix()).mul(event.getModelViewMatrix());
            camera = event.getCamera().getPosition();
        }
    }

    public static Spot of(Vec3 at) {
        Vector4f p = VIEW.transform(new Vector4f((float) (at.x - camera.x), (float) (at.y - camera.y), (float) (at.z - camera.z), 1F));
        return p.w > 0.05F ? new Spot(p.x / p.w, p.y / p.w, true) : new Spot(p.x / Math.max(0.05F, -p.w), 0F, false);
    }
}
