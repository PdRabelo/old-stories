package com.oldstories.network;

import com.oldstories.OldStories;

import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.ResourceLocation;

/**
 * Servidor → cliente: quanto falta no contrato de aluguel de oficina do jogador (docs/OFICIOS_FERRARIA.md 10.1), em
 * milissegundos; 0 = sem contrato. Vai ao alugar, prorrogar, a cada aviso e a cada 5 s; o cliente conta sozinho
 * entre um e outro.
 */
public record SyncRentalPayload(long remainingMs) implements CustomPacketPayload {

    public static final SyncRentalPayload NONE = new SyncRentalPayload(0L);

    public static final Type<SyncRentalPayload> TYPE =
            new Type<>(ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "sync_rental"));
    public static final StreamCodec<RegistryFriendlyByteBuf, SyncRentalPayload> STREAM_CODEC =
            StreamCodec.ofMember((p, buf) -> buf.writeVarLong(p.remainingMs),
                    buf -> new SyncRentalPayload(buf.readVarLong()));

    @Override
    public Type<? extends CustomPacketPayload> type() {
        return TYPE;
    }
}
