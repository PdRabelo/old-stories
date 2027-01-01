package com.oldstories.network;

import com.oldstories.OldStories;

import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.ResourceLocation;

/** Cliente → servidor, com a bancada da bigorna aberta: a peça do lugar {@code slot} do inventário vai para a bigorna; {@link #CLOSED}: fechou a tela. */
public record AnvilBenchPayload(int slot) implements CustomPacketPayload {
    public static final int CLOSED = -1;

    public static final Type<AnvilBenchPayload> TYPE =
            new Type<>(ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "anvil_bench"));
    public static final StreamCodec<FriendlyByteBuf, AnvilBenchPayload> STREAM_CODEC =
            StreamCodec.ofMember((payload, buf) -> buf.writeVarInt(payload.slot), buf -> new AnvilBenchPayload(buf.readVarInt()));

    @Override
    public Type<? extends CustomPacketPayload> type() {
        return TYPE;
    }
}
