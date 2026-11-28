package com.oldstories.worldgen;

/**
 * Ilhas voadoras (W7). Espelho exato de worldgen/osw/core/skymodel.py (a especificação): mesmas contas,
 * mesma ordem. O comando /oldstories wg check confere com golden_sky.json.
 *
 * Para a coluna (x, z), centro (cx, cz) = (x + .5, z + .5), e cada ilha da região:
 *   q = ((cx - X)/rx)² + ((cz - Z)/rz)², só se q &lt; 1;  r = sqrt(q);  t = 1 - r;  s = 1 - q
 *   topo  = top + dome·s + rough·fbm_top(cx, cz)·t
 *   fundo = top - depth·t·(1 + under·fbm_under(cx, cz))
 *   sólido se fundo &lt; y + .5 &lt; topo
 * A densidade inicial (superfície preliminar) não tem as ilhas; a final tem (MapTerrainDensity).
 */
public final class SkyModel {
    private SkyModel() {}

    /** Trechos sólidos de ilha numa coluna. Reaproveitável: fill() limpa e recalcula. */
    public static final class Column {
        int n;
        double[] bottom = new double[2], top = new double[2];

        public boolean any() {
            return n > 0;
        }

        private void add(double b, double t) {
            if (n == bottom.length) {
                bottom = java.util.Arrays.copyOf(bottom, n * 2);
                top = java.util.Arrays.copyOf(top, n * 2);
            }
            bottom[n] = b;
            top[n] = t;
            n++;
        }
    }

    public static void fill(WorldData d, int x, int z, Column col) {
        col.n = 0;
        if (!d.present || d.sky == null) return;
        RegionVectors rv = d.region(x, z);
        if (rv.islands().isEmpty()) return;
        double cx = x + 0.5, cz = z + 0.5;
        for (RegionVectors.Island i : rv.islands()) {
            if (!i.touchesColumn(x, z)) continue;
            double ex = (cx - i.cx()) / i.rx();
            double ez = (cz - i.cz()) / i.rz();
            double q = ex * ex + ez * ez;
            if (!(q < 1.0)) continue;
            double r = Math.sqrt(q);
            double t = 1.0 - r;
            double s = 1.0 - q;
            double top = i.top() + i.dome() * s;
            if (i.rough() != 0.0) top = top + i.rough() * d.sky.top().sample(cx, cz) * t;
            double depth = i.depth() * t;
            if (i.under() != 0.0) depth = depth * (1.0 + i.under() * d.sky.under().sample(cx, cz));
            double bottom = i.top() - depth;
            col.add(bottom, top);
        }
    }

    public static boolean solid(Column col, int y) {
        double yc = y + 0.5;
        for (int k = 0; k < col.n; k++) {
            if (yc > col.bottom[k] && yc < col.top[k]) return true;
        }
        return false;
    }

    /** Conveniência (comandos, conferência). */
    public static boolean solid(WorldData d, int x, int y, int z) {
        Column col = new Column();
        fill(d, x, z, col);
        return col.any() && solid(col, y);
    }
}
