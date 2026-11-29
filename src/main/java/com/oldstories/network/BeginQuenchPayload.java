package com.oldstories.network;

import com.oldstories.OldStories;

import net.minecraft.core.BlockPos;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.ResourceLocation;

/** Servidor → cliente: a peça entrou no barril; o cliente avisa quando o botão for solto (8.4). */
public record BeginQuenchPayload(BlockPos pos) implements CustomPacketPayload {

    public static final Type<BeginQuenchPayload> TYPE =
            new Type<>(ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "begin_quench"));
    public static final StreamCodec<FriendlyByteBuf, BeginQuenchPayload> STREAM_CODEC =
            StreamCodec.ofMember(BeginQuenchPayload::write, BeginQuenchPayload::read);

    private void write(FriendlyByteBuf buf) {
        buf.writeBlockPos(pos);
    }

    private static BeginQuenchPayload read(FriendlyByteBuf buf) {
        return new BeginQuenchPayload(buf.readBlockPos());
    }

    @Override
    public Type<? extends CustomPacketPayload> type() {
        return TYPE;
    }
}
