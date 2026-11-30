package com.oldstories.network;

import com.oldstories.OldStories;

import net.minecraft.core.BlockPos;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.ComponentSerialization;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.ResourceLocation;

/**
 * Servidor → cliente: o modo oficina do jogador (docs/OFICIOS_FERRARIA.md 6.4), a cada meio segundo enquanto ele
 * está numa oficina. Calor e carvão do núcleo, os limiares que a barra de calor usa, as estações ligadas (bits de
 * {@code Station}) e o <b>próximo passo</b> da peça (revisão O5b), já pronto para mostrar. A peça no ninho e na tenaz
 * o cliente lê dos próprios itens.
 */
public record SyncWorkshopPayload(boolean active, BlockPos core, float heat, float coal, float coalMax,
                                  float hotFrom, float whiteFrom, float hotAbove, int stations, Component hint)
        implements CustomPacketPayload {

    public static final SyncWorkshopPayload INACTIVE =
            new SyncWorkshopPayload(false, BlockPos.ZERO, 0F, 0F, 1F, 0F, 0F, 0F, 0, Component.empty());

    public static final Type<SyncWorkshopPayload> TYPE =
            new Type<>(ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "sync_workshop"));
    public static final StreamCodec<RegistryFriendlyByteBuf, SyncWorkshopPayload> STREAM_CODEC =
            StreamCodec.ofMember(SyncWorkshopPayload::write, SyncWorkshopPayload::read);

    private void write(RegistryFriendlyByteBuf buf) {
        buf.writeBoolean(active);
        buf.writeBlockPos(core);
        buf.writeFloat(heat);
        buf.writeFloat(coal);
        buf.writeFloat(coalMax);
        buf.writeFloat(hotFrom);
        buf.writeFloat(whiteFrom);
        buf.writeFloat(hotAbove);
        buf.writeVarInt(stations);
        ComponentSerialization.TRUSTED_STREAM_CODEC.encode(buf, hint);
    }

    private static SyncWorkshopPayload read(RegistryFriendlyByteBuf buf) {
        return new SyncWorkshopPayload(buf.readBoolean(), buf.readBlockPos(), buf.readFloat(), buf.readFloat(),
                buf.readFloat(), buf.readFloat(), buf.readFloat(), buf.readFloat(), buf.readVarInt(),
                ComponentSerialization.TRUSTED_STREAM_CODEC.decode(buf));
    }

    @Override
    public Type<? extends CustomPacketPayload> type() {
        return TYPE;
    }
}
