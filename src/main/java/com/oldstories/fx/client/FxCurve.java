package com.oldstories.fx.client;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;

/**
 * Valor que muda com o tempo normalizado (0 = começo, 1 = fim) de uma camada ou de uma partícula.
 *
 * <p>No JSON, três formas:
 * <pre>
 *   0.25                                       constante
 *   [[0, 0], [0.2, 1], [1, 0]]                 pontos (t, valor), interpolação linear
 *   {"points": [[0, 0], [1, 1]], "ease": "smooth"}   interpolação suave (smoothstep entre pontos)
 * </pre>
 * Antes do primeiro ponto vale o primeiro; depois do último, o último. A forja (passo 2) gera as curvas e o
 * QA dela reclama de {@code t} fora de 0..1; aqui só se limita.
 */
public final class FxCurve {
    public static final FxCurve ZERO = constant(0);
    public static final FxCurve ONE = constant(1);

    private final float[] t;
    private final float[] v;
    private final boolean smooth;

    private FxCurve(float[] t, float[] v, boolean smooth) {
        this.t = t;
        this.v = v;
        this.smooth = smooth;
    }

    public static FxCurve constant(float value) {
        return new FxCurve(new float[] {0}, new float[] {value}, false);
    }

    public boolean isConstant() {
        return t.length == 1;
    }

    public float at(float time) {
        if (t.length == 1 || time <= t[0]) {
            return v[0];
        }
        int last = t.length - 1;
        if (time >= t[last]) {
            return v[last];
        }
        int i = 1;
        while (t[i] < time) {
            i++;
        }
        float span = t[i] - t[i - 1];
        float f = span <= 0 ? 1 : (time - t[i - 1]) / span;
        if (smooth) {
            f = f * f * (3 - 2 * f);
        }
        return v[i - 1] + (v[i] - v[i - 1]) * f;
    }

    /** Maior valor da curva (para orçamento e caixa de desenho). */
    public float max() {
        float m = v[0];
        for (float x : v) {
            m = Math.max(m, x);
        }
        return m;
    }

    /** Lê uma curva; {@code fallback} quando o campo não existe. Erro de formato vira exceção com a causa. */
    public static FxCurve parse(JsonElement json, FxCurve fallback) {
        if (json == null || json.isJsonNull()) {
            return fallback;
        }
        if (json.isJsonPrimitive()) {
            return constant(json.getAsFloat());
        }
        boolean smooth = false;
        JsonArray points;
        if (json.isJsonObject()) {
            JsonObject obj = json.getAsJsonObject();
            smooth = "smooth".equals(FxJson.string(obj, "ease", "linear"));
            points = obj.getAsJsonArray("points");
        } else {
            points = json.getAsJsonArray();
        }
        if (points == null || points.isEmpty()) {
            throw new IllegalArgumentException("curva sem pontos");
        }
        float[] t = new float[points.size()];
        float[] v = new float[points.size()];
        for (int i = 0; i < points.size(); i++) {
            JsonArray p = points.get(i).getAsJsonArray();
            t[i] = Math.max(0, Math.min(1, p.get(0).getAsFloat()));
            v[i] = p.get(1).getAsFloat();
            if (i > 0 && t[i] < t[i - 1]) {
                throw new IllegalArgumentException("curva com tempo voltando (ponto " + i + ")");
            }
        }
        return new FxCurve(t, v, smooth);
    }
}
