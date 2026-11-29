package com.oldstories.network;

import java.util.ArrayList;
import java.util.List;

import com.oldstories.OldStories;

import net.minecraft.core.BlockPos;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.ResourceLocation;

/**
 * Servidor → cliente: começou uma passada na bigorna (docs/OFICIOS_FERRARIA.md 8.2). Para cada golpe, o tipo (0 plano,
 * botão esquerdo; 1 de borda, botão direito) e a posição ao longo da peça (-1 a 1); o ritmo em ticks e as janelas da
 * batida em milissegundos, já com a DES do jogador.
 */
public record StartPassPayload(BlockPos pos, List<Byte> types, List<Float> positions, int lead, int ring, int gap,
                               int perfectMs, int goodMs, int badMs) implements CustomPacketPayload {

    public static final Type<StartPassPayload> TYPE =
            new Type<>(ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "start_pass"));
    public static final StreamCodec<FriendlyByteBuf, StartPassPayload> STREAM_CODEC =
            StreamCodec.ofMember(StartPassPayload::write, StartPassPayload::read);

    private void write(FriendlyByteBuf buf) {
        buf.writeBlockPos(pos);
        buf.writeVarInt(types.size());
        for (int i = 0; i < types.size(); i++) {
            buf.writeByte(types.get(i));
            buf.writeFloat(positions.get(i));
        }
        buf.writeVarInt(lead);
        buf.writeVarInt(ring);
        buf.writeVarInt(gap);
        buf.writeVarInt(perfectMs);
        buf.writeVarInt(goodMs);
        buf.writeVarInt(badMs);
    }

    private static StartPassPayload read(FriendlyByteBuf buf) {
        BlockPos pos = buf.readBlockPos();
        int n = buf.readVarInt();
        List<Byte> types = new ArrayList<>();
        List<Float> positions = new ArrayList<>();
        for (int i = 0; i < n; i++) {
            types.add(buf.readByte());
            positions.add(buf.readFloat());
        }
        return new StartPassPayload(pos, types, positions, buf.readVarInt(), buf.readVarInt(), buf.readVarInt(),
                buf.readVarInt(), buf.readVarInt(), buf.readVarInt());
    }

    @Override
    public Type<? extends CustomPacketPayload> type() {
        return TYPE;
    }
}
