package com.oldstories.client.screen;

import java.util.List;

import javax.annotation.Nullable;

import com.oldstories.client.ui.InterfaceArt;
import com.oldstories.client.ui.InterfaceLayout;
import com.oldstories.client.ui.SheetScreen;
import com.oldstories.client.ui.TextColumn;
import com.oldstories.mixin.client.DeathScreenAccessor;

import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.screens.DeathScreen;
import net.minecraft.client.gui.screens.GenericMessageScreen;
import net.minecraft.client.gui.screens.TitleScreen;
import net.minecraft.network.chat.Component;
import net.minecraft.util.FormattedCharSequence;
import net.neoforged.neoforge.client.event.ScreenEvent;

/** A morte, no lugar da tela do jogo: uma página arrancada com o que derrubou o jogador, Levantar e Sair. */
public final class FallenScreen extends SheetScreen {
    /** Quem morre apertando o mouse não levanta sem querer. */
    private static final int WAIT_TICKS = 20;

    @Nullable
    private final Component cause;
    private final boolean hardcore;
    private int ticks;
    private boolean rising;

    private FallenScreen(@Nullable Component cause, boolean hardcore) {
        super(Component.translatable("screen.oldstories.fallen"), frame());
        this.cause = cause;
        this.hardcore = hardcore;
    }

    public static void onOpening(ScreenEvent.Opening event) {
        if (event.getNewScreen() instanceof DeathScreen screen) {
            DeathScreenAccessor told = (DeathScreenAccessor) screen;
            event.setNewScreen(new FallenScreen(told.oldstories$cause(), told.oldstories$hardcore()));
        }
    }

    private static Frame frame() {
        int[] page = InterfaceLayout.ints("morte.folha");
        return new Frame(page[0] + page[2] / 2 - 459, page[1] + page[3] / 2 - 252, 918, 504);      // na escala do caderno
    }

    @Override
    public void renderBackground(GuiGraphics g, int mx, int my, float partialTick) {
        renderBlurredBackground(partialTick);
        g.fillGradient(0, 0, width, height, 0x90200808, 0xD0100404);
    }

    @Override
    protected void renderSheet(GuiGraphics g) {
        int[] page = InterfaceLayout.ints("morte.folha");
        int center = page[0] + page[2] / 2;
        InterfaceArt.sprite(g, "caderno/folha_solta", page[0], page[1], page[2], page[3]);
        InterfaceArt.title(g, getTitle(), center, InterfaceLayout.number("morte.titulo_y"), page[2] - 60);
        InterfaceArt.rule(g, page[0] + 40, page[0] + page[2] - 40, InterfaceLayout.number("morte.regua_y"), null);
        if (cause != null) {
            int y = InterfaceLayout.number("morte.causa_y");
            List<FormattedCharSequence> lines = font.split(InterfaceArt.body(cause), page[2] - 80);
            for (FormattedCharSequence line : lines.subList(0, Math.min(4, lines.size()))) {
                InterfaceArt.sequence(g, line, center - font.width(line) / 2, y, InterfaceArt.INK_SOFT);
                y += TextColumn.LINE;
            }
        }
        boolean ready = ticks >= WAIT_TICKS && !rising;
        int y = InterfaceLayout.number("morte.botoes_y");
        button(g, "sair", new int[] {center - 166, y, 158, 26}, Component.translatable("screen.oldstories.fallen.leave"), true, ready, () ->
                minecraft.getReportingContext().draftReportHandled(minecraft, this, this::toTitle, true));
        button(g, "levantar", new int[] {center + 8, y, 158, 26}, Component.translatable(hardcore ? "deathScreen.spectate"
                : "screen.oldstories.fallen.rise"), false, ready, () -> {
            rising = true;
            minecraft.player.respawn();
        });
    }

    private void toTitle() {
        if (minecraft.level != null) {
            minecraft.level.disconnect();
        }
        minecraft.disconnect(new GenericMessageScreen(Component.translatable("menu.savingLevel")));
        minecraft.setScreen(new TitleScreen());
    }

    /** O jogo só fecha a tela dele quando o corpo volta: esta se fecha sozinha. */
    @Override
    public void tick() {
        ticks++;
        if (minecraft.player != null && !minecraft.player.isDeadOrDying()) {
            minecraft.setScreen(null);
        }
    }

    @Override
    public boolean shouldCloseOnEsc() {
        return false;
    }
}
