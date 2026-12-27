package com.oldstories.client.render;

import java.util.List;

import com.mojang.blaze3d.vertex.PoseStack;
import com.oldstories.client.ClientDamageNumbers;
import com.oldstories.combat.DamageNumbers;

import net.minecraft.client.Camera;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.Font;
import net.minecraft.client.renderer.LightTexture;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.network.chat.Component;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.client.event.RenderLevelStageEvent;

/**
 * Desenha os números de dano no mundo, virados para a câmera (como a placa de nome),
 * subindo e sumindo aos poucos.
 */
public final class DamageNumberRenderer {
    private DamageNumberRenderer() {}

    private static final float BASE_SCALE = 0.025F;
    private static final double RISE_PER_TICK = 0.04;
    private static final int FADE_START_TICKS = 14;

    public static void onRenderLevel(RenderLevelStageEvent event) {
        if (event.getStage() != RenderLevelStageEvent.Stage.AFTER_PARTICLES) {
            return;
        }
        List<ClientDamageNumbers.Entry> entries = ClientDamageNumbers.entries();
        if (entries.isEmpty()) {
            return;
        }
        Minecraft mc = Minecraft.getInstance();
        Font font = mc.font;
        Camera camera = event.getCamera();
        Vec3 cameraPos = camera.getPosition();
        float partialTick = event.getPartialTick().getGameTimeDeltaPartialTick(false);
        MultiBufferSource.BufferSource buffers = mc.renderBuffers().bufferSource();
        PoseStack pose = new PoseStack();

        for (ClientDamageNumbers.Entry entry : entries) {
            float age = entry.age + partialTick;
            String text = textFor(entry);
            float alpha = age <= FADE_START_TICKS ? 1F
                    : Math.max(0.1F, 1F - (age - FADE_START_TICKS) / (ClientDamageNumbers.LIFETIME_TICKS - FADE_START_TICKS));
            int color = ((int) (alpha * 255) << 24) | (entry.kind.color() & 0xFFFFFF);
            // Golpes maiores aparecem um pouco maiores.
            float scale = BASE_SCALE * (1F + Math.min(1F, entry.amount / 25F) * 0.6F);
            if (entry.kind == DamageNumbers.Kind.FINISH) {
                scale *= 1.3F;
            }

            pose.pushPose();
            pose.translate(entry.x - cameraPos.x, entry.y + age * RISE_PER_TICK - cameraPos.y, entry.z - cameraPos.z);
            pose.mulPose(camera.rotation());
            pose.scale(scale, -scale, scale);
            font.drawInBatch(text, -font.width(text) / 2F, 0, color, true, pose.last().pose(), buffers,
                    Font.DisplayMode.SEE_THROUGH, 0, LightTexture.FULL_BRIGHT);
            pose.popPose();
        }
        buffers.endBatch();
    }

    private static String textFor(ClientDamageNumbers.Entry entry) {
        if (entry.kind == DamageNumbers.Kind.DODGED) {
            return Component.translatable("damage.oldstories.dodged").getString();
        }
        if (entry.kind == DamageNumbers.Kind.MISS) {
            return Component.translatable("damage.oldstories.miss").getString();
        }
        if (entry.kind == DamageNumbers.Kind.COINS) {
            return Component.translatable("damage.oldstories.coins", Math.round(entry.amount)).getString();
        }
        String value = entry.amount >= 1 ? String.valueOf(Math.round(entry.amount))
                : String.format("%.1f", entry.amount);
        if (entry.kind == DamageNumbers.Kind.ABSORBED) {
            return "(" + value + ")";
        }
        if (entry.kind == DamageNumbers.Kind.CRIT || entry.kind == DamageNumbers.Kind.FINISH) {
            return value + "!";
        }
        return value;
    }
}
