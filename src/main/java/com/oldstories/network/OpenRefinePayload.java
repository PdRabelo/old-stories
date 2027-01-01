package com.oldstories.network;

import java.util.Optional;

import com.oldstories.OldStories;

import net.minecraft.core.BlockPos;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.ResourceLocation;

/**
 * Servidor → cliente: abrir a bancada de refino do ferreiro {@code npcEntityId} (-1 por comando), ou a da bigorna {@code anvil}, em que quem bate é
 * o jogador; {@code widen} é quanto a Destreza dele alarga as janelas das batidas. O resto o cliente já tem.
 */
public record OpenRefinePayload(int npcEntityId, Optional<BlockPos> anvil, float widen) implements CustomPacketPayload {

    public static final Type<OpenRefinePayload> TYPE =
            new Type<>(ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "open_refine"));
    public static final StreamCodec<FriendlyByteBuf, OpenRefinePayload> STREAM_CODEC =
            StreamCodec.ofMember(OpenRefinePayload::write, OpenRefinePayload::read);

    private void write(FriendlyByteBuf buf) {
        buf.writeInt(npcEntityId);
        buf.writeOptional(anvil, BlockPos.STREAM_CODEC);
        buf.writeFloat(widen);
    }

    private static OpenRefinePayload read(FriendlyByteBuf buf) {
        return new OpenRefinePayload(buf.readInt(), buf.readOptional(BlockPos.STREAM_CODEC), buf.readFloat());
    }

    @Override
    public Type<? extends CustomPacketPayload> type() {
        return TYPE;
    }
}
