package com.oldstories.fx.client;

import java.util.HashMap;
import java.util.Map;

import com.mojang.blaze3d.platform.GlStateManager;
import com.mojang.blaze3d.systems.RenderSystem;
import com.mojang.blaze3d.vertex.BufferBuilder;
import com.mojang.blaze3d.vertex.DefaultVertexFormat;
import com.mojang.blaze3d.vertex.Tesselator;
import com.mojang.blaze3d.vertex.VertexFormat;

import net.minecraft.client.particle.ParticleRenderType;
import net.minecraft.client.renderer.RenderStateShard;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.client.renderer.texture.TextureAtlas;
import net.minecraft.client.renderer.texture.TextureManager;

/**
 * Tipos de desenho das partículas V2 (3.4).
 *
 * <p>{@link #ADDITIVE}: luz somada ({@code SRC_ALPHA, ONE}, a mesma mistura do {@code RenderType.lightning()}),
 * sem escrever profundidade, sobre o atlas de partículas. A interface {@code ParticleRenderType} é aberta no
 * 1.21.1 e o {@code ParticleEngine} do NeoForge desenha os tipos próprios (conferido). Como a ordem dos tipos
 * no motor de partículas é a de um mapa, o aditivo não depende de ordem (soma é comutativa).
 *
 * <p><b>Verificar com shaders</b> (passo 8): se a partícula aditiva sumir ou ficar opaca com um pacote de
 * shaders, a camada passa a usar {@code "blend": "translucent"} com {@code "bright": true}.
 */
final class FxRenderTypes {
    private FxRenderTypes() {}

    private static final Map<ResourceLocation, RenderType> MESH_TRANSLUCENT = new HashMap<>();
    private static final Map<ResourceLocation, RenderType> MESH_ADDITIVE = new HashMap<>();

    /**
     * Malha translúcida ({@code FxMeshLayer}, "translucent"): o {@code entityTranslucent} do jogo (mesmo shader, luz
     * do mundo, sem descarte de face), mas <b>sem escrever profundidade</b>: a parede da frente de um funil não esconde
     * a poeira e os destroços de dentro, nem a parede de trás. Pacotes de shaders leem como entidade translúcida.
     */
    static RenderType meshTranslucent(ResourceLocation texture) {
        return MESH_TRANSLUCENT.computeIfAbsent(texture, t -> RenderType.create("oldstories_fx_mesh_translucent",
                DefaultVertexFormat.NEW_ENTITY, VertexFormat.Mode.QUADS, 1536, false, true,
                RenderType.CompositeState.builder()
                        .setShaderState(RenderStateShard.RENDERTYPE_ENTITY_TRANSLUCENT_SHADER)
                        .setTextureState(new RenderStateShard.TextureStateShard(t, false, false))
                        .setTransparencyState(RenderStateShard.TRANSLUCENT_TRANSPARENCY)
                        .setCullState(RenderStateShard.NO_CULL)
                        .setLightmapState(RenderStateShard.LIGHTMAP)
                        .setOverlayState(RenderStateShard.OVERLAY)
                        .setWriteMaskState(RenderStateShard.COLOR_WRITE)
                        .createCompositeState(false)));
    }

    /**
     * Soma com textura (malha {@code additive}, passe de decalque {@code additive}, luz com teste de profundidade):
     * o shader dos olhos de aranha (textura × cor, sem luz do mundo), {@code ONE, ONE}, sem descarte de face e
     * <b>sem escrever profundidade</b>. Antes era o {@code energySwirl} do jogo, que escreve profundidade até onde a
     * textura é preta: o quadrado da luz do conjurador, colado na câmera, escondia o círculo mágico no chão. Como a
     * mistura é {@code ONE, ONE}, a cor do vértice já vem multiplicada pelo alfa e a textura precisa ser preta onde é
     * transparente (a forja grava assim).
     */
    static RenderType meshAdditive(ResourceLocation texture) {
        return MESH_ADDITIVE.computeIfAbsent(texture, t -> RenderType.create("oldstories_fx_additive",
                DefaultVertexFormat.NEW_ENTITY, VertexFormat.Mode.QUADS, 1536, false, true,
                RenderType.CompositeState.builder()
                        .setShaderState(RenderStateShard.RENDERTYPE_EYES_SHADER)
                        .setTextureState(new RenderStateShard.TextureStateShard(t, false, false))
                        .setTransparencyState(RenderStateShard.ADDITIVE_TRANSPARENCY)
                        .setCullState(RenderStateShard.NO_CULL)
                        .setWriteMaskState(RenderStateShard.COLOR_WRITE)
                        .createCompositeState(false)));
    }

