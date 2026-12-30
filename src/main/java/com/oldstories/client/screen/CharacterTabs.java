package com.oldstories.client.screen;

import java.util.List;
import java.util.function.Consumer;

import com.oldstories.client.notebook.NotebookPage;

import net.minecraft.client.gui.components.Button;
import net.minecraft.network.chat.Component;

/** Os botões que levam da árvore de skills e do diário para o caderno, enquanto os dois não são páginas dele (docs/INTERFACE_COMBATE.md, T6). */
final class CharacterTabs {
    private CharacterTabs() {}

    private static final int WIDTH = 80;
    private static final int HEIGHT = 16;

    /**
     * Põe os botões em cima do painel. O da página aberta fica desligado.
     *
     * @param add o {@code addRenderableWidget} da tela
     */
    static void addButtons(NotebookPage current, int panelLeft, int panelTop, int panelWidth, Consumer<Button> add) {
        current.opened();
        List<NotebookPage> tabs = List.of(NotebookPage.values());
        int x = panelLeft + (panelWidth - tabs.size() * (WIDTH + 2) + 2) / 2;
        for (NotebookPage tab : tabs) {
            Button button = Button.builder(tab.title(), b -> tab.open()).bounds(x, panelTop - HEIGHT - 2, WIDTH, HEIGHT).build();
            button.active = tab != current;
            add.accept(button);
            x += WIDTH + 2;
        }
    }
}
