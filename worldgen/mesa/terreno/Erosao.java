import java.io.IOException;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.nio.file.Files;
import java.nio.file.Path;

/**
 * A erosão da mesa (mesa/terreno/erosao.py chama com {@code java Erosao.java entrada saida}). Em Java porque o laço é
 * célula a célula, o numpy não ajuda e todas as máquinas do projeto já têm o JDK 21.
 *
 * <p>Cada passo: (1) enche as bacias e acha por onde a água sai (priority flood); (2) soma a área que drena por cada
 * célula; (3) cava pela lei da potência do rio, implícita, da foz para a nascente (Braun e Willett, 2013); (4) deixa
 * escorregar o que passou do talude. No fundo das bacias cheias não cava: é lago, não rio.
 *
 * <p>Entrada, little-endian: int linhas, colunas, passos, camadas, saidas (bits 1 norte, 2 sul, 4 oeste, 8 leste),
 * semente; float célula, dt, mar, m, nascente, macio; depois, em float por célula: altura, soerguimento, erodibilidade, talude e, por
 * camada, a altura do topo dela; por fim, por camada, float espessura e fator. Saída: altura, área (float), para onde
 * escorre (int, -1 = foz) e o nível da água cheia (float).
 */
public final class Erosao {
    private static final int[] DI = {-1, -1, -1, 0, 0, 1, 1, 1}, DJ = {-1, 0, 1, -1, 1, -1, 0, 1};
    private static final float DIAG = 1.41421356f;

    private static int[] heap;
    private static float[] key;
    private static int size;

    private static void push(float k, int v) {
        int c = size++;
        while (c > 0) {
            int p = (c - 1) >> 1;
            if (key[p] <= k) break;
            key[c] = key[p];
            heap[c] = heap[p];
            c = p;
        }
        key[c] = k;
        heap[c] = v;
    }

    private static int pop() {
        int r = heap[0];
        float k = key[--size];
        int v = heap[size], p = 0;
        while (true) {
            int c = 2 * p + 1;
            if (c >= size) break;
            if (c + 1 < size && key[c + 1] < key[c]) c++;
            if (key[c] >= k) break;
            key[p] = key[c];
            heap[p] = heap[c];
            p = c;
        }
        key[p] = k;
        heap[p] = v;
        return r;
    }

    private static float jitter(int a, int k, int t, int seed) {
        int h = (a * 0x9E3779B1) ^ (k * 0x85EBCA6B) ^ (t * 0xC2B2AE35) ^ seed;
        h ^= h >>> 15;
        h *= 0x2C1B3C6D;
        h ^= h >>> 13;
        return 0.8f + 0.4f * ((h & 0xFFFF) / 65535f);
    }

