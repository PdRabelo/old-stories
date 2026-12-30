package com.oldstories.client.notebook;

import java.util.ArrayList;
import java.util.List;

import javax.annotation.Nullable;

import com.google.gson.JsonArray;
import com.google.gson.JsonObject;
import com.mojang.blaze3d.platform.InputConstants;
import com.mojang.blaze3d.platform.Window;
import com.oldstories.client.ClientKeys;
import com.oldstories.client.ui.InterfaceArt;
import com.oldstories.client.ui.InterfaceLayout;

import net.minecraft.Util;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.client.resources.sounds.SimpleSoundInstance;
import net.minecraft.network.chat.Component;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundEvents;

/**
 * Uma página do caderno aberto (docs/INTERFACE_COMBATE.md 5): a folha, as fitas e o que as páginas dividem.
 *
 * <p>A folha é desenhada em 960x540 e ampliada pelo maior inteiro que couber na janela, em px de verdade: a escala da interface do
 * Minecraft não conta aqui, e o traço nunca embaça. Só uma janela menor que a folha usa fração.
 *
 * <p>A página se redesenha inteira a cada quadro, e o que é clicável se anuncia na hora de se desenhar ({@link #hot}): o clique
 * procura no que o último quadro mostrou.
 */
public abstract class NotebookScreen extends Screen {
    /** O que se lê do canto da folha: o livro com as fitas, sem a margem vazia. */
    private static final int LEFT = 38, TOP = 18, WIDTH = 918, HEIGHT = 504;
    private static final int HOLD_AFTER_MS = 380, HOLD_EVERY_MS = 85;

    private record Hot(String id, int x, int y, int w, int h, Runnable click, boolean repeats) {
        boolean has(double mx, double my) {
            return mx >= x && mx < x + w && my >= y && my < y + h;
        }
    }

    private final NotebookPage page;
    private final List<Hot> hots = new ArrayList<>();
    /** px de verdade por px da folha, e onde o canto (0, 0) dela cai na janela. */
    private double zoom = 1;
    private int offsetX, offsetY;
    protected double mouseX, mouseY;
    /** O que o botão esquerdo está segurando, para o desenho do aperto e a repetição do +. */
    @Nullable
    private String pressed;
    private long nextRepeat;
    @Nullable
    private Component tip;
    /** Onde a dica termina, à esquerda da fita; 0 = ao lado do mouse. */
    private int tipEnd;

    protected NotebookScreen(NotebookPage page) {
        super(page.title());
        this.page = page;
    }

    // --- A folha na janela ---

    @Override
    protected void init() {
        page.opened();
        Window window = minecraft.getWindow();
        zoom = InterfaceArt.zoom(WIDTH, HEIGHT);
        offsetX = (int) Math.round((window.getWidth() - WIDTH * zoom) / 2 - LEFT * zoom);
        offsetY = (int) Math.round((window.getHeight() - HEIGHT * zoom) / 2 - TOP * zoom);
    }

    private double pageX(double guiX) {
        return (guiX * minecraft.getWindow().getGuiScale() - offsetX) / zoom;
    }

    private double pageY(double guiY) {
        return (guiY * minecraft.getWindow().getGuiScale() - offsetY) / zoom;
    }

    @Override
    public void renderBackground(GuiGraphics g, int mx, int my, float partialTick) {
        renderBlurredBackground(partialTick);
        g.fill(0, 0, width, height, 0x73100C10);
    }

    @Override
    public void render(GuiGraphics g, int mx, int my, float partialTick) {
        renderBackground(g, mx, my, partialTick);
        Window window = minecraft.getWindow();
        // o jogo entrega o mouse arredondado para a escala da interface: aqui é preciso o px
        mouseX = pageX(minecraft.mouseHandler.xpos() * window.getGuiScaledWidth() / window.getScreenWidth());
        mouseY = pageY(minecraft.mouseHandler.ypos() * window.getGuiScaledHeight() / window.getScreenHeight());
        hots.clear();
        tip = null;
        tipEnd = 0;
        float scale = (float) (zoom / window.getGuiScale());
        g.pose().pushPose();
        g.pose().translate(offsetX / window.getGuiScale(), offsetY / window.getGuiScale(), 0);
        g.pose().scale(scale, scale, scale);
        ribbons(g);
        int[] book = InterfaceLayout.ints("caderno.livro");
        InterfaceArt.blend();
        g.blit(InterfaceArt.id("textures/gui/caderno.png"), book[0], book[1], 0, 0, book[2], book[3], book[2], book[3]);
        renderPage(g);
        if (tip != null) {
            tip(g, tip);
        }
        g.pose().popPose();
        repeatHeld();
    }

