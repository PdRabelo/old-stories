package com.oldstories.client.notebook;

import java.util.ArrayList;
import java.util.List;

import javax.annotation.Nullable;

import com.google.gson.JsonObject;
import com.mojang.blaze3d.platform.InputConstants;
import com.oldstories.client.ClientSkillTree;
import com.oldstories.client.FightKeys;
import com.oldstories.client.ui.InterfaceArt;
import com.oldstories.network.SkillTreeActionPayload;
import com.oldstories.network.SyncSkillTreePayload.NodeView;
import com.oldstories.player.ClassDefinition;

import net.minecraft.client.KeyMapping;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.world.item.ItemStack;
import net.neoforged.neoforge.network.PacketDistributor;

/**
 * Uma página em que as skills se arrastam para as teclas: a das skills e a das teclas. Cada quadro, ela anuncia onde há skill para
 * pegar ({@link #listed}) e os lugares da barra ({@link #seats}); pegar, soltar, trocar e tirar são daqui.
 */
abstract class SkillPage extends NotebookScreen {
    private static final int DRAG_AFTER = 4;
    private static final int DRAGGED_Z = 560;

    /**
     * Onde uma skill está ou pode cair. {@code place} é o lugar da barra ({@link ClassDefinition#SKILL_PLACES}); {@code onCap} = numa
     * tecla, e não num dos dois quadros grandes da tecla escolhida.
     */
    protected record Seat(int place, int x, int y, int w, int h, boolean onCap) {}

    protected record Listed(NodeView node, int x, int y, int size) {}

    protected final List<Seat> seats = new ArrayList<>();
    protected final List<Listed> listed = new ArrayList<>();
    /** A skill apertada, de onde ela veio (-1 = da lista) e se já está sendo arrastada. */
    @Nullable
    protected ResourceLocation lifted;
    private int liftedFrom = -1;
    private double liftX, liftY;
    protected boolean dragging;

    protected SkillPage(NotebookPage page) {
        super(page);
    }

    @Override
    protected void init() {
        super.init();
        PacketDistributor.sendToServer(SkillTreeActionPayload.REQUEST);
    }

    // --- A barra ---

    @Nullable
    protected static NodeView skillAt(int place) {
        return ClientSkillTree.node(ClientSkillTree.barSlot(place));
    }

    protected static int second(int slot) {
        return slot + ClassDefinition.SKILL_BAR_SIZE;
    }

    protected static ItemStack icon(NodeView node) {
        return new ItemStack(BuiltInRegistries.ITEM.get(node.icon()));
    }

    /** A tecla que solta a skill, ou null. */
    @Nullable
    protected static KeyMapping keyOf(ResourceLocation skill) {
        int place = placeOf(skill);
        return place < 0 ? null : FightKeys.skill(place % ClassDefinition.SKILL_BAR_SIZE);
    }

    private static int placeOf(ResourceLocation skill) {
        for (int place = 0; place < ClassDefinition.SKILL_PLACES; place++) {
            if (skill.equals(ClientSkillTree.barSlot(place))) {
                return place;
            }
        }
        return -1;
    }

    private static void put(int place, @Nullable ResourceLocation skill) {
        PacketDistributor.sendToServer(SkillTreeActionPayload.setBar(place, skill));
    }

    // --- Desenho ---

    @Override
    protected final void renderPage(GuiGraphics g) {
        seats.clear();
        listed.clear();
        renderSkills(g);
        NodeView node = dragging ? ClientSkillTree.node(lifted) : null;
        if (node != null) {
            g.pose().pushPose();
            g.pose().translate(0, 0, DRAGGED_Z);
            InterfaceArt.icon(g, icon(node), (int) mouseX - 16, (int) mouseY - 16, 32, false);
            g.pose().popPose();
        }
    }

    protected abstract void renderSkills(GuiGraphics g);

    /** A outra skill da tecla, pequena, no canto dela: também é um lugar. */
    protected void ear(GuiGraphics g, NodeView node, int slot, int x, int y) {
        seats.add(new Seat(second(slot), x, y, 21, 21, true));
        g.pose().pushPose();
        g.pose().translate(0, 0, 200);
        InterfaceArt.sprite(g, "caderno/lugar_mouse", x, y, 21, 21);
        InterfaceArt.icon(g, icon(node), x + 2, y + 2, 16, false);
        g.pose().popPose();
    }

