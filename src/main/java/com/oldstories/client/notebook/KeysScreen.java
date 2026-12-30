package com.oldstories.client.notebook;

import java.util.ArrayList;
import java.util.List;

import javax.annotation.Nullable;

import com.google.gson.JsonObject;
import com.mojang.blaze3d.platform.InputConstants;
import com.oldstories.client.ClientKeys;
import com.oldstories.client.ClientSkillTree;
import com.oldstories.client.ClientStatsCache;
import com.oldstories.client.FightKeys;
import com.oldstories.client.SkillPair;
import com.oldstories.client.ui.InterfaceArt;
import com.oldstories.client.ui.InterfaceLayout;
import com.oldstories.network.SyncSkillTreePayload;
import com.oldstories.network.SyncSkillTreePayload.NodeView;
import com.oldstories.player.ClassDefinition;
import com.oldstories.player.Places;

import net.minecraft.client.KeyMapping;
import net.minecraft.client.Options;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.resources.language.I18n;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.util.FormattedCharSequence;
import net.minecraft.world.item.ItemStack;

/**
 * A página das teclas (docs/INTERFACE_COMBATE.md 3): à esquerda a mão no teclado e o mouse, com o que cada tecla solta; à direita as
 * skills aprendidas e as duas da tecla escolhida. As skills se arrastam para as teclas; o direito tira. A letra de uma tecla, clicada,
 * espera a tecla nova.
 */
public final class KeysScreen extends SkillPage {
    private static final int GRID_COLUMNS = 6;
    private static final int GRID_ROWS = 2;

    /** Uma tecla desenhada: a do teclado no lugar dela, ou, fora do desenho, a que o jogador escolheu. */
    private record Cap(InputConstants.Key key, int x, int y, int w, int h) {}

    private final List<Cap> board = new ArrayList<>();
    @Nullable
    private KeyMapping chosen = FightKeys.skill(0);
    /** A tecla que espera o aperto que vai ficar no lugar dela. */
    @Nullable
    private KeyMapping waiting;
    private int scroll;

    @Nullable
    private NodeView hovered;
    public KeysScreen() {
        super(NotebookPage.KEYS);
    }

    @Override
    protected void init() {
        super.init();
        board.clear();
        int size = InterfaceLayout.number("teclas.tecla");
        int step = InterfaceLayout.number("teclas.passo");
        int[] start = InterfaceLayout.ints("teclas.inicio");
        int[] shift = InterfaceLayout.ints("teclas.recuos");
        List<String> rows = InterfaceLayout.names("teclas.fileiras");
        for (int row = 0; row < rows.size(); row++) {
            for (int i = 0; i < rows.get(row).length(); i++) {
                board.add(new Cap(key(rows.get(row).charAt(i)), start[0] + shift[row] + i * step, start[1] + row * step, size, size));
            }
        }
        int[] thumb = InterfaceLayout.ints("teclas.polegar");
        board.add(new Cap(key(InputConstants.KEY_LALT), start[0], thumb[0], thumb[1], 36));
        board.add(new Cap(key(InputConstants.KEY_SPACE), start[0] + thumb[1] + 6, thumb[0], thumb[2], 36));
    }

    private static InputConstants.Key key(int code) {
        return InputConstants.Type.KEYSYM.getOrCreate(code);
    }

    private Options options() {
        return minecraft.options;
    }

    // --- O que está em cada tecla ---

    /** A tecla de luta que está nesta tecla do teclado ou do mouse, ou null. */
    @Nullable
    private KeyMapping boundTo(InputConstants.Key key) {
        for (KeyMapping mapping : FightKeys.shown()) {
            if (mapping.getKey().equals(key)) {
                return mapping;
            }
        }
        return null;
    }

    private boolean moves(InputConstants.Key key) {
        Options o = options();
        return key.equals(o.keyUp.getKey()) || key.equals(o.keyLeft.getKey()) || key.equals(o.keyDown.getKey())
                || key.equals(o.keyRight.getKey());
    }

    // --- Desenho ---

    @Override
    protected void renderSkills(GuiGraphics g) {
        hovered = null;
        keyboardSide(g);
        skillsSide(g);
    }

