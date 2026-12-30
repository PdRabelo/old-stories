package com.oldstories.client.notebook;

import java.util.ArrayList;
import java.util.List;

import javax.annotation.Nullable;

import com.oldstories.client.ClientSkillTree;
import com.oldstories.client.ClientStatsCache;
import com.oldstories.client.FightKeys;
import com.oldstories.client.ui.InterfaceArt;
import com.oldstories.client.ui.InterfaceArt.Align;
import com.oldstories.client.ui.InterfaceLayout;
import com.oldstories.client.ui.TextColumn;
import com.oldstories.network.SkillTreeActionPayload;
import com.oldstories.network.SyncSkillTreePayload;
import com.oldstories.network.SyncSkillTreePayload.NodeView;
import com.oldstories.network.SyncSkillTreePayload.Requirement;

import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.MutableComponent;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.util.FormattedCharSequence;
import net.neoforged.neoforge.network.PacketDistributor;

/**
 * A página das skills: à esquerda a árvore a tinta e, embaixo, as teclas; à direita a skill debaixo do mouse ou a escolhida, com o que
 * muda no próximo rank.
 * O + de um nó gasta um ponto nele. As skills se arrastam da árvore para as teclas.
 */
public final class SkillsScreen extends SkillPage {
    private static final int PIPS = 9;
    /** Por cima do ícone, que o jogo desenha à frente do papel. */
    private static final int OVER_ICON_Z = 200;

    @Nullable
    private static ResourceLocation chosen;

    /** A que a página da direita mostra: a debaixo do mouse ou, sem nenhuma, a escolhida. */
    @Nullable
    private ResourceLocation noted;
    /** Os nós de todas as árvores da classe, a segunda embaixo da primeira. */
    private List<NodeView> nodes = List.of();
    private int version = -1;
    private int treeScroll, noteScroll;

    public SkillsScreen() {
        super(NotebookPage.SKILLS);
    }

    private void refresh() {
        if (version == ClientSkillTree.version()) {
            return;
        }
        version = ClientSkillTree.version();
        List<NodeView> all = new ArrayList<>();
        int first = 0;
        for (SyncSkillTreePayload.Tab tree : ClientSkillTree.get().tabs()) {
            int start = first;
            for (NodeView node : tree.nodes()) {
                all.add(node.atRow(node.row() + start));
                first = Math.max(first, node.row() + start + 1);
            }
        }
        nodes = all;
        if (!all.isEmpty() && at(chosen) == null) {
            chosen = all.stream().filter(NodeView::learnable).findFirst().orElse(all.get(0)).skill();
        }
    }

    @Nullable
    private NodeView at(@Nullable ResourceLocation skill) {
        for (NodeView node : nodes) {
            if (node.skill().equals(skill)) {
                return node;
            }
        }
        return null;
    }

    // --- A árvore ---

    /** Onde os nós caem: a coluna e a linha crescem até o teto do layout; o que passa da altura rola. */
    private record Grid(int x, int y, int column, int row, int size, int first, int shown, int last) {
        int nodeX(NodeView node) {
            return x + node.column() * column + (column - size) / 2;
        }

        int nodeY(NodeView node) {
            return y + (node.row() - first) * row;
        }

        boolean shows(NodeView node) {
            return node.row() >= first && node.row() < first + shown;
        }
    }

    private Grid grid() {
        int[] area = InterfaceLayout.ints("skills.arvore");
        int columns = 1, rows = 1;
        for (NodeView node : nodes) {
            columns = Math.max(columns, node.column() + 1);
            rows = Math.max(rows, node.row() + 1);
        }
        int[] tall = InterfaceLayout.ints("skills.linha");
        int column = Math.min(InterfaceLayout.number("skills.coluna"), area[2] / columns);
        int size = Math.min(InterfaceLayout.number("skills.lugar"), column - 3);
        int room = area[3] - size - PIPS;                          // a última linha só precisa do nó e dos ranks dele
        int row = Math.max(tall[0], Math.min(tall[1], room / Math.max(1, rows - 1)));
        int shown = Math.min(rows, room / row + 1);
        treeScroll = Math.max(0, Math.min(treeScroll, rows - shown));
        return new Grid(area[0] + (area[2] - columns * column) / 2, area[1] + (room - (shown - 1) * row) / 2, column, row, size, treeScroll,
                shown, rows - shown);
    }

