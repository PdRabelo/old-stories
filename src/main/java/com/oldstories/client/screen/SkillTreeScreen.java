package com.oldstories.client.screen;

import java.util.ArrayList;
import java.util.List;
import java.util.Locale;

import javax.annotation.Nullable;

import com.oldstories.client.ClientKeys;
import com.oldstories.client.FightKeys;
import com.oldstories.client.hud.KeyGlyph;
import com.oldstories.client.ClientSkillTree;
import com.oldstories.network.SkillTreeActionPayload;
import com.oldstories.network.SyncSkillTreePayload;
import com.oldstories.network.SyncSkillTreePayload.NodeView;
import com.oldstories.player.ClassDefinition;

import net.minecraft.ChatFormatting;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.components.Button;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.MutableComponent;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.FormattedCharSequence;
import net.minecraft.world.item.ItemStack;
import net.neoforged.neoforge.network.PacketDistributor;

/**
 * A árvore de skills (docs/CLASSES_MAGO.md seção 8), a aba "Skills" da janela do personagem (tecla K).
 *
 * <pre>
 *   [ Personagem ][ Skills ]
 *   +--------------------------------------------+
 *   |                 Mago                       |
 *   | Pontos de skill: 3                         |
 *   |   o          [Projétil]          o         |   nós ligados pelos pré-requisitos
 *   |  [B] [E] [L] [Fogo] [Bolha] [Lâmina]       |   bolinhas = rank; borda = estado
 *   |  [P]     [Tremor]          [Redemoinho]    |
 *   | Projétil Arcano 2/5        [Subir (1 pt)]  |   clique escolhe; o botão gasta o ponto
 *   | Primeira [1][2][3][Q][E][R][C][V][D]       |   botão direito tira do slot
 *   | Segunda  [ ][ ][ ][ ][ ][ ][ ][ ][ ]       |   a mesma tecla, enquanto a primeira recarrega
 *   +--------------------------------------------+
 * </pre>
 * Uma tela só, sem abas: a árvore fica numa área com zoom (roda do mouse, no ponto do cursor) e arraste (no vazio, ou
 * com o botão do meio). Abre com a árvore inteira à vista; a que cabe (o Mago) abre no tamanho normal. Classe com mais
 * de uma árvore (a evolução traz a da classe base) mostra uma embaixo da outra, na mesma área.
 *
 * <p>Tudo vem do servidor ({@link ClientSkillTree}); a tela só pede ({@link SkillTreeActionPayload}).
 */
public class SkillTreeScreen extends Screen {
    private static final int PANEL_WIDTH = 344;
    private static final int PANEL_HEIGHT = 238;     // cabe na escala 4 de uma tela 1080p (270 de altura) com as abas
    private static final int PADDING = 10;
    /** A área da árvore, dentro do painel. */
    private static final int VIEW_TOP = 30;
    private static final int VIEW_WIDTH = PANEL_WIDTH - 2 * PADDING;
    private static final int VIEW_HEIGHT = 130;      // três linhas de nós no tamanho normal (o Mago)
    /** Folga acima da primeira linha (a moldura do nó escolhido passa 2 da caixa). */
    private static final int GRID_MARGIN = 4;
    private static final int CELL_WIDTH = 46;
    private static final int CELL_HEIGHT = 46;
    private static final float MAX_ZOOM = 1.5F;
    private static final double ZOOM_STEP = 1.15;
    private static final int BOX = 24;
    private static final int FOOTER_Y = 165;
    private static final int BAR_Y = 187;
    private static final int SLOT = 20;
    /** Da fileira das primeiras à das segundas. */
    private static final int ROW_STEP = 22;
    private static final int DRAG_THRESHOLD = 4;
    private static final int TOOLTIP_WIDTH = 220;

    private static final int COLOR_PANEL = 0xE0101418;
    private static final int COLOR_PANEL_BORDER = 0xFF6B5A3A;
    private static final int COLOR_TITLE = 0xFFE8D5A3;
    private static final int COLOR_TEXT = 0xFFFFFFFF;
    private static final int COLOR_MUTED = 0xFF8A8A8A;
    private static final int COLOR_POINTS = 0xFFFFE066;
    private static final int COLOR_SLOT = 0xFF1E2228;
    private static final int COLOR_DIM = 0xA0000000;
    private static final int COLOR_LINE_MET = 0xFFC9A65A;
    private static final int COLOR_LINE_OPEN = 0xFF4A4A4A;
    private static final int COLOR_BORDER_LOCKED = 0xFF3A3A3A;
    private static final int COLOR_BORDER_AVAILABLE = 0xFF7A7A7A;
    private static final int COLOR_BORDER_LEARNABLE = 0xFFFFE066;
    private static final int COLOR_BORDER_LEARNED = 0xFF5FB8B0;
    private static final int COLOR_BORDER_MAXED = 0xFFE8D5A3;
    private static final int COLOR_PIP_ON = 0xFFFFE066;
    private static final int COLOR_PIP_OFF = 0xFF3A3A3A;
    private static final int COLOR_SELECTED = 0xFFFFFFFF;
    private static final int COLOR_DROP = 0x60FFE066;
    /** Combina com a outra skill da tecla (a mesma cor da tecla acesa na luta). */
    private static final int COLOR_PAIR = 0xFFFFD873;

