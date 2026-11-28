package com.oldstories.worldgen;

/**
 * Vão abaixo da superfície: câmaras, túneis e cavernas naturais. Espelho exato de
 * worldgen/osw/core/cavemodel.py (a especificação): mesmas contas, mesma ordem. O comando
 * /oldstories wg check confere com golden_caves.json.
 *
 * O bloco (x, y, z) que a superfície deixa sólido (y &lt; h - 0.5) vira ar se:
 *   câmara   coluna dentro da elipse, y &gt; floor e fundo &lt; y+.5 &lt; teto (teto com relevo de ruído 2D)
 *   túnel    distância ao eixo &lt; w/2, y &gt; piso e (y - piso) - 0.5 &lt; arco (centro do bloco abaixo do arco)
 *   caverna  intensidade do raster &gt; 0, entre min_y e h - roof: queijo (fbm3 &gt; limiar) ou espaguete
 *            (a² + b² &lt; r²), com a força caindo nas pontas da faixa (fade)
 * O que não depende de y é calculado uma vez por coluna (Column).
 */
public final class CaveModel {
    private CaveModel() {}

    /** Vão de uma coluna. Reaproveitável: fill() limpa e recalcula. */
    public static final class Column {
        public double h;
        public double cx, cz;
        public double intensity;
        /** Câmaras: fundo, teto, piso. */
        int chambers;
        double[] chBottom = new double[4], chTop = new double[4], chFloor = new double[4];
        /** Túneis: piso, arco. */
        int tunnels;
        double[] tuFloor = new double[4], tuArch = new double[4];
        /** Menor y que pode ser vão nesta coluna (Integer.MAX_VALUE = nenhum). */
        public int minY;

        public boolean any() {
            return chambers > 0 || tunnels > 0 || intensity > 0.0;
        }

        private void addChamber(double bottom, double top, double floor) {
            if (chambers == chBottom.length) {
                chBottom = java.util.Arrays.copyOf(chBottom, chambers * 2);
                chTop = java.util.Arrays.copyOf(chTop, chambers * 2);
                chFloor = java.util.Arrays.copyOf(chFloor, chambers * 2);
            }
            chBottom[chambers] = bottom;
            chTop[chambers] = top;
            chFloor[chambers] = floor;
            chambers++;
        }

        private void addTunnel(double floor, double arch) {
            if (tunnels == tuFloor.length) {
                tuFloor = java.util.Arrays.copyOf(tuFloor, tunnels * 2);
                tuArch = java.util.Arrays.copyOf(tuArch, tunnels * 2);
            }
            tuFloor[tunnels] = floor;
            tuArch[tunnels] = arch;
            tunnels++;
        }
    }

    /** Intensidade de caverna (0..1) em (cx, cz): bilinear do raster (pixel no canto) / 255. */
    public static double intensity(WorldData d, double cx, double cz) {
        if (d.caves == null) return 0.0;
        double gx = (cx - d.minX) / d.rasterScale;
        double gz = (cz - d.minZ) / d.rasterScale;
        double fx0 = Math.floor(gx), fz0 = Math.floor(gz);
        int ix = (int) fx0, iz = (int) fz0;
        double tx = gx - fx0, tz = gz - fz0;
        double a00 = d.caveRaw(ix, iz), a10 = d.caveRaw(ix + 1, iz);
        double a01 = d.caveRaw(ix, iz + 1), a11 = d.caveRaw(ix + 1, iz + 1);
        double a = a00 + (a10 - a00) * tx;
        double b = a01 + (a11 - a01) * tx;
        return (a + (b - a) * tz) / 255.0;
    }

    /** Preenche col com o vão da coluna (x, z); h = altura da superfície (TerrainModel.height). */
    public static void fill(WorldData d, int x, int z, double h, Column col) {
        col.h = h;
        double cx = x + 0.5, cz = z + 0.5;
        col.cx = cx;
        col.cz = cz;
        col.chambers = 0;
        col.tunnels = 0;
        col.minY = Integer.MAX_VALUE;
        col.intensity = intensity(d, cx, cz);
        if (col.intensity > 0.0) col.minY = d.caves.minY();
        if (!d.present) return;
        RegionVectors rv = d.region(x, z);
        if (rv.chambers().isEmpty() && rv.tunnels().isEmpty()) return;
        Noise.Params rough = d.caves != null ? d.caves.rough() : Noise.Params.NONE;

        for (RegionVectors.Chamber c : rv.chambers()) {
            double ex = (cx - c.cx()) / c.rx();
            double ez = (cz - c.cz()) / c.rz();
            double q = ex * ex + ez * ez;
            if (!(q < 1.0)) continue;
            double s = Math.sqrt(1.0 - q);
            double bottom = c.cy() - c.ry() * s;
            double top = c.cy() + c.ry() * s;
            if (c.rough() != 0.0 && rough.octaves() > 0) top = top + c.rough() * rough.sample(cx, cz);
            col.addChamber(bottom, top, c.floor());
            col.minY = Math.min(col.minY, c.floor() + 1);
        }

        double[] out = new double[3];
        for (RegionVectors.Tunnel t : rv.tunnels()) {
            if (t.xs().length < 2) continue;
            Geom.polylineNearest(cx, cz, t.xs(), t.zs(), out);
            double dist = out[0];
            double hw = t.width() / 2.0;
            if (!(dist < hw)) continue;
            int seg = (int) out[2];
            double yf = t.ys()[seg] + (t.ys()[seg + 1] - t.ys()[seg]) * out[1];
            double piso = Math.floor(yf + 0.5);
            double qq = dist / hw;
            double arch = t.side() + (t.height() - t.side()) * Math.sqrt(1.0 - qq * qq);
            col.addTunnel(piso, arch);
            col.minY = Math.min(col.minY, (int) piso + 1);
        }
    }

    /** O vão abriu o bloco y desta coluna? (Só faz sentido abaixo da superfície.) */
    public static boolean carved(WorldData d, Column col, int y) {
        double yc = y + 0.5;
        for (int i = 0; i < col.chambers; i++) {
            if (y > col.chFloor[i] && yc > col.chBottom[i] && yc < col.chTop[i]) return true;
        }
        for (int i = 0; i < col.tunnels; i++) {
            if (y > col.tuFloor[i] && (y - col.tuFloor[i]) - 0.5 < col.tuArch[i]) return true;
        }
        if (col.intensity > 0.0) {
            WorldData.CaveParams p = d.caves;
            double top = col.h - p.roof();
            if (y <= top && y >= p.minY()) {
                double f = Math.min(1.0, Math.min((top - y) / p.fade(), (y - p.minY()) / p.fade()));
                double e = col.intensity * f;
                if (e > 0.0) {
                    double n = p.cheese().sample3(col.cx, yc * p.cheeseYScale(), col.cz);
                    if (n > 1.0 - (1.0 - p.cheeseThreshold()) * e) return true;
                    double a = p.spagA().sample3(col.cx, yc * p.spagYScale(), col.cz);
                    double b = p.spagB().sample3(col.cx, yc * p.spagYScale(), col.cz);
                    double r = p.spagWidth() * e;
                    if (a * a + b * b < r * r) return true;
                }
            }
        }
        return false;
    }

    /** Conveniência (comandos, conferência): monta a coluna e testa um bloco. */
    public static boolean carved(WorldData d, int x, int y, int z) {
        Column col = new Column();
        fill(d, x, z, TerrainModel.height(d, x, z), col);
        return col.any() && carved(d, col, y);
    }
}