    @Override
    protected void renderSkills(GuiGraphics g) {
        refresh();
        ResourceLocation cls = ClientStatsCache.classId();
        int points = ClientSkillTree.freePoints();
        MutableComponent under = Component.empty();
        if (cls != null) {
            under.append(Component.translatable("class." + cls.getNamespace() + "." + cls.getPath()));
        }
        if (points > 0) {
            under.append(cls == null ? "" : ", ").append(Component.translatable(points == 1 ? "screen.oldstories.notebook.point"
                    : "screen.oldstories.notebook.points", points).withColor(InterfaceArt.RED));
        }
        header(g, "esquerda", getTitle(), under);
        if (nodes.isEmpty()) {
            noTree(g);
            return;
        }
        Grid grid = grid();
        g.drawManaged(() -> lines(g, grid));
        for (NodeView node : nodes) {
            if (grid.shows(node)) {
                node(g, grid, node);
            }
        }
        int[] area = InterfaceLayout.ints("skills.arvore");
        scrollbar(g, area[0] + area[2] + 1, area[1], area[3], treeScroll, grid.last, grid.shown);
        keys(g);
        ResourceLocation over = dragging ? lifted : listedAtMouse();
        NodeView node = at(over != null ? over : chosen);
        if (node != null) {
            if (!node.skill().equals(noted)) {
                noted = node.skill();
                noteScroll = 0;
            }
            note(g, node);
        }
    }

    private void noTree(GuiGraphics g) {
        ClientSkillTree.get().noTree().ifPresent(why -> {
            int[] page = InterfaceLayout.ints("caderno.esquerda");
            int y = 236;
            for (FormattedCharSequence line : font.split(InterfaceArt.body(why), page[2] - 60)) {
                InterfaceArt.sequence(g, line, page[0] + (page[2] - font.width(line)) / 2, y, InterfaceArt.INK_SOFT);
                y += TextColumn.LINE;
            }
        });
    }

    /** Do pai ao filho: desce, anda e desce. O que falta é claro e vai por baixo; tracejado = basta um destes. */
    private void lines(GuiGraphics g, Grid grid) {
        for (boolean met : new boolean[] {false, true}) {
            for (NodeView child : nodes) {
                for (Requirement need : child.requires()) {
                    NodeView parent = at(need.skill());
                    if (need.met() == met && parent != null && grid.shows(child)) {
                        line(g, grid, parent, child, need);
                    }
                }
            }
        }
    }

    private static void line(GuiGraphics g, Grid grid, NodeView parent, NodeView child, Requirement need) {
        int color = need.met() ? InterfaceArt.INK_SOFT : InterfaceArt.GHOST;
        int half = grid.size / 2;
        int px = grid.nodeX(parent) + half - 1, cx = grid.nodeX(child) + half - 1;
        int cy = grid.nodeY(child);
        if (parent.row() == child.row()) {
            int from = Math.min(px, cx) + half + 1, to = Math.max(px, cx) - half + 1;
            stroke(g, from, cy + half - 1, to - from, 2, color, need.any());
            return;
        }
        int py = Math.max(grid.y - 6, grid.nodeY(parent) + grid.size + PIPS + 1);
        int turn = cy - 9;
        if (parent.row() > child.row() || turn < py) {
            return;
        }
        stroke(g, px, py, 2, turn - py, color, need.any());
        stroke(g, Math.min(px, cx), turn, Math.abs(px - cx) + 2, 2, color, need.any());
        stroke(g, cx, turn, 2, cy - turn, color, need.any());
    }

