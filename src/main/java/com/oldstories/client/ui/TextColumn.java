package com.oldstories.client.ui;

import java.util.ArrayList;
import java.util.List;

import javax.annotation.Nullable;

import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.Font;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.FormattedText;
import net.minecraft.network.chat.Style;
import net.minecraft.util.FormattedCharSequence;

/**
 * Uma coluna de texto do papel, montada linha a linha: parágrafos quebrados na largura, itens com símbolo e um número à direita,
 * réguas e desenhos próprios. O que não cabe rola de linha em linha.
 */
public final class TextColumn {
    /** De uma linha à outra, num parágrafo. */
    public static final int LINE = 17;
    private static final int INDENT = 18;

    /** Desenha uma linha com o canto de cima à esquerda em (x, y). */
    public interface Painter {
        void draw(GuiGraphics g, int x, int y, int width);
    }

    private record Row(int height, Painter painter) {}

    private final int width;
    private final List<Row> rows = new ArrayList<>();

    public TextColumn(int width) {
        this.width = width;
    }

    public TextColumn row(int height, Painter painter) {
        rows.add(new Row(height, painter));
        return this;
    }

    public TextColumn gap(int height) {
        return rows.isEmpty() ? this : row(height, (g, x, y, w) -> {});
    }

    public TextColumn text(Component text, int color) {
        return styled(InterfaceArt.body(text), 0, color);
    }

    public TextColumn text(Component text, int color, int indent) {
        return styled(InterfaceArt.body(text), indent, color);
    }

    /**
     * Um texto ao lado de um desenho: escreve as linhas que cabem em {@code at} (x, y, largura, altura) e devolve o que sobrou, para
     * continuar embaixo na largura toda ({@link #continued}).
     */
    public static String beside(GuiGraphics g, String text, int[] at) {
        StringBuilder rest = new StringBuilder();
        int y = at[1];
        for (FormattedText line : font().getSplitter().splitLines(InterfaceArt.body(Component.literal(text)), at[2], Style.EMPTY)) {
            if (rest.isEmpty() && y + LINE <= at[1] + at[3]) {
                InterfaceArt.text(g, line.getString(), at[0], y, InterfaceArt.INK, InterfaceArt.Align.LEFT);
                y += LINE;
            } else {
                rest.append(rest.isEmpty() ? "" : " ").append(line.getString().strip());
            }
        }
        return rest.toString();
    }

    public TextColumn continued(String rest, int color) {
        return rest.isEmpty() ? this : text(Component.literal(rest), color).gap(6);
    }

    public TextColumn bold(Component text, int color) {
        return styled(InterfaceArt.bold(text), 0, color);
    }

    private TextColumn styled(Component styled, int indent, int color) {
        if (!styled.getString().isBlank()) {
            for (FormattedCharSequence line : font().split(styled, width - indent)) {
                row(LINE, (g, x, y, w) -> InterfaceArt.sequence(g, line, x + indent, y, color));
            }
        }
        return this;
    }

    /** O nome de uma seção, no meio da régua. */
    public TextColumn rule(Component name) {
        gap(8);
        return row(20, (g, x, y, w) -> InterfaceArt.rule(g, x, x + w, y + 4, name.getString()));
    }

    /** Um item de lista: o símbolo, o texto e, à direita, o que se conta ({@code right} já com a cor nele, ou {@code rightColor}). */
    public TextColumn item(@Nullable String symbol, int symbolColor, Component text, int color, @Nullable Component right, int rightColor) {
        return listed(symbol == null ? null : (g, x, y, w) -> InterfaceArt.symbol(g, symbol, x + 6, y + 4, symbolColor), text, color, right,
                rightColor);
    }

    /** Uma tarefa: a caixinha, marcada quando está feita, e a conta à direita. */
    public TextColumn check(boolean done, Component text, Component right) {
        return listed((g, x, y, w) -> InterfaceArt.sprite(g, done ? "caderno/caixa_marcada" : "caderno/caixa", x, y - 2), text,
                done ? InterfaceArt.INK_SOFT : InterfaceArt.INK, right, done ? InterfaceArt.GREEN : InterfaceArt.INK);
    }

    private TextColumn listed(@Nullable Painter mark, Component text, int color, @Nullable Component right, int rightColor) {
        Component end = right == null ? null : InterfaceArt.body(right);
        int room = width - (mark == null ? 0 : INDENT) - (end == null ? 0 : InterfaceArt.width(end) + 10);
        List<FormattedCharSequence> lines = font().split(InterfaceArt.body(text), room);
        for (int i = 0; i < lines.size(); i++) {
            FormattedCharSequence line = lines.get(i);
            boolean first = i == 0;
            row(LINE, (g, x, y, w) -> {
                int start = x;
                if (mark != null) {
                    if (first) {
                        mark.draw(g, x, y, w);
                    }
                    start += INDENT;
                }
                InterfaceArt.sequence(g, line, start, y, color);
                if (first && end != null) {
                    InterfaceArt.styled(g, end, x + w, y, rightColor, InterfaceArt.Align.RIGHT);
                }
            });
        }
        return this;
    }

    public boolean isEmpty() {
        return rows.isEmpty();
    }

    /** Quantas linhas saem por cima até a última caber em {@code height}; 0 = cabe tudo. */
    public int lastScroll(int height) {
        int used = 0;
        for (int i = rows.size() - 1; i >= 0; i--) {
            used += rows.get(i).height;
            if (used > height) {
                return i + 1;
            }
        }
        return 0;
    }

    /** Desenha a partir da linha {@code scroll} o que couber inteiro em {@code height}, com a rolagem na margem de fora. */
    public void draw(GuiGraphics g, int x, int y, int height, int scroll) {
        int last = lastScroll(height);
        int at = 0;
        for (int i = Math.min(scroll, last); i < rows.size() && at + rows.get(i).height <= height; i++) {
            rows.get(i).painter.draw(g, x, y + at, width);
            at += rows.get(i).height;
        }
        if (last > 0) {
            SheetScreen.scrollbar(g, x + width + 3, y, height, scroll, last, Math.max(1, rows.size() - last));
        }
    }

    private static Font font() {
        return Minecraft.getInstance().font;
    }
}
