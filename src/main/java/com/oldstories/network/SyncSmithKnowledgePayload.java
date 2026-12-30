package com.oldstories.network;

import java.util.ArrayList;
import java.util.List;

import com.oldstories.OldStories;

import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.ComponentSerialization;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.ResourceLocation;

/**
 * Servidor → cliente: as receitas e ligas da ferraria e quais o jogador conhece (docs/OFICIOS_FERRARIA.md seção 12).
 * Vai ao entrar, a cada /reload e quando ele aprende ou esquece. O cliente usa na dica do esboço ("Esboço: Aço ·
 * ferraria 15", "Você já sabe isto") e no caderno do diário (O8-5, aba Ofícios, sob o ofício {@code profession}).
 * {@code icon} é o item que sai (a arma, o lingote da liga). {@code detail} são os ingredientes da liga ("3 Ferro, 1 Carvão"); vazio nas receitas.
 */
public record SyncSmithKnowledgePayload(ResourceLocation profession, List<Entry> entries)
        implements CustomPacketPayload {

    public record Entry(boolean alloy, ResourceLocation id, int level, boolean known, ResourceLocation icon,
                        Component name, Component detail) {}

    public static final Type<SyncSmithKnowledgePayload> TYPE =
            new Type<>(ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "sync_smith_knowledge"));
    public static final StreamCodec<RegistryFriendlyByteBuf, SyncSmithKnowledgePayload> STREAM_CODEC =
            StreamCodec.ofMember(SyncSmithKnowledgePayload::write, SyncSmithKnowledgePayload::read);

    private void write(RegistryFriendlyByteBuf buf) {
        buf.writeResourceLocation(profession);
        buf.writeVarInt(entries.size());
        for (Entry e : entries) {
            buf.writeBoolean(e.alloy());
            buf.writeResourceLocation(e.id());
            buf.writeVarInt(e.level());
            buf.writeBoolean(e.known());
            buf.writeResourceLocation(e.icon());
            ComponentSerialization.TRUSTED_STREAM_CODEC.encode(buf, e.name());
            ComponentSerialization.TRUSTED_STREAM_CODEC.encode(buf, e.detail());
        }
    }

    private static SyncSmithKnowledgePayload read(RegistryFriendlyByteBuf buf) {
        ResourceLocation profession = buf.readResourceLocation();
        int n = buf.readVarInt();
        List<Entry> entries = new ArrayList<>(n);
        for (int i = 0; i < n; i++) {
            entries.add(new Entry(buf.readBoolean(), buf.readResourceLocation(), buf.readVarInt(), buf.readBoolean(),
                    buf.readResourceLocation(),
                    ComponentSerialization.TRUSTED_STREAM_CODEC.decode(buf),
                    ComponentSerialization.TRUSTED_STREAM_CODEC.decode(buf)));
        }
        return new SyncSmithKnowledgePayload(profession, entries);
    }

    @Override
    public Type<? extends CustomPacketPayload> type() {
        return TYPE;
    }
}
