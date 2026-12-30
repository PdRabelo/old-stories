package com.oldstories.client.notebook;

import java.util.List;

import javax.annotation.Nullable;

import com.oldstories.client.ClientQuestLog;
import com.oldstories.client.ui.InterfaceArt;
import com.oldstories.client.ui.InterfaceArt.Align;
import com.oldstories.client.ui.InterfaceLayout;
import com.oldstories.client.ui.PosterNote;
import com.oldstories.client.ui.TextColumn;
import com.oldstories.network.OpenPosterPayload;
import com.oldstories.network.PosterActionPayload;
import com.oldstories.network.SyncQuestLogPayload.Entry;
import com.oldstories.network.SyncQuestLogPayload.Objective;
import com.oldstories.quest.QuestManager;

import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.FormattedCharSequence;
import net.neoforged.neoforge.network.PacketDistributor;

/**
 * A página do diário: à esquerda as quests e, embaixo, os contratos da Guilda como os cartazes arrancados do quadro
 * (docs/HISTORIA_MODELO.md 13.5); à direita o que foi escolhido.
 */
public final class DiaryScreen extends NotebookScreen {
    private enum Shelf {
        OPEN("open"), DONE("done"), FACTIONS("factions");

        final String id;

        Shelf(String id) {
            this.id = id;
        }
    }

    private static Shelf shelf = Shelf.OPEN;
    @Nullable
    private static ResourceLocation chosen;

    /** O contrato escolhido como o servidor o contou: só ele sabe o prêmio e quantas vezes já foi feito. */
    @Nullable
    private OpenPosterPayload view;
    private int listScroll, textScroll;

    public DiaryScreen() {
        super(NotebookPage.DIARY);
    }

    @Override
    protected void init() {
        super.init();
        ask(chosen());
    }

    /** O servidor respondeu com o contrato pedido. */
    public void show(OpenPosterPayload payload) {
        view = payload;
    }

    private static List<Entry> contracts() {
        return ClientQuestLog.active().stream().filter(Entry::contract).toList();
    }

    private static List<Entry> quests() {
        return ClientQuestLog.active().stream().filter(entry -> !entry.contract()).toList();
    }

    /** O que a página da direita mostra: a escolhida ou, se ela acabou, a primeira. */
    @Nullable
    private static Entry chosen() {
        Entry first = null;
        for (Entry entry : ClientQuestLog.active()) {
            if (entry.id().equals(chosen)) {
                return entry;
            }
            if (first == null || first.contract() && !entry.contract()) {
                first = entry;
            }
        }
        return first;
    }

    private void choose(Entry entry) {
        chosen = entry.id();
        textScroll = 0;
        ask(entry);
    }

    private static void ask(@Nullable Entry entry) {
        if (entry != null && entry.contract()) {
            PacketDistributor.sendToServer(PosterActionPayload.onQuest(PosterActionPayload.Action.VIEW_CONTRACT, entry.id()));
        }
    }

    // --- Página da esquerda ---

    @Override
    protected void renderPage(GuiGraphics g) {
        header(g, "esquerda", getTitle(), null);
        shelves(g);
        Entry about = chosen();
        switch (shelf) {
            case OPEN -> open(g, about);
            case DONE -> done(g);
            case FACTIONS -> factions(g);
        }
        contracts(g, about);
        if (about != null) {
            if (about.contract()) {
                contract(g, about);
            } else {
                quest(g, about);
            }
        }
    }

    private void shelves(GuiGraphics g) {
        int[] at = InterfaceLayout.ints("diario.filtros");         // x, y, largura, altura, passo
        for (Shelf to : Shelf.values()) {
            int x = at[0] + to.ordinal() * at[4];
            if (to == shelf) {
                InterfaceArt.sprite(g, "caderno/botao", x, at[1] - 2, at[2], at[3]);
            }
            boolean over = hot("filtro_" + to.id, x, at[1] - 2, at[2], at[3], () -> {
                shelf = to;
                listScroll = 0;
            });
            InterfaceArt.text(g, Component.translatable("screen.oldstories.notebook.quests." + to.id), x + at[2] / 2, at[1] + 4,
                    to == shelf ? InterfaceArt.CREAM : over ? InterfaceArt.RED : InterfaceArt.INK_SOFT, Align.CENTER);
        }
    }

