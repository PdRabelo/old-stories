package com.oldstories.effect;

import java.util.List;

import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.resources.ResourceLocation;

/**
 * Status com visual que todos os clientes precisam ver (docs/FORJA_EFEITOS_V2.md, seção 7): os efeitos de jogo
 * ({@code MobEffect}) não chegam aos outros jogadores, então a lista dos que têm visual vai num anexo sincronizado
 * ({@code ModAttachments.STATUS_VISUALS}). Quem tem visual: os efeitos na tag {@code #oldstories:visual}.
 *
 * <p>O id de cada entrada é o id do efeito ({@code oldstories:wet}); o cliente acha o visual em
 * {@code assets/<ns>/status_fx/<id>.json}. {@code end} é o tick do mundo em que o efeito acaba (-1 = sem fim),
 * só para o cliente não segurar um visual se a remoção se perder.
 */
public record StatusVisuals(List<Entry> entries) {
    public static final StatusVisuals EMPTY = new StatusVisuals(List.of());

    public record Entry(ResourceLocation id, long end) {
        static final StreamCodec<RegistryFriendlyByteBuf, Entry> STREAM_CODEC = StreamCodec.composite(
                ResourceLocation.STREAM_CODEC, Entry::id,
                ByteBufCodecs.VAR_LONG, Entry::end,
                Entry::new);
    }

    public static final StreamCodec<RegistryFriendlyByteBuf, StatusVisuals> STREAM_CODEC =
            Entry.STREAM_CODEC.apply(ByteBufCodecs.list()).map(StatusVisuals::new, StatusVisuals::entries);

    public StatusVisuals {
        entries = List.copyOf(entries);
    }

    public boolean isEmpty() {
        return entries.isEmpty();
    }

    /** O status {@code id} está valendo no tick {@code gameTime}? */
    public boolean has(ResourceLocation id, long gameTime) {
        for (Entry e : entries) {
            if (e.id.equals(id)) {
                return e.end < 0 || gameTime < e.end;
            }
        }
        return false;
    }
}