    /** A vista (zoom e deslocamento) da árvore, guardada para a próxima vez que a tela abrir. */
    @Nullable
    private static ResourceLocation viewTree;
    private static float zoom = 1F;
    private static double panX;
    private static double panY;
    @Nullable
    private static ResourceLocation selected;

    private Button learnButton;
    private int left;
    private int top;
    /** As árvores da classe juntas, e a versão dos dados de onde saíram. */
    @Nullable
    private SyncSkillTreePayload.Tab merged;
    private int mergedVersion = -1;

    // arrastar para a barra
    @Nullable
    private ResourceLocation pressedSkill;
    private int pressedSlot = -1;
    private double pressX;
    private double pressY;
    private boolean dragging;
    private boolean panning;

    public SkillTreeScreen() {
        super(Component.translatable("screen.oldstories.skills"));
    }

    @Override
    protected void init() {
        left = (width - PANEL_WIDTH) / 2;
        top = (height - PANEL_HEIGHT) / 2 + 9;     // espaço para as abas em cima
        CharacterTabs.addButtons(CharacterTabs.Tab.SKILLS, left, top, PANEL_WIDTH, this::addRenderableWidget);
        learnButton = addRenderableWidget(Button.builder(Component.empty(), b -> learnSelected())
                .bounds(left + PANEL_WIDTH - PADDING - 120, top + FOOTER_Y, 120, 16)
                .build());
        updateButtons();
        PacketDistributor.sendToServer(SkillTreeActionPayload.REQUEST);
    }

    @Override
    public void tick() {
        updateButtons();
    }

    private void updateButtons() {
        NodeView node = selectedNode();
        learnButton.visible = node != null && node.exists() && !node.maxed();
        learnButton.active = node != null && node.learnable();
        if (node != null) {
            learnButton.setMessage(node.rank() == 0
                    ? Component.translatable("screen.oldstories.skills.learn")
                    : Component.translatable("screen.oldstories.skills.rank_up", node.rank() + 1));
        }
    }

    private void learnSelected() {
        NodeView node = selectedNode();
        if (node != null && node.learnable()) {
            PacketDistributor.sendToServer(SkillTreeActionPayload.learn(node.skill()));
        }
    }

    // --- Dados ---

    /** A árvore inteira da classe: uma só, ou todas empilhadas numa (a de baixo começa depois da última linha). */
    @Nullable
    private SyncSkillTreePayload.Tab currentTab() {
        if (mergedVersion == ClientSkillTree.version()) {
            return merged;
        }
        mergedVersion = ClientSkillTree.version();
        List<SyncSkillTreePayload.Tab> trees = ClientSkillTree.get().tabs();
        if (trees.size() <= 1) {
            merged = trees.isEmpty() ? null : trees.get(0);
            return merged;
        }
        List<NodeView> nodes = new ArrayList<>();
        List<String> names = new ArrayList<>();
        int firstRow = 0;
        for (SyncSkillTreePayload.Tab tree : trees) {
            for (NodeView node : tree.nodes()) {
                nodes.add(node.atRow(node.row() + firstRow));
            }
            names.add(tree.name());
            firstRow += rows(tree);
        }
        merged = new SyncSkillTreePayload.Tab(trees.get(trees.size() - 1).id(), String.join(" · ", names), nodes);
        return merged;
    }

    @Nullable
    private NodeView selectedNode() {
        SyncSkillTreePayload.Tab tab = currentTab();
        if (tab == null || selected == null) {
            return null;
        }
        for (NodeView node : tab.nodes()) {
            if (node.skill().equals(selected)) {
                return node;
            }
        }
        return null;
    }

    private int columns(SyncSkillTreePayload.Tab tab) {
        int max = 0;
        for (NodeView node : tab.nodes()) {
            max = Math.max(max, node.column());
        }
        return max + 1;
    }

    private static int rows(SyncSkillTreePayload.Tab tab) {
        int max = 0;
        for (NodeView node : tab.nodes()) {
            max = Math.max(max, node.row());
        }
        return max + 1;
    }

    // --- Vista: zoom e deslocamento ---
    // As contas dos nós são em coordenadas da árvore (canto da área = 0,0); tela = canto da área + pan + árvore × zoom.

    private int cellWidth(SyncSkillTreePayload.Tab tab) {
        return Math.max(CELL_WIDTH, VIEW_WIDTH / columns(tab));     // árvore estreita espalha pela largura
    }

    private int treeWidth(SyncSkillTreePayload.Tab tab) {
        return columns(tab) * cellWidth(tab);
    }

    private int treeHeight(SyncSkillTreePayload.Tab tab) {
        return GRID_MARGIN + (rows(tab) - 1) * CELL_HEIGHT + BOX + 10;     // a caixa e as bolinhas da última linha
    }

    /** O zoom que mostra a árvore inteira (nunca maior que o normal). */
    private float fitZoom(SyncSkillTreePayload.Tab tab) {
        return Math.min(1F, Math.min((float) VIEW_WIDTH / treeWidth(tab), (float) VIEW_HEIGHT / treeHeight(tab)));
    }

