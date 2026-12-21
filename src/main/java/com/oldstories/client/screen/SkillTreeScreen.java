package com.oldstories.client.screen;

import java.util.ArrayList;
import java.util.List;
import java.util.Locale;

import javax.annotation.Nullable;

import com.oldstories.client.ClientKeys;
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
 *   | Barra de combate: arraste da árvore        |
 *   | [1][2][3][4][5][6][7][8][9]                |   botão direito tira do slot
 *   +--------------------------------------------+
 * </pre>
 * Tudo vem do servidor ({@link ClientSkillTree}); a tela só pede ({@link SkillTreeActionPayload}).
 */
public class SkillTreeScreen extends Screen {
    private static final int PANEL_WIDTH = 344;
    private static final int PANEL_HEIGHT = 238;     // cabe na escala 4 de uma tela 1080p (270 de altura) com as abas
    private static final int PADDING = 10;
    private static final int GRID_TOP = 34;
    private static final int CELL_HEIGHT = 46;
    private static final int BOX = 24;
    private static final int FOOTER_Y = 178;
    private static final int BAR_LABEL_Y = 200;
    private static final int BAR_Y = 210;
    private static final int SLOT = 20;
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

    /** Aba da árvore (Mago, 2ª classe) escolhida; guardada para a próxima vez que a tela abrir. */
    private static int tabIndex;
    @Nullable
    private static ResourceLocation selected;

    private final List<Button> treeTabButtons = new ArrayList<>();
    private Button learnButton;
    private int left;
    private int top;
    private int treeTabsBuilt = -1;

