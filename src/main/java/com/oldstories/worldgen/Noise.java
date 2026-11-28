package com.oldstories.worldgen;

/**
 * Ruído de gradiente 2D e 3D e fBm. Espelho exato de worldgen/osw/core/noise.py (a especificação):
 * mesmas constantes, mesmo hash de 64 bits, mesma ordem das contas em double.
 */
public final class Noise {
    private Noise() {}

    private static final long K1 = 0x9E3779B97F4A7C15L;
    private static final long K2 = 0xC2B2AE3D27D4EB4FL;
    private static final long K3 = 0x165667B19E3779F9L;
    private static final long M1 = 0xBF58476D1CE4E5B9L;
    private static final long M2 = 0x94D049BB133111EBL;

    /** Parâmetros de um fBm lidos do pacote (seed, comprimento de onda, oitavas, ganho). */
    public record Params(long seed, double wavelength, int octaves, double gain) {
        public static final Params NONE = new Params(0L, 1.0, 0, 0.5);

        public double sample(double x, double z) {
            return octaves <= 0 ? 0.0 : fbm(x, z, seed, wavelength, octaves, gain);
        }

        public double sample3(double x, double y, double z) {
            return octaves <= 0 ? 0.0 : fbm3(x, y, z, seed, wavelength, octaves, gain);
        }
    }

    public static long hash2(long ix, long iz, long seed) {
        long h = seed ^ (ix * K1) ^ (iz * K2);
        h = (h ^ (h >>> 30)) * M1;
        h = (h ^ (h >>> 27)) * M2;
        return h ^ (h >>> 31);
    }

    private static double gradDot(long ix, long iz, long seed, double dx, double dz) {
        long h = hash2(ix, iz, seed);
        double gx = (double) (h & 0xFFFFL) / 32768.0 - 1.0;
        double gz = (double) ((h >>> 16) & 0xFFFFL) / 32768.0 - 1.0;
        return gx * dx + gz * dz;
    }

    private static double fade(double t) {
        return t * t * t * (t * (t * 6.0 - 15.0) + 10.0);
    }

    public static double perlin(double x, double z, long seed) {
        double fx0 = Math.floor(x), fz0 = Math.floor(z);
        long ix = (long) fx0, iz = (long) fz0;
        double fx = x - fx0, fz = z - fz0;
        double n00 = gradDot(ix, iz, seed, fx, fz);
        double n10 = gradDot(ix + 1, iz, seed, fx - 1.0, fz);
        double n01 = gradDot(ix, iz + 1, seed, fx, fz - 1.0);
        double n11 = gradDot(ix + 1, iz + 1, seed, fx - 1.0, fz - 1.0);
        double u = fade(fx), v = fade(fz);
        double a = n00 + (n10 - n00) * u;
        double b = n01 + (n11 - n01) * u;
        return a + (b - a) * v;
    }

    public static double fbm(double x, double z, long seed, double wavelength, int octaves, double gain) {
        double f = 1.0 / wavelength;
        double total = 0.0, amp = 1.0, norm = 0.0;
        for (int o = 0; o < octaves; o++) {
            total = total + amp * perlin(x * f, z * f, seed + o);
            norm = norm + amp;
            amp = amp * gain;
            f = f * 2.0;
        }
        return total / norm;
    }

    // ------------------------------------------------------------------ 3D (cavernas)

    public static long hash3(long ix, long iy, long iz, long seed) {
        long h = seed ^ (ix * K1) ^ (iy * K3) ^ (iz * K2);
        h = (h ^ (h >>> 30)) * M1;
        h = (h ^ (h >>> 27)) * M2;
        return h ^ (h >>> 31);
    }

    private static double gradDot3(long ix, long iy, long iz, long seed, double dx, double dy, double dz) {
        long h = hash3(ix, iy, iz, seed);
        double gx = (double) (h & 0xFFFFL) / 32768.0 - 1.0;
        double gy = (double) ((h >>> 16) & 0xFFFFL) / 32768.0 - 1.0;
        double gz = (double) ((h >>> 32) & 0xFFFFL) / 32768.0 - 1.0;
        return gx * dx + gy * dy + gz * dz;
    }

    public static double perlin3(double x, double y, double z, long seed) {
        double fx0 = Math.floor(x), fy0 = Math.floor(y), fz0 = Math.floor(z);
        long ix = (long) fx0, iy = (long) fy0, iz = (long) fz0;
        double fx = x - fx0, fy = y - fy0, fz = z - fz0;
        double u = fade(fx), v = fade(fy), w = fade(fz);
        double lay0 = 0, lay1 = 0;
        for (int k = 0; k < 2; k++) {
            double oy = fy - k;
            double n00 = gradDot3(ix, iy + k, iz, seed, fx, oy, fz);
            double n10 = gradDot3(ix + 1, iy + k, iz, seed, fx - 1.0, oy, fz);
            double n01 = gradDot3(ix, iy + k, iz + 1, seed, fx, oy, fz - 1.0);
            double n11 = gradDot3(ix + 1, iy + k, iz + 1, seed, fx - 1.0, oy, fz - 1.0);
            double a = n00 + (n10 - n00) * u;
            double b = n01 + (n11 - n01) * u;
            double lay = a + (b - a) * w;
            if (k == 0) lay0 = lay;
            else lay1 = lay;
        }
        return lay0 + (lay1 - lay0) * v;
    }

    public static double fbm3(double x, double y, double z, long seed, double wavelength, int octaves, double gain) {
        double f = 1.0 / wavelength;
        double total = 0.0, amp = 1.0, norm = 0.0;
        for (int o = 0; o < octaves; o++) {
            total = total + amp * perlin3(x * f, y * f, z * f, seed + o);
            norm = norm + amp;
            amp = amp * gain;
            f = f * 2.0;
        }
        return total / norm;
    }
}