    private void open(GuiGraphics g, @Nullable Entry about) {
        List<Entry> quests = quests();
        if (quests.isEmpty()) {
            nothing(g, Component.translatable("screen.oldstories.notebook.quests.none"));
            return;
        }
        int[] area = InterfaceLayout.ints("diario.lista");
        int step = InterfaceLayout.number("diario.linha");
        int shown = area[3] / step;
        listScroll = Math.max(0, Math.min(listScroll, quests.size() - shown));
        for (int i = 0; i < Math.min(shown, quests.size()); i++) {
            Entry entry = quests.get(listScroll + i);
            int y = area[1] + i * step;
            boolean here = about != null && entry.id().equals(about.id());
            boolean over = hot("quest_" + entry.id().getPath(), area[0], y, area[2], step, () -> choose(entry));
            if (here) {
                InterfaceArt.sprite(g, "caderno/realce", area[0], y, area[2], step - 1);
            }
            if (entry.ready()) {
                InterfaceArt.symbol(g, "miudo_visto", area[0] + 13, y + 12, InterfaceArt.GREEN);
            } else if (here) {
                InterfaceArt.symbol(g, "miudo_direita", area[0] + 13, y + 12, InterfaceArt.RED);
            }
            Objective next = entry.objectives().stream().filter(o -> !o.done()).findFirst().orElse(null);
            String count = next == null || next.required() < 2 ? "" : next.progress() + "/" + next.required();
            InterfaceArt.text(g, count, area[0] + area[2] - 12, y + 8, InterfaceArt.INK_SOFT, Align.RIGHT);
            InterfaceArt.fitted(g, Component.literal(entry.name()), area[0] + 26, y + 8, area[2] - 80,
                    over && !here ? InterfaceArt.RED : InterfaceArt.INK);
        }
        scrollbar(g, area[0] + area[2] + 2, area[1], area[3], listScroll, quests.size() - shown, shown);
    }

    private void done(GuiGraphics g) {
        List<String> names = ClientQuestLog.completed();
        TextColumn column = column("diario.lista");
        for (int i = names.size() - 1; i >= 0; i--) {              // a última entregue em cima
            column.item("miudo_visto", InterfaceArt.GREEN, Component.literal(names.get(i)), InterfaceArt.INK_SOFT, null, 0);
        }
        list(g, column, "screen.oldstories.notebook.quests.none_done");
    }

    private void factions(GuiGraphics g) {
        TextColumn column = column("diario.lista");
        for (String faction : ClientQuestLog.factions()) {
            column.item("miudo_direita", InterfaceArt.INK_SOFT, Component.literal(faction), InterfaceArt.INK, null, 0);
        }
        list(g, column, "screen.oldstories.notebook.quests.no_factions");
    }

    private static TextColumn column(String at) {
        return new TextColumn(InterfaceLayout.ints(at)[2]);
    }

    private void list(GuiGraphics g, TextColumn column, String nothing) {
        int[] area = InterfaceLayout.ints("diario.lista");
        if (column.isEmpty()) {
            nothing(g, Component.translatable(nothing));
        }
        listScroll = Math.max(0, Math.min(listScroll, column.lastScroll(area[3])));
        column.draw(g, area[0], area[1] + 4, area[3] - 4, listScroll);
    }

    private static void nothing(GuiGraphics g, Component text) {
        int[] area = InterfaceLayout.ints("diario.lista");
        InterfaceArt.text(g, text, area[0] + area[2] / 2, area[1] + 80, InterfaceArt.INK_PALE, Align.CENTER);
    }

    // --- Contratos ---

