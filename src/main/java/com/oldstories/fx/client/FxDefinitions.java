package com.oldstories.fx.client;

import java.io.Reader;
import java.util.HashMap;
import java.util.Map;
import java.util.Set;

import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import com.oldstories.OldStories;

import net.minecraft.resources.FileToIdConverter;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.packs.resources.Resource;
import net.minecraft.server.packs.resources.ResourceManager;
import net.minecraft.server.packs.resources.ResourceManagerReloadListener;

/**
 * Carrega os efeitos V2 de {@code assets/<ns>/fx/*.json}. Registrado em {@code RegisterClientReloadListenersEvent}
 * (relê no F3+T); {@code /osfx reload} relê só esta pasta.
 *
 * <p>Os efeitos do motor V1 continuam em {@code data/oldstories/oldstories/fx/} (servidor) até a migração:
 * pastas diferentes, sem conflito.
 */
public final class FxDefinitions implements ResourceManagerReloadListener {
    public static final FxDefinitions INSTANCE = new FxDefinitions();

    private static final FileToIdConverter LISTER = FileToIdConverter.json("fx");

    private volatile Map<ResourceLocation, FxDefinition> values = Map.of();

    private FxDefinitions() {}

    static FxDefinition get(ResourceLocation id) {
        return INSTANCE.values.get(id);
    }

    public static Set<ResourceLocation> ids() {
        return INSTANCE.values.keySet();
    }

    @Override
    public void onResourceManagerReload(ResourceManager manager) {
        values = load(manager);
        FxClient.onDefinitionsReloaded();
    }

    /** Lê tudo de novo; devolve quantos efeitos carregaram e quantos falharam. */
    public static int[] reload(ResourceManager manager) {
        Map<ResourceLocation, FxDefinition> loaded = load(manager);
        int found = LISTER.listMatchingResources(manager).size();
        INSTANCE.values = loaded;
        FxClient.onDefinitionsReloaded();
        return new int[] {loaded.size(), found - loaded.size()};
    }

    private static Map<ResourceLocation, FxDefinition> load(ResourceManager manager) {
        Map<ResourceLocation, FxDefinition> loaded = new HashMap<>();
        FxSprites.Resolver sprites = FxSprites.resolver(manager);
        for (Map.Entry<ResourceLocation, Resource> file : LISTER.listMatchingResources(manager).entrySet()) {
            ResourceLocation id = LISTER.fileToId(file.getKey());
            try (Reader reader = file.getValue().openAsReader()) {
                JsonObject json = JsonParser.parseReader(reader).getAsJsonObject();
                loaded.put(id, new FxDefinition(id, json, sprites));
            } catch (Exception e) {
                OldStories.LOGGER.error("efeito V2 {} inválido: {}", id, e.getMessage());
            }
        }
        OldStories.LOGGER.info("{} efeitos V2 carregados", loaded.size());
        return Map.copyOf(loaded);
    }
}
