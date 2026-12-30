package com.oldstories.network;

import java.util.ArrayList;
import java.util.List;

import com.oldstories.OldStories;

import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.ResourceLocation;

/**
 * Servidor → cliente: as profissões do jogador, para a aba Ofícios do diário (docs/OFICIOS_FERRARIA.md 4.2).
 * Uma entrada por slot ocupado; {@code gathering} diz se é coleta ou ofício.
 */
public record SyncProfessionsPayload(List<Entry> entries) implements CustomPacketPayload {

    public record Unlock(int level, String text) {}

    public record Entry(boolean gathering, ResourceLocation id, ResourceLocation icon, String name, String description, int level,
                        int maxLevel, int xp, int xpToNext, List<Unlock> unlocks) {}

    public static final Type<SyncProfessionsPayload> TYPE =
            new Type<>(ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "sync_professions"));
    public static final StreamCodec<FriendlyByteBuf, SyncProfessionsPayload> STREAM_CODEC =
            StreamCodec.ofMember(SyncProfessionsPayload::write, SyncProfessionsPayload::read);

    private void write(FriendlyByteBuf buf) {
        buf.writeVarInt(entries.size());
        for (Entry e : entries) {
            buf.writeBoolean(e.gathering());
            buf.writeResourceLocation(e.id());
            buf.writeResourceLocation(e.icon());
            buf.writeUtf(e.name());
            buf.writeUtf(e.description());
            buf.writeVarInt(e.level());
            buf.writeVarInt(e.maxLevel());
            buf.writeVarInt(e.xp());
            buf.writeVarInt(e.xpToNext());
            buf.writeVarInt(e.unlocks().size());
            for (Unlock u : e.unlocks()) {
                buf.writeVarInt(u.level());
                buf.writeUtf(u.text());
            }
        }
    }

    private static SyncProfessionsPayload read(FriendlyByteBuf buf) {
        int n = buf.readVarInt();
        List<Entry> entries = new ArrayList<>(n);
        for (int i = 0; i < n; i++) {
            boolean gathering = buf.readBoolean();
            ResourceLocation id = buf.readResourceLocation();
            ResourceLocation icon = buf.readResourceLocation();
            String name = buf.readUtf();
            String description = buf.readUtf();
            int level = buf.readVarInt();
            int maxLevel = buf.readVarInt();
            int xp = buf.readVarInt();
            int xpToNext = buf.readVarInt();
            int u = buf.readVarInt();
            List<Unlock> unlocks = new ArrayList<>(u);
            for (int j = 0; j < u; j++) {
                unlocks.add(new Unlock(buf.readVarInt(), buf.readUtf()));
            }
            entries.add(new Entry(gathering, id, icon, name, description, level, maxLevel, xp, xpToNext, unlocks));
        }
        return new SyncProfessionsPayload(entries);
    }

    @Override
    public Type<? extends CustomPacketPayload> type() {
        return TYPE;
    }
}
