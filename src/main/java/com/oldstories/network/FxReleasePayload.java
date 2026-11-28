package com.oldstories.network;

import com.oldstories.OldStories;

import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.ResourceLocation;

/**
 * Servidor → cliente: soltar ou parar um efeito V2 preso a uma entidade (o brilho do conjurador quando a conjuração
 * acaba ou é interrompida). Soltar = a sustentação acaba e o efeito toca a saída; parar = some na hora (as partículas
 * já soltas terminam a vida).
 *
 * @param entity a entidade a que o efeito está preso
 * @param fx     id do efeito
 * @param stop   true = parar (conjuração interrompida); false = soltar (saída)
 */
public record FxReleasePayload(int entity, ResourceLocation fx, boolean stop) implements CustomPacketPayload {

    public static final Type<FxReleasePayload> TYPE =
            new Type<>(ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "fx_release"));
    public static final StreamCodec<FriendlyByteBuf, FxReleasePayload> STREAM_CODEC =
            StreamCodec.ofMember(FxReleasePayload::write, FxReleasePayload::read);

    private void write(FriendlyByteBuf buf) {
        buf.writeVarInt(entity);
        buf.writeResourceLocation(fx);
        buf.writeBoolean(stop);
    }

    private static FxReleasePayload read(FriendlyByteBuf buf) {
        return new FxReleasePayload(buf.readVarInt(), buf.readResourceLocation(), buf.readBoolean());
    }

    @Override
    public Type<? extends CustomPacketPayload> type() {
        return TYPE;
    }
}
