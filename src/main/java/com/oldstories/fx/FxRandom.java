package com.oldstories.fx;

/**
 * Gerador de números determinístico dos efeitos V2 (docs/FORJA_EFEITOS_V2.md, 3.1).
 *
 * <p>SplitMix64: pequeno, rápido e fácil de escrever igual em Python (a prévia offline da forja usa a mesma
 * conta, com máscara de 64 bits). Não usamos o {@code RandomSource} do jogo porque a forja precisa reproduzir
 * exatamente os mesmos sorteios. Dois clientes com a mesma semente desenham a mesma coisa.
 *
 * <p>Regra de semente: cada sorteio de uma instância sai de {@code FxRandom.of(seed, camada, tick, índice)},
 * nunca de {@code Math.random}.
 *
 * <pre>
 * # Python (espelho; art/forge/fx/v2/rng.py)
 * M = (1 &lt;&lt; 64) - 1
 * def mix(z):
 *     z = (z + 0x9E3779B97F4A7C15) &amp; M
 *     z = ((z ^ (z &gt;&gt; 30)) * 0xBF58476D1CE4E5B9) &amp; M
 *     z = ((z ^ (z &gt;&gt; 27)) * 0x94D049BB133111EB) &amp; M
 *     return z ^ (z &gt;&gt; 31)
 *
 * class FxRandom:
 *     def __init__(self, seed): self.state = seed &amp; M
 *     def next_long(self):
 *         z = mix(self.state); self.state = (self.state + 0x9E3779B97F4A7C15) &amp; M; return z
 *     def next_double(self): return (self.next_long() &gt;&gt; 11) * 2.0 ** -53
 * </pre>
 * ({@code >>} em Java é {@code >>>}: o Python trabalha com inteiros sem sinal. {@code of(seed, partes...)}:
 * {@code h = mix(seed)}, depois {@code h = mix(h ^ parte)} para cada parte, com a parte em 64 bits sem sinal. {@code hash}: FNV-1a
 * 64 sobre as unidades UTF-16 do nome, como {@code String.charAt}.)
 */
public final class FxRandom {
    private static final long GOLDEN = 0x9E3779B97F4A7C15L;

    private long state;

    public FxRandom(long seed) {
        this.state = seed;
    }

    /** Um gerador para (semente, partes...): cada parte é misturada em sequência. */
    public static FxRandom of(long seed, long... parts) {
        long h = mix(seed);
        for (long part : parts) {
            h = mix(h ^ part);
        }
        return new FxRandom(h);
    }

    /** Mistura de 64 bits (o passo final do SplitMix64, depois de somar a razão áurea). */
    public static long mix(long z) {
        z += GOLDEN;
        z = (z ^ (z >>> 30)) * 0xBF58476D1CE4E5B9L;
        z = (z ^ (z >>> 27)) * 0x94D049BB133111EBL;
        return z ^ (z >>> 31);
    }

    /** Hash estável de um texto (FNV-1a 64), para semear por nome de camada. */
    public static long hash(String text) {
        long h = 0xCBF29CE484222325L;
        for (int i = 0; i < text.length(); i++) {
            h ^= text.charAt(i);
            h *= 0x100000001B3L;
        }
        return h;
    }

    /** SplitMix64 padrão: {@code new FxRandom(42).nextLong()} = 0xBDD732262FEB6E95. */
    public long nextLong() {
        long z = mix(state);
        state += GOLDEN;
        return z;
    }

    /** Em [0, 1), 53 bits. */
    public double nextDouble() {
        return (nextLong() >>> 11) * 0x1.0p-53;
    }

    public float nextFloat() {
        return (float) nextDouble();
    }

    /** Em [min, max). */
    public double range(double min, double max) {
        return min + (max - min) * nextDouble();
    }

    /** Inteiro em [0, bound). */
    public int nextInt(int bound) {
        return bound <= 1 ? 0 : (int) (nextDouble() * bound);
    }

    /** Normal padrão (Box-Muller, um valor por chamada; dois sorteios). */
    public double nextGaussian() {
        double u = Math.max(1.0E-12, nextDouble());
        double v = nextDouble();
        return Math.sqrt(-2.0 * Math.log(u)) * Math.cos(2.0 * Math.PI * v);
    }
}
