package com.oldstories.client.ui;

import java.util.ArrayList;
import java.util.List;

import javax.annotation.Nullable;

import com.google.gson.JsonArray;
import com.google.gson.JsonObject;
import com.mojang.blaze3d.platform.InputConstants;
import com.mojang.blaze3d.platform.Window;
import com.mojang.blaze3d.systems.RenderSystem;

import net.minecraft.Util;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.client.resources.sounds.SimpleSoundInstance;
import net.minecraft.network.chat.Component;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundEvents;

/**
 * Uma tela do jogo na folha de 960x540 (docs/INTERFACE_COMBATE.md 6.1): o caderno, a loja, a conversa, o cartaz de perto e a morte.
 *
 * <p>A folha é ampliada pelo maior inteiro que couber na janela, em px de verdade: a escala da interface do Minecraft não conta aqui,
 * e o traço nunca embaça. Só uma janela menor que o quadro usa fração.
 *
 * <p>A tela se redesenha inteira a cada quadro, e o que é clicável se anuncia na hora de se desenhar ({@link #hot}): o clique procura
 * no que o último quadro mostrou.
 */
public abstract class SheetScreen extends Screen {
    private static final int HOLD_AFTER_MS = 380, HOLD_EVERY_MS = 85;

    /** O pedaço da folha que tem de caber na janela, sem as margens vazias. */
    public record Frame(int left, int top, int width, int height) {}

    private record Hot(String id, int x, int y, int w, int h, Runnable click, boolean repeats) {
        boolean has(double mx, double my) {
            return mx >= x && mx < x + w && my >= y && my < y + h;
        }
    }

    private final Frame frame;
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

    protected SheetScreen(Component title, Frame frame) {
        super(title);
        this.frame = frame;
    }

    // --- A folha na janela ---

    /** Onde o quadro encosta na janela: 0 = no alto, 0,5 = no meio, 1 = no pé. */
    protected double anchor() {
        return 0.5;
    }

    /** O mesmo, na horizontal: 0 = na esquerda, 1 = na direita. */
    protected double anchorX() {
        return 0.5;
    }

    @Override
    protected void init() {
        Window window = minecraft.getWindow();
        zoom = InterfaceArt.zoom(frame.width, frame.height);
        offsetX = (int) Math.round((window.getWidth() - frame.width * zoom) * anchorX() - frame.left * zoom);
        offsetY = (int) Math.round((window.getHeight() - frame.height * zoom) * anchor() - frame.top * zoom);
    }

    private double pageX(double guiX) {
        return (guiX * minecraft.getWindow().getGuiScale() - offsetX) / zoom;
    }

    private double pageY(double guiY) {
        return (guiY * minecraft.getWindow().getGuiScale() - offsetY) / zoom;
    }

    /** Um ponto da folha em px da interface do Minecraft, para o que não se desenha nela. */
    protected int guiX(int x) {
        return (int) ((offsetX + x * zoom) / minecraft.getWindow().getGuiScale());
    }

    protected int guiY(int y) {
        return (int) ((offsetY + y * zoom) / minecraft.getWindow().getGuiScale());
    }

    @Override
    public void renderBackground(GuiGraphics g, int mx, int my, float partialTick) {
        renderBlurredBackground(partialTick);
        g.fill(0, 0, width, height, 0x73100C10);
    }

    @Override
    public final void render(GuiGraphics g, int mx, int my, float partialTick) {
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
        renderSheet(g);
        if (tip != null) {
            tip(g, tip);
        }
        g.pose().popPose();
        repeatHeld();
    }

    protected abstract void renderSheet(GuiGraphics g);

    public boolean hovers(int x, int y, int w, int h) {
        return mouseX >= x && mouseX < x + w && mouseY >= y && mouseY < y + h;
    }

    /** O que {@code draw} desenhar não passa deste retângulo da folha. O recorte é no px da tela: a escala da interface não o entorta. */
    protected void clipped(GuiGraphics g, int x, int y, int w, int h, Runnable draw) {
        g.flush();
        int x0 = (int) Math.round(offsetX + x * zoom);
        int y0 = (int) Math.round(offsetY + y * zoom);
        int x1 = (int) Math.round(offsetX + (x + w) * zoom);
        int y1 = (int) Math.round(offsetY + (y + h) * zoom);
        RenderSystem.enableScissor(x0, minecraft.getWindow().getHeight() - y1, Math.max(0, x1 - x0), Math.max(0, y1 - y0));
        try {
            draw.run();
            g.flush();
        } finally {
            RenderSystem.disableScissor();
        }
    }

    // --- O que se clica ---

    /** Anuncia uma área clicável; devolve se o mouse está nela. */
    protected boolean hot(String id, int x, int y, int w, int h, Runnable click) {
        hots.add(new Hot(id, x, y, w, h, click, false));
        return hovers(x, y, w, h);
    }

    /** O botão de cera (ou de tinta). {@code label} ou {@code symbol}, um dos dois. Devolve se o mouse está nele. */
    public boolean button(GuiGraphics g, String id, int x, int y, int w, int h, @Nullable Component label, @Nullable String symbol,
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

    /** O botão do conjunto {@code botao} do layout: x, y, largura, altura. */
    protected boolean button(GuiGraphics g, String id, int[] at, Component label, boolean ink, boolean enabled, Runnable click) {
        return button(g, id, at[0], at[1], at[2], at[3], label, null, ink, enabled, false, click);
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
        if (clicks(hot.id)) {
            sound(SoundEvents.UI_BUTTON_CLICK.value(), 1F);
        }
        hot.click.run();
        return true;
    }

    /** O botão esquerdo ainda está segurando {@code id} (o que pede confirmação longa). */
    protected boolean holding(String id) {
        return id.equals(pressed);
    }

    /** Se apertar {@code id} faz o som de botão (o que tem o som dele, não). */
    protected boolean clicks(String id) {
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

    @Override
    public boolean mouseScrolled(double guiX, double guiY, double scrollX, double scrollY) {
        mouseX = pageX(guiX);
        mouseY = pageY(guiY);
        return scrollY != 0 && pageScrolled(scrollY > 0 ? -1 : 1);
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

    /** @param by 1 = para baixo, -1 = para cima */
    protected boolean pageScrolled(int by) {
        return false;
    }

    @Override
    public boolean isPauseScreen() {
        return false;
    }

    // --- Rolagem, dica e som ---

    /** O risco com o pino: {@code first} é a primeira linha à vista, de 0 a {@code last}. Sem o que rolar, nada. */
    protected static void scrollbar(GuiGraphics g, int x, int y, int h, int first, int last, int shown) {
        if (last > 0) {
            int pin = Math.max(18, h * shown / (shown + last));
            InterfaceArt.sprite(g, "caderno/rolagem", x, y, 9, h);
            InterfaceArt.sprite(g, "caderno/rolagem_pino", x, y + (h - pin) * Math.min(first, last) / last, 9, pin);
        }
    }

    protected void setTip(Component text) {
        tip = text;
    }

    /** A dica que termina em {@code end}, à esquerda do que ela nomeia. */
    protected void setTip(Component text, int end) {
        tip = text;
        tipEnd = end;
    }

    /** O nome curto do que está debaixo do mouse, numa chapinha ao lado dele. */
    private void tip(GuiGraphics g, Component text) {
        int w = InterfaceArt.width(InterfaceArt.body(text)) + 16;
        int x = tipEnd > 0 ? tipEnd - w : (int) Math.min(mouseX + 12, frame.left + frame.width - w);
        int y = (int) Math.max(frame.top, mouseY - (tipEnd > 0 ? 10 : 22));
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
