package com.oldstories.client.notebook;

import java.util.HashMap;
import java.util.Map;

import org.joml.Quaternionf;
import org.joml.Vector3f;

import com.oldstories.client.ui.InterfaceArt;
import com.oldstories.client.ui.InterfaceLayout;
import com.oldstories.player.Places;

import net.minecraft.Util;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.screens.inventory.InventoryScreen;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.item.ItemStack;

/** O corpo 3D do jogador em cima da rosa da página: gira com o mouse e veste o que está debaixo dele, para provar antes de pôr. */
final class CharacterFigure {
    /** Por cima do papel e atrás dos lugares ({@link BagScreen#PLACES_Z}): o corpo precisa de espaço para a frente e para trás. */
    private static final int Z = 180;
    private static final float DEGREES_PER_PX = 0.9F;
    /** Quanto do giro sobra a cada segundo depois de soltar. */
    private static final double GLIDE = 0.02;

    private static float yaw = -28F;
    private float speed;
    private boolean held;
    private long last = Util.getMillis();

    void grab() {
        held = true;
        speed = 0F;
    }

    void turn(double px) {
        float by = (float) px * DEGREES_PER_PX;
        yaw += by;
        speed = speed * 0.5F + by * 20F;
    }

    void release() {
        held = false;
    }

    boolean isHeld() {
        return held;
    }

    /**
     * @param tried o lugar do corpo ({@link Places}) em que {@code item} é provado, ou -1
     */
    void render(GuiGraphics g, LocalPlayer player, int tried, ItemStack item) {
        long now = Util.getMillis();
        float seconds = Math.min(0.1F, (now - last) / 1000F);
        last = now;
        if (!held) {
            yaw += speed * seconds;
        }
        speed *= (float) Math.pow(GLIDE, seconds);
        int[] feet = InterfaceLayout.ints("personagem.modelo.pes");
        int tilt = InterfaceLayout.number("personagem.modelo.inclina");
        InterfaceArt.sprite(g, "caderno/pedestal", feet[0] - 110, feet[1] - 35);
        rose(g, feet[0], feet[1], Math.sin(Math.toRadians(tilt)));

        Inventory inventory = player.getInventory();
        Map<Integer, ItemStack> worn = dress(inventory, tried, item);
        float bodyRot = player.yBodyRot;
        float bodyRotO = player.yBodyRotO;
        float headRot = player.yHeadRot;
        float headRotO = player.yHeadRotO;
        float yRot = player.getYRot();
        float xRot = player.getXRot();
        float xRotO = player.xRotO;
        player.yBodyRot = player.yBodyRotO = player.yHeadRot = player.yHeadRotO = 180F + yaw;
        player.setYRot(180F + yaw);
        player.setXRot(0F);
        player.xRotO = 0F;
        g.pose().pushPose();
        g.pose().translate(0, 0, Z);
        try {
            Quaternionf camera = new Quaternionf().rotateX((float) Math.toRadians(-tilt));
            InventoryScreen.renderEntityInInventory(g, feet[0], feet[1], InterfaceLayout.number("personagem.modelo.bloco"),
                    new Vector3f(), new Quaternionf().rotateZ((float) Math.PI).mul(camera), camera, player);
        } finally {
            g.pose().popPose();
            player.yBodyRot = bodyRot;
            player.yBodyRotO = bodyRotO;
            player.yHeadRot = headRot;
            player.yHeadRotO = headRotO;
            player.setYRot(yRot);
            player.setXRot(xRot);
            player.xRotO = xRotO;
            worn.forEach(inventory::setItem);
        }
    }

    /** Veste por um instante o que será desenhado; devolve o que estava em cada lugar, para voltar. */
    private static Map<Integer, ItemStack> dress(Inventory inventory, int tried, ItemStack item) {
        Map<Integer, ItemStack> wear = new HashMap<>();
        wear.put(inventory.selected, inventory.getItem(Places.HAND));       // colhendo, a página mostra a arma mesmo assim
        if (tried == Places.HAND) {
            wear.put(inventory.selected, item);
            if (Places.isTwoHanded(item)) {
                wear.put(Places.OFF_HAND, ItemStack.EMPTY);
            }
        } else if (tried >= 0) {
            wear.put(tried, item);
            if (tried == Places.OFF_HAND && Places.isTwoHanded(inventory.getItem(Places.HAND))) {
                wear.put(inventory.selected, ItemStack.EMPTY);
            }
        }
        Map<Integer, ItemStack> before = new HashMap<>();
        wear.forEach((index, stack) -> {
            before.put(index, inventory.getItem(index));
            inventory.setItem(index, stack);
        });
        return before;
    }

    /** Os traços do anel: giram com o corpo. */
    private static void rose(GuiGraphics g, int x, int y, double flat) {
        g.drawManaged(() -> {
            for (int i = 0; i < 24; i++) {
                double a = Math.toRadians(i * 15 + yaw);
                boolean big = i % 6 == 0;
                int r0 = big ? 64 : 70;
                int x0 = (int) Math.round(x + r0 * Math.sin(a));
                int y0 = (int) Math.round(y + r0 * Math.cos(a) * flat);
                int x1 = (int) Math.round(x + 82 * Math.sin(a));
                int y1 = (int) Math.round(y + 82 * Math.cos(a) * flat);
                InterfaceArt.line(g, x0, y0, x1, y1, InterfaceArt.INK_SOFT);
                if (big) {
                    InterfaceArt.line(g, x0 + 1, y0, x1 + 1, y1, InterfaceArt.INK_SOFT);
                }
            }
        });
    }
}
