package com.oldstories.client.ui;

import java.io.Reader;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

import com.google.gson.Gson;
import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.oldstories.OldStories;

import net.minecraft.client.Minecraft;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.packs.resources.ResourceManager;

/**
 * Onde fica cada coisa nas telas e na HUD: {@code assets/oldstories/interface/layout.json}, escrito pela forja
 * ({@code art/forge/gui/pecas/layout.py}), que usa os mesmos números nas prévias. Relido a cada recarga de recursos.
 */
public final class InterfaceLayout {
    private InterfaceLayout() {}

    private static final ResourceLocation FILE =
            ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "interface/layout.json");

    private static JsonObject root = new JsonObject();
    private static final Map<String, int[]> INTS = new HashMap<>();

    public static void reload(ResourceManager manager) {
        INTS.clear();
        root = new JsonObject();
        try (Reader reader = Minecraft.getInstance().getResourceManager().getResourceOrThrow(FILE).openAsReader()) {
            root = new Gson().fromJson(reader, JsonObject.class);
        } catch (Exception e) {
            OldStories.LOGGER.error("Falha lendo {}: {}", FILE, e.toString());
        }
    }

    /** Os números do caminho ({@code "mochila.ficha"}); um número só vira uma lista de um. */
    public static int[] ints(String path) {
        return INTS.computeIfAbsent(path, key -> {
            JsonElement at = find(key);
            if (at == null) {
                OldStories.LOGGER.error("{} não tem {}", FILE, key);
                return new int[8];
            }
            if (!at.isJsonArray()) {
                return new int[] {at.getAsInt()};
            }
            JsonArray array = at.getAsJsonArray();
            int[] out = new int[array.size()];
            for (int i = 0; i < out.length; i++) {
                out[i] = array.get(i).getAsInt();
            }
            return out;
        });
    }

    public static int number(String path) {
        return ints(path)[0];
    }

    public static List<String> names(String path) {
        List<String> out = new ArrayList<>();
        JsonElement at = find(path);
        if (at != null) {
            at.getAsJsonArray().forEach(e -> out.add(e.getAsString()));
        }
        return out;
    }

    private static JsonElement find(String path) {
        JsonElement at = root;
        for (String part : path.split("\\.")) {
            if (at == null || !at.isJsonObject()) {
                return null;
            }
            at = at.getAsJsonObject().get(part);
        }
        return at;
    }
}