    /** Árvore nova: mostra tudo. Sempre: o zoom e o deslocamento ficam dentro dos limites. */
    private void updateView(SyncSkillTreePayload.Tab tab) {
        float fit = fitZoom(tab);
        if (!tab.id().equals(viewTree)) {
            viewTree = tab.id();
            zoom = fit;
            panX = 0;
            panY = 0;
        }
        zoom = Math.max(fit, Math.min(zoom, MAX_ZOOM));
        double spareX = VIEW_WIDTH - treeWidth(tab) * zoom;
        double spareY = VIEW_HEIGHT - treeHeight(tab) * zoom;
        panX = spareX >= 0 ? spareX / 2 : Math.max(spareX, Math.min(panX, 0));     // cabe: no meio
        panY = spareY >= 0 ? 0 : Math.max(spareY, Math.min(panY, 0));              // cabe: no alto
    }

    private int viewLeft() {
        return left + PADDING;
    }

    private int viewTop() {
        return top + VIEW_TOP;
    }

    private boolean inView(double mouseX, double mouseY) {
        return mouseX >= viewLeft() && mouseX < viewLeft() + VIEW_WIDTH
                && mouseY >= viewTop() && mouseY < viewTop() + VIEW_HEIGHT;
    }

    /** Canto de cima à esquerda da caixa do nó, em coordenadas da árvore. */
    private int boxX(SyncSkillTreePayload.Tab tab, NodeView node) {
        int cell = cellWidth(tab);
        return node.column() * cell + (cell - BOX) / 2;
    }

    private int boxY(NodeView node) {
        return GRID_MARGIN + node.row() * CELL_HEIGHT;
    }

    @Nullable
    private NodeView nodeAt(double mouseX, double mouseY) {
        SyncSkillTreePayload.Tab tab = currentTab();
        if (tab == null || !inView(mouseX, mouseY)) {
            return null;
        }
        updateView(tab);
        double treeX = (mouseX - viewLeft() - panX) / zoom;
        double treeY = (mouseY - viewTop() - panY) / zoom;
        for (NodeView node : tab.nodes()) {
            int x = boxX(tab, node);
            int y = boxY(node);
            if (treeX >= x && treeX < x + BOX && treeY >= y && treeY < y + BOX) {
                return node;
            }
        }
        return null;
    }

    private int barLeft() {
        return left + (PANEL_WIDTH - SLOT * ClassDefinition.SKILL_BAR_SIZE) / 2;
    }

    private int slotAt(double mouseX, double mouseY) {
        if (!ClientSkillTree.hasTree()) {
            return -1;
        }
        int key = (int) Math.floor((mouseX - barLeft()) / SLOT);
        if (key < 0 || key >= ClassDefinition.SKILL_BAR_SIZE) {
            return -1;
        }
        for (int row = 0; row < 2; row++) {
            int y = top + BAR_Y + row * ROW_STEP;
            if (mouseY >= y && mouseY < y + SLOT) {
                return row * ClassDefinition.SKILL_BAR_SIZE + key;
            }
        }
        return -1;
    }

    // --- Pares (docs/INTERFACE_COMBATE.md 3.2) ---

    private static boolean isSecond(int place) {
        return place >= ClassDefinition.SKILL_BAR_SIZE;
    }

    /** O outro lugar da mesma tecla. */
    private static int partner(int place) {
        return isSecond(place) ? place - ClassDefinition.SKILL_BAR_SIZE : place + ClassDefinition.SKILL_BAR_SIZE;
    }

    /** O que acontece quando {@code second} vem depois de {@code first} no mesmo alvo ("Incêndio"); null = não combinam. */
    @Nullable
    private static Component combo(@Nullable NodeView first, @Nullable NodeView second) {
        if (first == null || second == null || first.skill().equals(second.skill())) {
            return null;
        }
        for (ResourceLocation status : second.exploits().keySet()) {
            if (first.leaves().contains(status)) {
                String name = second.exploits().get(status);
                return name.isEmpty() ? Component.translatable("screen.oldstories.skills.pair.finisher",
                        Component.translatable(status.toLanguageKey("effect"))) : Component.literal(name);
            }
        }
        return null;
    }

    /** O par que a skill faria no lugar, com a que já está na outra posição da tecla. */
    @Nullable
    private static Component comboAt(int place, @Nullable NodeView skill) {
        NodeView other = ClientSkillTree.node(ClientSkillTree.barSlot(partner(place)));
        return isSecond(place) ? combo(other, skill) : combo(skill, other);
    }

    /** O que dizer do lugar: a skill dele (ou a que está sendo arrastada para lá), a regra da tecla e as combinações. */
    private List<FormattedCharSequence> slotTooltip(int place) {
        NodeView here = ClientSkillTree.node(dragging ? pressedSkill : ClientSkillTree.barSlot(place));
        NodeView other = ClientSkillTree.node(ClientSkillTree.barSlot(partner(place)));
        if (dragging && other != null && other.skill().equals(pressedSkill)) {
            other = null;                                     // está saindo do outro lugar da mesma tecla
        }
        List<Component> lines = new ArrayList<>();
        if (here != null) {
            lines.add(Component.literal(here.name()).withStyle(ChatFormatting.GOLD));
        }
        if (isSecond(place)) {
            lines.add((other == null ? Component.translatable("screen.oldstories.skills.pair.no_first")
                    : Component.translatable("screen.oldstories.skills.pair.rule", other.name())).withStyle(ChatFormatting.GRAY));
        } else if (here != null && other != null) {
            lines.add(Component.translatable("screen.oldstories.skills.pair.then", other.name()).withStyle(ChatFormatting.GRAY));
        }
        Component combo = here == null || other == null ? null : comboAt(place, here);
        if (combo != null) {
            lines.add(Component.translatable("screen.oldstories.skills.pair.combo", combo).withStyle(ChatFormatting.YELLOW));
        }
        SyncSkillTreePayload.Tab tab = currentTab();
        if (here == null && isSecond(place) && other != null && tab != null) {
            for (NodeView node : tab.nodes()) {
                Component with = node.draggable() ? combo(other, node) : null;
                if (with != null) {
                    lines.add(Component.translatable("screen.oldstories.skills.pair.suggest", node.name(), with)
                            .withStyle(ChatFormatting.YELLOW));
                }
            }
        }
        if (here != null && !dragging) {
            lines.add(Component.translatable("screen.oldstories.skills.hint.slot").withStyle(ChatFormatting.DARK_GRAY));
        }
        List<FormattedCharSequence> out = new ArrayList<>();
        for (Component line : lines) {
            out.addAll(font.split(line, TOOLTIP_WIDTH));
        }
        return out;
    }

