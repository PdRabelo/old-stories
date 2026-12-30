package com.oldstories.client.screen;

import com.oldstories.client.ui.InterfaceArt;
import com.oldstories.client.ui.InterfaceLayout;
import com.oldstories.client.ui.PosterNote;
import com.oldstories.client.ui.SheetScreen;
import com.oldstories.client.ui.TextColumn;
import com.oldstories.network.OpenPosterPayload;
import com.oldstories.network.PosterActionPayload;

import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.network.chat.Component;
import net.neoforged.neoforge.network.PacketDistributor;

/** O cartaz da parede visto de perto (docs/HISTORIA_MODELO.md 13.5): uma folha com o cartaz, o que a quest pede e o que ela paga. */
public final class PosterScreen extends SheetScreen {
    private static final int BUTTON_W = 168, BUTTON_H = 25;

    private final OpenPosterPayload view;
    private int scroll;

    public PosterScreen(OpenPosterPayload view) {
        super(Component.literal(view.title()), frame());
        this.view = view;
    }

    private static Frame frame() {
        int[] page = InterfaceLayout.ints("cartaz.folha");
        return new Frame(page[0], page[1] - 6, page[2], page[3] + 12);
    }

    @Override
    protected void renderSheet(GuiGraphics g) {
        int[] page = InterfaceLayout.ints("cartaz.folha");
        InterfaceArt.sprite(g, "caderno/folha_solta", page[0], page[1], page[2], page[3]);
        int[] poster = InterfaceLayout.ints("cartaz.cartaz");
        PosterNote.poster(g, view.summary(), view.stamp(), poster[0], poster[1], 2);

        int[] beside = InterfaceLayout.ints("cartaz.ao_lado");
        TextColumn facts = new TextColumn(beside[2]).bold(getTitle(), InterfaceArt.INK).gap(5);
        PosterNote.objectives(facts, view.objectives());
        PosterNote.turnIn(facts, view.turnIn(), view.stamp().equals("ready"));
        PosterNote.reward(facts, view.reward()).draw(g, beside[0], beside[1], beside[3], 0);

        int[] under = InterfaceLayout.ints("cartaz.embaixo");
        TextColumn words = new TextColumn(under[2]).text(Component.literal(view.description()), InterfaceArt.INK);
        view.notes().forEach(note -> words.gap(5).text(note, InterfaceArt.INK_SOFT));
        scroll = Math.max(0, Math.min(scroll, words.lastScroll(under[3])));
        words.draw(g, under[0], under[1], under[3], scroll);

        int y = InterfaceLayout.number("cartaz.botoes_y");
        int center = page[0] + page[2] / 2;
        boolean offered = view.button() == OpenPosterPayload.Button.ACCEPT && view.pos().isPresent();
        button(g, "voltar", new int[] {offered ? center - BUTTON_W - 8 : center - BUTTON_W / 2, y, BUTTON_W, BUTTON_H},
                Component.translatable("poster.oldstories.view.back"), true, true, this::onClose);
        if (offered) {
            button(g, "aceitar", new int[] {center + 8, y, BUTTON_W, BUTTON_H}, Component.translatable("poster.oldstories.view.accept"),
                    false, true, () -> PacketDistributor.sendToServer(PosterActionPayload.accept(view.pos().get())));
        }
    }

    @Override
    protected boolean pageScrolled(int by) {
        scroll += by;
        return true;
    }
}
