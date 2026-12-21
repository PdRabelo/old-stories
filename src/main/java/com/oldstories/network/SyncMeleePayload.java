package com.oldstories.network;

import java.util.Map;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import com.oldstories.OldStories;
import com.oldstories.combat.melee.MeleeRules;
import com.oldstories.combat.melee.WeaponFamily;

import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.ResourceLocation;

/**
 * Servidor → cliente: as famílias de arma e as regras do corpo a corpo, ao entrar e a cada /reload. A máquina de
 * estados do cliente precisa dos mesmos ticks que a do servidor (num servidor dedicado o datapack não está no cliente).
 */
public record SyncMeleePayload(Map<ResourceLocation, WeaponFamily> families, MeleeRules rules)
        implements CustomPacketPayload {

    private static final Codec<SyncMeleePayload> CODEC = RecordCodecBuilder.create(i -> i.group(
            WeaponFamily.MAP_CODEC.fieldOf("families").forGetter(SyncMeleePayload::families),
            MeleeRules.CODEC.fieldOf("rules").forGetter(SyncMeleePayload::rules)
    ).apply(i, SyncMeleePayload::new));

    public static final Type<SyncMeleePayload> TYPE =
            new Type<>(ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "sync_melee"));
    public static final StreamCodec<FriendlyByteBuf, SyncMeleePayload> STREAM_CODEC =
            ByteBufCodecs.fromCodec(CODEC).<FriendlyByteBuf>cast();

    @Override
    public Type<? extends CustomPacketPayload> type() {
        return TYPE;
    }
}
