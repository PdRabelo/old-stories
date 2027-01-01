package com.oldstories.client.hud;

import com.oldstories.smithing.WorkshopStep.Gesture;

/**
 * Os movimentos que se repetem na HUD. Todo ciclo daqui sai do repouso e volta ao repouso: o último quadro encosta no primeiro, e
 * o desenho nunca salta. A direção se lê pela diferença entre a ida (rápida) e a volta (mansa).
 */
public final class Loop {
    private Loop() {}

    /** Quanto dura um gesto, em segundos. */
    public static final double BEAT = 1.25;

    /** Onde o desenho está em relação ao repouso: deslocado, girado (graus) e achatado (1: inteiro). */
    public record Pose(double dx, double dy, double turn, double squash) {
        static final Pose REST = new Pose(0, 0, 0, 1);
    }

    /** O gesto em {@code t}, de 0 a 1 dentro do ciclo. */
    public static Pose gesture(Gesture gesture, double t) {
        return switch (gesture) {
            case PUT -> new Pose(0, -5 * stroke(t, 0.0, 0.22, 0.34) + 6 * stroke(t, 0.34, 0.48, 0.95), 0, 1);      // toma fôlego, desce, volta
            case TAKE -> new Pose(0, 3 * stroke(t, 0.0, 0.22, 0.34) - 8 * stroke(t, 0.34, 0.5, 0.95), 0, 1);
            case STRIKE -> new Pose(0, 0, -34 * stroke(t, 0.0, 0.42, 0.58) + 16 * stroke(t, 0.5, 0.6, 0.95), 1);
            case PUMP -> new Pose(0, 0, 0, 1 - 0.38 * stroke(t, 0.05, 0.4, 0.95));
            case DIP -> new Pose(0, -4 * stroke(t, 0.0, 0.2, 0.34) + 9 * stroke(t, 0.28, 0.55, 0.95), 0, 1);
            case GRIND -> new Pose(1.8 * Math.sin(2 * Math.PI * 4 * t), 0, 0, 1);
            case POUR -> new Pose(0, 0, 62 * stroke(t, 0.05, 0.45, 0.95), 1);
            default -> Pose.REST;
        };
    }

    /** De 0 a 1 entre {@code from} e {@code top}, e de volta a 0 em {@code to}, sem quina. */
    static double stroke(double t, double from, double top, double to) {
        return t <= from || t >= to ? 0 : t <= top ? ease((t - from) / (top - from)) : ease((to - t) / (to - top));
    }

    static double ease(double t) {
        double c = Math.clamp(t, 0.0, 1.0);
        return c * c * (3 - 2 * c);
    }

    /** Um alvo que às vezes troca de lugar de repente: o desenho acompanha o alvo à risca e, na troca, desliza até o novo. */
    static final class Glide {
        /** Quanto dura o deslize, em s. */
        private static final double SLIDE = 0.45;
        /** Parado por mais que isto (em s), o desenho tinha sumido: reaparece já no lugar. */
        private static final double GONE = 0.25;

        private Object key;
        private double x, y, offX, offY, since, last = -1;

        /** @param key troca quando o alvo muda de lugar de uma vez */
        void move(Object key, double toX, double toY, double now) {
            double dt = now - last;
            if (last < 0 || dt < 0 || dt > GONE) {
                offX = offY = 0;
            } else {
                if (!key.equals(this.key)) {
                    offX = x - toX;
                    offY = y - toY;
                    since = now - dt;
                }
            }
            double keep = 1 - ease((now - since) / SLIDE);
            this.key = key;
            last = now;
            x = toX + offX * keep;
            y = toY + offY * keep;
        }

        double x() {
            return x;
        }

        double y() {
            return y;
        }
    }
}
