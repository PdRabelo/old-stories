package com.oldstories.network;

import com.oldstories.OldStories;
import com.oldstories.equipment.RollRules;

import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.ResourceLocation;

/** Servidor → cliente: as regras do sorteio (docs/REFINO.md 6.1), ao entrar e a cada /reload: a ficha mostra de que faixa saiu cada bônus. */
public record SyncRollRulesPayload(RollRules rules) implements CustomPacketPayload {

    public static final Type<SyncRollRulesPayload> TYPE = new Type<>(ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "sync_roll_rules"));
    public static final StreamCodec<FriendlyByteBuf, SyncRollRulesPayload> STREAM_CODEC = ByteBufCodecs.fromCodec(RollRules.CODEC)
            .map(SyncRollRulesPayload::new, SyncRollRulesPayload::rules).cast();

    @Override
    public Type<? extends CustomPacketPayload> type() {
        return TYPE;
    }
}
