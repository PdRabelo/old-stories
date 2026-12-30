package com.oldstories.network;

import com.oldstories.OldStories;

import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.ResourceLocation;

/** Servidor → cliente: mostrar um número de dano nesta posição do mundo. {@code entity}: em quem foi. */
public record DamageNumberPayload(double x, double y, double z, float amount, int kind, int entity)
        implements CustomPacketPayload {

    public static final Type<DamageNumberPayload> TYPE =
            new Type<>(ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "damage_number"));
    public static final StreamCodec<FriendlyByteBuf, DamageNumberPayload> STREAM_CODEC =
            StreamCodec.ofMember(DamageNumberPayload::write, DamageNumberPayload::read);

    private void write(FriendlyByteBuf buf) {
        buf.writeDouble(x);
        buf.writeDouble(y);
        buf.writeDouble(z);
        buf.writeFloat(amount);
        buf.writeVarInt(kind);
        buf.writeVarInt(entity);
    }

    private static DamageNumberPayload read(FriendlyByteBuf buf) {
        return new DamageNumberPayload(buf.readDouble(), buf.readDouble(), buf.readDouble(), buf.readFloat(),
                buf.readVarInt(), buf.readVarInt());
    }

    @Override
    public Type<? extends CustomPacketPayload> type() {
        return TYPE;
    }
}