    /**
     * Raio ({@code FxBoltLayer}): o {@code RenderType.lightning()} do jogo (mesmo shader, {@code SRC_ALPHA, ONE},
     * desenhado no alvo do clima quando o gráfico é "fabuloso"), mas <b>sem escrever profundidade</b> e sem descarte
     * de face: o brilho largo não esconde o núcleo nem os outros raios, e a fita aparece dos dois lados.
     */
    static final RenderType BOLT = RenderType.create("oldstories_fx_bolt", DefaultVertexFormat.POSITION_COLOR,
            VertexFormat.Mode.QUADS, 1536, false, true,
            RenderType.CompositeState.builder()
                    .setShaderState(RenderStateShard.RENDERTYPE_LIGHTNING_SHADER)
                    .setTransparencyState(RenderStateShard.LIGHTNING_TRANSPARENCY)
                    .setWriteMaskState(RenderStateShard.COLOR_WRITE)
                    .setCullState(RenderStateShard.NO_CULL)
                    .setOutputState(RenderStateShard.WEATHER_TARGET)
                    .createCompositeState(false));

    private static final Map<ResourceLocation, RenderType> LIGHT_NO_DEPTH = new HashMap<>();

    /**
     * Luz grande ({@code FxLightLayer} com {@code "depth": false}): o shader dos olhos de aranha (textura × cor, sem
     * luz do mundo), soma {@code ONE, ONE}, <b>sem teste de profundidade</b>: o quadrado virado para a câmera não é
     * cortado pelo chão (a luz de um ponto no chão vira um círculo, não meio retângulo).
     */
    static RenderType lightNoDepth(ResourceLocation texture) {
        return LIGHT_NO_DEPTH.computeIfAbsent(texture, t -> RenderType.create("oldstories_fx_light",
                DefaultVertexFormat.NEW_ENTITY, VertexFormat.Mode.QUADS, 1536, false, true,
                RenderType.CompositeState.builder()
                        .setShaderState(RenderStateShard.RENDERTYPE_EYES_SHADER)
                        .setTextureState(new RenderStateShard.TextureStateShard(t, false, false))
                        .setTransparencyState(RenderStateShard.ADDITIVE_TRANSPARENCY)
                        .setCullState(RenderStateShard.NO_CULL)
                        .setDepthTestState(RenderStateShard.NO_DEPTH_TEST)
                        .setWriteMaskState(RenderStateShard.COLOR_WRITE)
                        .createCompositeState(false)));
    }

    /** Tipo de soma: fechado depois dos translúcidos ({@code FxClient.onRenderLevel}). */
    static boolean additive(RenderType type) {
        return type == BOLT || MESH_ADDITIVE.containsValue(type) || LIGHT_NO_DEPTH.containsValue(type);
    }

    static final ParticleRenderType ADDITIVE = new ParticleRenderType() {
        @Override
        public BufferBuilder begin(Tesselator tesselator, TextureManager textureManager) {
            RenderSystem.depthMask(false);
            RenderSystem.setShaderTexture(0, TextureAtlas.LOCATION_PARTICLES);
            RenderSystem.enableBlend();
            RenderSystem.blendFunc(GlStateManager.SourceFactor.SRC_ALPHA, GlStateManager.DestFactor.ONE);
            return tesselator.begin(VertexFormat.Mode.QUADS, DefaultVertexFormat.PARTICLE);
        }

        @Override
        public String toString() {
            return "OLDSTORIES_FX_ADDITIVE";
        }
    };
}