    // --- Mouse ---

    @Override
    public boolean mouseClicked(double mouseX, double mouseY, int button) {
        if (super.mouseClicked(mouseX, mouseY, button)) {
            return true;
        }
        int slot = slotAt(mouseX, mouseY);
        if (button == 1 && slot >= 0 && ClientSkillTree.barSlot(slot) != null) {
            PacketDistributor.sendToServer(SkillTreeActionPayload.setBar(slot, null));
            return true;
        }
        if (button == 2 && inView(mouseX, mouseY)) {
            panning = true;
            return true;
        }
        if (button != 0) {
            return false;
        }
        NodeView node = nodeAt(mouseX, mouseY);
        if (node != null) {
            pressedSkill = node.skill();
            pressedSlot = -1;
        } else if (slot >= 0 && ClientSkillTree.barSlot(slot) != null) {
            pressedSkill = ClientSkillTree.barSlot(slot);
            pressedSlot = slot;
        } else if (currentTab() != null && inView(mouseX, mouseY)) {
            panning = true;
            return true;
        } else {
            return false;
        }
        pressX = mouseX;
        pressY = mouseY;
        dragging = false;
        return true;
    }

    @Override
    public boolean mouseDragged(double mouseX, double mouseY, int button, double dragX, double dragY) {
        if (panning) {
            panX += dragX;
            panY += dragY;     // o limite é conferido ao desenhar
            return true;
        }
        if (pressedSkill != null && !dragging && Math.hypot(mouseX - pressX, mouseY - pressY) > DRAG_THRESHOLD) {
            NodeView node = ClientSkillTree.node(pressedSkill);
            dragging = node != null && node.draggable();
            if (!dragging && pressedSlot < 0) {
                pressedSkill = null;     // nó que não vai para a barra: arrastar move a árvore
                panning = true;
                return true;
            }
        }
        return pressedSkill != null || super.mouseDragged(mouseX, mouseY, button, dragX, dragY);
    }

    @Override
    public boolean mouseReleased(double mouseX, double mouseY, int button) {
        if (panning) {
            panning = false;
            return true;
        }
        if (pressedSkill == null) {
            return super.mouseReleased(mouseX, mouseY, button);
        }
        if (dragging) {
            int target = slotAt(mouseX, mouseY);
            if (target >= 0 && target != pressedSlot) {
                ResourceLocation previous = ClientSkillTree.barSlot(target);
                PacketDistributor.sendToServer(SkillTreeActionPayload.setBar(target, pressedSkill));
                if (pressedSlot >= 0) {
                    // troca: o que estava no destino vai para o slot de onde saiu
                    PacketDistributor.sendToServer(SkillTreeActionPayload.setBar(pressedSlot, previous));
                }
            } else if (target < 0 && pressedSlot >= 0) {
                PacketDistributor.sendToServer(SkillTreeActionPayload.setBar(pressedSlot, null));     // largou fora
            }
        } else {
            selected = pressedSkill;
            updateButtons();
        }
        pressedSkill = null;
        pressedSlot = -1;
        dragging = false;
        return true;
    }

    /** Roda do mouse: zoom no ponto do cursor. */
    @Override
    public boolean mouseScrolled(double mouseX, double mouseY, double scrollX, double scrollY) {
        SyncSkillTreePayload.Tab tab = currentTab();
        if (tab == null || scrollY == 0 || !inView(mouseX, mouseY)) {
            return super.mouseScrolled(mouseX, mouseY, scrollX, scrollY);
        }
        updateView(tab);
        double overX = mouseX - viewLeft();
        double overY = mouseY - viewTop();
        double treeX = (overX - panX) / zoom;
        double treeY = (overY - panY) / zoom;
        zoom = Math.max(fitZoom(tab), Math.min((float) (zoom * Math.pow(ZOOM_STEP, scrollY)), MAX_ZOOM));
        panX = overX - treeX * zoom;
        panY = overY - treeY * zoom;
        updateView(tab);
        return true;
    }

    @Override
    public boolean keyPressed(int keyCode, int scanCode, int modifiers) {
        if (ClientKeys.CHARACTER_SCREEN.matches(keyCode, scanCode) || ClientKeys.SKILL_TREE.matches(keyCode, scanCode)) {
            onClose();
            return true;
        }
        return super.keyPressed(keyCode, scanCode, modifiers);
    }

    // --- Desenho ---

