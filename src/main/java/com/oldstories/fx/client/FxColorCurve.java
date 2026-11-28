package com.oldstories.fx.client;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;

/**
 * Cor que muda com o tempo normalizado, interpolada em OKLab (a mesma conta de {@code art/forge/color.py}):
 * branco para azul passa por azul-claro, não por cinza.
 *
 * <pre>
 *   "#ffffff"
 *   [[0, "#ffffff"], [0.3, "#7fd8ff"], [1, "#1f3cff"]]
 *   {"points": [...], "ease": "smooth"}
 * </pre>
 * O resultado é RGB em 0..1 (sRGB, que é o que o vértice do jogo recebe).
 */
public final class FxColorCurve {
    public static final FxColorCurve WHITE = constant(1, 1, 1);

    private final float[] t;
    /** OKLab por ponto: L, a, b. */
    private final float[][] lab;
    private final boolean smooth;

    private FxColorCurve(float[] t, float[][] lab, boolean smooth) {
        this.t = t;
        this.lab = lab;
        this.smooth = smooth;
    }

    public static FxColorCurve constant(float r, float g, float b) {
        return new FxColorCurve(new float[] {0}, new float[][] {toLab(r, g, b)}, false);
    }

    /** Cor no tempo {@code time}, escrita em {@code out} (r, g, b em 0..1). */
    public void at(float time, float[] out) {
        float[] c;
        if (t.length == 1 || time <= t[0]) {
            c = lab[0];
        } else if (time >= t[t.length - 1]) {
            c = lab[t.length - 1];
        } else {
            int i = 1;
            while (t[i] < time) {
                i++;
            }
            float span = t[i] - t[i - 1];
            float f = span <= 0 ? 1 : (time - t[i - 1]) / span;
            if (smooth) {
                f = f * f * (3 - 2 * f);
            }
            float[] a = lab[i - 1];
            float[] b = lab[i];
            c = new float[] {a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f, a[2] + (b[2] - a[2]) * f};
        }
        fromLab(c, out);
    }

    public static FxColorCurve parse(JsonElement json, FxColorCurve fallback) {
        if (json == null || json.isJsonNull()) {
            return fallback;
        }
        if (json.isJsonPrimitive()) {
            float[] rgb = hex(json.getAsString());
            return constant(rgb[0], rgb[1], rgb[2]);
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
            throw new IllegalArgumentException("curva de cor sem pontos");
        }
        float[] t = new float[points.size()];
        float[][] lab = new float[points.size()][];
        for (int i = 0; i < points.size(); i++) {
            JsonArray p = points.get(i).getAsJsonArray();
            t[i] = Math.max(0, Math.min(1, p.get(0).getAsFloat()));
            float[] rgb = hex(p.get(1).getAsString());
            lab[i] = toLab(rgb[0], rgb[1], rgb[2]);
        }
        return new FxColorCurve(t, lab, smooth);
    }

    /** "#rrggbb" para RGB 0..1. */
    public static float[] hex(String text) {
        String s = text.startsWith("#") ? text.substring(1) : text;
        if (s.length() != 6) {
            throw new IllegalArgumentException("cor inválida: " + text);
        }
        int v = Integer.parseInt(s, 16);
        return new float[] {((v >> 16) & 255) / 255F, ((v >> 8) & 255) / 255F, (v & 255) / 255F};
    }

    // ------------------------------------------------------------------ OKLab (Björn Ottosson)

    private static float toLinear(float c) {
        return c <= 0.04045F ? c / 12.92F : (float) Math.pow((c + 0.055) / 1.055, 2.4);
    }

    private static float toSrgb(float c) {
        float v = c <= 0.0031308F ? 12.92F * c : (float) (1.055 * Math.pow(c, 1 / 2.4) - 0.055);
        return Math.max(0, Math.min(1, v));
    }

    static float[] toLab(float r8, float g8, float b8) {
        float r = toLinear(r8);
        float g = toLinear(g8);
        float b = toLinear(b8);
        double l = Math.cbrt(0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b);
        double m = Math.cbrt(0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b);
        double s = Math.cbrt(0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b);
        return new float[] {
                (float) (0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s),
                (float) (1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s),
                (float) (0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s)};
    }

    static void fromLab(float[] lab, float[] out) {
        double l = lab[0] + 0.3963377774 * lab[1] + 0.2158037573 * lab[2];
        double m = lab[0] - 0.1055613458 * lab[1] - 0.0638541728 * lab[2];
        double s = lab[0] - 0.0894841775 * lab[1] - 1.2914855480 * lab[2];
        l = l * l * l;
        m = m * m * m;
        s = s * s * s;
        out[0] = toSrgb((float) (4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s));
        out[1] = toSrgb((float) (-1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s));
        out[2] = toSrgb((float) (-0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s));
    }
}
