package com.oldstories.network;

import java.util.Optional;

import com.oldstories.OldStories;

import net.minecraft.core.BlockPos;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.ComponentSerialization;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.item.ItemStack;

/**
 * Servidor → cliente: a resposta de um clique em desenho, no lugar de uma frase ({@link com.oldstories.player.Cues}).
 *
 * @param done  true: algo ficou pronto (o item aparece, com a barra da nota); false: não dá (o item treme em vermelho)
 * @param at    o bloco clicado, ou vazio: perto da mira
 * @param shown o que faltava, ou o que ficou pronto; vazio numa recusa: o cadeado
 * @param score 0 a 1, a nota; negativa: sem nota
 * @param label só nome ou número (de quem é, o nível que falta), ou vazio
 */
public record CuePayload(boolean done, Optional<BlockPos> at, ItemStack shown, float score, Component label)
        implements CustomPacketPayload {

    public static final Type<CuePayload> TYPE = new Type<>(ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "cue"));

    public static final StreamCodec<RegistryFriendlyByteBuf, CuePayload> STREAM_CODEC = StreamCodec.composite(
            ByteBufCodecs.BOOL, CuePayload::done,
            ByteBufCodecs.optional(BlockPos.STREAM_CODEC), CuePayload::at,
            ItemStack.OPTIONAL_STREAM_CODEC, CuePayload::shown,
            ByteBufCodecs.FLOAT, CuePayload::score,
            ComponentSerialization.TRUSTED_STREAM_CODEC, CuePayload::label,
            CuePayload::new);

    @Override
    public Type<? extends CustomPacketPayload> type() {
        return TYPE;
    }
}