    private static void stroke(GuiGraphics g, int x, int y, int w, int h, int color, boolean dashed) {
        if (!dashed) {
            g.fill(x, y, x + w, y + h, color);
            return;
        }
        boolean flat = w > h;
        for (int i = 0; i < Math.max(w, h); i += 6) {
            g.fill(flat ? x + i : x, flat ? y : y + i, flat ? Math.min(x + w, x + i + 3) : x + w, flat ? y + h : Math.min(y + h, y + i + 3), color);
        }
    }

    private void node(GuiGraphics g, Grid grid, NodeView node) {
        int x = grid.nodeX(node), y = grid.nodeY(node), size = grid.size;
        boolean over = hovers(x, y, size, size);
        boolean reached = node.learned() || node.exists() && node.open() && !node.flagLocked();
        String state = node.skill().equals(chosen) ? "_escolhido" : over ? "_mouse" : reached ? "" : "_fechado";
        InterfaceArt.sprite(g, "caderno/" + (node.passive() ? "passiva" : "lugar") + state, x, y, size, size);
        listed.add(new Listed(node, x, y, size));
        if (node.exists()) {
            int margin = (size - 32) / 2;
            InterfaceArt.icon(g, icon(node), x + margin, y + margin, 32, false);
            g.pose().pushPose();
            g.pose().translate(0, 0, OVER_ICON_Z);
            if (!node.learned()) {                                // ainda não é sua: o papel cobre o desenho
                g.fill(x + margin, y + margin, x + margin + 32, y + margin + 32, reached ? 0x90D3C7A5 : 0xBCD3C7A5);
            }
            if (node.flagLocked()) {
                InterfaceArt.symbol(g, "miudo_cadeado", x + size / 2, y + size / 2, InterfaceArt.INK);
            }
            if (node.learnable()) {
                button(g, "mais_" + node.skill().getPath(), x + size - 15, y + size - 13, 18, 16, null, "miudo_mais", false, true, false,
                        () -> learn(node));
            }
            g.pose().popPose();
        } else {
            InterfaceArt.sign(g, "?", x + size / 2, y + size / 2 - 7, InterfaceArt.INK_PALE, 2, Align.CENTER);
        }
        pips(g, node, x, y + size + 3, size);
    }

    /** Um risco por rank: a tinta, os que você tem. */
    private static void pips(GuiGraphics g, NodeView node, int x, int y, int size) {
        int max = Math.max(1, node.maxRank());
        int wide = Math.max(2, Math.min(6, (size + 1) / max - 1));
        int left = x + (size - max * (wide + 1) + 1) / 2;
        g.drawManaged(() -> {
            for (int i = 0; i < max; i++) {
                int at = left + i * (wide + 1);
                g.fill(at, y, at + wide, y + 5, i < node.rank() ? node.maxed() ? InterfaceArt.OCHRE : InterfaceArt.INK_SOFT : InterfaceArt.GHOST);
                if (i >= node.rank() && wide > 2) {
                    g.fill(at + 1, y + 1, at + wide - 1, y + 4, InterfaceArt.PAPER);
                }
            }
        });
    }

    private void learn(NodeView node) {
        chosen = node.skill();
        PacketDistributor.sendToServer(SkillTreeActionPayload.learn(node.skill()));
        sound(SoundEvents.VILLAGER_WORK_CARTOGRAPHER, 1.2F);
    }

    // --- As teclas ---

