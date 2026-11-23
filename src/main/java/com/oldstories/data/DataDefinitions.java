package com.oldstories.data;

import java.util.Collection;
import java.util.HashMap;
import java.util.Map;
import java.util.Set;

import com.google.gson.Gson;
import com.google.gson.JsonElement;
import com.mojang.serialization.Codec;
import com.mojang.serialization.JsonOps;
import com.oldstories.OldStories;

import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.packs.resources.PreparableReloadListener;
import net.minecraft.server.packs.resources.ResourceManager;
import net.minecraft.server.packs.resources.SimpleJsonResourceReloadListener;
import net.minecraft.util.profiling.ProfilerFiller;

/**
 * Um tipo de conteúdo lido de JSONs dos datapacks (só no servidor), recarregável com /reload.
 * Arquivos: data/&lt;namespace&gt;/&lt;directory&gt;/&lt;nome&gt;.json → id "&lt;namespace&gt;:&lt;nome&gt;".
 *
 * Exemplo: new DataDefinitions&lt;&gt;("oldstories/mob", MobDefinition.CODEC, "mob").
 */
public final class DataDefinitions<T> {
    private static final Gson GSON = new Gson();

    private final String directory;
    private final Codec<T> codec;
    private final String label;
    private volatile Map<ResourceLocation, T> values = Map.of();

    public DataDefinitions(String directory, Codec<T> codec, String label) {
        this.directory = directory;
        this.codec = codec;
        this.label = label;
    }

    /** A definição com esse id, ou null. */
    public T get(ResourceLocation id) {
        return id == null ? null : values.get(id);
    }

    public Set<ResourceLocation> ids() {
        return values.keySet();
    }

    /** Todas as definições carregadas. */
    public Collection<T> all() {
        return values.values();
    }

    /** O "leitor" a registrar no AddReloadListenerEvent. */
    public PreparableReloadListener loader() {
        return new SimpleJsonResourceReloadListener(GSON, directory) {
            @Override
            protected void apply(Map<ResourceLocation, JsonElement> files, ResourceManager resourceManager,
                                 ProfilerFiller profiler) {
                Map<ResourceLocation, T> loaded = new HashMap<>();
                files.forEach((id, json) -> codec.parse(JsonOps.INSTANCE, json)
                        .resultOrPartial(error -> OldStories.LOGGER.error("{} {} inválido: {}", label, id, error))
                        .ifPresent(value -> loaded.put(id, value)));
                values = Map.copyOf(loaded);
                OldStories.LOGGER.info("{} definições de {} carregadas", values.size(), label);
            }
        };
    }
}
