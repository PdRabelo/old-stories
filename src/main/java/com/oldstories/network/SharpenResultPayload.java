package com.oldstories.network;

import com.oldstories.OldStories;

import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.ResourceLocation;

/** Cliente → servidor: acabou a amolação; {@code inside} é a fração do tempo com o marcador dentro da faixa. */
public record SharpenResultPayload(float inside) implements CustomPacketPayload {

    public static final Type<SharpenResultPayload> TYPE =
            new Type<>(ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "sharpen_result"));
    public static final StreamCodec<FriendlyByteBuf, SharpenResultPayload> STREAM_CODEC =
            StreamCodec.ofMember(SharpenResultPayload::write, SharpenResultPayload::read);

    private void write(FriendlyByteBuf buf) {
        buf.writeFloat(inside);
    }

    private static SharpenResultPayload read(FriendlyByteBuf buf) {
        return new SharpenResultPayload(buf.readFloat());
    }

    @Override
    public Type<? extends CustomPacketPayload> type() {
        return TYPE;
    }
}
