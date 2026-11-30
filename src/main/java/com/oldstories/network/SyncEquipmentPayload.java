package com.oldstories.network;

import java.util.Map;

import com.oldstories.OldStories;
import com.oldstories.equipment.EquipmentDefinition;

import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.ResourceLocation;

/**
 * Servidor → cliente: as definições de equipamento (docs/EQUIPAMENTO.md), ao entrar e a cada /reload. A ficha do
 * item é desenhada no cliente, que não tem o datapack num servidor dedicado.
 */
public record SyncEquipmentPayload(Map<ResourceLocation, EquipmentDefinition> definitions)
        implements CustomPacketPayload {

    public static final Type<SyncEquipmentPayload> TYPE =
            new Type<>(ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "sync_equipment"));
    public static final StreamCodec<FriendlyByteBuf, SyncEquipmentPayload> STREAM_CODEC =
            ByteBufCodecs.fromCodec(EquipmentDefinition.MAP_CODEC)
                    .map(SyncEquipmentPayload::new, SyncEquipmentPayload::definitions)
                    .cast();

    @Override
    public Type<? extends CustomPacketPayload> type() {
        return TYPE;
    }
}
