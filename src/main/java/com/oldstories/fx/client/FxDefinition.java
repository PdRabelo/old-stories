package com.oldstories.fx.client;

import java.util.ArrayList;
import java.util.List;

import com.google.gson.JsonArray;
import com.google.gson.JsonObject;

import net.minecraft.resources.ResourceLocation;

/**
 * Um efeito V2, lido de {@code assets/<ns>/fx/<id>.json} (recurso do cliente: F3+T ou {@code /osfx reload}).
 * Quem escreve é a forja ({@code art/forge/fx/v2}, passo 2); aqui não se escreve efeito à mão.
 *
 * <pre>
 * {
 *   "name": "Teste V2",
 *   "radius": 1.5,        raio de projeto: o raio pedido na hora de tocar escala as formas (raio / radius)
 *   "length": 40,         opcional: duração do relógio do efeito; padrão = maior "to" das camadas + 1
 *   "sustain": [20, 40],  opcional: trecho que se repete enquanto o efeito é "segurado" (zona viva: furacão,
 *                         lamaçal). Ticks 20..39 em laço; quando a zona some, o efeito segue do 40 (saída) ao fim.
 *                         A cada volta as partículas sorteiam de novo (semente da volta), então não se repetem.
 *   "hold": 60,           opcional: por quantos ticks o /osfx play e a prévia da forja seguram o trecho
 *                         (padrão: duas voltas)
 *   "steps": {"stride": 0.8, "reach": 1.0},
 *                         opcional, para camadas que usam passos (FxInstance): passada em blocos (de quem tem
 *                         0,6 de largura; maior para os largos) e alcance em raios do efeito
 *   "turn": true,         opcional, preso a uma entidade: a frente é a do corpo dela, quadro a quadro (o manto fica nas
 *                         costas). Padrão: a frente do momento em que nasceu
 *   "bone_at": 0.65,      opcional, preso a um osso: onde fica a origem, do pivô (0) ao ponto pedido (1, o padrão). A
 *                         camada blade não muda: ela vai sempre do pivô ao ponto
 *   "layers": [ {...}, {...} ]
 * }
 * </pre>
 *
 * Camadas: {@link FxParticleLayer}, {@link FxSoundLayer}, {@link FxDecalLayer}, {@link FxMeshLayer},
 * {@link FxDebrisLayer}, {@link FxBoltLayer}, {@link FxLightLayer}, {@link FxScreenLayer}, {@link FxShakeLayer}.
 */
final class FxDefinition {
    final ResourceLocation id;
    final String name;
    final float radius;
    /** Ticks em que as camadas recebem o relógio (0 .. length-1). */
    final int length;
    /** Ticks a mais em que algo ainda pode estar visível (vida das partículas). */
    final int tail;
    /** Ticks a mais em que a instância continua viva para camadas desenhadas por ela (destroços no ar). */
    final int drawnTail;
    final List<FxLayer> layers;
    /** Trecho de sustentação [sustainFrom, sustainTo) ou -1 sem trecho. */
    final int sustainFrom;
    final int sustainTo;
    /** Ticks de sustentação no /osfx play. */
    final int hold;
    /** Alguma camada usa passos; passada e alcance (em raios do efeito). */
    final boolean usesSteps;
    final float stepStride;
    final float stepReach;

    /** A frente acompanha o corpo da entidade seguida. */
    final boolean turn;
    /** Fração do caminho do pivô ao ponto do osso em que fica a origem. */
    final float boneAt;

    boolean sustains() {
        return sustainFrom >= 0;
    }

    FxDefinition(ResourceLocation id, JsonObject json, FxSprites.Resolver sprites) {
        this.id = id;
        this.name = FxJson.string(json, "name", id.toString());
        this.radius = Math.max(0.01F, FxJson.number(json, "radius", 1));
        this.turn = FxJson.bool(json, "turn", false);
        this.boneAt = Math.max(0F, FxJson.number(json, "bone_at", 1F));
        JsonArray array = json.getAsJsonArray("layers");
        if (array == null || array.isEmpty()) {
            throw new IllegalArgumentException("efeito sem camadas");
        }
        List<FxLayer> parsed = new ArrayList<>();
        for (int i = 0; i < array.size(); i++) {
            try {
                parsed.add(FxLayer.parse(array.get(i).getAsJsonObject(), i, sprites));
            } catch (RuntimeException e) {
                throw new IllegalArgumentException("camada " + i + ": " + e.getMessage(), e);
            }
        }
        this.layers = List.copyOf(parsed);
        int last = layers.stream().mapToInt(layer -> layer.to).max().orElse(0);
        this.length = Math.max(last + 1, FxJson.integer(json, "length", 0));
        this.tail = layers.stream().mapToInt(FxLayer::tail).max().orElse(0);
        this.drawnTail = layers.stream().filter(FxLayer::drawn).mapToInt(FxLayer::tail).max().orElse(0);
        JsonArray sustain = json.getAsJsonArray("sustain");
        if (sustain != null) {
            if (sustain.size() != 2) {
                throw new IllegalArgumentException("\"sustain\" precisa de [de, até]");
            }
            int a = sustain.get(0).getAsInt();
            int b = sustain.get(1).getAsInt();
            if (a < 0 || b <= a || b > length) {
                throw new IllegalArgumentException("\"sustain\" fora do efeito: [" + a + ", " + b + "], length " + length);
            }
            this.sustainFrom = a;
            this.sustainTo = b;
        } else {
            this.sustainFrom = -1;
            this.sustainTo = -1;
        }
        this.hold = Math.max(0, FxJson.integer(json, "hold", sustainFrom >= 0 ? 2 * (sustainTo - sustainFrom) : 0));
        this.usesSteps = layers.stream().anyMatch(FxLayer::usesSteps);
        JsonObject steps = FxJson.object(json, "steps");
        this.stepStride = Math.max(0.2F, steps == null ? 0.8F : FxJson.number(steps, "stride", 0.8F));
        this.stepReach = Math.max(0.05F, steps == null ? 1F : FxJson.number(steps, "reach", 1F));
    }
}
