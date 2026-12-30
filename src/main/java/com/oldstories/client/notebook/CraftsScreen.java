package com.oldstories.client.notebook;

import java.util.List;

import com.oldstories.client.ClientProfessions;
import com.oldstories.client.ClientSmithKnowledge;
import com.oldstories.client.ui.InterfaceArt;
import com.oldstories.client.ui.InterfaceArt.Align;
import com.oldstories.client.ui.InterfaceLayout;
import com.oldstories.client.ui.TextColumn;
import com.oldstories.network.SyncProfessionsPayload;
import com.oldstories.network.SyncSmithKnowledgePayload;

import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.item.ItemStack;

/** A página dos ofícios (docs/OFICIOS_FERRARIA.md 4.2): a coleta à esquerda e o ofício à direita, com o que cada nível abre. */
public final class CraftsScreen extends NotebookScreen {
    private int gatherScroll, craftScroll;

    public CraftsScreen() {
        super(NotebookPage.CRAFTS);
    }

    @Override
    protected void renderPage(GuiGraphics g) {
        gatherScroll = side(g, true, gatherScroll);
        craftScroll = side(g, false, craftScroll);
    }

    /** Desenha um dos dois ofícios e devolve a rolagem dele, já dentro do que há para rolar. */
    private int side(GuiGraphics g, boolean gathering, int scroll) {
        String side = gathering ? "esquerda" : "direita";
        int[] page = InterfaceLayout.ints("caderno." + side);
        Component slot = Component.translatable(gathering ? "screen.oldstories.notebook.gathering" : "screen.oldstories.notebook.craft");
        SyncProfessionsPayload.Entry craft = ClientProfessions.slot(gathering);
        if (craft == null) {
            header(g, side, slot, null);
            InterfaceArt.text(g, Component.translatable("screen.oldstories.notebook.no_craft"), page[0] + page[2] / 2, 190, InterfaceArt.INK_PALE,
                    Align.CENTER);
            return 0;
        }
        header(g, side, Component.literal(craft.name()), Component.translatable("screen.oldstories.notebook.class_level", slot, craft.level()));
        int[] icon = InterfaceLayout.ints("oficios.icone");
        InterfaceArt.sprite(g, "caderno/lugar", page[0] + icon[0], icon[1], icon[2], icon[2]);
        InterfaceArt.icon(g, stack(craft.icon()), page[0] + icon[0] + 6, icon[1] + 6, 64, false);
        int[] text = InterfaceLayout.ints("oficios.texto");
        String rest = TextColumn.beside(g, craft.description(), new int[] {page[0] + text[0], text[1], text[2], text[3]});
        meter(g, page[0], craft);

        int[] body = InterfaceLayout.ints("oficios.corpo");
        TextColumn column = new TextColumn(body[2]).continued(rest, InterfaceArt.INK);
        for (SyncProfessionsPayload.Unlock unlock : craft.unlocks()) {
            boolean open = craft.level() >= unlock.level();
            column.item(open ? "miudo_visto" : "miudo_cadeado", open ? InterfaceArt.GREEN : InterfaceArt.INK_PALE, Component.literal(unlock.text()),
                    open ? InterfaceArt.INK : InterfaceArt.INK_PALE, level(unlock.level()), InterfaceArt.INK_PALE);
        }
        if (craft.id().equals(ClientSmithKnowledge.profession())) {
            known(column, craft.level(), false);
            known(column, craft.level(), true);
        }
        int kept = Math.max(0, Math.min(scroll, column.lastScroll(body[3])));
        column.draw(g, page[0] + body[0], body[1], body[3], kept);
        return kept;
    }

    private static void meter(GuiGraphics g, int left, SyncProfessionsPayload.Entry craft) {
        int[] at = InterfaceLayout.ints("oficios.medidor");
        int x = left + at[0];
        InterfaceArt.text(g, craft.xpToNext() > 0 ? Component.translatable("screen.oldstories.notebook.xp", craft.xp(), craft.xpToNext())
                : Component.translatable("screen.oldstories.notebook.max_level"), x, at[1] - 14, InterfaceArt.INK_SOFT);
        InterfaceArt.sprite(g, "caderno/medidor", x, at[1], at[2], 9);
        float part = craft.xpToNext() > 0 ? Math.min(1F, craft.xp() / (float) craft.xpToNext()) : 1F;
        InterfaceArt.sprite(g, "caderno/medidor_cheio", x + 2, at[1] + 2, Math.round((at[2] - 4) * part), 5);
    }

    /** As receitas ou as ligas que o ferreiro sabe; a que pede nível acima do dele fica apagada. */
    private static void known(TextColumn column, int level, boolean alloys) {
        List<SyncSmithKnowledgePayload.Entry> known = ClientSmithKnowledge.entries().stream()
                .filter(entry -> entry.alloy() == alloys && entry.known()).toList();
        if (known.isEmpty()) {
            return;
        }
        column.rule(Component.translatable(alloys ? "screen.oldstories.notebook.alloys" : "screen.oldstories.notebook.recipes"));
        for (SyncSmithKnowledgePayload.Entry entry : known) {
            boolean open = level >= entry.level();
            ItemStack item = stack(entry.icon());
            boolean detailed = !entry.detail().getString().isBlank();
            column.row(36, (g, x, y, w) -> {
                InterfaceArt.icon(g, item, x, y, 32, false);
                InterfaceArt.fitted(g, entry.name(), x + 42, y + (detailed ? 5 : 12), w - 110, open ? InterfaceArt.INK : InterfaceArt.INK_PALE);
                if (detailed) {
                    InterfaceArt.fitted(g, entry.detail(), x + 42, y + 20, w - 110, open ? InterfaceArt.INK_SOFT : InterfaceArt.INK_PALE);
                }
                InterfaceArt.text(g, level(entry.level()), x + w, y + 12, InterfaceArt.INK_PALE, Align.RIGHT);
            });
        }
    }

    private static Component level(int level) {
        return Component.translatable("screen.oldstories.notebook.level", level);
    }

    private static ItemStack stack(ResourceLocation item) {
        return new ItemStack(BuiltInRegistries.ITEM.get(item));
    }

    @Override
    protected boolean pageScrolled(int by) {
        if (mouseX >= InterfaceLayout.ints("caderno.direita")[0]) {
            craftScroll += by;
        } else {
            gatherScroll += by;
        }
        return true;
    }
}
