package com.oldstories.network;

import com.oldstories.OldStories;
import com.oldstories.equipment.Refining;

import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.ResourceLocation;

/** Servidor → cliente: o que o refino deu, o nível de antes e o de agora, e em que lugar do inventário a peça está. */
public record RefineResultPayload(int slot, Refining.Outcome outcome, int from, int to) implements CustomPacketPayload {

    public static final Type<RefineResultPayload> TYPE =
            new Type<>(ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "refine_result"));
    public static final StreamCodec<FriendlyByteBuf, RefineResultPayload> STREAM_CODEC =
            StreamCodec.ofMember(RefineResultPayload::write, RefineResultPayload::read);

    private void write(FriendlyByteBuf buf) {
        buf.writeVarInt(slot);
        buf.writeEnum(outcome);
        buf.writeVarInt(from);
        buf.writeVarInt(to);
    }

    private static RefineResultPayload read(FriendlyByteBuf buf) {
        return new RefineResultPayload(buf.readVarInt(), buf.readEnum(Refining.Outcome.class), buf.readVarInt(), buf.readVarInt());
    }

    @Override
    public Type<? extends CustomPacketPayload> type() {
        return TYPE;
    }
}
