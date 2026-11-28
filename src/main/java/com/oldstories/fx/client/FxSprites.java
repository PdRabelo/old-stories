package com.oldstories.fx.client;

import java.io.Reader;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;

import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import com.oldstories.OldStories;

import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.texture.AbstractTexture;
import net.minecraft.client.renderer.texture.TextureAtlas;
import net.minecraft.client.renderer.texture.TextureAtlasSprite;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.packs.resources.Resource;
import net.minecraft.server.packs.resources.ResourceManager;

/**
 * Sprites das partículas V2.
 *
 * <p>O atlas de partículas do jogo junta <b>todas</b> as texturas de {@code textures/particle/} de todos os
 * namespaces (fonte {@code directory} em {@code assets/minecraft/atlases/particles.json}, conferido no 1.21.1),
 * então o motor pega o sprite direto do atlas pelo id, sem registrar um {@code ParticleType} por efeito.
 *
 * <p>No JSON da camada, {@code "sprite": "oldstories:veil_spark"} aceita duas coisas:
 * <ul>
 *   <li>uma folha de partícula da forja ({@code assets/oldstories/particles/veil_spark.json}, formato do jogo:
 *       {@code {"textures": ["oldstories:veil_spark_0", ...]}}): vira a lista de quadros;</li>
 *   <li>senão, uma textura avulsa ({@code textures/particle/veil_spark.png}).</li>
 * </ul>
 */
final class FxSprites {
    private FxSprites() {}

    /** Converte o campo {@code sprite} em quadros, na carga (tem o gerenciador de recursos). */
    interface Resolver {
        List<ResourceLocation> frames(String sprite);
    }

    /** O resolvedor da carga: lê as folhas de partícula e avisa (log) de textura que não existe. */
    static Resolver resolver(ResourceManager manager) {
        Map<String, List<ResourceLocation>> seen = new HashMap<>();
        return sprite -> seen.computeIfAbsent(sprite, key -> {
            ResourceLocation id = ResourceLocation.parse(key);
            ResourceLocation sheet = id.withPath(path -> "particles/" + path + ".json");
            Optional<Resource> resource = manager.getResource(sheet);
            List<ResourceLocation> frames = new ArrayList<>();
            if (resource.isPresent()) {
                try (Reader reader = resource.get().openAsReader()) {
                    JsonObject json = JsonParser.parseReader(reader).getAsJsonObject();
                    for (JsonElement e : json.getAsJsonArray("textures")) {
                        frames.add(ResourceLocation.parse(e.getAsString()));
                    }
                } catch (Exception e) {
                    throw new IllegalArgumentException("folha de partícula " + sheet + " ilegível: " + e.getMessage());
                }
            } else {
                frames.add(id);
            }
            for (ResourceLocation frame : frames) {
                ResourceLocation png = frame.withPath(path -> "textures/particle/" + path + ".png");
                if (manager.getResource(png).isEmpty()) {
                    OldStories.LOGGER.warn("efeito: sprite {} sem textura ({})", frame, png);
                }
            }
            return List.copyOf(frames);
        });
    }

    /**
     * Os sprites dos quadros, do atlas de partículas atual. Sem cache de propósito: o F3+T troca os objetos de
     * sprite, e a busca no atlas é um mapa.
     */
    static TextureAtlasSprite[] get(List<ResourceLocation> frames) {
        AbstractTexture texture = Minecraft.getInstance().getTextureManager().getTexture(TextureAtlas.LOCATION_PARTICLES);
        TextureAtlasSprite[] out = new TextureAtlasSprite[frames.size()];
        for (int i = 0; i < out.length; i++) {
            out[i] = ((TextureAtlas) texture).getSprite(frames.get(i));
        }
        return out;
    }
}
