package com.oldstories.client;

import java.io.BufferedInputStream;
import java.io.IOException;
import java.io.InputStream;
import java.nio.ByteBuffer;
import java.util.Arrays;

import javax.annotation.Nullable;
import javax.sound.sampled.AudioFormat;

import org.lwjgl.BufferUtils;

import net.minecraft.client.sounds.AudioStream;
import net.minecraft.client.sounds.JOrbisAudioStream;

/**
 * A mesa da trilha de chefe: soma, amostra por amostra, a vinheta de entrada (uma vez), o laço da fase e a camada de tensão, que é o mesmo
 * laço com outros instrumentos. O laço começa no instante exato em que a vinheta entrega o compasso, por baixo da cauda dela, e a tensão nunca
 * sai do lugar porque as duas partes são lidas juntas. {@link #read} é chamado pela linha de execução do som; o jogo só mexe em {@link #tension}.
 */
final class ScoreStream implements AudioStream {
    static final int RATE = 44100;
    private static final AudioFormat FORMAT = new AudioFormat(RATE, 16, 2, true, false);
    /** Meio segundo por bloco (o jogo guarda 4 na fila): folga de 2 s para um engasgo, sem atrasar demais a tensão. */
    private static final int BLOCK = RATE / 2;
    /** A tensão leva 4 s para ir de nada a tudo. */
    private static final float TENSION_PER_FRAME = 1F / (4F * RATE);

    @FunctionalInterface
    interface Source {
        InputStream open() throws IOException;
    }

    @Nullable
    private Voice lead;
    private final Voice body;
    @Nullable
    private final Voice tense;
    private final long leadFrames;
    private final float[] mix = new float[BLOCK * 2];
    private long position;
    private float tensionNow;
    private volatile float tension;

    /** @param leadFrames quando o laço entra, contado do começo da vinheta; @param fromFrame de onde o laço parte na primeira volta. */
    ScoreStream(@Nullable Source lead, long leadFrames, Source body, @Nullable Source tense, long fromFrame, float tension) throws IOException {
        this.lead = lead == null ? null : new Voice(lead, false);
        this.leadFrames = lead == null ? 0 : leadFrames;
        this.body = new Voice(body, true);
        this.tense = tense == null ? null : new Voice(tense, true);
        this.body.skip(fromFrame);
        if (this.tense != null) {
            this.tense.skip(fromFrame);
        }
        this.tension = tension;
        this.tensionNow = tension;
    }

    void tension(float value) {
        tension = Math.clamp(value, 0F, 1F);
    }

    @Override
    public AudioFormat getFormat() {
        return FORMAT;
    }

    @Override
    public ByteBuffer read(int size) throws IOException {
        int frames = Math.min(BLOCK, size / 4);
        Arrays.fill(mix, 0, frames * 2, 0F);
        if (lead != null && !lead.add(mix, 0, frames, 1F, 1F)) {
            lead.close();
            lead = null;
        }
        long wait = leadFrames - position;
        if (wait < frames) {
            int at = (int) Math.max(0, wait);
            int n = frames - at;
            body.add(mix, at, n, 1F, 1F);
            if (tense != null) {
                float step = TENSION_PER_FRAME * n;
                float next = tensionNow + Math.clamp(tension - tensionNow, -step, step);
                tense.add(mix, at, n, tensionNow, next);                // lida até em silêncio: assim não sai do lugar
                tensionNow = next;
            }
        }
        position += frames;
        ByteBuffer out = BufferUtils.createByteBuffer(frames * 4);
        for (int i = 0; i < frames * 2; i++) {
            out.putShort((short) Math.round(soften(mix[i]) * 32767F));
        }
        return out.flip();
    }

    /** Joelho no topo: a cauda da vinheta mais o primeiro golpe do laço podem passar de 1; dobra em vez de cortar. Abaixo de 0,89 não mexe. */
    private static float soften(float v) {
        float a = Math.abs(v);
        return a <= 0.89F ? v : Math.copySign(0.89F + 0.11F * (float) Math.tanh((a - 0.89F) / 0.11F), v);
    }

    @Override
    public void close() throws IOException {
        if (lead != null) {
            lead.close();
        }
        body.close();
        if (tense != null) {
            tense.close();
        }
    }

    /** Um OGG aberto. Em laço, reabre no fim: o decodificador corta no número exato de amostras, então a emenda é a do arquivo. */
    private static final class Voice {
        private final Source source;
        private final boolean loop;
        private JOrbisAudioStream in;
        private int channels;
        private float[] buf = new float[32768];
        private int from;
        private int to;

        Voice(Source source, boolean loop) throws IOException {
            this.source = source;
            this.loop = loop;
            open();
        }

        private void open() throws IOException {
            in = new JOrbisAudioStream(new BufferedInputStream(source.open(), 65536));
            channels = in.getFormat().getChannels();
            if (Math.round(in.getFormat().getSampleRate()) != RATE || channels > 2) {
                throw new IOException("trilha de chefe: o OGG precisa ser mono ou estéreo a 44100 Hz");
            }
        }

        private void push(float v) {
            if (to + 2 > buf.length) {
                if (from > 0) {
                    System.arraycopy(buf, from, buf, 0, to - from);
                    to -= from;
                    from = 0;
                }
                if (to + 2 > buf.length) {
                    buf = Arrays.copyOf(buf, buf.length * 2);
                }
            }
            buf[to++] = v;
            if (channels == 1) {
                buf[to++] = v;
            }
        }

        /** Deixa pelo menos `frames` quadros prontos; devolve quantos há. */
        private int fill(int frames) throws IOException {
            int empty = 0;
            while (to - from < frames * 2) {
                int before = to - from;
                if (!in.readChunk(this::push)) {
                    if (!loop || empty > 1) {
                        break;
                    }
                    in.close();
                    open();
                    empty++;
                } else if (to - from > before) {
                    empty = 0;
                }
            }
            return Math.min(frames, (to - from) / 2);
        }

        void skip(long frames) throws IOException {
            while (frames > 0) {
                int n = fill((int) Math.min(frames, 8192));
                if (n <= 0) {
                    return;
                }
                from += n * 2;
                frames -= n;
            }
        }

        /** Soma `frames` quadros em `mix` a partir do quadro `at`, com o volume indo de g0 a g1. Falso quando acabou. */
        boolean add(float[] mix, int at, int frames, float g0, float g1) throws IOException {
            int n = fill(frames);
            float step = (g1 - g0) / Math.max(1, frames);
            if (g0 > 0F || g1 > 0F) {
                for (int i = 0; i < n; i++) {
                    float g = g0 + step * i;
                    mix[(at + i) * 2] += buf[from + i * 2] * g;
                    mix[(at + i) * 2 + 1] += buf[from + i * 2 + 1] * g;
                }
            }
            from += n * 2;
            return n == frames;
        }

        void close() throws IOException {
            in.close();
        }
    }
}