    // arrastar para a barra
    @Nullable
    private ResourceLocation pressedSkill;
    private int pressedSlot = -1;
    private double pressX;
    private double pressY;
    private boolean dragging;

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
        treeTabButtons.clear();
        treeTabsBuilt = -1;
        rebuildTreeTabs();
        updateButtons();
        PacketDistributor.sendToServer(SkillTreeActionPayload.REQUEST);
    }

    @Override
    public void tick() {
        rebuildTreeTabs();
        updateButtons();
    }

    /** Uma aba por árvore da classe, só quando há mais de uma. */
    private void rebuildTreeTabs() {
        int count = ClientSkillTree.get().tabs().size();
        if (count == treeTabsBuilt) {
            return;
        }
        treeTabButtons.forEach(this::removeWidget);
        treeTabButtons.clear();
        treeTabsBuilt = count;
        if (count <= 1) {
            return;
        }
        int x = left + PANEL_WIDTH - PADDING;
        for (int i = count - 1; i >= 0; i--) {
            final int index = i;
            String name = ClientSkillTree.get().tabs().get(i).name();
            int w = font.width(name) + 10;
            x -= w;
            treeTabButtons.add(addRenderableWidget(Button.builder(Component.literal(name), b -> tabIndex = index)
                    .bounds(x, top + 4, w, 14).build()));
            x -= 2;
        }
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
        for (int i = 0; i < treeTabButtons.size(); i++) {
            // os botões foram criados de trás para frente
            treeTabButtons.get(i).active = treeTabButtons.size() - 1 - i != currentTabIndex();
        }
    }

    private void learnSelected() {
        NodeView node = selectedNode();
        if (node != null && node.learnable()) {
            PacketDistributor.sendToServer(SkillTreeActionPayload.learn(node.skill()));
        }
    }

    // --- Dados ---

    @Nullable
    private SyncSkillTreePayload.Tab currentTab() {
        List<SyncSkillTreePayload.Tab> tabs = ClientSkillTree.get().tabs();
        return tabs.isEmpty() ? null : tabs.get(currentTabIndex());
    }

    private int currentTabIndex() {
        int count = ClientSkillTree.get().tabs().size();
        return count == 0 ? 0 : Math.max(0, Math.min(tabIndex, count - 1));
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

    private int cellWidth(SyncSkillTreePayload.Tab tab) {
        return (PANEL_WIDTH - 2 * PADDING) / columns(tab);
    }

    /** Canto de cima à esquerda da caixa do nó. */
    private int boxX(SyncSkillTreePayload.Tab tab, NodeView node) {
        int cell = cellWidth(tab);
        return left + PADDING + node.column() * cell + (cell - BOX) / 2;
    }

    private int boxY(NodeView node) {
        return top + GRID_TOP + node.row() * CELL_HEIGHT;
    }

    @Nullable
    private NodeView nodeAt(double mouseX, double mouseY) {
        SyncSkillTreePayload.Tab tab = currentTab();
        if (tab == null) {
            return null;
        }
        for (NodeView node : tab.nodes()) {
            int x = boxX(tab, node);
            int y = boxY(node);
            if (mouseX >= x && mouseX < x + BOX && mouseY >= y && mouseY < y + BOX) {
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
        int y = top + BAR_Y;
        if (mouseY < y || mouseY >= y + SLOT) {
            return -1;
        }
        int slot = (int) Math.floor((mouseX - barLeft()) / SLOT);
        return slot >= 0 && slot < ClassDefinition.SKILL_BAR_SIZE ? slot : -1;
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
        if (pressedSkill != null && !dragging && Math.hypot(mouseX - pressX, mouseY - pressY) > DRAG_THRESHOLD) {
            NodeView node = ClientSkillTree.node(pressedSkill);
            dragging = node != null && node.draggable();
        }
        return pressedSkill != null || super.mouseDragged(mouseX, mouseY, button, dragX, dragY);
    }

    @Override
    public boolean mouseReleased(double mouseX, double mouseY, int button) {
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

        renderLines(graphics, tab);
        NodeView hovered = null;
        for (NodeView node : tab.nodes()) {
            renderNode(graphics, tab, node);
            int x = boxX(tab, node);
            int y = boxY(node);
            if (mouseX >= x && mouseX < x + BOX && mouseY >= y && mouseY < y + BOX) {
                hovered = node;
            }
        }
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
        } else if (hoveredSlot >= 0) {
            NodeView node = ClientSkillTree.node(ClientSkillTree.barSlot(hoveredSlot));
            if (node != null) {
                List<FormattedCharSequence> lines = new ArrayList<>();
                lines.add(Component.literal(node.name()).withStyle(ChatFormatting.GOLD).getVisualOrderText());
                lines.add(Component.translatable("screen.oldstories.skills.hint.slot").withStyle(ChatFormatting.DARK_GRAY)
                        .getVisualOrderText());
                graphics.renderTooltip(font, lines, mouseX, mouseY);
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
     * Linhas dos pré-requisitos: desce do pai, anda na horizontal no meio do caminho, desce até o filho. As que faltam
     * primeiro, as cumpridas por cima (os trechos se sobrepõem quando o pai tem vários filhos).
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
                    int px = boxX(tab, parent) + BOX / 2;
                    int py = boxY(parent) + BOX + 8;     // abaixo das bolinhas de rank
                    int cx = boxX(tab, child) + BOX / 2;
                    int cy = boxY(child);
                    if (cy <= py) {
                        continue;     // pai na mesma linha ou abaixo: a dica diz o pré-requisito
                    }
                    int midY = (py + cy) / 2;
                    graphics.fill(px, py, px + 1, midY + 1, color);
                    graphics.fill(Math.min(px, cx), midY, Math.max(px, cx) + 1, midY + 1, color);
                    graphics.fill(cx, midY, cx + 1, cy, color);
                    if (requirement.rank() > 1) {
                        // o rank pedido, do lado de onde a linha não vem
                        String text = String.valueOf(requirement.rank());
                        int tx = px > cx ? cx - 2 - font.width(text) : cx + 3;
                        graphics.drawString(font, text, tx, cy - 8, color, false);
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
            boolean open = node.requires().stream().allMatch(SyncSkillTreePayload.Requirement::met);
            border = open ? COLOR_BORDER_AVAILABLE : COLOR_BORDER_LOCKED;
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

    /** A barra do jogador; retorna o slot sob o mouse (-1 = nenhum). */
    private int renderBar(GuiGraphics graphics, int mouseX, int mouseY) {
        graphics.drawString(font, Component.translatable("screen.oldstories.skills.bar"), left + PADDING,
                top + BAR_LABEL_Y, COLOR_MUTED, false);
        int x0 = barLeft();
        int y = top + BAR_Y;
        int hovered = slotAt(mouseX, mouseY);
        for (int slot = 0; slot < ClassDefinition.SKILL_BAR_SIZE; slot++) {
            int x = x0 + slot * SLOT;
            graphics.fill(x + 1, y + 1, x + SLOT - 1, y + SLOT - 1, COLOR_SLOT);
            graphics.renderOutline(x, y, SLOT, SLOT, COLOR_PANEL_BORDER);
            NodeView node = ClientSkillTree.node(ClientSkillTree.barSlot(slot));
            boolean liftedHere = dragging && slot == pressedSlot;
            if (node != null && !liftedHere) {
                graphics.renderItem(icon(node), x + 2, y + 2);
            }
            graphics.pose().pushPose();
            graphics.pose().translate(0, 0, 200);
            if (dragging && slot == hovered) {
                graphics.fill(x + 1, y + 1, x + SLOT - 1, y + SLOT - 1, COLOR_DROP);
            }
            graphics.drawString(font, String.valueOf(slot + 1), x + 2, y + 1, COLOR_TITLE, true);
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
                String segment = row.path().substring(row.path().lastIndexOf('.') + 1);
                Component label = Component.translatableWithFallback("skill.oldstories.value." + segment, segment);
                lines.add(valueLine(label, toList(row.perRank()), now, next, segment.endsWith("_ticks")));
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
            for (SyncSkillTreePayload.Requirement requirement : node.requires()) {
                lines.add(Component.translatable("screen.oldstories.skills.requires", requirement.name(), requirement.rank())
                        .withStyle(requirement.met() ? ChatFormatting.GREEN : ChatFormatting.RED));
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
