package com.oldstories.worldgen;

/**
 * Altura do terreno numa coluna. Espelho exato de worldgen/osw/core/heightmodel.py (a especificação):
 * mesmas etapas, mesma ordem, mesmas fórmulas. O comando /oldstories wg check compara com golden.json.
 *
 * h = altura do primeiro bloco de ar acima do chão; o bloco y é sólido se y &lt; h - 0.5.
 */
public final class TerrainModel {
    private TerrainModel() {}

    public static final double RIVER_BANK = 6.0;
    public static final double ROAD_SHOULDER = 4.0;
    /** O fundo do abismo fica em min_y - 16: nenhum bloco sólido na coluna. */
    public static final double ABYSS_BELOW = 16.0;

    public static double baseHeight(WorldData d, int x, int z) {
        double cx = x + 0.5, cz = z + 0.5;
        double gx = (cx - d.minX) / d.rasterScale;
        double gz = (cz - d.minZ) / d.rasterScale;
        int ix = (int) Math.floor(gx), iz = (int) Math.floor(gz);
        double tx = gx - ix, tz = gz - iz;
        double[] rows = new double[4];
        for (int k = 0; k < 4; k++) {
            int zz = iz + k - 1;
            rows[k] = Geom.catmullRom(d.rasterHeight(ix - 1, zz), d.rasterHeight(ix, zz),
                    d.rasterHeight(ix + 1, zz), d.rasterHeight(ix + 2, zz), tx);
        }
        return Geom.catmullRom(rows[0], rows[1], rows[2], rows[3], tz);
    }

    /** Amplitude do ruído fino em (cx, cz): bilinear do raster de detalhe (pixel no canto), em blocos. */
    public static double detailAmp(WorldData d, double cx, double cz) {
        double gx = (cx - d.minX) / d.rasterScale;
        double gz = (cz - d.minZ) / d.rasterScale;
        double fx0 = Math.floor(gx), fz0 = Math.floor(gz);
        int ix = (int) fx0, iz = (int) fz0;
        double tx = gx - fx0, tz = gz - fz0;
        double a00 = d.detailRaw(ix, iz), a10 = d.detailRaw(ix + 1, iz);
        double a01 = d.detailRaw(ix, iz + 1), a11 = d.detailRaw(ix + 1, iz + 1);
        double a = a00 + (a10 - a00) * tx;
        double b = a01 + (a11 - a01) * tx;
        return (a + (b - a) * tz) / d.detailScale;
    }

    public static double height(WorldData d, int x, int z) {
        if (!d.present) return d.seaLevel - 8;
        double cx = x + 0.5, cz = z + 0.5;
        double h = baseHeight(d, x, z);

        // 2. ruído fino
        if (d.detail.octaves() > 0) {
            double amp = detailAmp(d, cx, cz);
            if (amp != 0.0) h = h + amp * d.detail.sample(cx, cz);
        }

        RegionVectors rv = d.region(x, z);
        if (rv.isEmpty()) return h;
        double[] out = new double[3];

        // 3. patches
        for (String pid : rv.patches()) {
            WorldData.Patch p = d.patch(pid);
            if (p == null) continue;
            int lx = x - p.x0(), lz = z - p.z0();
            if (lx < 0 || lx >= p.w() || lz < 0 || lz >= p.d()) continue;
            int i = lz * p.w() + lx;
            double ph = (double) (p.heights()[i] & 0xFFFF) / d.heightScale + d.minY;
            double a = (p.alpha()[i] & 0xFF) / 255.0;
            h = h + (ph - h) * a;
        }

        // 3b. abismos (W7): despenca até abaixo do fundo do mundo em `edge` blocos
        for (RegionVectors.Abyss a : rv.abysses()) {
            if (!a.inBox(cx, cz) || !Geom.pointInPolygon(cx, cz, a.xs(), a.zs())) continue;
            double e = Geom.polygonEdgeDist(cx, cz, a.xs(), a.zs());
            double t = Geom.smoothstep(e / a.edge());
            h = h + ((d.minY - ABYSS_BELOW) - h) * t;
        }

        // 4. lagos
        for (RegionVectors.Lake l : rv.lakes()) {
            if (cx < l.minX() || cx > l.maxX() || cz < l.minZ() || cz > l.maxZ()) continue;
            if (!Geom.pointInPolygon(cx, cz, l.xs(), l.zs())) continue;
            double e = Geom.polygonEdgeDist(cx, cz, l.xs(), l.zs());
            double dep = Math.min(l.depth(), 1.0 + e / 2.0);
            h = Math.min(h, l.level() - dep + 1.0);
        }

        // 5. rios
        for (RegionVectors.River r : rv.rivers()) {
            Geom.polylineNearest(cx, cz, r.xs(), r.zs(), out);
            double dist = out[0];
            double level = r.levels()[(int) out[2]];
            double hw = r.width() / 2.0;
            if (dist < hw) {
                double q = dist / hw;
                h = Math.min(h, level - r.depth() * (1.0 - q * q) + 1.0);
            } else if (dist < hw + RIVER_BANK) {
                h = Math.min(h, level + (dist - hw) + 1.0);
            }
        }

        // 6. pads
        for (RegionVectors.Pad p : rv.pads()) {
            double dx = Math.max(Math.max(p.x0() - cx, 0.0), cx - (p.x1() + 1));
            double dz = Math.max(Math.max(p.z0() - cz, 0.0), cz - (p.z1() + 1));
            double dd = Math.hypot(dx, dz);
            double target = p.y() + 1.0;
            double t = dd <= 0.0 ? 1.0 : Geom.smoothstep(1.0 - dd / Math.max(p.blend(), 1e-9));
            h = h + (target - h) * t;
        }

        // 7. estradas (ponte e túnel não mexem no terreno)
        double[] seg = new double[2];
        for (RegionVectors.Road r : rv.roads()) {
            double hw = r.width() / 2.0;
            for (int i = 0; i < r.xs().length - 1; i++) {
                if (r.kinds()[i] != RegionVectors.GROUND) continue;
                Geom.segDist(cx, cz, r.xs()[i], r.zs()[i], r.xs()[i + 1], r.zs()[i + 1], seg);
                double dist = seg[0];
                if (!(dist < hw + ROAD_SHOULDER)) continue;
                double y = r.ys()[i] + (r.ys()[i + 1] - r.ys()[i]) * seg[1];
                double ry = Math.floor(y + 0.5) + 1.0;
                double blend = dist <= hw ? 1.0 : Geom.smoothstep(1.0 - (dist - hw) / ROAD_SHOULDER);
                h = h + (ry - h) * blend;
            }
        }
        return h;
    }
}
