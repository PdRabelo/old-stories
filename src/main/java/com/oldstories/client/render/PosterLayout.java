package com.oldstories.client.render;

import java.io.Reader;
import java.util.HashMap;
import java.util.Map;
import java.util.Optional;

import org.jetbrains.annotations.Nullable;

import com.google.gson.Gson;
import com.google.gson.JsonObject;
import com.oldstories.OldStories;

import net.minecraft.client.Minecraft;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.packs.resources.Resource;
import net.minecraft.server.packs.resources.ResourceManager;

/**
 * As posições dos cartazes, lidas de {@code assets/oldstories/poster/layout.json} (escrito pela forja,
 * {@code art/forge/poster}). Medidas em px de cartaz: 1/96 de bloco. Relido a cada recarga de recursos.
 */
public final class PosterLayout {
    private static final ResourceLocation FILE =
            ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "poster/layout.json");

    @Nullable
    private static PosterLayout cached;
    private static boolean failed;
    /** Se uma textura existe (retrato de mob pode não existir: aí vale o ícone). */
    private static final Map<ResourceLocation, Boolean> EXISTS = new HashMap<>();

    private final JsonObject root;

    private PosterLayout(JsonObject root) {
        this.root = root;
    }

    @Nullable
    static PosterLayout get() {
        if (cached == null && !failed) {
            Optional<Resource> resource = Minecraft.getInstance().getResourceManager().getResource(FILE);
            try (Reader reader = resource.orElseThrow().openAsReader()) {
                cached = new PosterLayout(new Gson().fromJson(reader, JsonObject.class));
            } catch (Exception e) {
                failed = true;
                OldStories.LOGGER.error("Falha lendo {}: {}", FILE, e.toString());
            }
        }
        return cached;
    }

    public static void reload(ResourceManager manager) {
        cached = null;
        failed = false;
        EXISTS.clear();
    }

    static boolean exists(ResourceLocation texture) {
        return EXISTS.computeIfAbsent(texture,
                id -> Minecraft.getInstance().getResourceManager().getResource(id).isPresent());
    }

    int paperWidth(String size) {
        return root.getAsJsonObject("sizes").getAsJsonArray(size).get(0).getAsInt();
    }

    int paperHeight(String size) {
        return root.getAsJsonObject("sizes").getAsJsonArray(size).get(1).getAsInt();
    }

    int number(String size, String key) {
        return root.getAsJsonObject("layout").getAsJsonObject(size).get(key).getAsInt();
    }

    int number(String size, String key, int index) {
        return root.getAsJsonObject("layout").getAsJsonObject(size).getAsJsonArray(key).get(index).getAsInt();
    }

    int scribbles() {
        return root.get("scribbles").getAsInt();
    }

    @Nullable
    Kind kind(String id) {
        JsonObject kinds = root.getAsJsonObject("kinds");
        if (!kinds.has(id)) {
            return null;
        }
        JsonObject kind = kinds.getAsJsonObject(id);
        var accent = kind.getAsJsonArray("accent");
        int color = accent.get(0).getAsInt() << 16 | accent.get(1).getAsInt() << 8 | accent.get(2).getAsInt();
        return new Kind(kind.get("icon").getAsString(), color, "tarja".equals(kind.get("style").getAsString()),
                kind.get("seal").getAsBoolean());
    }

    record Kind(String icon, int accent, boolean band, boolean seal) {}
}
