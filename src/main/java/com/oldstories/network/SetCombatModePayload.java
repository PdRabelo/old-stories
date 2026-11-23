package com.oldstories.network;

import com.oldstories.OldStories;

import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.ResourceLocation;

/** Cliente → servidor: liguei ou desliguei o modo de combate. */
public record SetCombatModePayload(boolean active) implements CustomPacketPayload {

    public static final Type<SetCombatModePayload> TYPE =
            new Type<>(ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "set_combat_mode"));
    public static final StreamCodec<FriendlyByteBuf, SetCombatModePayload> STREAM_CODEC =
            StreamCodec.ofMember(SetCombatModePayload::write, SetCombatModePayload::read);

    private void write(FriendlyByteBuf buf) {
        buf.writeBoolean(active);
    }

    private static SetCombatModePayload read(FriendlyByteBuf buf) {
        return new SetCombatModePayload(buf.readBoolean());
    }

    @Override
    public Type<? extends CustomPacketPayload> type() {
        return TYPE;
    }
}