    @Override
    public void renderBackground(GuiGraphics graphics, int mouseX, int mouseY, float partialTick) {
        super.renderBackground(graphics, mouseX, mouseY, partialTick);
        graphics.fill(left, top, left + PANEL_WIDTH, top + PANEL_HEIGHT, COLOR_PANEL);
        graphics.renderOutline(left, top, PANEL_WIDTH, PANEL_HEIGHT, COLOR_PANEL_BORDER);
    }

    @Override
    public void render(GuiGraphics graphics, int mouseX, int mouseY, float partialTick) {
        super.render(graphics, mouseX, mouseY, partialTick);
        SyncSkillTreePayload tree = ClientSkillTree.get();
        SyncSkillTreePayload.Tab tab = currentTab();
        if (tab == null) {
            renderNoTree(graphics, tree);
            return;
        }

        graphics.drawString(font, tab.name(), left + PADDING, top + 8, COLOR_TITLE, false);
        int points = tree.freePoints();
        graphics.drawString(font, Component.translatable("screen.oldstories.skills.points", points),
                left + PADDING, top + 20, points > 0 ? COLOR_POINTS : COLOR_MUTED, false);

        Component hint = Component.translatable("screen.oldstories.skills.hint.view");
        graphics.drawString(font, hint, left + PANEL_WIDTH - PADDING - font.width(hint), top + 20, COLOR_MUTED, false);

        updateView(tab);
        graphics.enableScissor(viewLeft(), viewTop(), viewLeft() + VIEW_WIDTH, viewTop() + VIEW_HEIGHT);
        graphics.pose().pushPose();
        graphics.pose().translate(viewLeft() + panX, viewTop() + panY, 0);
        graphics.pose().scale(zoom, zoom, 1F);
        renderLines(graphics, tab);
        int overSlot = slotAt(mouseX, mouseY);
        // com o mouse num lugar vazio, a árvore apaga o que não combina com a outra skill da tecla
        boolean choosing = !dragging && overSlot >= 0 && ClientSkillTree.barSlot(overSlot) == null
                && tab.nodes().stream().anyMatch(node -> node.draggable() && comboAt(overSlot, node) != null);
        for (NodeView node : tab.nodes()) {
            renderNode(graphics, tab, node);
            if (choosing && !(node.draggable() && comboAt(overSlot, node) != null)) {
                graphics.pose().pushPose();
                graphics.pose().translate(0, 0, 220);
                graphics.fill(boxX(tab, node), boxY(node), boxX(tab, node) + BOX, boxY(node) + BOX, COLOR_DIM);
                graphics.pose().popPose();
            }
        }
        graphics.pose().popPose();
        graphics.disableScissor();
        NodeView hovered = panning ? null : nodeAt(mouseX, mouseY);
        renderFooter(graphics);
        int hoveredSlot = renderBar(graphics, mouseX, mouseY);

        if (dragging && pressedSkill != null) {
            NodeView node = ClientSkillTree.node(pressedSkill);
            if (node != null) {
                graphics.pose().pushPose();
                graphics.pose().translate(0, 0, 300);
                graphics.renderItem(icon(node), mouseX - 8, mouseY - 8);
                graphics.pose().popPose();
            }
        } else if (hovered != null) {
            graphics.renderTooltip(font, tooltip(hovered), mouseX, mouseY);
        }
        if (hoveredSlot >= 0) {
            List<FormattedCharSequence> lines = slotTooltip(hoveredSlot);
            if (!lines.isEmpty()) {
                // em cima da barra, e não do lado do mouse: ali ela taparia os lugares para onde se está arrastando
                graphics.renderTooltip(font, lines, (screenWidth, screenHeight, x, y, tipWidth, tipHeight) -> new org.joml.Vector2i(
                        Math.max(4, Math.min(x - tipWidth / 2, screenWidth - tipWidth - 4)), top + BAR_Y - 6 - tipHeight), mouseX, mouseY);
            }
        }
    }

    private void renderNoTree(GuiGraphics graphics, SyncSkillTreePayload tree) {
        graphics.drawCenteredString(font, title, left + PANEL_WIDTH / 2, top + 8, COLOR_TITLE);
        Component reason = tree.noTree().orElse(Component.translatable("screen.oldstories.skills.loading"));
        List<FormattedCharSequence> lines = font.split(reason, PANEL_WIDTH - 4 * PADDING);
        int y = top + PANEL_HEIGHT / 2 - lines.size() * 5;
        for (FormattedCharSequence line : lines) {
            graphics.drawCenteredString(font, line, left + PANEL_WIDTH / 2, y, COLOR_MUTED);
            y += 10;
        }
    }

