package com.oldstories.spell;

import java.util.ArrayList;
import java.util.List;

import com.mojang.serialization.Codec;
import com.mojang.serialization.DataResult;

/**
 * Curva de comportamento no servidor (força do puxão pela distância ao centro, por exemplo): pontos
 * {@code [x, valor]} com x de 0 a 1, interpolação linear, constante fora dos extremos. Um número solto é uma curva
 * constante.
 * <pre>"strength": [[0, 0.30], [0.6, 0.12], [1, 0.0]]     ou     "strength": 0.2</pre>
 */
public record Curve(float[] xs, float[] ys) {

    public static final Curve ZERO = constant(0F);

    private static final Codec<Curve> POINTS = Codec.FLOAT.listOf().listOf().comapFlatMap(Curve::fromPoints,
            Curve::toPoints);

    public static final Codec<Curve> CODEC = Codec.withAlternative(POINTS,
            Codec.FLOAT.xmap(Curve::constant, curve -> curve.ys[0]));

    public static Curve constant(float value) {
        return new Curve(new float[] {0F}, new float[] {value});
    }

    private static DataResult<Curve> fromPoints(List<List<Float>> points) {
        if (points.isEmpty()) {
            return DataResult.error(() -> "curva vazia");
        }
        float[] xs = new float[points.size()];
        float[] ys = new float[points.size()];
        for (int i = 0; i < points.size(); i++) {
            List<Float> p = points.get(i);
            if (p.size() != 2) {
                return DataResult.error(() -> "ponto de curva precisa de [x, valor]: " + p);
            }
            xs[i] = p.get(0);
            ys[i] = p.get(1);
            if (i > 0 && xs[i] < xs[i - 1]) {
                return DataResult.error(() -> "pontos da curva fora de ordem: " + points);
            }
        }
        return DataResult.success(new Curve(xs, ys));
    }

    private List<List<Float>> toPoints() {
        List<List<Float>> out = new ArrayList<>();
        for (int i = 0; i < xs.length; i++) {
            out.add(List.of(xs[i], ys[i]));
        }
        return out;
    }

    public float at(float x) {
        int last = xs.length - 1;
        if (x <= xs[0]) {
            return ys[0];
        }
        if (x >= xs[last]) {
            return ys[last];
        }
        for (int i = 1; i <= last; i++) {
            if (x <= xs[i]) {
                float span = xs[i] - xs[i - 1];
                float t = span <= 0 ? 1F : (x - xs[i - 1]) / span;
                return ys[i - 1] + (ys[i] - ys[i - 1]) * t;
            }
        }
        return ys[last];
    }
}
