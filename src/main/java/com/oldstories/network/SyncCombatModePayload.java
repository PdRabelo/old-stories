package com.oldstories.network;

import com.oldstories.OldStories;

import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.ResourceLocation;

/**
 * Servidor → cliente: um jogador entrou ou saiu do modo de combate.
 * {@code self} = true quando o aviso é sobre o próprio jogador que recebe.
 */
public record SyncCombatModePayload(int entityId, boolean active, boolean self) implements CustomPacketPayload {

    public static final Type<SyncCombatModePayload> TYPE =
            new Type<>(ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "sync_combat_mode"));
    public static final StreamCodec<FriendlyByteBuf, SyncCombatModePayload> STREAM_CODEC =
            StreamCodec.ofMember(SyncCombatModePayload::write, SyncCombatModePayload::read);

    private void write(FriendlyByteBuf buf) {
        buf.writeVarInt(entityId);
        buf.writeBoolean(active);
        buf.writeBoolean(self);
    }

    private static SyncCombatModePayload read(FriendlyByteBuf buf) {
        return new SyncCombatModePayload(buf.readVarInt(), buf.readBoolean(), buf.readBoolean());
    }

    @Override
    public Type<? extends CustomPacketPayload> type() {
        return TYPE;
    }
}
