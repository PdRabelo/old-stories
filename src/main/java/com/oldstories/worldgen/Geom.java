package com.oldstories.worldgen;

/** Mesmas fórmulas de worldgen/osw/core/geom.py, na mesma ordem de operações. */
public final class Geom {
    private Geom() {}

    public static double smoothstep(double t) {
        t = Math.max(0.0, Math.min(1.0, t));
        return t * t * (3.0 - 2.0 * t);
    }

    public static double catmullRom(double p0, double p1, double p2, double p3, double t) {
        return 0.5 * ((2.0 * p1) + (-p0 + p2) * t + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t * t
                + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t * t * t);
    }

    /** Distância do ponto ao segmento AB; out[0] = distância, out[1] = t da projeção (0..1). */
    public static void segDist(double px, double pz, double ax, double az, double bx, double bz, double[] out) {
        double dx = bx - ax, dz = bz - az;
        double ll = dx * dx + dz * dz;
        double t = ll == 0 ? 0.0 : Math.max(0.0, Math.min(1.0, ((px - ax) * dx + (pz - az) * dz) / ll));
        double qx = ax + t * dx, qz = az + t * dz;
        out[0] = Math.hypot(px - qx, pz - qz);
        out[1] = t;
    }

    /**
     * Segmento mais próximo da polilinha. out[0] = distância, out[1] = t, out[2] = índice do segmento.
     * Empate: vence o primeiro (igual ao Python).
     */
    public static void polylineNearest(double px, double pz, double[] xs, double[] zs, double[] out) {
        double best = Double.POSITIVE_INFINITY, bestT = 0;
        int seg = 0;
        double[] tmp = new double[2];
        for (int i = 0; i < xs.length - 1; i++) {
            segDist(px, pz, xs[i], zs[i], xs[i + 1], zs[i + 1], tmp);
            if (tmp[0] < best) {
                best = tmp[0];
                bestT = tmp[1];
                seg = i;
            }
        }
        out[0] = best;
        out[1] = bestT;
        out[2] = seg;
    }

    public static boolean pointInPolygon(double px, double pz, double[] xs, double[] zs) {
        boolean inside = false;
        int n = xs.length;
        for (int i = 0; i < n; i++) {
            double x1 = xs[i], z1 = zs[i];
            double x2 = xs[(i + 1) % n], z2 = zs[(i + 1) % n];
            if (z1 == z2) continue;
            boolean cond = (z1 > pz) != (z2 > pz);
            double xcross = x1 + (pz - z1) * (x2 - x1) / (z2 - z1);
            if (cond && px < xcross) inside = !inside;
        }
        return inside;
    }

    public static double polygonEdgeDist(double px, double pz, double[] xs, double[] zs) {
        double best = Double.POSITIVE_INFINITY;
        double[] tmp = new double[2];
        int n = xs.length;
        for (int i = 0; i < n; i++) {
            segDist(px, pz, xs[i], zs[i], xs[(i + 1) % n], zs[(i + 1) % n], tmp);
            best = Math.min(best, tmp[0]);
        }
        return best;
    }
}
