package com.oldstories.block;

import net.minecraft.util.StringRepresentable;

/**
 * Partes das peças que emendam com o vizinho (FORJA_ITENS_V3 5.7.2). Os nomes são os do blockstate e das chaves
 * de forma escritos pela forja ({@code art/forge/block/pieces.py}).
 */
public final class PieceParts {
    private PieceParts() {}

    /** Coluna: sozinha, base (vizinho só em cima), meio, topo (vizinho só embaixo). */
    public enum Pillar implements StringRepresentable {
        SINGLE("single"), BASE("base"), MIDDLE("middle"), TOP("top");

        private final String name;

        Pillar(String name) {
            this.name = name;
        }

        @Override
        public String getSerializedName() {
            return name;
        }

        public static Pillar of(boolean below, boolean above) {
            return below && above ? MIDDLE : below ? TOP : above ? BASE : SINGLE;
        }
    }

    /** Viga: sozinha, ponta A (lado negativo do eixo, sem vizinho), meio, ponta B (lado positivo). */
    public enum Beam implements StringRepresentable {
        SINGLE("single"), END_A("end_a"), MIDDLE("middle"), END_B("end_b");

        private final String name;

        Beam(String name) {
            this.name = name;
        }

        @Override
        public String getSerializedName() {
            return name;
        }

        public static Beam of(boolean negative, boolean positive) {
            return negative && positive ? MIDDLE : positive ? END_A : negative ? END_B : SINGLE;
        }
    }

    /**
     * Fileira (mesa, banco, parapeito): sozinha, esquerda (a ponta -X da autoria, vizinho só no +X), meio, direita.
     * Com a {@code facing} girada, o +X da autoria é {@code facing.getClockWise()}.
     */
    public enum Row implements StringRepresentable {
        SINGLE("single"), LEFT("left"), MIDDLE("middle"), RIGHT("right");

        private final String name;

        Row(String name) {
            this.name = name;
        }

        @Override
        public String getSerializedName() {
            return name;
        }

        public static Row of(boolean negative, boolean positive) {
            return negative && positive ? MIDDLE : positive ? LEFT : negative ? RIGHT : SINGLE;
        }
    }

    /**
     * Onde a peça solta ({@code shape}) se apoia: chão, parede (atrás), teto, ou DEITADA no chão (barril, tora
     * solta), que o jogador escolhe agachando ao pôr no chão. Cada uma tem o próprio desenho na forja.
     */
    public enum Mount implements StringRepresentable {
        FLOOR("floor"), WALL("wall"), CEILING("ceiling"), LYING("lying");

        private final String name;

        Mount(String name) {
            this.name = name;
        }

        @Override
        public String getSerializedName() {
            return name;
        }

        public static Mount of(String name) {
            for (Mount m : values()) {
                if (m.name.equals(name)) {
                    return m;
                }
            }
            return FLOOR;
        }
    }
}
