package com.oldstories.block;

import java.util.ArrayList;
import java.util.List;

import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.oldstories.OldStories;

import net.minecraft.resources.ResourceLocation;

/**
 * Movimento das partes de uma peça animada, lido do campo {@code motion} de {@code oldstories_blocks.json} (escrito
 * pela forja de blocos, {@code art/forge/block/motion.py}). As partes giram em volta de um eixo X que passa por
 * {@code pivot} (px do bloco, com a peça virada para o norte); cada uma gira a fração {@code frac} do ângulo do
 * momento, então várias fatias abrem em leque (a sanfona do fole). Ângulo positivo levanta o lado +Z.
 *
 * <p>Só dados: serve ao servidor (que registra o bloco) e ao cliente (que desenha). A curva é a mesma de
 * {@code motion.angle_at} na forja.
 */
public record PieceMotion(float pivotX, float pivotY, float pivotZ, float min, float max, int cycleTicks,
        int openTicks, List<Part> parts) {

    public record Part(ResourceLocation model, float frac) {}

    public static PieceMotion read(JsonObject json) {
        var pivot = json.getAsJsonArray("pivot");
        List<Part> parts = new ArrayList<>();
        for (JsonElement element : json.getAsJsonArray("parts")) {
            JsonObject part = element.getAsJsonObject();
            ResourceLocation model = ResourceLocation.tryParse(part.get("model").getAsString());
            if (model == null) {
                OldStories.LOGGER.error("motion: modelo inválido {}", part.get("model"));
                continue;
            }
            parts.add(new Part(model, part.get("frac").getAsFloat()));
        }
        int cycle = Math.max(2, json.get("cycle_ticks").getAsInt());
        int open = Math.max(1, Math.min(cycle - 1, json.get("open_ticks").getAsInt()));
        return new PieceMotion(pivot.get(0).getAsFloat(), pivot.get(1).getAsFloat(), pivot.get(2).getAsFloat(),
                json.get("min").getAsFloat(), json.get("max").getAsFloat(), cycle, open, List.copyOf(parts));
    }

    /** O ângulo, em graus, no instante {@code ticks}: abre devagar em {@code openTicks} e fecha no resto do ciclo. */
    public float angle(float ticks) {
        float t = ticks % cycleTicks;
        float x = t < openTicks ? t / openTicks : 1F - (t - openTicks) / (cycleTicks - openTicks);
        return min + (max - min) * (0.5F - 0.5F * (float) Math.cos(Math.PI * x));
    }
}
