package com.oldstories.fx.client;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;

import net.minecraft.world.phys.Vec3;

/** Leitura tolerante dos campos dos efeitos V2 (valor padrão quando o campo falta). */
final class FxJson {
    private FxJson() {}

    static String string(JsonObject obj, String key, String fallback) {
        JsonElement e = obj.get(key);
        return e == null || e.isJsonNull() ? fallback : e.getAsString();
    }

    static float number(JsonObject obj, String key, float fallback) {
        JsonElement e = obj.get(key);
        return e == null || e.isJsonNull() ? fallback : e.getAsFloat();
    }

    static int integer(JsonObject obj, String key, int fallback) {
        JsonElement e = obj.get(key);
        return e == null || e.isJsonNull() ? fallback : e.getAsInt();
    }

    static boolean bool(JsonObject obj, String key, boolean fallback) {
        JsonElement e = obj.get(key);
        return e == null || e.isJsonNull() ? fallback : e.getAsBoolean();
    }

    static Vec3 vec(JsonObject obj, String key, Vec3 fallback) {
        JsonElement e = obj.get(key);
        if (e == null || e.isJsonNull()) {
            return fallback;
        }
        JsonArray a = e.getAsJsonArray();
        return new Vec3(a.get(0).getAsDouble(), a.get(1).getAsDouble(), a.get(2).getAsDouble());
    }

    /** Faixa {@code [min, max]} ou número só (min = max). Devolve {min, max}. */
    static float[] range(JsonObject obj, String key, float fallback) {
        JsonElement e = obj.get(key);
        if (e == null || e.isJsonNull()) {
            return new float[] {fallback, fallback};
        }
        if (e.isJsonPrimitive()) {
            float v = e.getAsFloat();
            return new float[] {v, v};
        }
        JsonArray a = e.getAsJsonArray();
        float lo = a.get(0).getAsFloat();
        float hi = a.size() > 1 ? a.get(1).getAsFloat() : lo;
        return new float[] {Math.min(lo, hi), Math.max(lo, hi)};
    }

    static JsonObject object(JsonObject obj, String key) {
        JsonElement e = obj.get(key);
        return e != null && e.isJsonObject() ? e.getAsJsonObject() : null;
    }
}
