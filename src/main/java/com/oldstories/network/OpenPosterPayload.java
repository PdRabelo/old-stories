package com.oldstories.network;

import java.util.ArrayList;
import java.util.List;
import java.util.Optional;

import com.oldstories.OldStories;
import com.oldstories.poster.PosterSummary;

import net.minecraft.core.BlockPos;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.ComponentSerialization;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.item.ItemStack;

/**
 * Servidor → cliente: abre o cartaz ampliado (o clique no cartaz da parede ou num contrato do diário). Tudo vem
 * pronto do servidor; o cliente só desenha.
 *
 * <p>{@code pos}: o cartaz da parede (o Aceitar manda de volta a posição). {@code quest}: a quest mostrada (o
 * Desistir manda de volta o id). {@code reward}: o que ela paga. {@code turnIn}: com
 * quem se fala no fim, ou vazio. {@code stamp}: "" | "accepted" | "ready" | "done" (o carimbo sobre o cartaz).
 */
public record OpenPosterPayload(PosterSummary summary, ResourceLocation quest, String title, String description,
                                List<SyncQuestLogPayload.Objective> objectives, Reward reward, String turnIn,
                                List<Component> notes, Button button, String stamp, Optional<BlockPos> pos)
        implements CustomPacketPayload {

    private static final int MAX_LINES = 16;

    public record Reward(int coins, int xp, List<ItemStack> items) {
        public boolean isEmpty() {
            return coins == 0 && xp == 0 && items.isEmpty();
        }

        private static Reward read(RegistryFriendlyByteBuf buf) {
            return new Reward(buf.readVarInt(), buf.readVarInt(), ItemStack.LIST_STREAM_CODEC.decode(buf));
        }

        private void write(RegistryFriendlyByteBuf buf) {
            buf.writeVarInt(coins);
            buf.writeVarInt(xp);
            ItemStack.LIST_STREAM_CODEC.encode(buf, items);
        }
    }

    /** O botão de baixo além de Voltar. */
    public enum Button { NONE, ACCEPT, ABANDON }

    public static final Type<OpenPosterPayload> TYPE =
            new Type<>(ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "open_poster"));
    public static final StreamCodec<RegistryFriendlyByteBuf, OpenPosterPayload> STREAM_CODEC =
            StreamCodec.ofMember(OpenPosterPayload::write, OpenPosterPayload::read);

    private void write(RegistryFriendlyByteBuf buf) {
        summary.write(buf);
        buf.writeResourceLocation(quest);
        buf.writeUtf(title);
        buf.writeUtf(description);
        int count = Math.min(objectives.size(), MAX_LINES);
        buf.writeVarInt(count);
        for (int i = 0; i < count; i++) {
            SyncQuestLogPayload.Objective objective = objectives.get(i);
            ComponentSerialization.TRUSTED_STREAM_CODEC.encode(buf, objective.label());
            buf.writeVarInt(objective.progress());
            buf.writeVarInt(objective.required());
        }
        reward.write(buf);
        buf.writeUtf(turnIn);
        int lines = Math.min(notes.size(), MAX_LINES);
        buf.writeVarInt(lines);
        for (int i = 0; i < lines; i++) {
            ComponentSerialization.TRUSTED_STREAM_CODEC.encode(buf, notes.get(i));
        }
        buf.writeEnum(button);
        buf.writeUtf(stamp);
        buf.writeBoolean(pos.isPresent());
        pos.ifPresent(buf::writeBlockPos);
    }

    private static OpenPosterPayload read(RegistryFriendlyByteBuf buf) {
        PosterSummary summary = PosterSummary.read(buf);
        ResourceLocation quest = buf.readResourceLocation();
        String title = buf.readUtf();
        String description = buf.readUtf();
        int count = Math.min(buf.readVarInt(), MAX_LINES);
        List<SyncQuestLogPayload.Objective> objectives = new ArrayList<>(count);
        for (int i = 0; i < count; i++) {
            Component label = ComponentSerialization.TRUSTED_STREAM_CODEC.decode(buf);
            objectives.add(new SyncQuestLogPayload.Objective(label, buf.readVarInt(), buf.readVarInt()));
        }
        Reward reward = Reward.read(buf);
        String turnIn = buf.readUtf();
        int lines = Math.min(buf.readVarInt(), MAX_LINES);
        List<Component> notes = new ArrayList<>(lines);
        for (int i = 0; i < lines; i++) {
            notes.add(ComponentSerialization.TRUSTED_STREAM_CODEC.decode(buf));
        }
        Button button = buf.readEnum(Button.class);
        String stamp = buf.readUtf();
        Optional<BlockPos> pos = buf.readBoolean() ? Optional.of(buf.readBlockPos()) : Optional.empty();
        return new OpenPosterPayload(summary, quest, title, description, objectives, reward, turnIn, notes, button,
                stamp, pos);
    }

    @Override
    public Type<? extends CustomPacketPayload> type() {
        return TYPE;
    }
}
