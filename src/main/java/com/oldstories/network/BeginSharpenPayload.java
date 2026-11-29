package com.oldstories.network;

import com.oldstories.OldStories;

import net.minecraft.core.BlockPos;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.ResourceLocation;

/**
 * Servidor → cliente: começou a amolação (8.5). Duração em ticks, meia largura da faixa (já com a DES), deriva por
 * tick, quanto um grau de mouse move o marcador e a semente da deriva.
 */
public record BeginSharpenPayload(BlockPos pos, int ticks, float band, float drift, float sensitivity, long seed)
        implements CustomPacketPayload {

    public static final Type<BeginSharpenPayload> TYPE =
            new Type<>(ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "begin_sharpen"));
    public static final StreamCodec<FriendlyByteBuf, BeginSharpenPayload> STREAM_CODEC =
            StreamCodec.ofMember(BeginSharpenPayload::write, BeginSharpenPayload::read);

    private void write(FriendlyByteBuf buf) {
        buf.writeBlockPos(pos);
        buf.writeVarInt(ticks);
        buf.writeFloat(band);
        buf.writeFloat(drift);
        buf.writeFloat(sensitivity);
        buf.writeLong(seed);
    }

    private static BeginSharpenPayload read(FriendlyByteBuf buf) {
        return new BeginSharpenPayload(buf.readBlockPos(), buf.readVarInt(), buf.readFloat(), buf.readFloat(),
                buf.readFloat(), buf.readLong());
    }

    @Override
    public Type<? extends CustomPacketPayload> type() {
        return TYPE;
    }
}
