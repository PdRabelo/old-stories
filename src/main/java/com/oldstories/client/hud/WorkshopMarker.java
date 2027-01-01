package com.oldstories.client.hud;

import java.util.List;

import javax.annotation.Nullable;

import org.joml.Vector4f;

import com.mojang.math.Axis;
import com.oldstories.client.ClientKeys;
import com.oldstories.client.ClientWorkshop;
import com.oldstories.client.camera.WorldToScreen;
import com.oldstories.client.ui.InterfaceArt;
import com.oldstories.client.ui.InterfaceArt.Align;
import com.oldstories.network.SyncWorkshopPayload;
import com.oldstories.smithing.Temperature;
import com.oldstories.smithing.Workshop;
import com.oldstories.smithing.WorkshopStep;
import com.oldstories.smithing.WorkshopStep.Gesture;

import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.core.BlockPos;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.phys.Vec3;

/**
 * O próximo passo da ferraria em cima do bloco onde é o próximo clique (docs/OFICIOS_FERRARIA.md 6.5), sem frase: uma casa com
 * a ferramenta fazendo o gesto, a régua de calor com a faixa boa, os ingredientes (os que entraram acesos, os que faltam só o
 * vulto) e, na bigorna, a peça pronta se enchendo conforme a forma sai. Fora da vista, encosta na beira da tela e aponta.
 */
final class WorkshopMarker {
    private WorkshopMarker() {}

    private static final int BOX = 44, STRIP = 72;
    private static final int RED = 0xFFFF6A55, GHOST = 0x99585C66;            // escuro e ralo: o bloco 3D não fica transparente
    /** Onde a casa pode ficar na folha: longe das beiradas e das placas de baixo. */
    private static final int EDGE = 56, TOP = 96, BOTTOM = 372;

    /** A casa de um desenho preso ao mundo: onde, e para que lado aponta quando o bloco está fora da vista (0: está à vista). */
    record Place(int x, int y, int side) {}

    /** Em px da folha presa ao meio ({@link HudSheet#HALF}): o ponto fica embaixo da casa. */
    static Place place(Vec3 at) {
        WorldToScreen.Spot spot = WorldToScreen.of(at);
        int[] p = HudSheet.point(spot.x(), spot.y());
        int left = HudSheet.left() + EDGE, right = HudSheet.right() - EDGE;
        int side = !spot.ahead() ? (spot.x() < 0F ? -1 : 1) : p[0] < left ? -1 : p[0] > right ? 1 : 0;
        int x = side == 0 ? p[0] : side < 0 ? left : right;
        return new Place(x, side == 0 || spot.ahead() ? Math.clamp(p[1], TOP, BOTTOM) : HudSheet.MIDDLE, side);
    }

    static Vec3 above(BlockPos pos) {
        return new Vec3(pos.getX() + 0.5, pos.getY() + 1.25, pos.getZ() + 0.5);
    }

    /** O item que este passo pede na mão agora, ou vazio: a barra acende a casa dele. */
    static boolean wants(ItemStack stack) {
        WorkshopStep step = ClientWorkshop.state().step();
        if (stack.isEmpty() || step.at().isEmpty() || step.denied() || step.gesture() == Gesture.PUMP || step.gesture() == Gesture.WAIT) {
            return false;
        }
        ItemStack held = stack.is(Workshop.TONGS) ? Workshop.held(stack) : ItemStack.EMPTY;
        for (ItemStack tool : step.tools()) {
            if (stack.is(tool.getItem()) && (held.isEmpty() || step.gesture() != Gesture.TAKE)
                    || !held.isEmpty() && held.is(tool.getItem())) {
                return true;
            }
        }
        return false;
    }

    /** A folha já está presa ao meio da tela. */
    static void render(GuiGraphics g, @Nullable BlockPos refusing) {
        Minecraft mc = Minecraft.getInstance();
        SyncWorkshopPayload s = ClientWorkshop.state();
        WorkshopStep step = s.step();
        if (step.at().isEmpty() || step.tools().isEmpty() || step.at().get().equals(refusing)) {
            return;
        }
        double time = System.currentTimeMillis() % 3_600_000L / 1000.0;
        Place at = place(above(step.at().get()));
        int bottom = at.y() + (at.side() == 0 ? (int) Math.round(Math.sin(time * 3.5) * 2) : 0);
        int color = step.denied() ? InterfaceArt.HURT : InterfaceArt.BRASS;
        String arrow = at.side() == 0 ? "miudo_baixo" : at.side() < 0 ? "miudo_esquerda" : "miudo_direita";
        arrow(g, arrow, at.x() + at.side() * (BOX / 2 + 12), at.side() == 0 ? bottom - 6 : bottom - 34, color);
        int y = bottom - 14;
        if (step.to() > 0F) {
            float heat = step.piece().isEmpty() ? s.heat() : Temperature.of(step.piece(), mc.level);
            HeatStrip.draw(g, at.x() - STRIP / 2, y - 8, STRIP, 6, heat, step.from(), step.to());
            y -= 16;
        }
        int x = at.x() - BOX / 2;
        y -= BOX;
        InterfaceArt.sprite(g, "luta/casa", x, y, BOX, BOX);
        ItemStack tool = step.tools().get((int) (time / 1.2) % step.tools().size());
        tool(g, step, tool, x + 6, y + 6, time);
        if (step.level() > 0) {
            g.pose().pushPose();
            g.pose().translate(0, 0, 250);
            InterfaceArt.outlinedSign(g, String.valueOf(step.level()), x + BOX - 5, y + BOX - 14, InterfaceArt.HURT, InterfaceArt.NIGHT, 1, Align.RIGHT);
            g.pose().popPose();
        }
        if (step.sneak()) {
            InterfaceArt.metalKey(g, mc.options.keyShift, x - 18, y + 14, y + 11);
        }
        if (step.gesture() == Gesture.PUMP) {
            InterfaceArt.metalKey(g, mc.options.keyUse, x - 14, y + 14, y + 11);
        }
        if (!step.needs().isEmpty()) {
            needs(g, step.needs(), at.x(), y - 30);
        } else if (!step.goal().isEmpty() && step.gesture() == Gesture.STRIKE) {
            goal(g, step.goal(), step.form(), at.x() - 16, y - 38, 32);
        }
    }

