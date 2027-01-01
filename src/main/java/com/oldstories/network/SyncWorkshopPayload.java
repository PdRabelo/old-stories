package com.oldstories.network;

import com.oldstories.OldStories;
import com.oldstories.smithing.WorkshopStep;

import net.minecraft.core.BlockPos;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.ResourceLocation;

/**
 * Servidor → cliente: o modo oficina do jogador (docs/OFICIOS_FERRARIA.md 6.4), a cada meio segundo enquanto ele
 * está numa oficina, e logo depois de cada clique. Calor e carvão do núcleo, os limiares que a barra de calor usa, as estações ligadas (bits de
 * {@code Station}) e o <b>próximo passo</b> da peça ({@link WorkshopStep}). A peça no ninho e na tenaz
 * o cliente lê dos próprios itens.
 */
public record SyncWorkshopPayload(boolean active, BlockPos core, float heat, float coal, float coalMax,
                                  float hotFrom, float whiteFrom, float hotAbove, int stations, WorkshopStep step)
        implements CustomPacketPayload {

    public static final SyncWorkshopPayload INACTIVE =
            new SyncWorkshopPayload(false, BlockPos.ZERO, 0F, 0F, 1F, 0F, 0F, 0F, 0, WorkshopStep.NONE);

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
        WorkshopStep.STREAM_CODEC.encode(buf, step);
    }

    private static SyncWorkshopPayload read(RegistryFriendlyByteBuf buf) {
        return new SyncWorkshopPayload(buf.readBoolean(), buf.readBlockPos(), buf.readFloat(), buf.readFloat(),
                buf.readFloat(), buf.readFloat(), buf.readFloat(), buf.readFloat(), buf.readVarInt(),
                WorkshopStep.STREAM_CODEC.decode(buf));
    }

    @Override
    public Type<? extends CustomPacketPayload> type() {
        return TYPE;
    }
}
