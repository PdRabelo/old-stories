package com.oldstories.fx.client;

import com.google.gson.JsonObject;

import net.minecraft.util.Mth;
import net.minecraft.world.phys.Vec3;

/**
 * Camada {@code camera_shake}: tremor de câmera (docs/FORJA_EFEITOS_V2.md, 3.2; decisão 12). Somado de todas as
 * instâncias em {@link FxClient#onCameraAngles} ({@code ViewportEvent.ComputeCameraAngles}): ruído suave em
 * guinada, inclinação e rolagem, multiplicado pela opção "tremor de câmera" ({@link FxSettings#shake}).
 *
 * <pre>
 * {"type": "camera_shake", "name": "tremor", "from": 0, "to": 79,
 *  "intensity": [[0, 2.5], [0.1, 0.6], [1, 0.4]],   graus, no tempo da camada
 *  "pulse": {"every": 8, "decay": 2.5, "floor": 0.3},   opcional: pulsos (sobe a cada "every" ticks e cai com
 *                                                   meia-vida ~"decay"; "floor" = o que sobra entre pulsos)
 *  "range": [6, 24],                                distância da câmera à origem (blocos × escala): cheio até o
 *                                                   primeiro, some no segundo
 *  "freq": 7, "roll": 0.4}                          rapidez do tremor (Hz) e quanto vai para a rolagem
 * </pre>
 */
final class FxShakeLayer extends FxLayer {
    final FxCurve intensity;
    final int pulseEvery;
    final float pulseDecay;
    final float pulseFloor;
    final float near;
    final float far;
    final float freq;
    final float roll;

    FxShakeLayer(JsonObject json, int index) {
        super(json, index);
        this.intensity = FxCurve.parse(json.get("intensity"), FxCurve.ONE);
        JsonObject pulse = FxJson.object(json, "pulse");
        this.pulseEvery = pulse == null ? 0 : Math.max(1, FxJson.integer(pulse, "every", 8));
        this.pulseDecay = pulse == null ? 1F : Math.max(0.1F, FxJson.number(pulse, "decay", 2.5F));
        this.pulseFloor = pulse == null ? 1F : Mth.clamp(FxJson.number(pulse, "floor", 0.3F), 0F, 1F);
        float[] range = json.has("range") ? FxJson.range(json, "range", 0) : new float[] {6, 24};
        this.near = Math.max(0, range[0]);
        this.far = Math.max(near + 0.01F, range[1]);
        this.freq = Math.max(0.1F, FxJson.number(json, "freq", 7));
        this.roll = Mth.clamp(FxJson.number(json, "roll", 0.4F), 0F, 2F);
    }

    @Override
    void tick(FxInstance instance, int tick, int late) {
    }

    /** Graus de tremor agora para a câmera em {@code camera} (antes da opção do cliente). */
    float amount(FxInstance instance, float partialTick, Vec3 camera) {
        float tick = instance.renderTick(partialTick);
        if (tick < from || tick > to + 1) {
            return 0;
        }
        float t = Mth.clamp(to > from ? (tick - from) / (to - from) : 0F, 0F, 1F);
        float a = Math.max(0, intensity.at(t));
        if (pulseEvery > 0) {
            float phase = ((tick - from) % pulseEvery + pulseEvery) % pulseEvery;
            a *= pulseFloor + (1 - pulseFloor) * (float) Math.exp(-phase / pulseDecay);
        }
        double d = camera.distanceTo(instance.renderOrigin(partialTick));
        float s = instance.scale;
        return a * (float) Mth.clamp((far * s - d) / ((far - near) * s), 0, 1);
    }
}
