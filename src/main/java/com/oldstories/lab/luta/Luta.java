package com.oldstories.lab.luta;

import com.google.gson.JsonObject;

import net.minecraft.resources.ResourceLocation;

/**
 * Uma luta do lote (docs/LAB_COMBATE.md 5.2): o mob, a arena, o encontro, o bot, a semente, a duração máxima e o
 * modo. O Python escreve; aqui só se lê.
 *
 * @param bot      o cérebro: {@code inerte}, {@code parado} (gira e conjura), {@code fujao}, {@code andarilho}
 * @param mobs     quantos mobs do mesmo tipo (o bando); o primeiro é o principal
 * @param dist     distância inicial do mob principal ao bot (blocos, centro a centro); 0 = o ponto da arena
 * @param replay   modo replay (D: uma luta sozinha, sementes também no sorteio do mundo) ou estatístico
 * @param slot     vaga pedida (para rever uma luta na mesma origem); -1 = qualquer
 * @param extra    os blocos da F4, como vieram: {@code cerebro} (parâmetros já sorteados), {@code kit} e
 *                 {@code personagem} (atributos e equipamento); vazio nas lutas de bot sem cérebro
 */
public record Luta(String id, ResourceLocation mob, String arena, String bot, long seed, int maxTicks,
                   ResourceLocation classId, int level, int mobs, double dist, boolean replay, int slot,
                   JsonObject extra) {

    private static final String[] EXTRAS = {"cerebro", "kit", "personagem"};

    public static Luta parse(JsonObject o) {
        return new Luta(
                o.get("id").getAsString(),
                ResourceLocation.parse(o.get("mob").getAsString()),
                o.has("arena") ? o.get("arena").getAsString() : "plano",
                o.has("bot") ? o.get("bot").getAsString() : "inerte",
                o.has("semente") ? o.get("semente").getAsLong() : 1L,
                o.has("max_ticks") ? o.get("max_ticks").getAsInt() : 2400,
                ResourceLocation.parse(o.has("classe") ? o.get("classe").getAsString() : "oldstories:mage"),
                o.has("nivel") ? o.get("nivel").getAsInt() : 1,
                o.has("mobs") ? o.get("mobs").getAsInt() : 1,
                o.has("dist") ? o.get("dist").getAsDouble() : 0.0,
                o.has("modo") && "replay".equals(o.get("modo").getAsString()),
                o.has("vaga") ? o.get("vaga").getAsInt() : -1,
                extras(o));
    }

    private static JsonObject extras(JsonObject o) {
        JsonObject e = new JsonObject();
        for (String k : EXTRAS) {
            if (o.has(k)) e.add(k, o.get(k));
        }
        return e;
    }

    @javax.annotation.Nullable
    public JsonObject cerebro() {
        return extra.has("cerebro") ? extra.getAsJsonObject("cerebro") : null;
    }

    @javax.annotation.Nullable
    public com.google.gson.JsonArray kit() {
        return extra.has("kit") ? extra.getAsJsonArray("kit") : null;
    }

    @javax.annotation.Nullable
    public JsonObject personagem() {
        return extra.has("personagem") ? extra.getAsJsonObject("personagem") : null;
    }

    public JsonObject toJson() {
        JsonObject o = new JsonObject();
        o.addProperty("id", id);
        o.addProperty("mob", mob.toString());
        o.addProperty("arena", arena);
        o.addProperty("bot", bot);
        o.addProperty("semente", seed);
        o.addProperty("max_ticks", maxTicks);
        o.addProperty("classe", classId.toString());
        o.addProperty("nivel", level);
        o.addProperty("mobs", mobs);
        o.addProperty("dist", dist);
        o.addProperty("modo", replay ? "replay" : "estatistico");
        if (slot >= 0) o.addProperty("vaga", slot);
        for (String k : extra.keySet()) o.add(k, extra.get(k));
        return o;
    }

    public Luta withSlot(int s) {
        return new Luta(id, mob, arena, bot, seed, maxTicks, classId, level, mobs, dist, replay, s, extra);
    }

    public Luta withReplay(boolean r) {
        return new Luta(id, mob, arena, bot, seed, maxTicks, classId, level, mobs, dist, r, slot, extra);
    }
}
