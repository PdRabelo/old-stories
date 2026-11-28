package com.oldstories.fx.client;

import com.oldstories.fx.FxRandom;

/**
 * Ruído de valor 3D, suave e determinístico (para a turbulência das partículas). Pontos da grade sorteados por
 * hash de (semente, x, y, z); entre eles, interpolação com smoothstep. Saída em [-1, 1].
 */
final class FxNoise {
    private FxNoise() {}

    static double sample(long seed, double x, double y, double z) {
        int x0 = (int) Math.floor(x);
        int y0 = (int) Math.floor(y);
        int z0 = (int) Math.floor(z);
        double fx = smooth(x - x0);
        double fy = smooth(y - y0);
        double fz = smooth(z - z0);
        double c000 = lattice(seed, x0, y0, z0);
        double c100 = lattice(seed, x0 + 1, y0, z0);
        double c010 = lattice(seed, x0, y0 + 1, z0);
        double c110 = lattice(seed, x0 + 1, y0 + 1, z0);
        double c001 = lattice(seed, x0, y0, z0 + 1);
        double c101 = lattice(seed, x0 + 1, y0, z0 + 1);
        double c011 = lattice(seed, x0, y0 + 1, z0 + 1);
        double c111 = lattice(seed, x0 + 1, y0 + 1, z0 + 1);
        double x00 = c000 + (c100 - c000) * fx;
        double x10 = c010 + (c110 - c010) * fx;
        double x01 = c001 + (c101 - c001) * fx;
        double x11 = c011 + (c111 - c011) * fx;
        double y0v = x00 + (x10 - x00) * fy;
        double y1v = x01 + (x11 - x01) * fy;
        return y0v + (y1v - y0v) * fz;
    }

    private static double smooth(double f) {
        return f * f * (3 - 2 * f);
    }

    private static double lattice(long seed, int x, int y, int z) {
        long h = FxRandom.mix(seed ^ FxRandom.mix(x ^ FxRandom.mix(y ^ FxRandom.mix(z))));
        return ((h >>> 11) * 0x1.0p-53) * 2 - 1;
    }
}
