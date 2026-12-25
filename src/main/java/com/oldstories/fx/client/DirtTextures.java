package com.oldstories.fx.client;

import java.io.IOException;
import java.io.InputStream;
import java.util.HashMap;
import java.util.Map;
import java.util.Optional;

import javax.annotation.Nullable;

import com.mojang.blaze3d.platform.NativeImage;
import com.oldstories.OldStories;

import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.texture.DynamicTexture;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.packs.resources.Resource;

/**
 * A pele suja de um mob ({@code tint.dirt} do {@link StatusFxDefinitions}): manchas de barro no recorte da textura dele,
 * texel a texel, com um pó fino entre elas. Montada uma vez por textura e cor, na primeira vez que alguém se suja, e
 * guardada até o recarregamento dos recursos. Mesma conta em {@code art/forge/fx/v2/onbody.py} ({@code dirt}).
 */
final class DirtTextures {
    /** Pó entre as manchas: quanto do alfa delas. */
    private static final float FILM = 0.5F;
    private record Key(ResourceLocation base, StatusFxDefinitions.Tint tint) {}

    private static final Map<Key, Optional<ResourceLocation>> CACHE = new HashMap<>();
    private static int made;

    private DirtTextures() {}

    /** A textura suja, ou null se a do mob não é um arquivo do jogo (pele de jogador, que vem da rede). */
    @Nullable
    static ResourceLocation get(ResourceLocation base, StatusFxDefinitions.Tint tint) {
        return CACHE.computeIfAbsent(new Key(base, tint), k -> Optional.ofNullable(make(base, tint))).orElse(null);
    }

    static void clear() {
        for (Optional<ResourceLocation> id : CACHE.values()) {
            id.ifPresent(Minecraft.getInstance().getTextureManager()::release);
        }
        CACHE.clear();
    }

    @Nullable
    private static ResourceLocation make(ResourceLocation base, StatusFxDefinitions.Tint tint) {
        Optional<Resource> file = Minecraft.getInstance().getResourceManager().getResource(base);
        if (file.isEmpty()) {
            return null;
        }
        try (InputStream in = file.get().open(); NativeImage src = NativeImage.read(in)) {
            int w = src.getWidth();
            int h = src.getHeight();
            NativeImage out = new NativeImage(w, h, true);
            float cell = w > 64 ? 4F : 2F;                 // mancha de tamanho parecido no mundo
            for (int y = 0; y < h; y++) {
                for (int x = 0; x < w; x++) {
                    int c = src.getPixelRGBA(x, y);          // ABGR
                    if ((c >>> 24) < 128) {
                        continue;
                    }
                    float n = noise(x / cell, y / cell, 1) * 0.68F + noise(x / cell * 2.3F, y / cell * 2.3F, 2) * 0.32F;
                    if (tint.cracks() > 0) {                 // só as linhas: entre elas a pele fica inteira
                        if (cracked(x, y, w > 64 ? 9F : 4.5F, tint.cracks())) {
                            out.setPixelRGBA(x, y, 0xFF << 24 | channel(tint.b()) << 16 | channel(tint.g()) << 8
                                    | channel(tint.r()));
                        }
                        continue;
                    }
                    boolean patch = n < tint.dirt();
                    //  barro: tom que varia em degraus, com um resto do desenho de baixo
                    float lum = ((c & 0xFF) * 0.3F + (c >> 8 & 0xFF) * 0.59F + (c >> 16 & 0xFF) * 0.11F) / 255F;
                    float tone = 0.8F + 0.12F * (int) (hash(x, y, 3) * 3.99F) + (lum - 0.4F) * 0.5F;
                    if (patch && n > tint.dirt() - 0.05F) {
                        tone *= 0.78F;                       // beirada seca, mais escura
                    }
                    int a = Math.round((patch ? 1F : FILM) * 255);
                    out.setPixelRGBA(x, y, a << 24 | channel(tint.b() * tone) << 16 | channel(tint.g() * tone) << 8
                            | channel(tint.r() * tone));
                }
            }
            ResourceLocation id = ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "dynamic/dirt_" + made++);
            Minecraft.getInstance().getTextureManager().register(id, new DynamicTexture(out));
            return id;
        } catch (IOException e) {
            OldStories.LOGGER.error("pele suja de {}: {}", base, e.getMessage());
            return null;
        }
    }

    /**
     * Barro seco: cada casa de {@code cell} texels tem um ponto sorteado, e é rachadura o texel quase tão perto do segundo
     * ponto quanto do primeiro, menos onde o ruído grande falha a linha. Mesma conta de {@code rachaduras} em
     * {@code art/forge/melee/skills/stone_lance.py}.
     */
    private static boolean cracked(int x, int y, float cell, float width) {
        int cx = (int) (x / cell);
        int cy = (int) (y / cell);
        double first = Double.MAX_VALUE;
        double second = Double.MAX_VALUE;
        for (int i = -1; i <= 1; i++) {
            for (int j = -1; j <= 1; j++) {
                float qx = (cx + i + hash(cx + i + 8, cy + j + 8, 5)) * cell;
                float qy = (cy + j + hash(cx + i + 8, cy + j + 8, 6)) * cell;
                double d = Math.hypot(x + 0.5F - qx, y + 0.5F - qy);
                if (d < first) {
                    second = first;
                    first = d;
                } else if (d < second) {
                    second = d;
                }
            }
        }
        return second - first < width * cell / 4.5F && noise(x / cell, y / cell, 7) > 0.27F;
    }

    private static int channel(float v) {
        return Math.max(0, Math.min(255, Math.round(v * 255)));
    }

    /** 0..1, o mesmo para a mesma posição. */
    private static float hash(int x, int y, int salt) {
        int h = x * 374761393 + y * 668265263 + salt * 1274126177;
        h = (h ^ h >>> 13) * 1274126177;
        return ((h ^ h >>> 16) & 0xFFFF) / 65535F;
    }

    private static float noise(float x, float y, int salt) {
        int ix = (int) x;
        int iy = (int) y;
        float fx = x - ix;
        float fy = y - iy;
        fx = fx * fx * (3 - 2 * fx);
        fy = fy * fy * (3 - 2 * fy);
        float a = hash(ix, iy, salt) * (1 - fx) + hash(ix + 1, iy, salt) * fx;
        float b = hash(ix, iy + 1, salt) * (1 - fx) + hash(ix + 1, iy + 1, salt) * fx;
        return a * (1 - fy) + b * fy;
    }
}
