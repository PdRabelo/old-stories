package com.oldstories.fx.client;

import javax.annotation.Nullable;

import com.google.gson.JsonObject;

import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.Mth;
import net.minecraft.world.phys.Vec3;

/**
 * Camada {@code screen}: sobreposição na tela de quem está perto (docs/FORJA_EFEITOS_V2.md, 3.2 e seção 7). Clarão
 * que toma a tela, tela tingida, vinheta. Desenhada como camada de GUI ({@link FxClient#renderScreen}), sem
 * pós-processamento: funciona igual com e sem shaders.
 *
 * <pre>
 * {"type": "screen", "name": "clarao_tela", "from": 0, "to": 10, "flash": true,
 *  "color": [[0, "#ffffff"], [1, "#ffb060"]], "alpha": [[0, 0.85], [1, 0]],
 *  "vignette": 0.4,                        parte do alfa que vai só nas bordas (0 = tela inteira por igual)
 *  "texture": "oldstories:screen_vignette",  textures/fx/&lt;nome&gt;.png esticada na tela (a vinheta); sem ela,
 *                                          a vinheta vira tela inteira
 *  "range": [8, 22],                       distância da câmera à origem (blocos × escala): cheio até o primeiro,
 *                                          some no segundo
 *  "own_only": true}                       só na tela de quem carrega o efeito (preso a ele, ou dele), em primeira ou
 *                                          terceira pessoa; a distância não conta
 * </pre>
 *
 * <p>{@code flash: true} marca clarão: a opção "reduzir clarões" ({@link FxSettings#reduceFlashes}) corta a camada.
 */
final class FxScreenLayer extends FxLayer {
    final FxColorCurve color;
    final FxCurve alpha;
    final float vignette;
    @Nullable final ResourceLocation texture;
    final float near;
    final float far;
    final boolean flash;
    final boolean ownOnly;

    FxScreenLayer(JsonObject json, int index) {
        super(json, index);
        this.color = FxColorCurve.parse(json.get("color"), FxColorCurve.WHITE);
        this.alpha = FxCurve.parse(json.get("alpha"), FxCurve.ONE);
        this.vignette = Mth.clamp(FxJson.number(json, "vignette", 0), 0F, 1F);
        String tex = FxJson.string(json, "texture", "");
        this.texture = tex.isEmpty() ? null
                : ResourceLocation.parse(tex).withPath(path -> "textures/fx/" + path + ".png");
        float[] range = FxJson.range(json, "range", 0);
        if (!json.has("range")) {
            range = new float[] {8, 22};
        }
        this.near = Math.max(0, range[0]);
        this.far = Math.max(near + 0.01F, range[1]);
        this.flash = FxJson.bool(json, "flash", false);
        this.ownOnly = FxJson.bool(json, "own_only", false);
    }

    @Override
    void tick(FxInstance instance, int tick, int late) {
    }

    /** Alfa na tela agora (com a distância e a opção de clarão), e a cor em {@code rgb}. */
    float alpha(FxInstance instance, float partialTick, Vec3 camera, float[] rgb) {
        if (flash && FxSettings.reduceFlashes || ownOnly && !instance.ownBody()) {
            return 0;
        }
        float tick = instance.renderTick(partialTick);
        if (tick < from || tick > to + 1) {
            return 0;
        }
        float t = Mth.clamp(to > from ? (tick - from) / (to - from) : 0F, 0F, 1F);
        double d = camera.distanceTo(instance.renderOrigin(partialTick));
        float s = instance.scale;
        float fall = ownOnly ? 1F : (float) Mth.clamp((far * s - d) / ((far - near) * s), 0, 1);
        float a = Mth.clamp(alpha.at(t), 0F, 1F) * fall;
        color.at(t, rgb);
        return a;
    }
}