    /**
     * Linhas dos pré-requisitos: desce pela coluna do pai, anda na horizontal logo acima do filho, desce até ele. As que
     * faltam primeiro, as cumpridas por cima (os trechos se sobrepõem quando o pai tem vários filhos). Pai na mesma
     * linha, à esquerda: linha reta de caixa a caixa.
     */
    private void renderLines(GuiGraphics graphics, SyncSkillTreePayload.Tab tab) {
        for (boolean metPass : new boolean[] {false, true}) {
            for (NodeView child : tab.nodes()) {
                for (SyncSkillTreePayload.Requirement requirement : child.requires()) {
                    if (requirement.met() != metPass) {
                        continue;
                    }
                    NodeView parent = null;
                    for (NodeView node : tab.nodes()) {
                        if (node.skill().equals(requirement.skill())) {
                            parent = node;
                        }
                    }
                    if (parent == null) {
                        continue;
                    }
                    int color = metPass ? COLOR_LINE_MET : COLOR_LINE_OPEN;
                    if (parent.row() == child.row() && parent.column() < child.column()) {
                        int fromX = boxX(tab, parent) + BOX;
                        int toX = boxX(tab, child);
                        int lineY = boxY(child) + BOX / 2;
                        graphics.fill(fromX, lineY, toX, lineY + 1, color);
                        if (requirement.rank() > 1) {
                            String text = String.valueOf(requirement.rank());
                            graphics.drawString(font, text, toX - 3 - font.width(text), lineY - 9, color, false);
                        }
                        continue;
                    }
                    int px = boxX(tab, parent) + BOX / 2;
                    int py = boxY(parent) + BOX + 8;     // abaixo das bolinhas de rank
                    int cx = boxX(tab, child) + BOX / 2;
                    int cy = boxY(child);
                    if (cy <= py) {
                        continue;     // pai abaixo ou à direita: a dica diz o pré-requisito
                    }
                    int midY = cy - (CELL_HEIGHT - BOX - 8) / 2;     // no vão acima do filho, mesmo com o pai longe
                    graphics.fill(px, py, px + 1, midY + 1, color);
                    graphics.fill(Math.min(px, cx), midY, Math.max(px, cx) + 1, midY + 1, color);
                    graphics.fill(cx, midY, cx + 1, cy, color);
                    if (requirement.rank() > 1) {
                        // o rank pedido: ao lado da linha reta, ou em cima da linha, do lado de onde ela vem
                        String text = String.valueOf(requirement.rank());
                        int tx = px < cx ? cx - 2 - font.width(text) : cx + 3;
                        graphics.drawString(font, text, tx, px == cx ? cy - 8 : midY - 9, color, false);
                    }
                }
            }
        }
    }

    private void renderNode(GuiGraphics graphics, SyncSkillTreePayload.Tab tab, NodeView node) {
        int x = boxX(tab, node);
        int y = boxY(node);
        int border;
        if (!node.exists() || node.flagLocked()) {
            border = COLOR_BORDER_LOCKED;
        } else if (node.maxed()) {
            border = COLOR_BORDER_MAXED;
        } else if (node.learnable()) {
            border = COLOR_BORDER_LEARNABLE;
        } else if (node.learned()) {
            border = COLOR_BORDER_LEARNED;
        } else {
            border = node.open() ? COLOR_BORDER_AVAILABLE : COLOR_BORDER_LOCKED;
        }
        if (node.skill().equals(selected)) {
            graphics.renderOutline(x - 2, y - 2, BOX + 4, BOX + 4, COLOR_SELECTED);
        }
        graphics.fill(x, y, x + BOX, y + BOX, COLOR_SLOT);
        graphics.renderOutline(x, y, BOX, BOX, border);
        if (node.passive()) {
            graphics.renderOutline(x + 2, y + 2, BOX - 4, BOX - 4, border);     // moldura dupla: passiva
        }

        if (!node.exists()) {
            graphics.drawCenteredString(font, "?", x + BOX / 2, y + 8, COLOR_MUTED);
        } else {
            graphics.renderItem(icon(node), x + 4, y + 4);
            if (!node.learned()) {
                graphics.pose().pushPose();
                graphics.pose().translate(0, 0, 200);
                graphics.fill(x + 1, y + 1, x + BOX - 1, y + BOX - 1, COLOR_DIM);
                graphics.pose().popPose();
            }
        }
        if (node.flagLocked()) {
            drawLock(graphics, x + BOX - 8, y + BOX - 9);
        }

        // bolinhas de rank
        int max = Math.max(1, node.maxRank());
        int pip = max > 10 ? 2 : 3;
        int gap = 1;
        int total = max * pip + (max - 1) * gap;
        int pipX = x + (BOX - total) / 2;
        for (int r = 0; r < max; r++) {
            graphics.fill(pipX, y + BOX + 3, pipX + pip, y + BOX + 3 + pip, r < node.rank() ? COLOR_PIP_ON : COLOR_PIP_OFF);
            pipX += pip + gap;
        }
    }

    /** Cadeado pequeno: o nó abre por quest ou santuário. */
    private static void drawLock(GuiGraphics graphics, int x, int y) {
        graphics.pose().pushPose();
        graphics.pose().translate(0, 0, 250);
        int c = 0xFFD0C090;
        graphics.fill(x + 1, y, x + 5, y + 1, c);
        graphics.fill(x + 1, y, x + 2, y + 4, c);
        graphics.fill(x + 4, y, x + 5, y + 4, c);
        graphics.fill(x, y + 3, x + 6, y + 8, c);
        graphics.fill(x + 2, y + 5, x + 4, y + 7, 0xFF3A3020);
        graphics.pose().popPose();
    }

