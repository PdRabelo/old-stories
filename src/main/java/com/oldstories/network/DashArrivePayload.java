package com.oldstories.network;

import com.oldstories.OldStories;

import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.ResourceLocation;

/**
 * Cliente → servidor: a corrida ({@link DashPayload}) parou, com o mob em que ela parou (ou -1). O servidor confere o
 * alvo e dá o golpe de onde ele vê o jogador.
 */
public record DashArrivePayload(int target) implements CustomPacketPayload {
    public static final Type<DashArrivePayload> TYPE =
            new Type<>(ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "dash_arrive"));
    public static final StreamCodec<FriendlyByteBuf, DashArrivePayload> STREAM_CODEC =
            StreamCodec.ofMember(DashArrivePayload::write, DashArrivePayload::read);

    private void write(FriendlyByteBuf buf) {
        buf.writeVarInt(target + 1);
    }

    private static DashArrivePayload read(FriendlyByteBuf buf) {
        return new DashArrivePayload(buf.readVarInt() - 1);
    }

    @Override
    public Type<? extends CustomPacketPayload> type() {
        return TYPE;
    }
}
