package com.oldstories.data;

import java.util.Collection;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.concurrent.CopyOnWriteArrayList;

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
 *
 * Um arquivo com erro fica registrado em {@link #errors()} (e é mostrado a quem tem op, ver {@link DataErrorEvents}).
 * Sem "strict", o que deu para ler é aproveitado (leitura parcial); com "strict", o arquivo inteiro é recusado: um mob
 * pela metade (o Campeão Caído de 2026-12-05 perdeu o golpe do Iai assim, em silêncio) é pior que mob nenhum.
 */
public final class DataDefinitions<T> {
    private static final Gson GSON = new Gson();
    /** Todos os tipos criados, para o aviso de erros. */
    private static final List<DataDefinitions<?>> ALL = new CopyOnWriteArrayList<>();

    private final String directory;
    private final Codec<T> codec;
    private final String label;
    private final boolean strict;
    private volatile Map<ResourceLocation, T> values = Map.of();
    private volatile Map<ResourceLocation, String> errors = Map.of();

    public DataDefinitions(String directory, Codec<T> codec, String label) {
        this(directory, codec, label, false);
    }

    public DataDefinitions(String directory, Codec<T> codec, String label, boolean strict) {
        this.directory = directory;
        this.codec = codec;
        this.label = label;
        this.strict = strict;
        ALL.add(this);
    }

    /** Todos os tipos de conteúdo criados até agora. */
    public static List<DataDefinitions<?>> types() {
        return ALL;
    }

    public String label() {
        return label;
    }

    public boolean strict() {
        return strict;
    }

    /** Arquivos com erro na última leitura: id → mensagem. */
    public Map<ResourceLocation, String> errors() {
        return errors;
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
                Map<ResourceLocation, String> failed = new HashMap<>();
                files.forEach((id, json) -> {
                    var result = codec.parse(JsonOps.INSTANCE, json);
                    result.error().ifPresent(error -> {
                        failed.put(id, error.message());
                        OldStories.LOGGER.error("{} {} {}: {}", label, id, strict ? "RECUSADO" : "inválido (lido em parte)",
                                error.message());
                    });
                    if (strict && result.error().isPresent()) {
                        return;
                    }
                    result.resultOrPartial(error -> { }).ifPresent(value -> loaded.put(id, value));
                });
                values = Map.copyOf(loaded);
                errors = Map.copyOf(failed);
                OldStories.LOGGER.info("{} definições de {} carregadas ({} com erro)", values.size(), label, failed.size());
            }
        };
    }
}
