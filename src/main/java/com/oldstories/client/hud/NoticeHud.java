package com.oldstories.client.hud;

import com.oldstories.OldStories;
import com.oldstories.client.ClientKeys;
import com.oldstories.client.ClientWorkshop;
import com.oldstories.client.ui.InterfaceArt;
import com.oldstories.client.ui.InterfaceArt.Align;
import com.oldstories.client.ui.InterfaceLayout;
import com.oldstories.mixin.client.GuiAccessor;

import net.minecraft.ChatFormatting;
import net.minecraft.client.DeltaTracker;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.TextColor;
import net.minecraft.resources.ResourceLocation;

/**
 * O recado do jogo ("sem mana", "precisa de uma picareta") numa linha acima das barras e, fora da luta, o nome do item que acabou de
 * vir à mão. Os dois vêm do Minecraft; o lugar e a letra são os da folha, para nada cair em cima do próximo passo da oficina
 * ({@link WorkshopHud}).
 */
public final class NoticeHud {
    private NoticeHud() {}

    public static final ResourceLocation ID = ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "notice");

    /** Ticks em que o recado e o nome somem. */
    private static final float MESSAGE_FADE = 20F, NAME_FADE = 10F;

    public static void render(GuiGraphics g, DeltaTracker delta) {
        Minecraft mc = Minecraft.getInstance();
        if (!SkillBarHud.isShown(mc)) {
            return;
        }
        GuiAccessor gui = (GuiAccessor) mc.gui;
        float partial = delta.getGameTimeDeltaPartialTick(false);
        HudSheet.push(g, HudSheet.BOTTOM);
        Component message = gui.oldstories$message();
        if (message != null) {
            line(g, message, color(message), (gui.oldstories$messageTicks() - partial) / MESSAGE_FADE, "luta.recado_y");
        }
        if (!ClientKeys.isCombatMode() && !ClientWorkshop.isActive() && !gui.oldstories$namedItem().isEmpty()) {
            line(g, gui.oldstories$namedItem().getHoverName(), InterfaceArt.LIGHT, (gui.oldstories$nameTicks() - partial) / NAME_FADE,
                    "luta.passo_y");
        }
        g.pose().popPose();
    }

    private static void line(GuiGraphics g, Component text, int color, float shown, String place) {
        int alpha = (int) (Math.min(1F, shown) * 255);
        if (alpha > 8) {
            // só o texto: a cor do estilo pintaria também o contorno
            InterfaceArt.outlined(g, InterfaceArt.body(Component.literal(text.getString())), HudSheet.CENTER,
                    InterfaceLayout.number(place), alpha << 24 | color & 0xFFFFFF, Align.CENTER);
        }
    }

    /** A cor do recado na paleta da interface: o vermelho e o dourado do Minecraft viram os nossos. */
    private static int color(Component message) {
        TextColor color = message.getStyle().getColor();
        if (color == null) {
            return InterfaceArt.LIGHT;
        }
        return color.equals(TextColor.fromLegacyFormat(ChatFormatting.RED)) ? InterfaceArt.HURT
                : color.equals(TextColor.fromLegacyFormat(ChatFormatting.GOLD)) ? InterfaceArt.GOLD : color.getValue();
    }
}
