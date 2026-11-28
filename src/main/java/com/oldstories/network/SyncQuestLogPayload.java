package com.oldstories.network;

import java.util.ArrayList;
import java.util.List;
import java.util.Optional;

import com.oldstories.OldStories;
import com.oldstories.poster.PosterSummary;

import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.ComponentSerialization;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.ResourceLocation;

/**
 * Servidor → cliente: o registro de quests já pronto para mostrar (HUD e diário).
 * Os textos vêm montados do servidor; o cliente não conhece os JSONs de quest. {@code factions}: uma linha por
 * facção conhecida, já em palavras ("Guarda da Capital: te respeitam"), nunca o número.
 */
public record SyncQuestLogPayload(List<Entry> active, List<String> completed, List<String> factions)
        implements CustomPacketPayload {

    private static final int MAX_QUESTS = 64;
    private static final int MAX_OBJECTIVES = 16;

    /**
     * Quest ativa. {@code turnIn} vazio = não precisa entregar. {@code poster}: só nos contratos da Guilda, o cartaz
     * que o diário desenha na aba Contratos.
     */
    public record Entry(ResourceLocation id, String name, String description, boolean ready, String turnIn,
                        List<Objective> objectives, Optional<PosterSummary> poster) {
        public boolean contract() {
            return poster.isPresent();
        }
    }

    public record Objective(Component label, int progress, int required) {
        public boolean done() {
            return progress >= required;
        }
    }

    public static final Type<SyncQuestLogPayload> TYPE =
            new Type<>(ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "sync_quest_log"));
    public static final StreamCodec<RegistryFriendlyByteBuf, SyncQuestLogPayload> STREAM_CODEC =
            StreamCodec.ofMember(SyncQuestLogPayload::write, SyncQuestLogPayload::read);

    private void write(RegistryFriendlyByteBuf buf) {
        int count = Math.min(active.size(), MAX_QUESTS);
        buf.writeVarInt(count);
        for (int i = 0; i < count; i++) {
            Entry entry = active.get(i);
            buf.writeResourceLocation(entry.id());
            buf.writeUtf(entry.name());
            buf.writeUtf(entry.description());
            buf.writeBoolean(entry.ready());
            buf.writeUtf(entry.turnIn());
            int objectives = Math.min(entry.objectives().size(), MAX_OBJECTIVES);
            buf.writeVarInt(objectives);
            for (int j = 0; j < objectives; j++) {
                Objective objective = entry.objectives().get(j);
                ComponentSerialization.TRUSTED_STREAM_CODEC.encode(buf, objective.label());
                buf.writeVarInt(objective.progress());
                buf.writeVarInt(objective.required());
            }
            buf.writeBoolean(entry.poster().isPresent());
            entry.poster().ifPresent(poster -> poster.write(buf));
        }
        int done = Math.min(completed.size(), MAX_QUESTS);
        buf.writeVarInt(done);
        for (int i = 0; i < done; i++) {
            buf.writeUtf(completed.get(i));
        }
        int known = Math.min(factions.size(), MAX_QUESTS);
        buf.writeVarInt(known);
        for (int i = 0; i < known; i++) {
            buf.writeUtf(factions.get(i));
        }
    }

    private static SyncQuestLogPayload read(RegistryFriendlyByteBuf buf) {
        int count = Math.min(buf.readVarInt(), MAX_QUESTS);
        List<Entry> active = new ArrayList<>(count);
        for (int i = 0; i < count; i++) {
            ResourceLocation id = buf.readResourceLocation();
            String name = buf.readUtf();
            String description = buf.readUtf();
            boolean ready = buf.readBoolean();
            String turnIn = buf.readUtf();
            int objectives = Math.min(buf.readVarInt(), MAX_OBJECTIVES);
            List<Objective> list = new ArrayList<>(objectives);
            for (int j = 0; j < objectives; j++) {
                Component label = ComponentSerialization.TRUSTED_STREAM_CODEC.decode(buf);
                list.add(new Objective(label, buf.readVarInt(), buf.readVarInt()));
            }
            Optional<PosterSummary> poster = buf.readBoolean() ? Optional.of(PosterSummary.read(buf)) : Optional.empty();
            active.add(new Entry(id, name, description, ready, turnIn, list, poster));
        }
        int done = Math.min(buf.readVarInt(), MAX_QUESTS);
        List<String> completed = new ArrayList<>(done);
        for (int i = 0; i < done; i++) {
            completed.add(buf.readUtf());
        }
        int known = Math.min(buf.readVarInt(), MAX_QUESTS);
        List<String> factions = new ArrayList<>(known);
        for (int i = 0; i < known; i++) {
            factions.add(buf.readUtf());
        }
        return new SyncQuestLogPayload(active, completed, factions);
    }

    @Override
    public Type<? extends CustomPacketPayload> type() {
        return TYPE;
    }
}
