package com.oldstories.fx.client;

import com.google.gson.JsonObject;
import com.oldstories.fx.FxRandom;

/**
 * Uma camada de um efeito V2 (docs/FORJA_EFEITOS_V2.md, 3.2): tem uma janela de tempo {@code from..to} (ticks,
 * inclusive) e recebe cada tick da instância. Camadas: {@code particle}, {@code sound} (passo 1), {@code decal}
 * (passo 5), {@code mesh} e {@code block_debris} (passo 6), {@code bolt}, {@code light}, {@code screen} e
 * {@code camera_shake} (passo 7), {@code ground_wave} (Tremor, migração), {@code ribbon} (Jato d'Água, migração), {@code blade} (rastro de lâmina, R5 do Campeão Caído). Camadas desenhadas por
 * nós (não pelo motor de partículas) também recebem {@link #render} a cada quadro.
 *
 * <p>Campos comuns no JSON: {@code type}, {@code name} (semente e mensagens; padrão "layer&lt;i&gt;"),
 * {@code from}, {@code to}, {@code essential} (nunca reduzida pela qualidade nem pelo teto de partículas).
 */
abstract class FxLayer {
    final String name;
    final long hash;
    final int from;
    final int to;
    final boolean essential;

    FxLayer(JsonObject json, int index) {
        this.name = FxJson.string(json, "name", "layer" + index);
        this.hash = FxRandom.hash(name);
        this.from = Math.max(0, FxJson.integer(json, "from", 0));
        this.to = Math.max(from, FxJson.integer(json, "to", from));
        this.essential = FxJson.bool(json, "essential", false);
    }

    /** Tempo normalizado da camada no tick {@code tick} (0 no {@code from}, 1 no {@code to}). */
    float progress(int tick) {
        return to > from ? (tick - from) / (float) (to - from) : 0F;
    }

    boolean active(int tick) {
        return tick >= from && tick <= to;
    }

    /** Ticks que a camada ainda pode mostrar algo depois do {@code to} (vida das partículas). */
    int tail() {
        return 0;
    }

    /** A camada usa os passos de quem anda dentro do efeito ({@link FxInstance#steps()}). */
    boolean usesSteps() {
        return false;
    }

    /** A camada desenha (recebe {@link #render} a cada quadro). */
    boolean drawn() {
        return false;
    }

    /** Um quadro: desenha no {@code ctx} (coordenadas relativas à câmera). */
    void render(FxInstance instance, FxRender ctx) {
    }

    /**
     * Tick {@code tick} do efeito. {@code late} é quantos ticks esse tick já passou (instância que começou
     * "adiantada", 3.1): partícula nasce envelhecida, som atrasado demais não toca.
     */
    abstract void tick(FxInstance instance, int tick, int late);

    static FxLayer parse(JsonObject json, int index, FxSprites.Resolver sprites) {
        String type = FxJson.string(json, "type", "");
        return switch (type) {
            case "particle" -> new FxParticleLayer(json, index, sprites);
            case "sound" -> new FxSoundLayer(json, index);
            case "decal" -> new FxDecalLayer(json, index);
            case "mesh" -> new FxMeshLayer(json, index);
            case "block_debris" -> new FxDebrisLayer(json, index);
            case "ground_wave" -> new FxGroundWaveLayer(json, index);
            case "bolt" -> new FxBoltLayer(json, index);
            case "light" -> new FxLightLayer(json, index);
            case "screen" -> new FxScreenLayer(json, index);
            case "hue_keep" -> new FxHueKeepLayer(json, index);
            case "camera_shake" -> new FxShakeLayer(json, index);
            case "ribbon" -> new FxRibbonLayer(json, index);
            case "sheet" -> new FxSheetLayer(json, index);
            case "blade" -> new FxBladeLayer(json, index);
            default -> throw new IllegalArgumentException("tipo de camada desconhecido: '" + type + "'");
        };
    }
}
