package com.oldstories.network;

import com.oldstories.OldStories;

import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.ResourceLocation;

/**
 * Cliente → servidor: refinar (ou, com {@code mend}, consertar) a peça do lugar {@code slot} do inventário ({@code Refining.ANVIL}: a da bigorna). {@code level} é o refino que
 * a tela mostrava: se a peça já mudou, o servidor ignora. {@code protect} gasta o item de proteção.
 */
public record RefineActionPayload(int slot, int level, boolean mend, boolean protect) implements CustomPacketPayload {

    public static final Type<RefineActionPayload> TYPE =
            new Type<>(ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "refine_action"));
    public static final StreamCodec<FriendlyByteBuf, RefineActionPayload> STREAM_CODEC =
            StreamCodec.ofMember(RefineActionPayload::write, RefineActionPayload::read);

    private void write(FriendlyByteBuf buf) {
        buf.writeVarInt(slot);
        buf.writeVarInt(level);
        buf.writeBoolean(mend);
        buf.writeBoolean(protect);
    }

    private static RefineActionPayload read(FriendlyByteBuf buf) {
        return new RefineActionPayload(buf.readVarInt(), buf.readVarInt(), buf.readBoolean(), buf.readBoolean());
    }

    @Override
    public Type<? extends CustomPacketPayload> type() {
        return TYPE;
    }
}