    protected abstract void renderPage(GuiGraphics g);

    /** O miolo do livro está debaixo do mouse. */
    protected boolean overBook() {
        int[] book = InterfaceLayout.ints("caderno.livro");
        return hovers(book[0], book[1], book[2], book[3]);
    }

    protected boolean hovers(int x, int y, int w, int h) {
        return mouseX >= x && mouseX < x + w && mouseY >= y && mouseY < y + h;
    }

    // --- Fitas ---

    private void ribbons(GuiGraphics g) {
        int x = InterfaceLayout.number("caderno.fitas.x");
        int y = InterfaceLayout.number("caderno.fitas.y");
        List<String> order = InterfaceLayout.names("caderno.fitas.ordem");
        for (String id : order) {
            NotebookPage to = NotebookPage.byId(id);
            if (to == null) {
                continue;
            }
            boolean open = to == page;
            int[] size = InterfaceLayout.ints(open ? "caderno.fitas.aberta" : "caderno.fitas.fechada");
            boolean over = hovers(x, y, size[0], size[1]);
            InterfaceArt.sprite(g, open ? "caderno/fita_aberta" : over ? "caderno/fita_mouse" : "caderno/fita", x, y);
            int cx = x + (open ? 31 : 27);
            InterfaceArt.symbol(g, "fita_" + id, cx + 1, y + 22, 0xFF3C0C0A);
            InterfaceArt.symbol(g, "fita_" + id, cx, y + 21, open || over ? InterfaceArt.CREAM : InterfaceArt.dim(InterfaceArt.CREAM, 0.80F));
            if (to.waiting()) {
                InterfaceArt.sprite(g, "caderno/aviso", x + (open ? 47 : 37), y + 3);
            }
            if (over) {
                String key = to.key().isUnbound() ? "" : InterfaceArt.keyName(to.key());
                tipEnd = x - 2;
                tip = key.isEmpty() ? to.title() : Component.empty().append(to.title()).append("  [" + key + "]");
            }
            if (!open) {
                hot("fita_" + id, x, y, size[0], size[1], () -> turnTo(to));
            }
            y += InterfaceLayout.number("caderno.fitas.passo");
        }
    }

    private void turnTo(NotebookPage to) {
        sound(SoundEvents.BOOK_PAGE_TURN, 1F);
        leave();
        to.open();
    }

    /** Antes de abrir outra página: a mochila devolve o que o mouse carrega. */
    protected void leave() {}

    // --- O que se clica ---

    /** Anuncia uma área clicável; devolve se o mouse está nela. */
    protected boolean hot(String id, int x, int y, int w, int h, Runnable click) {
        hots.add(new Hot(id, x, y, w, h, click, false));
        return hovers(x, y, w, h);
    }

    /** O botão de cera (ou de tinta). {@code label} ou {@code symbol}, um dos dois. Devolve se o mouse está nele. */
    protected boolean button(GuiGraphics g, String id, int x, int y, int w, int h, @Nullable Component label, @Nullable String symbol,
                             boolean ink, boolean enabled, boolean repeats, Runnable click) {
        boolean over = enabled && hovers(x, y, w, h);
        boolean down = over && id.equals(pressed);
        String state = !enabled ? "_apagado" : down ? "_aperto" : over ? "_mouse" : "";
        InterfaceArt.sprite(g, (ink ? "caderno/botao_tinta" : "caderno/botao") + state, x, y, w, h);
        int color = !enabled ? InterfaceArt.INK_PALE : ink ? InterfaceArt.INK_SOFT : InterfaceArt.CREAM;
        int push = down ? 1 : 0;
        if (symbol != null) {
            InterfaceArt.symbol(g, symbol, x + w / 2, y + h / 2 + push, color);
        }
        if (label != null) {
            InterfaceArt.text(g, label, x + w / 2, y + (h - 9) / 2 + push, color, InterfaceArt.Align.CENTER);
        }
        if (enabled) {
            hots.add(new Hot(id, x, y, w, h, click, repeats));
        }
        return over;
    }

    @Nullable
    private Hot hotAt(double x, double y) {
        for (int i = hots.size() - 1; i >= 0; i--) {
            if (hots.get(i).has(x, y)) {
                return hots.get(i);
            }
        }
        return null;
    }

