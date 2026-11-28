package com.oldstories.network;

import java.util.Optional;

import com.oldstories.OldStories;

import net.minecraft.core.BlockPos;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.ResourceLocation;

/**
 * Cliente → servidor: o que o jogador fez na tela do cartaz ou no diário.
 * <ul>
 * <li>{@code ACCEPT} + {@code pos}: aceitar a quest do cartaz da parede (ou arrancar o contrato da vaga);</li>
 * <li>{@code ABANDON} + {@code quest}: desistir de um contrato;</li>
 * <li>{@code VIEW_CONTRACT} + {@code quest}: abrir o cartaz de um contrato ativo (clique no diário).</li>
 * </ul>
 * O servidor revalida tudo (distância, vaga, limite, requisito).
 */
public record PosterActionPayload(Action action, Optional<BlockPos> pos, Optional<ResourceLocation> quest)
        implements CustomPacketPayload {

    public enum Action { ACCEPT, ABANDON, VIEW_CONTRACT }

    public static final Type<PosterActionPayload> TYPE =
            new Type<>(ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "poster_action"));
    public static final StreamCodec<RegistryFriendlyByteBuf, PosterActionPayload> STREAM_CODEC =
            StreamCodec.ofMember(PosterActionPayload::write, PosterActionPayload::read);

    public static PosterActionPayload accept(BlockPos pos) {
        return new PosterActionPayload(Action.ACCEPT, Optional.of(pos), Optional.empty());
    }

    public static PosterActionPayload onQuest(Action action, ResourceLocation quest) {
        return new PosterActionPayload(action, Optional.empty(), Optional.of(quest));
    }

    private void write(RegistryFriendlyByteBuf buf) {
        buf.writeEnum(action);
        buf.writeBoolean(pos.isPresent());
        pos.ifPresent(buf::writeBlockPos);
        buf.writeBoolean(quest.isPresent());
        quest.ifPresent(buf::writeResourceLocation);
    }

    private static PosterActionPayload read(RegistryFriendlyByteBuf buf) {
        Action action = buf.readEnum(Action.class);
        Optional<BlockPos> pos = buf.readBoolean() ? Optional.of(buf.readBlockPos()) : Optional.empty();
        Optional<ResourceLocation> quest = buf.readBoolean() ? Optional.of(buf.readResourceLocation()) : Optional.empty();
        return new PosterActionPayload(action, pos, quest);
    }

    @Override
    public Type<? extends CustomPacketPayload> type() {
        return TYPE;
    }
}