    public static void main(String[] args) throws IOException {
        ByteBuffer in = ByteBuffer.wrap(Files.readAllBytes(Path.of(args[0]))).order(ByteOrder.LITTLE_ENDIAN);
        int R = in.getInt(), C = in.getInt(), steps = in.getInt(), layers = in.getInt(), out = in.getInt(), seed = in.getInt();
        float cell = in.getFloat(), dt = in.getFloat(), sea = in.getFloat(), m = in.getFloat();
        float spring = in.getFloat(), soft = in.getFloat();
        int n = R * C;
        float[] h = floats(in, n), up = floats(in, n), K = floats(in, n), talus = floats(in, n);
        float[][] top = new float[layers][];
        for (int l = 0; l < layers; l++) top[l] = floats(in, n);
        float[] thick = new float[layers], factor = new float[layers];
        for (int l = 0; l < layers; l++) {
            thick[l] = in.getFloat();
            factor[l] = in.getFloat();
        }
        heap = new int[n + 8];
        key = new float[n + 8];
        float[] f = new float[n], A = new float[n];
        int[] rc = new int[n], order = new int[n];
        boolean[] done = new boolean[n];

        for (int t = 0; t <= steps; t++) {
            // 1. bacias cheias; a última volta (t == steps) só mede a drenagem do relevo pronto
            size = 0;
            int no = 0;
            for (int a = 0; a < n; a++) {
                int i = a / C, j = a % C;
                boolean mouth = h[a] < sea || (i == 0 && (out & 1) != 0) || (i == R - 1 && (out & 2) != 0)
                        || (j == 0 && (out & 4) != 0) || (j == C - 1 && (out & 8) != 0);
                done[a] = mouth;
                if (mouth) {
                    f[a] = h[a];
                    rc[a] = -1;
                    push(h[a], a);
                }
            }
            if (size == 0) throw new IllegalStateException("a água não tem para onde sair: sem mar e sem 'saidas'");
            while (size > 0) {
                int a = pop(), i = a / C, j = a % C;
                order[no++] = a;
                for (int k = 0; k < 8; k++) {
                    int u = i + DI[k], v = j + DJ[k];
                    if (u < 0 || v < 0 || u >= R || v >= C) continue;
                    int b = u * C + v;
                    if (done[b]) continue;
                    done[b] = true;
                    f[b] = Math.max(h[b], f[a] + 0.001f);
                    rc[b] = a;
                    push(f[b], b);
                }
            }
            // 2. o vizinho mais íngreme, com um sorteio leve que tira a cara de grade dos rios
            for (int a = 0; a < n; a++) {
                if (rc[a] < 0) continue;
                int i = a / C, j = a % C, bb = rc[a];
                float best = 0;
                for (int k = 0; k < 8; k++) {
                    int u = i + DI[k], v = j + DJ[k];
                    if (u < 0 || v < 0 || u >= R || v >= C) continue;
                    int b = u * C + v;
                    float s = (f[a] - f[b]) / (DI[k] != 0 && DJ[k] != 0 ? DIAG : 1f) * jitter(a, k, t, seed);
                    if (s > best) {
                        best = s;
                        bb = b;
                    }
                }
                rc[a] = bb;
            }
            java.util.Arrays.fill(A, cell * cell);
            for (int q = no - 1; q >= 0; q--) {
                int a = order[q];
                if (rc[a] >= 0) A[rc[a]] += A[a];
            }
            if (t == steps) break;
            // 3. a água cava
            for (int q = 0; q < no; q++) {
                int a = order[q], r = rc[a];
                if (r < 0) continue;
                float base = h[a] + up[a] * dt;
                if (f[a] > h[a] + 0.05f) {          // fundo de lago
                    h[a] = base;
                    continue;
                }
                boolean diag = a / C != r / C && a % C != r % C;
                float d = cell * (diag ? DIAG : 1f), k = K[a];
                for (int l = 0; l < layers; l++) {
                    float e = top[l][a] - h[a];      // quanto está abaixo do topo da camada
                    if (e > -1 && e < thick[l]) k *= factor[l];
                }
                k *= A[a] * A[a] / (A[a] * A[a] + spring * spring);   // antes de juntar água, encosta: não vira sulco
                float c = k * dt * (float) Math.pow(A[a], m) / d;
                float nh = (base + c * h[r]) / (1 + c);
                h[a] = h[r] > base ? base : nh;
            }
            // 4. o solo se espalha (as lombas ficam redondas) e o que passou do talude escorrega
            if (soft > 0) {
                System.arraycopy(h, 0, f, 0, n);
                for (int i = 1; i < R - 1; i++) {
                    for (int a = i * C + 1; a < i * C + C - 1; a++) {
                        if (f[a] < sea) continue;
                        float lap = (f[a - 1] + f[a + 1] + f[a - C] + f[a + C]) / 4 - f[a];
                        // rocha íngreme não se espalha: a escarpa continua escarpa
                        float g = Math.max(Math.abs(f[a + 1] - f[a - 1]), Math.abs(f[a + C] - f[a - C])) / (2 * cell);
                        h[a] += soft * lap / (1 + 25 * g * g * g * g);
                    }
                }
            }
            for (int s = 0; s < 3; s++) {
                for (int a = 0; a < n; a++) {
                    int i = a / C, j = a % C;
                    for (int k = 0; k < 8; k++) {
                        int u = i + DI[k], v = j + DJ[k];
                        if (u < 0 || v < 0 || u >= R || v >= C) continue;
                        int b = u * C + v;
                        float ex = h[a] - h[b] - talus[a] * cell * (DI[k] != 0 && DJ[k] != 0 ? DIAG : 1f);
                        if (ex > 0) {
                            h[a] -= ex * 0.12f;
                            h[b] += ex * 0.12f;
                        }
                    }
                }
            }
        }
        ByteBuffer o = ByteBuffer.allocate(16 * n).order(ByteOrder.LITTLE_ENDIAN);
        for (float x : h) o.putFloat(x);
        for (float x : A) o.putFloat(x);
        for (int x : rc) o.putInt(x);
        for (float x : f) o.putFloat(x);
        Files.write(Path.of(args[1]), o.array());
    }

    private static float[] floats(ByteBuffer in, int n) {
        float[] a = new float[n];
        in.asFloatBuffer().get(a);
        in.position(in.position() + 4 * n);
        return a;
    }
}