    private void keyboardSide(GuiGraphics g) {
        int[] page = InterfaceLayout.ints("caderno.esquerda");
        int left = page[0], right = page[0] + page[2], center = page[0] + page[2] / 2;
        InterfaceArt.title(g, getTitle(), center, InterfaceLayout.number("caderno.titulo_y"), page[2]);
        ResourceLocation cls = ClientStatsCache.classId();
        if (cls != null) {
            InterfaceArt.text(g, Component.translatable("class." + cls.getNamespace() + "." + cls.getPath()), center,
                    InterfaceLayout.number("caderno.subtitulo_y"), InterfaceArt.INK_SOFT, InterfaceArt.Align.CENTER);
        }
        InterfaceArt.rule(g, left, right, InterfaceLayout.number("caderno.regua_y"), null);
        for (Cap cap : board) {
            cap(g, cap);
        }
        mouse(g);
        InterfaceArt.rule(g, left, right, InterfaceLayout.number("teclas.dedos_y"), null);

        int[] box = InterfaceLayout.ints("teclas.caixa");
        Component side = Component.translatable("screen.oldstories.notebook.side_buttons");
        InterfaceArt.sprite(g, FightKeys.sideButtons() ? "caderno/caixa_marcada" : "caderno/caixa", box[0], box[1]);
        boolean over = hot("laterais", box[0], box[1] - 2, 26 + InterfaceArt.width(InterfaceArt.body(side)), 17,
                () -> FightKeys.setSideButtons(minecraft, !FightKeys.sideButtons()));
        InterfaceArt.text(g, side, box[0] + 21, box[1] + 2, over ? InterfaceArt.RED : InterfaceArt.INK, InterfaceArt.Align.LEFT);

        // o que o jogador pôs numa tecla que o desenho não tem
        int[] other = InterfaceLayout.ints("teclas.fora");
        int size = InterfaceLayout.number("teclas.tecla");
        int x = other[0];
        for (KeyMapping mapping : FightKeys.shown()) {
            InputConstants.Key key = mapping.getKey();
            boolean drawn = board.stream().anyMatch(cap -> cap.key.equals(key))
                    || key.getType() == InputConstants.Type.MOUSE && key.getValue() == InputConstants.MOUSE_BUTTON_RIGHT;
            if (!drawn && x + size <= right) {
                cap(g, new Cap(key, x, other[1], size, size), mapping);
                x += InterfaceLayout.number("teclas.passo");
            }
        }

        int y = InterfaceLayout.number("teclas.botoes_y");
        button(g, "troca", left + 2, y, 184, 24, waiting != null ? Component.translatable("screen.oldstories.notebook.press_key")
                : Component.translatable("screen.oldstories.notebook.change_key"), null, false, chosen != null && waiting == null, false,
                () -> waiting = chosen);
        button(g, "restaura", right - 186, y, 184, 24, Component.translatable("screen.oldstories.notebook.restore"), null, true, true, false,
                () -> {
                    waiting = null;
                    FightKeys.restore(minecraft);
                });
    }

    private void cap(GuiGraphics g, Cap cap) {
        cap(g, cap, boundTo(cap.key));
    }

    private void cap(GuiGraphics g, Cap cap, @Nullable KeyMapping mapping) {
        String name = mapping != null ? InterfaceArt.keyName(mapping) : cap.key.getDisplayName().getString();
        int middle = cap.x + cap.w / 2;
        if (mapping == null && moves(cap.key)) {
            InterfaceArt.sprite(g, "caderno/tecla_grande_andar", cap.x, cap.y, cap.w, cap.h);
            InterfaceArt.sign(g, name, middle, cap.y + 11, InterfaceArt.CREAM, 2, InterfaceArt.Align.CENTER);
            return;
        }
        boolean over = mapping != null && hovers(cap.x, cap.y, cap.w, cap.h);
        String state = mapping != null && mapping == chosen ? "_escolhida" : over ? "_mouse" : "";
        InterfaceArt.sprite(g, "caderno/tecla_grande" + state, cap.x, cap.y, cap.w, cap.h);
        if (mapping == null) {
            if (cap.key.equals(options().keyJump.getKey())) {
                InterfaceArt.text(g, Component.translatable("key.jump"), middle, cap.y + 12, InterfaceArt.INK, InterfaceArt.Align.CENTER);
            }
        } else {
            boolean wide = cap.h < 40;
            content(g, mapping, wide ? middle - 10 : cap.x + 7, wide ? cap.y - 1 : cap.y + 4, cap);
        }
        chip(g, mapping, name, cap);
    }

