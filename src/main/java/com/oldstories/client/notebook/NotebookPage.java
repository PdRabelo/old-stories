package com.oldstories.client.notebook;

import java.util.Arrays;

import com.oldstories.client.ClientKeys;
import com.oldstories.client.ClientSkillTree;
import com.oldstories.client.ClientStatsCache;

import net.minecraft.client.KeyMapping;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.network.chat.Component;

/** As páginas do caderno, uma por fita. {@code id} é o nome da fita no layout e no símbolo dela. */
public enum NotebookPage {
    CHARACTER("personagem"), BAG("bag"), SKILLS("skills"), KEYS("teclas"), DIARY("diario"), CRAFTS("oficios");

    private static NotebookPage last = CHARACTER;

    private final String id;

    NotebookPage(String id) {
        this.id = id;
    }

    static NotebookPage byId(String id) {
        for (NotebookPage page : values()) {
            if (page.id.equals(id)) {
                return page;
            }
        }
        return null;
    }

    public Component title() {
        return Component.translatable("screen.oldstories.notebook." + id);
    }

    KeyMapping key() {
        return switch (this) {
            case CHARACTER -> null;
            case BAG -> ClientKeys.BAG;
            case SKILLS -> ClientKeys.SKILLS;
            case KEYS -> ClientKeys.KEYS;
            case DIARY -> ClientKeys.QUEST_JOURNAL;
            case CRAFTS -> ClientKeys.CRAFTS;
        };
    }

    /** Há ponto para gastar nesta página. */
    boolean waiting() {
        return switch (this) {
            case CHARACTER -> ClientStatsCache.unspentPoints() > 0;
            case SKILLS -> ClientSkillTree.freePoints() > 0;
            case BAG, KEYS, DIARY, CRAFTS -> false;
        };
    }

    /** Há ponto para gastar em alguma página: a HUD avisa fora da luta. */
    public static boolean anyWaiting() {
        return Arrays.stream(values()).anyMatch(NotebookPage::waiting);
    }

    /** Anota a página aberta: a tecla do caderno volta nela. */
    public void opened() {
        last = this;
    }

    public static void openLast() {
        last.open();
    }

    public void open() {
        Minecraft mc = Minecraft.getInstance();
        if (mc.player == null) {
            return;
        }
        Screen screen = switch (this) {
            case CHARACTER -> mc.gameMode != null && !mc.gameMode.hasInfiniteItems() && !mc.gameMode.isServerControlledInventory()
                    ? new BagScreen(mc.player, mc.player.inventoryMenu, null, CHARACTER) : null;
            case BAG -> null;
            case SKILLS -> new SkillsScreen();
            case KEYS -> new KeysScreen();
            case DIARY -> new DiaryScreen();
            case CRAFTS -> new CraftsScreen();
        };
        opened();
        if (screen == null) {
            ClientKeys.openInventory(mc);
        } else {
            mc.setScreen(screen);
        }
    }
}