    @Override
    public boolean mouseClicked(double guiX, double guiY, int button) {
        mouseX = pageX(guiX);
        mouseY = pageY(guiY);
        Hot hot = button == InputConstants.MOUSE_BUTTON_LEFT ? hotAt(mouseX, mouseY) : null;
        if (hot == null) {
            return pageClicked(button);
        }
        pressed = hot.id;
        nextRepeat = Util.getMillis() + HOLD_AFTER_MS;
        if (!hot.id.startsWith("fita_")) {
            sound(SoundEvents.UI_BUTTON_CLICK.value(), 1F);
        }
        hot.click.run();
        return true;
    }

    /** O botão seguro repete, se ele é de repetir (o + dos atributos). */
    private void repeatHeld() {
        if (pressed == null || Util.getMillis() < nextRepeat) {
            return;
        }
        Hot hot = hotAt(mouseX, mouseY);
        if (hot != null && hot.repeats && hot.id.equals(pressed)) {
            hot.click.run();
        }
        nextRepeat = Util.getMillis() + HOLD_EVERY_MS;
    }

    @Override
    public boolean mouseReleased(double guiX, double guiY, int button) {
        mouseX = pageX(guiX);
        mouseY = pageY(guiY);
        if (button == InputConstants.MOUSE_BUTTON_LEFT && pressed != null) {
            pressed = null;
            return true;
        }
        return pageReleased(button);
    }

    @Override
    public boolean mouseDragged(double guiX, double guiY, int button, double dx, double dy) {
        double toPage = minecraft.getWindow().getGuiScale() / zoom;
        mouseX = pageX(guiX);
        mouseY = pageY(guiY);
        return pressed != null || pageDragged(button, dx * toPage, dy * toPage);
    }

    protected boolean pageClicked(int button) {
        return false;
    }

    protected boolean pageReleased(int button) {
        return false;
    }

    protected boolean pageDragged(int button, double dx, double dy) {
        return false;
    }

    // --- Teclas ---

    /** Cada tecla do caderno abre a página dela, e fecha se já está nela. */
    @Override
    public boolean keyPressed(int keyCode, int scanCode, int modifiers) {
        for (NotebookPage to : NotebookPage.values()) {
            if (to.key().matches(keyCode, scanCode)) {
                if (to == page) {
                    onClose();
                } else {
                    turnTo(to);
                }
                return true;
            }
        }
        if (ClientKeys.NOTEBOOK.matches(keyCode, scanCode) || minecraft.options.keyInventory.matches(keyCode, scanCode)) {
            onClose();
            return true;
        }
        return super.keyPressed(keyCode, scanCode, modifiers);
    }

    @Override
    public boolean isPauseScreen() {
        return false;
    }

    // --- Dica e som ---

    protected void setTip(Component text) {
        tip = text;
    }

    /** O nome curto do que está debaixo do mouse, numa chapinha ao lado dele. */
    private void tip(GuiGraphics g, Component text) {
        int w = InterfaceArt.width(InterfaceArt.body(text)) + 16;
        int x = tipEnd > 0 ? tipEnd - w : (int) Math.min(mouseX + 12, LEFT + WIDTH - w);
        int y = (int) Math.max(TOP, mouseY - (tipEnd > 0 ? 10 : 22));
        g.pose().pushPose();
        g.pose().translate(0, 0, 700);
        InterfaceArt.sprite(g, "caderno/tecla", x, y, w, 19);
        InterfaceArt.text(g, text, x + 8, y + 5, InterfaceArt.CREAM);
        g.pose().popPose();
    }

    protected static void sound(SoundEvent sound, float pitch) {
        Minecraft.getInstance().getSoundManager().play(SimpleSoundInstance.forUI(sound, pitch));
    }

    // --- Laboratório ---

    /** Onde está cada coisa clicável, na escala da interface: a cena do laboratório clica pelo nome. */
    public JsonObject measure() {
        JsonObject out = new JsonObject();
        for (Hot hot : hots) {
            out.add(hot.id, guiPoint(hot.x + hot.w / 2.0, hot.y + hot.h / 2.0));
        }
        return out;
    }

    protected final JsonArray guiPoint(double x, double y) {
        double gui = minecraft.getWindow().getGuiScale();
        JsonArray at = new JsonArray();
        at.add((x * zoom + offsetX) / gui);
        at.add((y * zoom + offsetY) / gui);
        return at;
    }
}