    /** O desenho do que a tecla faz: as skills dela, o item rápido, ou o símbolo da ação. */
    private void content(GuiGraphics g, KeyMapping mapping, int x, int y, Cap cap) {
        int slot = FightKeys.slotOf(mapping);
        if (slot >= 0) {
            seats.add(new Seat(slot, cap.x, cap.y, cap.w, cap.h, true));
            NodeView first = skillAt(slot);
            NodeView then = skillAt(second(slot));
            if (first != null) {
                InterfaceArt.icon(g, icon(first), x, y, 32, false);
            }
            if (then != null) {
                ear(g, then, slot, cap.x + cap.w - 20, cap.y + cap.h - 21);
            }
            return;
        }
        int quick = FightKeys.quickOf(mapping);
        if (quick >= 0) {
            ItemStack stack = minecraft.player.getInventory().getItem(Places.QUICK + quick);
            if (!stack.isEmpty()) {
                InterfaceArt.icon(g, stack, x, y, 32, false);
            }
        } else {
            InterfaceArt.symbol(g, mapping == ClientKeys.DODGE ? "luta_esquiva" : "luta_usar", cap.x + cap.w / 2 + 2, cap.y + 21,
                    InterfaceArt.INK_SOFT);
        }
    }

    /** A letra da tecla, no canto. Clicada, espera a nova. */
    private void chip(GuiGraphics g, @Nullable KeyMapping mapping, String name, Cap cap) {
        boolean asks = mapping != null && mapping == waiting;
        String shown = asks ? "..." : name;
        int w = Math.max(15, InterfaceArt.signWidth(shown) + 8);
        int x = cap.x - 2;
        g.pose().pushPose();
        g.pose().translate(0, 0, 210);
        InterfaceArt.sprite(g, "caderno/tecla", x, cap.y - 3, w, 14);
        boolean over = mapping != null && hot("letra_" + mapping.getName(), x, cap.y - 3, w, 14, () -> {
            chosen = mapping;
            waiting = mapping;
        });
        InterfaceArt.sign(g, shown, x + w / 2, cap.y - 1, asks || over ? InterfaceArt.GOLD : InterfaceArt.CREAM, 1, InterfaceArt.Align.CENTER);
        g.pose().popPose();
    }

    private void mouse(GuiGraphics g) {
        int[] at = InterfaceLayout.ints("teclas.mouse");
        int x = at[0], y = at[1], w = at[2];
        InterfaceArt.sprite(g, "caderno/rato", x, y);
        InterfaceArt.symbol(g, "luta_golpe", x + 19, y + 30, InterfaceArt.INK);
        KeyMapping right = boundTo(InputConstants.Type.MOUSE.getOrCreate(InputConstants.MOUSE_BUTTON_RIGHT));
        if (right != null) {
            Cap cap = new Cap(right.getKey(), x + w - 33, y + 14, 30, 32);
            boolean over = hovers(cap.x, cap.y, cap.w, cap.h);
            if (right == chosen || over) {
                InterfaceArt.sprite(g, right == chosen ? "caderno/lugar_escolhido" : "caderno/lugar_mouse", cap.x - 1, cap.y, cap.w, cap.w);
            }
            int slot = FightKeys.slotOf(right);
            NodeView first = slot < 0 ? null : skillAt(slot);
            NodeView then = slot < 0 ? null : skillAt(second(slot));
            if (slot >= 0) {
                seats.add(new Seat(slot, cap.x, cap.y, cap.w, cap.h, true));
            }
            if (first != null) {
                InterfaceArt.icon(g, icon(first), cap.x + 2, cap.y + 3, 24, false);
            }
            if (then != null) {
                g.pose().pushPose();
                g.pose().translate(0, 0, 200);
                InterfaceArt.icon(g, icon(then), cap.x + 14, cap.y + 18, 16, false);
                g.pose().popPose();
            }
        }
        for (int i = 0; i < 2; i++) {                             // os laterais: o da frente em cima
            KeyMapping side = FightKeys.side(2 - i);
            if (side != null && !side.isUnbound()) {
                InterfaceArt.sprite(g, "caderno/rato_lado", x - 7, y + 58 + i * 24);
                InterfaceArt.sign(g, InterfaceArt.keyName(FightKeys.skill(2 - i)), x - 2, y + 64 + i * 24, InterfaceArt.CREAM, 1,
                        InterfaceArt.Align.CENTER);
            }
        }
    }

