package com.oldstories.network;

import com.oldstories.OldStories;

import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.ResourceLocation;

/** Cliente → servidor: a nota de um golpe da passada ({@code Forging.Judgment}, pela ordem). */
public record StrikePayload(int index, int judgment) implements CustomPacketPayload {

    public static final Type<StrikePayload> TYPE =
            new Type<>(ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "strike"));
    public static final StreamCodec<FriendlyByteBuf, StrikePayload> STREAM_CODEC =
            StreamCodec.ofMember(StrikePayload::write, StrikePayload::read);

    private void write(FriendlyByteBuf buf) {
        buf.writeVarInt(index);
        buf.writeVarInt(judgment);
    }

    private static StrikePayload read(FriendlyByteBuf buf) {
        return new StrikePayload(buf.readVarInt(), buf.readVarInt());
    }

    @Override
    public Type<? extends CustomPacketPayload> type() {
        return TYPE;
    }
}
