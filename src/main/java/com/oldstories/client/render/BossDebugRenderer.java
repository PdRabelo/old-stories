package com.oldstories.client.render;

import java.util.HashMap;
import java.util.Iterator;
import java.util.List;
import java.util.Map;

import org.joml.Matrix4f;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import com.oldstories.network.BossDebugPayload;

import net.minecraft.client.Camera;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.Font;
import net.minecraft.client.renderer.LightTexture;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.client.event.RenderLevelStageEvent;

/**
 * O modo de depuração dos chefes no cliente (R0 da reforma do Campeão Caído; ligado com /oldstories boss debug). Em cima
 * de cada chefe: o estado da IA e o resumo da telemetria; no chão: o arco e o alcance do próximo impacto (amarelo, fica
 * vermelho nos 3 ticks antes de bater), o raio seguro do golpe (verde, o Iai) e as linhas travadas dos passos (ciano).
 */
public final class BossDebugRenderer {
    /** Sem pacote novo por este tempo (ticks), o chefe some do desenho. */
    private static final int EXPIRE_TICKS = 10;
    private static final int ARC_STEPS = 24;

    private record Entry(BossDebugPayload payload, long at) {}

    private static final Map<Integer, Entry> ENTRIES = new HashMap<>();

    private BossDebugRenderer() {
    }

    public static void receive(BossDebugPayload payload) {
        Minecraft mc = Minecraft.getInstance();
        long now = mc.level == null ? 0 : mc.level.getGameTime();
        ENTRIES.put(payload.entityId(), new Entry(payload, now));
    }

    public static void onRenderLevel(RenderLevelStageEvent event) {
        if (event.getStage() != RenderLevelStageEvent.Stage.AFTER_PARTICLES || ENTRIES.isEmpty()) {
            return;
        }
        Minecraft mc = Minecraft.getInstance();
        if (mc.level == null) {
            ENTRIES.clear();
            return;
        }
        long now = mc.level.getGameTime();
        Camera camera = event.getCamera();
        Vec3 cam = camera.getPosition();
        float partial = event.getPartialTick().getGameTimeDeltaPartialTick(false);
        MultiBufferSource.BufferSource buffers = mc.renderBuffers().bufferSource();
        PoseStack pose = new PoseStack();
        for (Iterator<Map.Entry<Integer, Entry>> it = ENTRIES.entrySet().iterator(); it.hasNext(); ) {
            Entry e = it.next().getValue();
            Entity entity = mc.level.getEntity(e.payload().entityId());
            if (entity == null || now - e.at() > EXPIRE_TICKS) {
                it.remove();
                continue;
            }
            Vec3 at = entity.getPosition(partial);
            BossDebugPayload p = e.payload();
            VertexConsumer lines = buffers.getBuffer(RenderType.lines());
            PoseStack.Pose last = pose.last();
            double y = at.y + 0.06;
            if (p.radius() > 0F) {
                int color = p.hitTick() >= 0 && p.hitTick() <= 3 ? 0xFFFF3030 : 0xFFFFD040;
                arc(lines, last, cam, at.x, y, at.z, p.radius(), p.yaw(), p.arc(), color);
            }
            if (p.safe() > 0F) {
                arc(lines, last, cam, at.x, y, at.z, p.safe(), p.yaw(), 360F, 0xFF40FF60);
            }
            List<Double> s = p.segments();
            for (int i = 0; i + 5 < s.size(); i += 6) {
                line(lines, last, cam, s.get(i), s.get(i + 1) + 0.08, s.get(i + 2), s.get(i + 3), s.get(i + 4) + 0.08,
                        s.get(i + 5), 0xFF40E0FF);
            }
            buffers.endBatch(RenderType.lines());
            text(mc.font, buffers, pose, camera, cam, at.add(0, entity.getBbHeight() + 1.1, 0),
                    p.state(), p.hitTick() >= 0 ? String.format("impacto em %d t | arco %.0f° | alcance %.1f",
                            p.hitTick(), p.arc(), p.radius()) : "", p.summary());
        }
        buffers.endBatch();
    }

    /** Arco no chão (ou círculo, com 360°): as duas bordas a partir do centro e a curva. */
    private static void arc(VertexConsumer vc, PoseStack.Pose pose, Vec3 cam, double cx, double cy, double cz,
                            float radius, float yaw, float arc, int color) {
        boolean full = arc >= 359.9F;
        float from = yaw - (full ? 180F : arc / 2F);
        float span = full ? 360F : arc;
        double px = 0;
        double pz = 0;
        for (int i = 0; i <= ARC_STEPS; i++) {
            float a = (from + span * i / ARC_STEPS) * Mth.DEG_TO_RAD;
            double x = cx - Mth.sin(a) * radius;
            double z = cz + Mth.cos(a) * radius;
            if (i > 0) {
                line(vc, pose, cam, px, cy, pz, x, cy, z, color);
            }
            if (!full && (i == 0 || i == ARC_STEPS)) {
                line(vc, pose, cam, cx, cy, cz, x, cy, z, color);
            }
            px = x;
            pz = z;
        }
    }

    private static void line(VertexConsumer vc, PoseStack.Pose pose, Vec3 cam, double x1, double y1, double z1,
                             double x2, double y2, double z2, int color) {
        float dx = (float) (x2 - x1);
        float dy = (float) (y2 - y1);
        float dz = (float) (z2 - z1);
        float len = Mth.sqrt(dx * dx + dy * dy + dz * dz);
        if (len < 1.0E-4F) {
            return;
        }
        dx /= len;
        dy /= len;
        dz /= len;
        int a = color >>> 24;
        int r = (color >> 16) & 0xFF;
        int g = (color >> 8) & 0xFF;
        int b = color & 0xFF;
        vc.addVertex(pose, (float) (x1 - cam.x), (float) (y1 - cam.y), (float) (z1 - cam.z)).setColor(r, g, b, a)
                .setNormal(pose, dx, dy, dz);
        vc.addVertex(pose, (float) (x2 - cam.x), (float) (y2 - cam.y), (float) (z2 - cam.z)).setColor(r, g, b, a)
                .setNormal(pose, dx, dy, dz);
    }

    /** Até três linhas de texto viradas para a câmera, vistas através das paredes. */
    private static void text(Font font, MultiBufferSource buffers, PoseStack pose, Camera camera, Vec3 cam, Vec3 at,
                             String... rows) {
        pose.pushPose();
        pose.translate(at.x - cam.x, at.y - cam.y, at.z - cam.z);
        pose.mulPose(camera.rotation());
        float scale = 0.025F;
        pose.scale(scale, -scale, scale);
        Matrix4f m = pose.last().pose();
        int y = 0;
        for (String row : rows) {
            if (row == null || row.isEmpty()) {
                continue;
            }
            font.drawInBatch(row, -font.width(row) / 2F, y, 0xFFFFFFFF, true, m, buffers, Font.DisplayMode.SEE_THROUGH,
                    0x60000000, LightTexture.FULL_BRIGHT);
            y += 10;
        }
        pose.popPose();
    }
}