    // --- As skills ---

    private static List<NodeView> learned() {
        List<NodeView> nodes = new ArrayList<>();
        for (SyncSkillTreePayload.Tab tab : ClientSkillTree.get().tabs()) {
            tab.nodes().stream().filter(NodeView::draggable).forEach(nodes::add);
        }
        return nodes;
    }

    private int lastScroll() {
        return Math.max(0, (learned().size() + GRID_COLUMNS - 1) / GRID_COLUMNS - GRID_ROWS);
    }

    private void skillsSide(GuiGraphics g) {
        int[] page = InterfaceLayout.ints("caderno.direita");
        int left = page[0], right = page[0] + page[2], center = page[0] + page[2] / 2;
        InterfaceArt.title(g, NotebookPage.SKILLS.title(), center, InterfaceLayout.number("caderno.titulo_y"), page[2]);
        InterfaceArt.rule(g, left, right, InterfaceLayout.number("caderno.regua_y"), null);

        int slot = chosen == null ? -1 : FightKeys.slotOf(chosen);
        NodeView first = slot < 0 ? null : skillAt(slot);
        List<NodeView> nodes = learned();
        int[] grid = InterfaceLayout.ints("teclas.skills");
        int size = InterfaceLayout.number("teclas.skills_lugar");
        scroll = Math.min(scroll, lastScroll());
        for (int i = scroll * GRID_COLUMNS; i < Math.min(nodes.size(), (scroll + GRID_ROWS) * GRID_COLUMNS); i++) {
            NodeView node = nodes.get(i);
            int k = i - scroll * GRID_COLUMNS;
            int x = grid[0] + k % GRID_COLUMNS * grid[2];
            int y = grid[1] + k / GRID_COLUMNS * grid[3];
            boolean here = first != null && first.skill().equals(node.skill());
            String state = here ? "_escolhido" : SkillPair.of(first, node) != null ? "_combina" : "";
            seat(g, node, -1, x, y, size, state);
            KeyMapping key = keyOf(node.skill());
            if (key != null) {
                InterfaceArt.key(g, key, x + size / 2, y + size + 1);
            }
        }
        if (nodes.isEmpty()) {
            ClientSkillTree.get().noTree().ifPresent(why -> {
                int y = grid[1] + 30;
                for (FormattedCharSequence line : font.split(InterfaceArt.body(why), 320)) {
                    InterfaceArt.sequence(g, line, center - (font.width(line) - 1) / 2, y, InterfaceArt.INK_SOFT);
                    y += 17;
                }
            });
        }
        scrollbar(g, right - 10, grid[1], grid[3] * GRID_ROWS - 8, scroll, lastScroll(), GRID_ROWS);
        if (chosen != null) {
            pair(g, slot, first, left, right, center);
        }
        NodeView note = dragging ? ClientSkillTree.node(lifted) : hovered != null ? hovered : first;
        note(g, note);
    }

    /** Um lugar com uma skill, da lista ({@code place} -1) ou da barra. */
    private void seat(GuiGraphics g, @Nullable NodeView node, int place, int x, int y, int size, String state) {
        boolean over = hovers(x, y, size, size);
        InterfaceArt.sprite(g, "caderno/lugar" + (over && state.isEmpty() ? "_mouse" : state), x, y, size, size);
        if (place >= 0) {
            seats.add(new Seat(place, x, y, size, size, false));
        } else if (node != null) {
            listed.add(new Listed(node, x, y, size));
        }
        if (node != null) {
            InterfaceArt.icon(g, icon(node), x + (size - 32) / 2, y + (size - 32) / 2, 32, false);
            if (over) {
                hovered = node;
            }
        }
    }

