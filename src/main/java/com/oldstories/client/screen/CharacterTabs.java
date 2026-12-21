package com.oldstories.client.screen;

import java.util.List;
import java.util.function.Consumer;

import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.components.Button;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.network.chat.Component;

/**
 * As abas da janela do personagem (tecla K): Personagem (atributos) e Skills (árvore, docs/CLASSES_MAGO.md seção 8).
 * A tecla abre a última aba usada.
 */
public final class CharacterTabs {
    private CharacterTabs() {}

    public enum Tab { CHARACTER, SKILLS }

    private static final int WIDTH = 80;
    private static final int HEIGHT = 16;

    private static Tab last = Tab.CHARACTER;

    /** Abre a janela na última aba usada. */
    public static Screen openLast() {
        return create(last);
    }

    public static Screen create(Tab tab) {
        last = tab;
        return tab == Tab.SKILLS ? new SkillTreeScreen() : new CharacterScreen();
    }

    /**
     * Põe os botões das abas em cima do painel. A aba aberta fica desligada (é onde você está).
     *
     * @param add o {@code addRenderableWidget} da tela
     */
    public static void addButtons(Tab current, int panelLeft, int panelTop, int panelWidth, Consumer<Button> add) {
        last = current;
        List<Tab> tabs = List.of(Tab.CHARACTER, Tab.SKILLS);
        int total = tabs.size() * WIDTH + (tabs.size() - 1) * 2;
        int x = panelLeft + (panelWidth - total) / 2;
        for (Tab tab : tabs) {
            Button button = Button.builder(Component.translatable("screen.oldstories.tab." + tab.name().toLowerCase()),
                            b -> Minecraft.getInstance().setScreen(create(tab)))
                    .bounds(x, panelTop - HEIGHT - 2, WIDTH, HEIGHT)
                    .build();
            button.active = tab != current;
            add.accept(button);
            x += WIDTH + 2;
        }
    }
}
