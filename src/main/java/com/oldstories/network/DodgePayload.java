package com.oldstories.network;

import com.oldstories.OldStories;

import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.ResourceLocation;

/** Cliente → servidor: esquivei (o impulso já foi aplicado no cliente). */
public record DodgePayload() implements CustomPacketPayload {

    public static final DodgePayload INSTANCE = new DodgePayload();
    public static final Type<DodgePayload> TYPE =
            new Type<>(ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "dodge"));
    public static final StreamCodec<FriendlyByteBuf, DodgePayload> STREAM_CODEC = StreamCodec.unit(INSTANCE);

    @Override
    public Type<? extends CustomPacketPayload> type() {
        return TYPE;
    }
}
