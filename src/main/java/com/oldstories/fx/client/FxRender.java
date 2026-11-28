package com.oldstories.fx.client;

import java.util.Set;

import com.mojang.blaze3d.vertex.PoseStack;

import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.world.phys.Vec3;

/**
 * Um quadro das camadas desenhadas ({@link FxLayer#render}): a pose do mundo (o {@code PoseStack} do
 * {@code RenderLevelStageEvent}, já sem a rotação da câmera, que fica na matriz de vista), a câmera (os vértices
 * vão relativos a ela, em double até a subtração), o tick parcial e o buffer de entidades do jogo. Quem desenha
 * anota em {@code used} os tipos que pediu, para o {@code FxClient} fechar só esses lotes.
 */
record FxRender(PoseStack pose, MultiBufferSource.BufferSource buffers, Vec3 camera, float partialTick,
                Set<RenderType> used) {

    com.mojang.blaze3d.vertex.VertexConsumer buffer(RenderType type) {
        used.add(type);
        return buffers.getBuffer(type);
    }
}
