package com.oldstories.client.notebook;

import java.util.List;

import com.oldstories.client.ClientKeys;
import com.oldstories.client.ui.InterfaceArt;
import com.oldstories.client.ui.InterfaceLayout;
import com.oldstories.client.ui.SheetScreen;

import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.network.chat.Component;
import net.minecraft.sounds.SoundEvents;

/** Uma página do caderno aberto (docs/INTERFACE_COMBATE.md 5): o livro, as fitas e as teclas que viram a página. */
public abstract class NotebookScreen extends SheetScreen {
    /** O livro com as fitas, sem a margem vazia da folha. */
    private static final Frame FRAME = new Frame(38, 18, 918, 504);

    private final NotebookPage page;

    protected NotebookScreen(NotebookPage page) {
        super(page.title(), FRAME);
        this.page = page;
    }

    @Override
    protected void init() {
        page.opened();
        super.init();
    }

    @Override
    protected final void renderSheet(GuiGraphics g) {
        ribbons(g);
        int[] book = InterfaceLayout.ints("caderno.livro");
        InterfaceArt.blend();
        g.blit(InterfaceArt.id("textures/gui/caderno.png"), book[0], book[1], 0, 0, book[2], book[3], book[2], book[3]);
        renderPage(g);
    }

    protected abstract void renderPage(GuiGraphics g);

    /** O miolo do livro está debaixo do mouse. */
    protected boolean overBook() {
        int[] book = InterfaceLayout.ints("caderno.livro");
        return hovers(book[0], book[1], book[2], book[3]);
    }

    /** O alto de uma página: o título, a linha miúda e a régua. {@code side}: {@code esquerda} ou {@code direita}. */
    protected static void header(GuiGraphics g, String side, Component title, Component under) {
        int[] page = InterfaceLayout.ints("caderno." + side);
        int center = page[0] + page[2] / 2;
        InterfaceArt.title(g, title, center, InterfaceLayout.number("caderno.titulo_y"), page[2]);
        if (under != null) {
            InterfaceArt.text(g, under, center, InterfaceLayout.number("caderno.subtitulo_y"), InterfaceArt.INK_SOFT, InterfaceArt.Align.CENTER);
        }
        InterfaceArt.rule(g, page[0], page[0] + page[2], InterfaceLayout.number("caderno.regua_y"), null);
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
                String key = to.key() == null || to.key().isUnbound() ? "" : InterfaceArt.keyName(to.key());
                setTip(key.isEmpty() ? to.title() : Component.empty().append(to.title()).append("  [" + key + "]"), x - 2);
            }
            if (!open) {
                hot("fita_" + id, x, y, size[0], size[1], () -> turnTo(to));
            }
            y += InterfaceLayout.number("caderno.fitas.passo");
        }
    }

    @Override
    protected boolean clicks(String id) {
        return !id.startsWith("fita_");
    }

    private void turnTo(NotebookPage to) {
        sound(SoundEvents.BOOK_PAGE_TURN, 1F);
        leave();
        to.open();
    }

    /** Antes de abrir outra página: a mochila devolve o que o mouse carrega. */
    protected void leave() {}

    // --- Teclas ---

    /** Cada tecla do caderno abre a página dela, e fecha se já está nela. */
    @Override
    public boolean keyPressed(int keyCode, int scanCode, int modifiers) {
        for (NotebookPage to : NotebookPage.values()) {
            if (to.key() != null && to.key().matches(keyCode, scanCode)) {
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
}
