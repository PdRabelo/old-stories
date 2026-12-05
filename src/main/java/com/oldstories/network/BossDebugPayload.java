package com.oldstories.network;

import java.util.ArrayList;
import java.util.List;

import com.oldstories.OldStories;

import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.ResourceLocation;

/**
 * Servidor → cliente, só para quem ligou o /oldstories boss debug (R0 da reforma do Campeão Caído): o que um chefe está
 * fazendo agora, para o cliente desenhar em cima dele.
 *
 * @param entityId  o chefe (ou a sombra)
 * @param state     o estado da IA ou do corpo ("rodeando", "golpe combo_thrust 12/40"...)
 * @param yaw       para onde o corpo está virado no servidor (é o que o arco do golpe usa)
 * @param hitTick   ticks até o próximo impacto do golpe em curso (-1 = nenhum)
 * @param arc       abertura do próximo impacto, em graus
 * @param radius    alcance do próximo impacto, do centro do chefe (meia largura + caixa de ataque + reach), em blocos
 * @param safe      raio seguro do golpe (o Iai); 0 = nenhum
 * @param segments  linhas travadas no chão (passos-relâmpago): x1, y1, z1, x2, y2, z2 em sequência
 * @param summary   resumo curto da telemetria ("impactos 12/40")
 */
public record BossDebugPayload(int entityId, String state, float yaw, int hitTick, float arc, float radius, float safe,
                               List<Double> segments, String summary) implements CustomPacketPayload {

    public static final Type<BossDebugPayload> TYPE =
            new Type<>(ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "boss_debug"));
    public static final StreamCodec<FriendlyByteBuf, BossDebugPayload> STREAM_CODEC =
            StreamCodec.ofMember(BossDebugPayload::write, BossDebugPayload::read);

    private void write(FriendlyByteBuf buf) {
        buf.writeVarInt(entityId);
        buf.writeUtf(state, 256);
        buf.writeFloat(yaw);
        buf.writeVarInt(hitTick + 1);
        buf.writeFloat(arc);
        buf.writeFloat(radius);
        buf.writeFloat(safe);
        buf.writeVarInt(segments.size());
        for (double d : segments) {
            buf.writeFloat((float) d);
        }
        buf.writeUtf(summary, 256);
    }

    private static BossDebugPayload read(FriendlyByteBuf buf) {
        int id = buf.readVarInt();
        String state = buf.readUtf(256);
        float yaw = buf.readFloat();
        int hitTick = buf.readVarInt() - 1;
        float arc = buf.readFloat();
        float radius = buf.readFloat();
        float safe = buf.readFloat();
        int n = Math.min(buf.readVarInt(), 6 * 16);
        List<Double> segments = new ArrayList<>(n);
        for (int i = 0; i < n; i++) {
            segments.add((double) buf.readFloat());
        }
        return new BossDebugPayload(id, state, yaw, hitTick, arc, radius, safe, segments, buf.readUtf(256));
    }

    @Override
    public Type<? extends CustomPacketPayload> type() {
        return TYPE;
    }
}
