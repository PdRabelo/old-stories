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
     * Balcão ({@link CounterBlock}): as partes da fileira mais os cantos do L. Os cantos {@code left}/{@code right}
     * dividem a mesma forma ({@link #shapeKey}), girada pelo bloco.
     */
    public enum Counter implements StringRepresentable {
        SINGLE("single"), LEFT("left"), MIDDLE("middle"), RIGHT("right"),
        CORNER_OUT_LEFT("corner_out_left"), CORNER_OUT_RIGHT("corner_out_right"),
        CORNER_IN_LEFT("corner_in_left"), CORNER_IN_RIGHT("corner_in_right");

        private final String name;

        Counter(String name) {
            this.name = name;
        }

        @Override
        public String getSerializedName() {
            return name;
        }

        public static Counter row(boolean negative, boolean positive) {
            return negative && positive ? MIDDLE : positive ? LEFT : negative ? RIGHT : SINGLE;
        }

        /** A chave em {@code shapes} do JSON. */
        public String shapeKey() {
            return switch (this) {
                case CORNER_OUT_LEFT, CORNER_OUT_RIGHT -> "corner_out";
                case CORNER_IN_LEFT, CORNER_IN_RIGHT -> "corner_in";
                default -> name;
            };
        }

        public Counter mirrored() {
            return switch (this) {
                case LEFT -> RIGHT;
                case RIGHT -> LEFT;
                case CORNER_OUT_LEFT -> CORNER_OUT_RIGHT;
                case CORNER_OUT_RIGHT -> CORNER_OUT_LEFT;
                case CORNER_IN_LEFT -> CORNER_IN_RIGHT;
                case CORNER_IN_RIGHT -> CORNER_IN_LEFT;
                default -> this;
            };
        }
    }

    /**
     * Onde a peça solta ({@code shape}) se apoia: chão, parede (atrás), teto, ou DEITADA no chão (barril, tora
     * solta), que o jogador escolhe agachando ao pôr no chão. Cada uma tem o próprio desenho na forja.
     *
     * <p>{@code WALL_2/4/6}: a mesma parede, mas o hospedeiro é fino (tora de 12 px, muro de 8 px, cerca de 4 px):
     * a face dele fica 2, 4 ou 6 px depois do limite do bloco, e a peça tem o braço mais longo para alcançá-la
     * (lanterna em poste). O {@link ShapeBlock} escolhe pela forma do bloco de trás.
     */
    public enum Mount implements StringRepresentable {
        FLOOR("floor", -1), WALL("wall", 0), CEILING("ceiling", -1), LYING("lying", -1),
        WALL_2("wall2", 2), WALL_4("wall4", 4), WALL_6("wall6", 6);

        private final String name;
        private final int gap;

        Mount(String name, int gap) {
            this.name = name;
            this.gap = gap;
        }

        @Override
        public String getSerializedName() {
            return name;
        }

        /** É uma das paredes (a lisa ou a de hospedeiro fino)? */
        public boolean isWall() {
            return gap >= 0;
        }

        /** Quantos px a face do hospedeiro fica depois do limite do bloco (só nas paredes). */
        public int gapPx() {
            return gap;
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
