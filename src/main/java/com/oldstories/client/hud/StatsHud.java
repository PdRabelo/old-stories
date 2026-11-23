package com.oldstories.client.hud;

import com.oldstories.OldStories;
import com.oldstories.client.ClientKeys;
import com.oldstories.client.ClientStatsCache;

import net.minecraft.client.DeltaTracker;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.Font;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.player.Player;

/**
 * HUD do personagem, no lugar dos corações, da fome e da XP vanilla.
 *
 *   Nv. 5  +3 pontos (K)
 *   [ vida 120/150 ]  [ mana  80/90 ]
 *   ------------- stamina -------------
 *   ================ XP ================
 *   [            hotbar               ]
 */
public final class StatsHud {
    private StatsHud() {}

    public static final ResourceLocation ID = ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "stats_hud");

    private static final int HOTBAR_HALF_WIDTH = 91;
    private static final int BAR_WIDTH = 88;
    private static final int BAR_HEIGHT = 10;

    private static final int COLOR_BACKGROUND = 0xC0101010;
    private static final int COLOR_BORDER = 0xFF000000;
    private static final int COLOR_HEALTH = 0xFFB3261E;
    private static final int COLOR_MANA = 0xFF2D5BD1;
    private static final int COLOR_STAMINA = 0xFFE0B83A;
    private static final int COLOR_XP = 0xFF7FD13B;
    private static final int COLOR_TEXT = 0xFFFFFFFF;
    private static final int COLOR_POINTS = 0xFFFFE066;

    /** Altura ocupada acima do fundo da tela, para outros elementos (ex.: bolhas de ar) desenharem acima. */
    private static final int RESERVED_HEIGHT = 56;

    public static void render(GuiGraphics graphics, DeltaTracker deltaTracker) {
        Minecraft mc = Minecraft.getInstance();
        Player player = mc.player;
        if (player == null || mc.gameMode == null || !mc.gameMode.canHurtPlayer()) {
            return;
        }
        mc.gui.leftHeight = Math.max(mc.gui.leftHeight, RESERVED_HEIGHT);
        mc.gui.rightHeight = Math.max(mc.gui.rightHeight, RESERVED_HEIGHT);

        Font font = mc.font;
        int screenHeight = graphics.guiHeight();
        int left = graphics.guiWidth() / 2 - HOTBAR_HALF_WIDTH;
        int fullWidth = HOTBAR_HALF_WIDTH * 2;

        // Vida e mana
        int barY = screenHeight - 44;
        float health = player.getHealth();
        float maxHealth = player.getMaxHealth();
        drawBar(graphics, font, left, barY, BAR_WIDTH, BAR_HEIGHT, ratio(health, maxHealth), COLOR_HEALTH,
                valueText(health, maxHealth));
        float mana = ClientStatsCache.mana();
        float maxMana = ClientStatsCache.maxMana();
        drawBar(graphics, font, left + fullWidth - BAR_WIDTH, barY, BAR_WIDTH, BAR_HEIGHT, ratio(mana, maxMana),
                COLOR_MANA, valueText(mana, maxMana));

        // Stamina e XP (barras finas)
        drawThinBar(graphics, left, screenHeight - 31, fullWidth, 2,
                ratio(ClientStatsCache.stamina(), ClientStatsCache.maxStamina()), COLOR_STAMINA);
        drawThinBar(graphics, left, screenHeight - 27, fullWidth, 3,
                ratio(ClientStatsCache.xp(), ClientStatsCache.xpToNextLevel()), COLOR_XP);

        // Nível e pontos disponíveis
        int textY = screenHeight - 55;
        Component levelText = Component.translatable("hud.oldstories.level", ClientStatsCache.level());
        graphics.drawString(font, levelText, left, textY, COLOR_TEXT, true);
        int points = ClientStatsCache.unspentPoints();
        if (points > 0) {
            Component pointsText = Component.translatable("hud.oldstories.points", points,
                    ClientKeys.CHARACTER_SCREEN.getTranslatedKeyMessage());
            graphics.drawString(font, pointsText, left + font.width(levelText) + 6, textY, COLOR_POINTS, true);
        }
    }

    private static void drawBar(GuiGraphics graphics, Font font, int x, int y, int width, int height,
                                float fill, int color, String text) {
        graphics.fill(x - 1, y - 1, x + width + 1, y + height + 1, COLOR_BORDER);
        graphics.fill(x, y, x + width, y + height, COLOR_BACKGROUND);
        graphics.fill(x, y, x + Math.round(width * fill), y + height, color);
        graphics.drawCenteredString(font, text, x + width / 2, y + 1, COLOR_TEXT);
    }

    private static void drawThinBar(GuiGraphics graphics, int x, int y, int width, int height, float fill, int color) {
        graphics.fill(x, y, x + width, y + height, COLOR_BACKGROUND);
        graphics.fill(x, y, x + Math.round(width * fill), y + height, color);
    }

    private static float ratio(float value, float max) {
        if (max <= 0) {
            return 0;
        }
        return Math.max(0, Math.min(1, value / max));
    }

    private static String valueText(float value, float max) {
        return (int) Math.ceil(value) + "/" + Math.round(max);
    }
}