    private void renderFooter(GuiGraphics graphics) {
        int y = top + FOOTER_Y;
        graphics.fill(left + PADDING, y - 4, left + PANEL_WIDTH - PADDING, y - 3, COLOR_PANEL_BORDER);
        NodeView node = selectedNode();
        if (node == null) {
            graphics.drawString(font, Component.translatable("screen.oldstories.skills.hint.select"),
                    left + PADDING, y + 4, COLOR_MUTED, false);
            return;
        }
        MutableComponent name = Component.literal(node.name()).withStyle(ChatFormatting.GOLD)
                .append(Component.literal("  " + node.rank() + "/" + node.maxRank()).withStyle(ChatFormatting.GRAY));
        graphics.drawString(font, name, left + PADDING, y, COLOR_TEXT, false);
        Component status;
        if (!node.exists()) {
            status = Component.translatable("screen.oldstories.skills.under_construction");
        } else if (node.maxed()) {
            status = Component.translatable("screen.oldstories.skills.maxed");
        } else {
            status = node.blocker().orElse(Component.empty());
        }
        int width = PANEL_WIDTH - 2 * PADDING - (learnButton.visible ? 126 : 0);
        List<FormattedCharSequence> lines = font.split(status, width);
        if (!lines.isEmpty()) {
            graphics.drawString(font, lines.get(0), left + PADDING, y + 10,
                    node.learnable() || node.maxed() ? COLOR_MUTED : 0xFFE07060, false);
        }
    }

    /** A barra do jogador, as primeiras em cima e as segundas embaixo; retorna o lugar sob o mouse (-1 = nenhum). */
    private int renderBar(GuiGraphics graphics, int mouseX, int mouseY) {
        int x0 = barLeft();
        int hovered = slotAt(mouseX, mouseY);
        NodeView dragged = dragging ? ClientSkillTree.node(pressedSkill) : null;
        for (int row = 0; row < 2; row++) {
            Component label = Component.translatable(row == 0 ? "screen.oldstories.skills.first" : "screen.oldstories.skills.second");
            graphics.drawString(font, label, x0 - 6 - font.width(label), top + BAR_Y + row * ROW_STEP + 6, COLOR_MUTED, false);
        }
        int hintX = x0 + SLOT * ClassDefinition.SKILL_BAR_SIZE + 6;
        int hintY = top + BAR_Y + 6;
        for (FormattedCharSequence line : font.split(Component.translatable("screen.oldstories.skills.bar"),
                left + PANEL_WIDTH - PADDING - hintX)) {
            graphics.drawString(font, line, hintX, hintY, COLOR_MUTED, false);
            hintY += 10;
        }
        for (int place = 0; place < ClassDefinition.SKILL_PLACES; place++) {
            int key = place % ClassDefinition.SKILL_BAR_SIZE;
            int x = x0 + key * SLOT;
            int y = top + BAR_Y + (isSecond(place) ? ROW_STEP : 0);
            graphics.fill(x + 1, y + 1, x + SLOT - 1, y + SLOT - 1, COLOR_SLOT);
            boolean fits = dragged != null && !dragged.skill().equals(ClientSkillTree.barSlot(partner(place)))
                    && comboAt(place, dragged) != null;
            graphics.renderOutline(x, y, SLOT, SLOT, COLOR_PANEL_BORDER);
            NodeView node = ClientSkillTree.node(ClientSkillTree.barSlot(place));
            boolean liftedHere = dragging && place == pressedSlot;
            if (node != null && !liftedHere) {
                graphics.renderItem(icon(node), x + 2, y + 2);
            }
            graphics.pose().pushPose();
            graphics.pose().translate(0, 0, 200);
            if (dragging && place == hovered) {
                graphics.fill(x + 1, y + 1, x + SLOT - 1, y + SLOT - 1, COLOR_DROP);
            }
            if (fits) {
                graphics.renderOutline(x, y, SLOT, SLOT, COLOR_PAIR);
            }
            if (!isSecond(place)) {
                KeyGlyph.draw(graphics, font, FightKeys.skill(key), x + 2, y + 1);
            }
            graphics.pose().popPose();
        }
        return hovered;
    }

    private static ItemStack icon(NodeView node) {
        return new ItemStack(BuiltInRegistries.ITEM.get(node.icon()));
    }

    // --- Dica do nó ---