    /** As duas skills da tecla escolhida, e o estado que liga uma à outra. */
    private void pair(GuiGraphics g, int slot, @Nullable NodeView first, int left, int right, int center) {
        InputConstants.Key key = chosen.getKey();
        String name = key.getType() == InputConstants.Type.MOUSE || chosen.isUnbound() ? chosen.getTranslatedKeyMessage().getString()
                : I18n.get("screen.oldstories.notebook.key", InterfaceArt.keyName(chosen));
        InterfaceArt.rule(g, left, right, InterfaceLayout.number("teclas.par_y"), name);
        int[] a = InterfaceLayout.ints("teclas.primeira");
        int[] b = InterfaceLayout.ints("teclas.segunda");
        if (slot < 0) {                                            // um item rápido, usar ou esquivar
            int x = center - a[2] / 2;
            InterfaceArt.sprite(g, "caderno/lugar", x, a[1], a[2], a[2]);
            int quick = FightKeys.quickOf(chosen);
            ItemStack stack = quick < 0 ? ItemStack.EMPTY : minecraft.player.getInventory().getItem(Places.QUICK + quick);
            if (!stack.isEmpty()) {
                InterfaceArt.icon(g, stack, x + 12, a[1] + 12, 32, false);
            } else if (quick < 0) {
                InterfaceArt.symbol(g, chosen == ClientKeys.DODGE ? "luta_esquiva" : "luta_usar", center, a[1] + a[2] / 2, InterfaceArt.INK_SOFT);
            }
            Component what = stack.isEmpty() ? Component.translatable(chosen.getName()) : stack.getHoverName();
            InterfaceArt.styled(g, InterfaceArt.bold(what), center, a[1] + a[2] + 6, InterfaceArt.INK, InterfaceArt.Align.CENTER);
            return;
        }
        NodeView then = skillAt(second(slot));
        SkillPair match = SkillPair.of(first, then);
        half(g, first, slot, a, first == null ? "" : "_escolhido", "first");
        half(g, then, second(slot), b, match == null ? "" : "_combina", "second");
        int y = a[1] + a[2] / 2;
        int ink = then == null ? InterfaceArt.INK_PALE : InterfaceArt.INK;
        if (match == null) {
            g.fill(center - 24, y, center + 20, y + 2, ink);
        } else {
            g.fill(center - 44, y, center - 19, y + 2, ink);
            g.fill(center + 20, y, center + 37, y + 2, ink);
            BuiltInRegistries.MOB_EFFECT.getHolder(match.status()).ifPresent(effect ->
                    g.blit(center - 12, y - 13, 0, 24, 24, minecraft.getMobEffectTextures().get(effect)));
            InterfaceArt.styled(g, InterfaceArt.bold(match.name()), center, y + 18, InterfaceArt.OCHRE, InterfaceArt.Align.CENTER);
        }
        InterfaceArt.symbol(g, "miudo_direita", center + (match == null ? 24 : 40), y + 1, ink);
    }

    private void half(GuiGraphics g, @Nullable NodeView node, int place, int[] at, String state, String order) {
        seat(g, node, place, at[0], at[1], at[2], state);
        int middle = at[0] + at[2] / 2;
        if (node != null) {
            InterfaceArt.styled(g, InterfaceArt.bold(Component.literal(node.name())), middle, at[1] + at[2] + 6, InterfaceArt.INK,
                    InterfaceArt.Align.CENTER);
        }
        InterfaceArt.text(g, Component.translatable("screen.oldstories.notebook." + order), middle, at[1] + at[2] + (node == null ? 6 : 20),
                InterfaceArt.INK_SOFT, InterfaceArt.Align.CENTER);
    }

