package com.oldstories.block;

import java.util.ArrayList;
import java.util.List;

import com.google.gson.JsonElement;
import com.google.gson.JsonObject;

import net.minecraft.resources.ResourceLocation;

/**
 * A barriga de um varal, lida do campo {@code sag} de {@code oldstories_blocks.json} (forja de blocos,
 * {@code art/forge/block/sag.py}, que tem a mesma conta para a prévia). A corda cede conforme o vão (quantos blocos
 * iguais em fila) e um pouco mais no bloco com pano. Tudo em px do bloco. Os modelos são avulsos: meio bloco de corda,
 * a amarração da ponta e o pano de cada desenho a partir do 1.
 */
public record Sag(float perBlock, float max, float load, ResourceLocation rope, ResourceLocation tie,
        List<ResourceLocation> cloth) {

    /** Até onde se conta o vão para cada lado. */
    public static final int REACH = 16;

    public static Sag read(JsonObject json) {
        List<ResourceLocation> cloth = new ArrayList<>();
        for (JsonElement e : json.getAsJsonArray("cloth")) {
            cloth.add(ResourceLocation.parse(e.getAsString()));
        }
        return new Sag(json.get("per_block").getAsFloat(), json.get("max").getAsFloat(), json.get("load").getAsFloat(),
                ResourceLocation.parse(json.get("rope").getAsString()),
                ResourceLocation.parse(json.get("tie").getAsString()), List.copyOf(cloth));
    }

    /** Quanto a corda desce (px) na fração {@code s} de um vão de {@code blocks} blocos. */
    public float drop(float s, int blocks) {
        return Math.min(max, perBlock * blocks) * 4F * s * (1F - s);
    }
}