    private List<FormattedCharSequence> tooltip(NodeView node) {
        List<Component> lines = new ArrayList<>();
        MutableComponent head = Component.literal(node.name()).withStyle(ChatFormatting.GOLD);
        if (node.exists()) {
            head.append(Component.literal("  ").append(node.passive()
                    ? Component.translatable("screen.oldstories.skills.passive_rank", node.rank(), node.maxRank())
                    : Component.translatable("screen.oldstories.skills.rank", node.rank(), node.maxRank()))
                    .withStyle(ChatFormatting.GRAY));
        }
        lines.add(head);
        if (!node.description().isEmpty()) {
            lines.add(Component.literal(node.description()).withStyle(ChatFormatting.GRAY));
        }

        if (!node.exists()) {
            lines.add(Component.translatable("screen.oldstories.skills.under_construction")
                    .withStyle(ChatFormatting.DARK_GRAY, ChatFormatting.ITALIC));
        } else {
            int now = node.rank();
            int next = now < node.maxRank() ? now + 1 : 0;
            if (now == 0) {
                lines.add(Component.translatable("screen.oldstories.skills.at_rank_1").withStyle(ChatFormatting.DARK_AQUA));
            }
            if (anyPositive(node.mana())) {
                lines.add(valueLine(Component.translatable("screen.oldstories.skills.value.mana"),
                        toList(node.mana()), now, next, false));
            }
            if (anyPositive(node.cooldown())) {
                List<Float> cooldown = new ArrayList<>();
                for (int ticks : node.cooldown()) {
                    cooldown.add((float) ticks);
                }
                lines.add(valueLine(Component.translatable("screen.oldstories.skills.value.cooldown"), cooldown, now,
                        next, true));
            }
            for (SyncSkillTreePayload.ValueRow row : node.values()) {
                // o golpe da arma mede a potência pelo dano dela, não pelo Poder Mágico
                String segment = row.path().endsWith("strike.power") ? "strike_power"
                        : row.path().substring(row.path().lastIndexOf('.') + 1);
                // a skill pode ter o próprio nome para um valor ("skill.oldstories.value.<skill>.<campo>"); "-" o esconde
                String own = "skill.oldstories.value." + node.skill().getPath() + "." + segment;
                boolean named = net.minecraft.client.resources.language.I18n.exists(own);
                if (named && "-".equals(net.minecraft.client.resources.language.I18n.get(own))) {
                    continue;
                }
                Component label = named ? Component.translatable(own)
                        : Component.translatableWithFallback("skill.oldstories.value." + segment, segment);
                lines.add(valueLine(label, toList(row.perRank()), now, next,
                        segment.endsWith("_ticks") || segment.equals("ticks")));
            }
            SyncSkillTreePayload.Milestone milestone = node.nextMilestone();
            if (milestone != null) {
                Component text = milestone.text().isEmpty()
                        ? Component.translatable("screen.oldstories.skills.milestone_unnamed")
                        : Component.literal(milestone.text());
                lines.add(Component.translatable("screen.oldstories.skills.milestone", milestone.rank(), text)
                        .withStyle(ChatFormatting.AQUA));
            }
        }

        if (!node.requires().isEmpty()) {
            List<String> anyOf = new ArrayList<>();
            for (SyncSkillTreePayload.Requirement requirement : node.requires()) {
                if (requirement.any()) {
                    anyOf.add(requirement.name() + " " + requirement.rank());
                    continue;
                }
                lines.add(Component.translatable("screen.oldstories.skills.requires", requirement.name(), requirement.rank())
                        .withStyle(requirement.met() ? ChatFormatting.GREEN : ChatFormatting.RED));
            }
            if (!anyOf.isEmpty()) {
                lines.add(Component.translatable("screen.oldstories.skills.requires_any", String.join(" / ", anyOf))
                        .withStyle(node.anyMet() ? ChatFormatting.GREEN : ChatFormatting.RED));
            }
        }
        if (node.flagLocked()) {
            lines.add(Component.translatable("screen.oldstories.skills.flag_locked").withStyle(ChatFormatting.RED));
        }
        if (!node.combos().isEmpty()) {
            lines.add(Component.translatable("screen.oldstories.skills.combos").withStyle(ChatFormatting.LIGHT_PURPLE));
            for (String combo : node.combos()) {
                lines.add(Component.literal("  " + combo).withStyle(ChatFormatting.LIGHT_PURPLE));
            }
        }
        if (node.draggable()) {
            lines.add(Component.translatable("screen.oldstories.skills.hint.drag").withStyle(ChatFormatting.DARK_GRAY));
        } else if (node.learnable()) {
            lines.add(Component.translatable("screen.oldstories.skills.hint.learn").withStyle(ChatFormatting.DARK_GRAY));
        }

        List<FormattedCharSequence> out = new ArrayList<>();
        for (Component line : lines) {
            out.addAll(font.split(line, TOOLTIP_WIDTH));
        }
        return out;
    }

    /**
     * "Rótulo: atual → próximo". Rank 0: o valor do rank 1. Rank máximo, ou valor igual no próximo: só o atual.
     *
     * @param ticks o número é em ticks: mostra em segundos
     */
    private static Component valueLine(Component label, List<Float> perRank, int now, int next, boolean ticks) {
        if (perRank.isEmpty()) {
            return label.copy();
        }
        int shownRank = Math.max(1, now);
        float current = perRank.get(Math.min(shownRank, perRank.size()) - 1);
        MutableComponent line = Component.empty().append(label).append(": ")
                .withStyle(ChatFormatting.GRAY)
                .append(Component.literal(format(current, ticks)).withStyle(ChatFormatting.WHITE));
        if (now > 0 && next > 0 && next <= perRank.size()) {
            float after = perRank.get(next - 1);
            if (after != current) {
                line.append(Component.literal(" → ").withStyle(ChatFormatting.DARK_GRAY))
                        .append(Component.literal(format(after, ticks)).withStyle(ChatFormatting.GREEN));
            }
        }
        return line;
    }

    private static String format(float value, boolean ticks) {
        float shown = ticks ? value / 20F : value;
        String number = shown == Math.rint(shown) ? String.valueOf((long) shown)
                : String.format(Locale.ROOT, "%.1f", shown).replace('.', ',');
        return ticks ? number + " s" : number;
    }

    private static List<Float> toList(float[] values) {
        List<Float> out = new ArrayList<>(values.length);
        for (float value : values) {
            out.add(value);
        }
        return out;
    }

    private static boolean anyPositive(float[] values) {
        for (float value : values) {
            if (value > 0) {
                return true;
            }
        }
        return false;
    }

    private static boolean anyPositive(int[] values) {
        for (int value : values) {
            if (value > 0) {
                return true;
            }
        }
        return false;
    }

    @Override
    public boolean isPauseScreen() {
        return false;
    }
}
