package com.oldstories.mob;

import java.util.HashMap;
import java.util.Map;
import java.util.Set;

import com.google.gson.Gson;
import com.google.gson.JsonElement;
import com.mojang.serialization.JsonOps;
import com.oldstories.OldStories;

import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.packs.resources.ResourceManager;
import net.minecraft.server.packs.resources.SimpleJsonResourceReloadListener;
import net.minecraft.util.profiling.ProfilerFiller;

/**
 * Todas as definições de mob carregadas dos datapacks (só no servidor).
 * Arquivos: data/&lt;namespace&gt;/oldstories/mob/&lt;id&gt;.json → id "&lt;namespace&gt;:&lt;id&gt;".
 */
public final class MobDefinitions {
    private MobDefinitions() {}

    private static Map<ResourceLocation, MobDefinition> definitions = Map.of();

    public static MobDefinition get(ResourceLocation id) {
        return definitions.get(id);
    }

    public static Set<ResourceLocation> ids() {
        return definitions.keySet();
    }

    /** Lê os JSONs na inicialização do servidor e a cada /reload. */
    public static class Loader extends SimpleJsonResourceReloadListener {
        private static final Gson GSON = new Gson();

        public Loader() {
            super(GSON, "oldstories/mob");
        }

        @Override
        protected void apply(Map<ResourceLocation, JsonElement> files, ResourceManager resourceManager,
                             ProfilerFiller profiler) {
            Map<ResourceLocation, MobDefinition> loaded = new HashMap<>();
            files.forEach((id, json) -> MobDefinition.CODEC.parse(JsonOps.INSTANCE, json)
                    .resultOrPartial(error -> OldStories.LOGGER.error("Mob {} inválido: {}", id, error))
                    .ifPresent(definition -> loaded.put(id, definition)));
            definitions = Map.copyOf(loaded);
            OldStories.LOGGER.info("{} definições de mob carregadas", definitions.size());
        }
    }
}
