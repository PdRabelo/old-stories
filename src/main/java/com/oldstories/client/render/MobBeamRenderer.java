package com.oldstories.client.render;

import org.joml.Matrix4f;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import com.oldstories.entity.GeoRpgMob;

import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.ListTag;
import net.minecraft.nbt.Tag;
import net.minecraft.util.Mth;
import net.minecraft.world.phys.Vec3;

/**
 * Desenha a linha de mira, os raios e o feixe de um mob (dados sincronizados pelo RayAttackRunner): fitas viradas
 * para a câmera, em luz somada. A origem vem relativa ao mob, para ficar presa ao corpo interpolado; a ponta é
 * interpolada entre o pacote anterior e o atual.
 *
 * Estilos: 0 mira (fio fraco), 1 mira travada (fio claro, pisca), 2 raio disparado (apaga em 6 ticks), 3 feixe.
 */
final class MobBeamRenderer {
    private static final int STYLE_AIM = 0;
    private static final int STYLE_LOCKED = 1;
    private static final int STYLE_SHOT = 2;
    private static final int STYLE_BEAM = 3;
    private static final float SHOT_LIFE = 6F;

    private MobBeamRenderer() {}

    static boolean hasBeams(GeoRpgMob mob) {
        return mob.getBeams().contains("l", Tag.TAG_LIST);
    }

    /** Chamado com a pilha na posição interpolada do mob, em eixos do mundo. */
    static void render(GeoRpgMob mob, float partialTick, PoseStack poseStack, MultiBufferSource buffers) {
        if (!hasBeams(mob)) {
            return;
        }
        ListTag lines = mob.getBeams().getList("l", Tag.TAG_COMPOUND);
        ListTag before = mob.getPreviousBeams().getList("l", Tag.TAG_COMPOUND);
        Vec3 base = mob.getPosition(partialTick);
        Vec3 camera = Minecraft.getInstance().gameRenderer.getMainCamera().getPosition().subtract(base);
        float yaw = Mth.rotLerp(partialTick, mob.yBodyRotO, mob.yBodyRot) * Mth.DEG_TO_RAD;
        Vec3 forward = new Vec3(-Mth.sin(yaw), 0, Mth.cos(yaw));
        Vec3 right = new Vec3(-Mth.cos(yaw), 0, -Mth.sin(yaw));
        float since = mob.tickCount + partialTick - mob.getBeamsTick();
        float blend = Mth.clamp(since, 0F, 1F);
        float time = mob.tickCount + partialTick;

        VertexConsumer out = buffers.getBuffer(RenderType.lightning());
        Matrix4f pose = poseStack.last().pose();
        for (int i = 0; i < lines.size(); i++) {
            CompoundTag line = lines.getCompound(i);
            Vec3 from = right.scale(line.getFloat("or")).add(0, line.getFloat("ou"), 0)
                    .add(forward.scale(line.getFloat("of")));
            Vec3 end = end(line);
            Vec3 old = find(before, line.getInt("i"));
            if (old != null) {
                end = old.lerp(end, blend);
            }
            Vec3 to = end.subtract(base);
            int color = line.getInt("c");
            float width = line.getFloat("w");
            switch (line.getInt("s")) {
                case STYLE_AIM -> ribbon(out, pose, camera, from, to, 0.025F, color, 0.35F);
                case STYLE_LOCKED -> {
                    float flash = 0.75F + 0.25F * Mth.sin(time * 2.4F);
                    ribbon(out, pose, camera, from, to, 0.09F, color, 0.35F * flash);
                    ribbon(out, pose, camera, from, to, 0.03F, white(color, 0.6F), 0.95F * flash);
                }
                case STYLE_SHOT -> {
                    float fade = Mth.clamp((line.getInt("t") - Math.min(since, 1F)) / SHOT_LIFE, 0F, 1F);
                    ribbon(out, pose, camera, from, to, width * 2.6F * fade, color, 0.35F * fade);
                    ribbon(out, pose, camera, from, to, width * fade, color, 0.85F * fade);
                    ribbon(out, pose, camera, from, to, width * 0.35F * fade, white(color, 0.85F), fade);
                }
                case STYLE_BEAM -> {
                    float pulse = 1F + 0.14F * Mth.sin(time * 1.9F) + 0.08F * Mth.sin(time * 4.3F);
                    ribbon(out, pose, camera, from, to, width * 2.4F * pulse, color, 0.22F);
                    ribbon(out, pose, camera, from, to, width * 1.3F * pulse, color, 0.55F);
                    ribbon(out, pose, camera, from, to, width * 0.7F * pulse, white(color, 0.45F), 0.8F);
                    ribbon(out, pose, camera, from, to, width * 0.28F, white(color, 0.92F), 1F);
                }
                default -> {
                }
            }
        }
    }

    private static Vec3 end(CompoundTag line) {
        return new Vec3(line.getDouble("x"), line.getDouble("y"), line.getDouble("z"));
    }

    private static Vec3 find(ListTag lines, int id) {
        for (int i = 0; i < lines.size(); i++) {
            CompoundTag line = lines.getCompound(i);
            if (line.getInt("i") == id) {
                return end(line);
            }
        }
        return null;
    }

    private static int white(int color, float amount) {
        int r = Math.round(Mth.lerp(amount, (color >> 16) & 0xFF, 255));
        int g = Math.round(Mth.lerp(amount, (color >> 8) & 0xFF, 255));
        int b = Math.round(Mth.lerp(amount, color & 0xFF, 255));
        return (r << 16) | (g << 8) | b;
    }

    /** Uma fita de largura constante entre dois pontos, virada para a câmera; as duas faces. */
    private static void ribbon(VertexConsumer out, Matrix4f pose, Vec3 camera, Vec3 from, Vec3 to, float width,
                               int color, float alpha) {
        Vec3 along = to.subtract(from);
        if (width <= 0.001F || alpha <= 0.004F || along.lengthSqr() < 1.0E-4) {
            return;
        }
        Vec3 view = camera.subtract(from.add(along.scale(0.5)));
        Vec3 side = along.cross(view);
        if (side.lengthSqr() < 1.0E-8) {
            side = along.cross(new Vec3(0, 1, 0));
        }
        side = side.normalize().scale(width * 0.5);
        int r = (color >> 16) & 0xFF;
        int g = (color >> 8) & 0xFF;
        int b = color & 0xFF;
        int a = Math.round(Mth.clamp(alpha, 0F, 1F) * 255);
        Vec3 p0 = from.add(side);
        Vec3 p1 = from.subtract(side);
        Vec3 p2 = to.subtract(side);
        Vec3 p3 = to.add(side);
        vertex(out, pose, p0, r, g, b, a);
        vertex(out, pose, p1, r, g, b, a);
        vertex(out, pose, p2, r, g, b, a);
        vertex(out, pose, p3, r, g, b, a);
        vertex(out, pose, p3, r, g, b, a);
        vertex(out, pose, p2, r, g, b, a);
        vertex(out, pose, p1, r, g, b, a);
        vertex(out, pose, p0, r, g, b, a);
    }

    private static void vertex(VertexConsumer out, Matrix4f pose, Vec3 p, int r, int g, int b, int a) {
        out.addVertex(pose, (float) p.x, (float) p.y, (float) p.z).setColor(r, g, b, a);
    }
}
