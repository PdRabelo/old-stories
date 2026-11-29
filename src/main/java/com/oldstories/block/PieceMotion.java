package com.oldstories.block;

import java.util.ArrayList;
import java.util.List;

import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.oldstories.OldStories;

import net.minecraft.resources.ResourceLocation;
import net.minecraft.sounds.SoundEvent;

/**
 * Movimento das partes de uma peça acionada pelo jogador, lido do campo {@code motion} de
 * {@code oldstories_blocks.json} (escrito pela forja de blocos, {@code art/forge/block/motion.py}). As partes giram
 * em volta de um eixo X que passa por {@code pivot} (px do bloco, com a peça virada para o norte); cada uma gira a
 * fração {@code frac} do ângulo do momento, então várias fatias abrem em leque (a sanfona do fole). Ângulo positivo
 * levanta o lado +Z.
 *
 * <p>Parada, a peça fica em {@code max} (o fole todo aberto). Cada acionamento fecha até {@code min} (o sopro) e
 * reabre. A força ({@code 0..1}) é o quanto ela estava aberta no clique: acionada antes de reabrir, o sopro é curto.
 *
 * <p>Só dados: serve ao servidor (que registra o bloco) e ao cliente (que desenha). A curva é a mesma de
 * {@code motion.angle_at} na forja.
 */
public record PieceMotion(float pivotX, float pivotY, float pivotZ, float min, float max, int blowTicks,
        int openTicks, Sound sound, List<Part> parts) {

    public record Part(ResourceLocation model, float frac) {}

    /** O som de um sopro cheio; {@code null} no JSON = peça muda. */
    public record Sound(SoundEvent event, float volume, float pitch) {}

    private static final float MIN_BLOW_TICKS = 2F;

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
        return new PieceMotion(pivot.get(0).getAsFloat(), pivot.get(1).getAsFloat(), pivot.get(2).getAsFloat(),
                json.get("min").getAsFloat(), json.get("max").getAsFloat(),
                Math.max(1, json.get("blow_ticks").getAsInt()), Math.max(1, json.get("open_ticks").getAsInt()),
                readSound(json), List.copyOf(parts));
    }

    /** O campo opcional {@code sound} de um {@code motion}. */
    static Sound readSound(JsonObject json) {
        if (!json.has("sound")) {
            return null;
        }
        JsonObject s = json.getAsJsonObject("sound");
        ResourceLocation id = ResourceLocation.tryParse(s.get("id").getAsString());
        if (id == null) {
            OldStories.LOGGER.error("motion: som inválido {}", s.get("id"));
            return null;
        }
        return new Sound(SoundEvent.createVariableRangeEvent(id), s.get("volume").getAsFloat(),
                s.get("pitch").getAsFloat());
    }

    /** Quanto dura o sopro de força {@code strength}: sopro curto fecha mais depressa. */
    public float blowDuration(float strength) {
        return Math.max(MIN_BLOW_TICKS, blowTicks * strength);
    }

    /** O ângulo, em graus, {@code ticks} depois de um acionamento de força {@code strength}. */
    public float angle(float ticks, float strength) {
        float blow = blowDuration(strength);
        if (ticks < blow) {
            float start = min + (max - min) * strength;
            return min + (start - min) * ease(1F - Math.max(0F, ticks) / blow);
        }
        return min + (max - min) * ease(Math.min(1F, (ticks - blow) / openTicks));
    }

    /** O quanto a peça está aberta num ângulo, de 0 (fechada) a 1 (toda aberta). */
    public float openness(float angle) {
        return Math.max(0F, Math.min(1F, (angle - min) / (max - min)));
    }

    private static float ease(float x) {
        return 0.5F - 0.5F * (float) Math.cos(Math.PI * x);
    }
}