    private static void arrow(GuiGraphics g, String name, int x, int y, int color) {
        for (int[] d : new int[][] {{-1, 0}, {1, 0}, {0, -1}, {0, 1}}) {
            InterfaceArt.symbol(g, name, x + d[0], y + d[1], InterfaceArt.NIGHT);
        }
        InterfaceArt.symbol(g, name, x, y, color);
    }

    /** Cada ingrediente uma vez: aceso se já entrou, só o vulto se falta. Muitos do mesmo: um desenho e a conta. */
    private static void needs(GuiGraphics g, List<WorkshopStep.Need> needs, int cx, int y) {
        int total = needs.stream().mapToInt(WorkshopStep.Need::count).sum();
        boolean each = total <= 6;
        int size = 24, gap = 4, shown = each ? total : needs.size();
        int width = shown * (size + gap) - gap;
        int x = cx - width / 2;
        InterfaceArt.sprite(g, "luta/barra", x - 7, y - 4, width + 14, size + 8);
        for (WorkshopStep.Need need : needs) {
            for (int i = 0; i < (each ? need.count() : 1); i++) {
                boolean in = each ? i < need.have() : need.have() >= need.count();
                InterfaceArt.tinted(g, need.item(), x, y, size, in ? 0xFFFFFFFF : GHOST);
                if (!each) {
                    g.pose().pushPose();
                    g.pose().translate(0, 0, 250);
                    InterfaceArt.outlinedSign(g, need.have() + "/" + need.count(), x + size, y + size - 7,
                            in ? InterfaceArt.GOLD : InterfaceArt.LIGHT, InterfaceArt.NIGHT, 1, Align.RIGHT);
                    g.pose().popPose();
                }
                x += size + gap;
            }
        }
    }

    /** O que a peça vai ser: o vulto, cheio de baixo para cima até onde a forma chegou. */
    static void goal(GuiGraphics g, ItemStack goal, float form, int x, int y, int size) {
        InterfaceArt.tinted(g, goal, x, y, size, GHOST);
        int filled = Math.round(size * Math.clamp(form, 0F, 1F));
        if (filled <= 0) {
            return;
        }
        Vector4f a = g.pose().last().pose().transform(new Vector4f(x, y + size - filled, 0, 1));
        Vector4f b = g.pose().last().pose().transform(new Vector4f(x + size, y + size, 0, 1));
        g.enableScissor((int) Math.floor(a.x), Math.round(a.y), (int) Math.ceil(b.x), Math.round(b.y));
        InterfaceArt.tinted(g, goal, x, y, size, 0xFFFFFFFF);
        g.disableScissor();
    }

    /** A ferramenta no gesto dela, dentro da casa. */
    private static void tool(GuiGraphics g, WorkshopStep step, ItemStack tool, int x, int y, double time) {
        double beat = time % 1.1 / 1.1;
        double dx = 0, dy = 0, turn = 0, squash = 1;
        switch (step.gesture()) {
            case PUT -> dy = -7 + 9 * ease(beat / 0.6);
            case TAKE -> dy = 3 - 9 * ease(beat / 0.6);
            case STRIKE -> turn = beat < 0.55 ? -34 * ease(beat / 0.55) : beat < 0.68 ? -34 + 50 * (beat - 0.55) / 0.13 : 16 * (1 - (beat - 0.68) / 0.32);
            case PUMP -> squash = 1 - 0.38 * Math.sin(Math.PI * beat);
            case DIP -> dy = beat < 0.5 ? 14 * ease(beat / 0.5) - 5 : 9 - 14 * ease((beat - 0.5) / 0.5);
            case GRIND -> dx = Math.sin(time * 30) * 1.6;
            case POUR -> turn = 62 * Math.sin(Math.PI * beat);
            default -> { }
        }
        g.pose().pushPose();
        // o martelo gira pelo cabo; o resto, pelo meio; o fole achata até o chão
        float px = step.gesture() == Gesture.STRIKE ? 5 : 16, py = step.gesture() == Gesture.STRIKE ? 27 : step.gesture() == Gesture.PUMP ? 30 : 16;
        g.pose().translate(x + px + dx, y + py + dy, 0);
        g.pose().mulPose(Axis.ZP.rotationDegrees((float) turn));
        g.pose().scale(1F, (float) squash, 1F);
        InterfaceArt.tinted(g, tool, Math.round(-px), Math.round(-py), 32, step.denied() ? RED : 0xFFFFFFFF);
        g.pose().popPose();
    }

    private static double ease(double t) {
        double c = Math.clamp(t, 0.0, 1.0);
        return c * c * (3 - 2 * c);
    }

    static boolean hidden() {
        return ClientKeys.isCombatMode() || Minecraft.getInstance().screen != null;
    }
}
