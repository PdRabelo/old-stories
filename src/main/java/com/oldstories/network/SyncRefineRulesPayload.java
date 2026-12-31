package com.oldstories.network;

import java.util.Map;

import com.oldstories.OldStories;
import com.oldstories.equipment.RefineRules;

import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.ResourceLocation;

/**
 * Servidor → cliente: as regras do refino (docs/REFINO.md), ao entrar e a cada /reload. A ficha do item
 * e a bancada fazem as contas no cliente, que não tem o datapack num servidor dedicado.
 */
public record SyncRefineRulesPayload(Map<ResourceLocation, RefineRules> rules)
        implements CustomPacketPayload {

    public static final Type<SyncRefineRulesPayload> TYPE =
            new Type<>(ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "sync_refine_rules"));
    public static final StreamCodec<FriendlyByteBuf, SyncRefineRulesPayload> STREAM_CODEC =
            ByteBufCodecs.fromCodec(RefineRules.MAP_CODEC)
                    .map(SyncRefineRulesPayload::new, SyncRefineRulesPayload::rules)
                    .cast();

    @Override
    public Type<? extends CustomPacketPayload> type() {
        return TYPE;
    }
}