    private void note(GuiGraphics g, @Nullable NodeView node) {
        int[] at = InterfaceLayout.ints("teclas.ficha");
        InterfaceArt.sprite(g, "caderno/ficha", at[0], at[1], at[2], at[3]);
        if (node == null) {
            return;
        }
        InterfaceArt.sign(g, node.name(), at[0] + 18, at[1] + 17, InterfaceArt.INK, 1, InterfaceArt.Align.LEFT);
        int rank = Math.max(0, node.rank() - 1);
        List<String> costs = new ArrayList<>();
        if (rank < node.mana().length && node.mana()[rank] > 0F) {
            costs.add(I18n.get("screen.oldstories.notebook.mana", Math.round(node.mana()[rank])));
        }
        if (rank < node.cooldown().length && node.cooldown()[rank] > 0) {
            costs.add(I18n.get("screen.oldstories.notebook.cooldown",
                    com.oldstories.client.ItemCard.shown("", Math.round(node.cooldown()[rank] / 2F) / 10F)));
        }
        InterfaceArt.text(g, String.join(", ", costs), at[0] + 18, at[1] + 34, InterfaceArt.INK_SOFT, InterfaceArt.Align.LEFT);
        int y = at[1] + 54;
        for (FormattedCharSequence line : font.split(InterfaceArt.body(Component.literal(node.description())), 350)) {
            if (y > at[1] + at[3] - 20) {
                break;
            }
            InterfaceArt.sequence(g, line, at[0] + 18, y, InterfaceArt.INK);
            y += 17;
        }
    }

    // --- Mouse ---

    @Override
    public boolean mouseClicked(double guiX, double guiY, int button) {
        if (waiting != null) {
            KeyMapping mapping = waiting;
            waiting = null;
            if (button != InputConstants.MOUSE_BUTTON_LEFT) {
                bind(mapping, InputConstants.Type.MOUSE.getOrCreate(button));
            }
            return true;
        }
        return super.mouseClicked(guiX, guiY, button);
    }

    @Override
    protected void pressedAt(@Nullable Seat seat, @Nullable ResourceLocation fromList) {
        for (KeyMapping mapping : FightKeys.shown()) {
            if (overCap(mapping)) {
                chosen = mapping;
                sound(SoundEvents.UI_BUTTON_CLICK.value(), 1F);
            }
        }
    }

    @Override
    protected void droppedOn(int slot) {
        chosen = FightKeys.skill(slot);
    }

    private boolean overCap(KeyMapping mapping) {
        for (Cap cap : board) {
            if (cap.key.equals(mapping.getKey()) && hovers(cap.x, cap.y, cap.w, cap.h)) {
                return true;
            }
        }
        int slot = FightKeys.slotOf(mapping);
        Seat seat = seatAtMouse();
        return seat != null && slot >= 0 && seat.onCap() && seat.place() % ClassDefinition.SKILL_BAR_SIZE == slot;
    }

    @Override
    protected boolean pageScrolled(int by) {
        scroll = Math.max(0, Math.min(lastScroll(), scroll + by));
        return true;
    }

    // --- Trocar a tecla ---

    private void bind(KeyMapping mapping, InputConstants.Key key) {
        if (moves(key) || key.equals(options().keyJump.getKey()) || key.equals(options().keyAttack.getKey())) {
            waiting = mapping;                                     // andar, pular e atacar não se perdem: continua esperando
            return;
        }
        FightKeys.bind(minecraft, mapping, key);
        sound(SoundEvents.UI_BUTTON_CLICK.value(), 1.2F);
    }

    @Override
    public boolean keyPressed(int keyCode, int scanCode, int modifiers) {
        if (waiting != null) {
            KeyMapping mapping = waiting;
            waiting = null;
            if (keyCode != InputConstants.KEY_ESCAPE) {
                bind(mapping, InputConstants.getKey(keyCode, scanCode));
            }
            return true;
        }
        return super.keyPressed(keyCode, scanCode, modifiers);
    }

    @Override
    public JsonObject measure() {
        JsonObject out = super.measure();
        out.add("fora", guiPoint(InterfaceLayout.ints("teclas.ficha")[0] + 20, InterfaceLayout.number("teclas.botoes_y") + 10));
        out.addProperty("espera", waiting == null ? "" : waiting.getName());
        out.addProperty("escolhida", chosen == null ? "" : chosen.getName());
        return out;
    }
}