    private void keys(GuiGraphics g) {
        int[] page = InterfaceLayout.ints("caderno.esquerda");
        InterfaceArt.rule(g, page[0], page[0] + page[2], InterfaceLayout.number("skills.barra_y"), NotebookPage.KEYS.title().getString());
        int[] bar = InterfaceLayout.ints("skills.barra");         // meio, y, passo, lado
        int[] ear = InterfaceLayout.ints("skills.orelha");
        int count = FightKeys.count();
        int x = bar[0] - (count * bar[2] - (bar[2] - bar[3])) / 2;
        for (int slot = 0; slot < count; slot++, x += bar[2]) {
            boolean over = hovers(x, bar[1], bar[3], bar[3]);
            NodeView first = skillAt(slot);
            NodeView then = skillAt(second(slot));
            InterfaceArt.sprite(g, "caderno/lugar" + (over ? "_mouse" : ""), x, bar[1], bar[3], bar[3]);
            seats.add(new Seat(slot, x, bar[1], bar[3], bar[3], true));
            if (first != null) {
                InterfaceArt.icon(g, icon(first), x + 2, bar[1] + 2, 32, false);
            }
            if (then != null) {
                ear(g, then, slot, x + ear[0], bar[1] + ear[1]);
            }
            g.pose().pushPose();
            g.pose().translate(0, 0, OVER_ICON_Z);
            InterfaceArt.key(g, FightKeys.skill(slot), x + bar[3] / 2, bar[1] + InterfaceLayout.number("skills.tecla_dy"));
            g.pose().popPose();
        }
    }

    // --- A skill escolhida ---

    private void note(GuiGraphics g, NodeView node) {
        header(g, "direita", Component.literal(node.name()), !node.exists() ? null : Component.translatable(node.passive()
                ? "screen.oldstories.skills.passive_rank" : "screen.oldstories.skills.rank", node.rank(), node.maxRank()));
        int[] slot = InterfaceLayout.ints("skills.icone");
        InterfaceArt.sprite(g, "caderno/" + (node.passive() ? "passiva" : "lugar"), slot[0], slot[1], slot[2], slot[2]);
        if (node.exists()) {
            InterfaceArt.icon(g, icon(node), slot[0] + 6, slot[1] + 6, 64, false);
        }
        int[] text = InterfaceLayout.ints("skills.texto");
        int[] body = InterfaceLayout.ints("skills.corpo");
        TextColumn column = new TextColumn(body[2]);
        column.continued(TextColumn.beside(g, node.description(), text), InterfaceArt.INK);
        SkillNote.write(column, node);
        noteScroll = Math.min(noteScroll, column.lastScroll(body[3]));
        column.draw(g, body[0], body[1], body[3], noteScroll);
        if (!node.exists()) {
            return;
        }
        int[] why = InterfaceLayout.ints("skills.porque");
        if (node.maxed()) {
            InterfaceArt.text(g, Component.translatable("screen.oldstories.skills.maxed"), why[0], why[1] + 12, InterfaceArt.OCHRE);
            return;
        }
        node.blocker().ifPresent(blocker -> {
            List<FormattedCharSequence> lines = font.split(InterfaceArt.body(blocker), why[2]);
            int y = why[1] + (lines.size() == 1 ? 12 : 4);
            for (FormattedCharSequence line : lines.subList(0, Math.min(2, lines.size()))) {
                InterfaceArt.sequence(g, line, why[0], y, InterfaceArt.RED);
                y += 15;
            }
        });
        button(g, "aprender", InterfaceLayout.ints("skills.botao"), node.learned() ? Component.translatable("screen.oldstories.skills.rank_up",
                node.rank() + 1) : Component.translatable("screen.oldstories.skills.learn"), false, node.learnable(), () -> learn(node));
    }

    // --- Mouse ---

    @Override
    protected void pressedAt(@Nullable Seat seat, @Nullable ResourceLocation fromList) {
        ResourceLocation skill = seat != null ? ClientSkillTree.barSlot(seat.place()) : fromList;
        if (skill != null && !skill.equals(chosen)) {
            chosen = skill;
            sound(SoundEvents.UI_BUTTON_CLICK.value(), 1F);
        }
    }

    @Override
    protected boolean pageScrolled(int by) {
        if (mouseX >= InterfaceLayout.ints("caderno.direita")[0]) {
            noteScroll = Math.max(0, noteScroll + by);
        } else {
            treeScroll += by;
        }
        return true;
    }
}