    private void contracts(GuiGraphics g, @Nullable Entry about) {
        List<Entry> contracts = contracts();
        int[] page = InterfaceLayout.ints("caderno.esquerda");
        InterfaceArt.rule(g, page[0], page[0] + page[2], InterfaceLayout.number("diario.contratos_y"),
                Component.translatable("screen.oldstories.notebook.contracts", contracts.size(), QuestManager.MAX_ACTIVE_CONTRACTS).getString());
        int[] at = InterfaceLayout.ints("diario.cartazes");
        for (int i = 0; i < QuestManager.MAX_ACTIVE_CONTRACTS; i++) {
            int x = at[0] + i * at[2], y = at[1], w = PosterNote.WIDTH, h = PosterNote.HEIGHT;
            if (i >= contracts.size()) {
                InterfaceArt.sprite(g, "caderno/lugar_fechado", x, y, w, h);
                continue;
            }
            Entry entry = contracts.get(i);
            boolean here = about != null && entry.id().equals(about.id());
            if (here) {
                InterfaceArt.sprite(g, "caderno/realce", x - 12, y - 9, w + 24, h + 56);
            }
            boolean over = hot("contrato_" + i, x, y, w, h, () -> choose(entry));
            PosterNote.poster(g, entry.poster().orElseThrow(), entry.ready() ? "ready" : "", x, y - (over && !here ? 2 : 0), 1);
            int line = y + InterfaceLayout.number("diario.nome_dy");
            List<FormattedCharSequence> name = font.split(InterfaceArt.body(entry.poster().get().name()), at[2] - 8);
            for (FormattedCharSequence part : name.subList(0, Math.min(2, name.size()))) {
                InterfaceArt.sequence(g, part, x + (w - font.width(part)) / 2, line, over ? InterfaceArt.RED : InterfaceArt.INK);
                line += 14;
            }
            if (!entry.objectives().isEmpty()) {
                Objective first = entry.objectives().get(0);
                InterfaceArt.text(g, first.progress() + "/" + first.required(), x + w / 2, line + 1,
                        entry.ready() ? InterfaceArt.GREEN : InterfaceArt.INK_SOFT, Align.CENTER);
            }
        }
    }

    // --- Página da direita ---

    private void quest(GuiGraphics g, Entry entry) {
        header(g, "direita", Component.literal(entry.name()), null);
        int[] at = InterfaceLayout.ints("diario.texto");
        TextColumn column = new TextColumn(at[2]).text(Component.literal(entry.description()), InterfaceArt.INK);
        column.rule(Component.translatable("screen.oldstories.notebook.objectives"));
        PosterNote.turnIn(PosterNote.objectives(column, entry.objectives()), entry.turnIn(), entry.ready());
        scrolled(g, column, at);
    }

    private void contract(GuiGraphics g, Entry entry) {
        header(g, "direita", Component.literal(entry.name()), null);
        int[] poster = InterfaceLayout.ints("diario.cartaz");
        PosterNote.poster(g, entry.poster().orElseThrow(), entry.ready() ? "ready" : "", poster[0], poster[1], 2);
        OpenPosterPayload told = view != null && view.quest().equals(entry.id()) ? view : null;
        int[] beside = InterfaceLayout.ints("diario.ao_lado");
        TextColumn column = PosterNote.objectives(new TextColumn(beside[2]), entry.objectives());
        PosterNote.turnIn(column, entry.turnIn(), entry.ready());
        if (told != null) {
            PosterNote.reward(column, told.reward());
        }
        column.draw(g, beside[0], beside[1], beside[3], 0);
        int[] under = InterfaceLayout.ints("diario.embaixo");
        TextColumn words = new TextColumn(under[2]).text(Component.literal(entry.description()), InterfaceArt.INK);
        if (told != null) {
            told.notes().forEach(note -> words.gap(5).text(note, InterfaceArt.INK_SOFT));
        }
        scrolled(g, words, under);
        button(g, "desistir", InterfaceLayout.ints("diario.botao"), Component.translatable("poster.oldstories.view.abandon"), true, true,
                () -> PacketDistributor.sendToServer(PosterActionPayload.onQuest(PosterActionPayload.Action.ABANDON, entry.id())));
    }

    private void scrolled(GuiGraphics g, TextColumn column, int[] at) {
        textScroll = Math.max(0, Math.min(textScroll, column.lastScroll(at[3])));
        column.draw(g, at[0], at[1], at[3], textScroll);
    }

    @Override
    protected boolean pageScrolled(int by) {
        if (mouseX >= InterfaceLayout.ints("caderno.direita")[0]) {
            textScroll += by;
        } else {
            listScroll += by;
        }
        return true;
    }
}