    // --- Mouse ---

    /** O lugar debaixo do mouse, ou null. O último desenhado está por cima. */
    @Nullable
    protected Seat seatAtMouse() {
        for (int i = seats.size() - 1; i >= 0; i--) {
            Seat seat = seats.get(i);
            if (hovers(seat.x, seat.y, seat.w, seat.h)) {
                return seat;
            }
        }
        return null;
    }

    /** A skill da lista debaixo do mouse, ou null. */
    @Nullable
    protected ResourceLocation listedAtMouse() {
        for (Listed at : listed) {
            if (hovers(at.x, at.y, at.size, at.size)) {
                return at.node.skill();
            }
        }
        return null;
    }

    /** O botão esquerdo apertou em alguma coisa da página: a tecla ou a skill que passa a ser a escolhida. */
    protected abstract void pressedAt(@Nullable Seat seat, @Nullable ResourceLocation fromList);

    /** Uma skill caiu nesta tecla. */
    protected void droppedOn(int slot) {}

    @Override
    protected boolean pageClicked(int button) {
        Seat seat = seatAtMouse();
        ResourceLocation fromList = seat != null ? null : listedAtMouse();
        if (button == InputConstants.MOUSE_BUTTON_RIGHT) {
            int place = seat != null ? seat.place : fromList == null ? -1 : placeOf(fromList);
            if (place >= 0 && place < ClassDefinition.SKILL_BAR_SIZE && seat != null && seat.onCap && skillAt(second(place)) != null) {
                place = second(place);                             // numa tecla com duas, sai a segunda primeiro
            }
            if (place >= 0 && ClientSkillTree.barSlot(place) != null) {
                put(place, null);
                sound(SoundEvents.BUNDLE_REMOVE_ONE, 1F);
            }
            return true;
        }
        if (button != InputConstants.MOUSE_BUTTON_LEFT) {
            return false;
        }
        pressedAt(seat, fromList);
        NodeView node = ClientSkillTree.node(fromList);
        liftedFrom = seat == null ? -1 : seat.place;
        lifted = seat != null ? ClientSkillTree.barSlot(seat.place) : node != null && node.draggable() ? fromList : null;
        liftX = mouseX;
        liftY = mouseY;
        dragging = false;
        return true;
    }

    @Override
    protected boolean pageDragged(int button, double dx, double dy) {
        if (lifted != null && !dragging && Math.max(Math.abs(mouseX - liftX), Math.abs(mouseY - liftY)) > DRAG_AFTER) {
            dragging = true;
            sound(SoundEvents.BUNDLE_REMOVE_ONE, 1F);
        }
        return true;
    }

    @Override
    protected boolean pageReleased(int button) {
        ResourceLocation skill = lifted;
        lifted = null;
        if (!dragging || skill == null) {
            return false;
        }
        dragging = false;
        Seat seat = seatAtMouse();
        if (seat == null) {
            if (liftedFrom >= 0) {
                put(liftedFrom, null);                             // largou fora: sai da tecla
            }
            return true;
        }
        int place = seat.place;                                    // numa tecla: na vaga dela; nos dois quadros grandes: onde soltou
        int slot = place % ClassDefinition.SKILL_BAR_SIZE;
        if (seat.onCap && place == slot && ClientSkillTree.barSlot(slot) != null && ClientSkillTree.barSlot(second(slot)) == null
                && liftedFrom != slot) {
            place = second(slot);
        }
        if (place != liftedFrom) {
            ResourceLocation previous = ClientSkillTree.barSlot(place);
            int from = liftedFrom >= 0 ? liftedFrom : placeOf(skill);
            put(place, skill);
            if (from >= 0 && from != place) {
                put(from, previous);                               // o que estava lá vai para onde ela estava
            }
        }
        droppedOn(slot);
        sound(SoundEvents.BUNDLE_INSERT, 1F);
        return true;
    }

    @Override
    public JsonObject measure() {
        JsonObject out = super.measure();
        for (Seat seat : seats) {
            out.add((seat.onCap ? "tecla_" : "par_") + seat.place, guiPoint(seat.x + seat.w / 2.0, seat.y + seat.h / 2.0));
        }
        for (Listed at : listed) {
            out.add("skill_" + at.node.skill().getPath(), guiPoint(at.x + at.size / 2.0, at.y + at.size / 2.0));
        }
        return out;
    }
}
