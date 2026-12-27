package com.oldstories.client.screen;

import java.util.EnumMap;
import java.util.Map;

import com.oldstories.client.ClientStatsCache;
import com.oldstories.network.SpendAttributePointPayload;
import com.oldstories.player.RpgAttribute;

import net.minecraft.ChatFormatting;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.components.Button;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.network.chat.Component;
import net.neoforged.neoforge.network.PacketDistributor;

/** Tela de personagem: nível, XP, recursos e distribuição de pontos de atributo. Aba ao lado: {@link SkillTreeScreen}. */
public class CharacterScreen extends Screen {
    private static final int PANEL_WIDTH = 230;
    private static final int PANEL_HEIGHT = 244;
    private static final int PADDING = 10;
    private static final int ATTRIBUTES_Y = 56;
    private static final int ROW_HEIGHT = 16;

    private static final int COLOR_PANEL = 0xE0101418;
    private static final int COLOR_PANEL_BORDER = 0xFF6B5A3A;
    private static final int COLOR_TITLE = 0xFFE8D5A3;
    private static final int COLOR_TEXT = 0xFFFFFFFF;
    private static final int COLOR_MUTED = 0xFF8A8A8A;
    private static final int COLOR_POINTS = 0xFFFFE066;

    private final Map<RpgAttribute, Button> plusButtons = new EnumMap<>(RpgAttribute.class);
    private int left;
    private int top;

    public CharacterScreen() {
        super(Component.translatable("screen.oldstories.character"));
    }

    @Override
    protected void init() {
        left = (width - PANEL_WIDTH) / 2;
        top = (height - PANEL_HEIGHT) / 2 + 9;     // espaço para as abas em cima
        plusButtons.clear();
        CharacterTabs.addButtons(CharacterTabs.Tab.CHARACTER, left, top, PANEL_WIDTH, this::addRenderableWidget);

        int y = top + ATTRIBUTES_Y;
        for (RpgAttribute attribute : RpgAttribute.values()) {
            Button button = Button.builder(Component.literal("+"),
                            b -> PacketDistributor.sendToServer(new SpendAttributePointPayload(attribute)))
                    .bounds(left + PANEL_WIDTH - PADDING - 14, y - 2, 14, 12)
                    .build();
            plusButtons.put(attribute, addRenderableWidget(button));
            y += ROW_HEIGHT;
        }
        updateButtons();
    }

    @Override
    public void tick() {
        updateButtons();
    }

    private void updateButtons() {
        boolean hasPoints = ClientStatsCache.unspentPoints() > 0;
        plusButtons.forEach((attribute, button) -> button.active = hasPoints && attribute.isActiveInPrototype());
    }

    @Override
    public void renderBackground(GuiGraphics graphics, int mouseX, int mouseY, float partialTick) {
        super.renderBackground(graphics, mouseX, mouseY, partialTick);
        graphics.fill(left, top, left + PANEL_WIDTH, top + PANEL_HEIGHT, COLOR_PANEL);
        graphics.renderOutline(left, top, PANEL_WIDTH, PANEL_HEIGHT, COLOR_PANEL_BORDER);
    }

    @Override
    public void render(GuiGraphics graphics, int mouseX, int mouseY, float partialTick) {
        super.render(graphics, mouseX, mouseY, partialTick);

        int x = left + PADDING;
        graphics.drawCenteredString(font, title, left + PANEL_WIDTH / 2, top + 8, COLOR_TITLE);

        Component xpText = ClientStatsCache.xpToNextLevel() > 0
                ? Component.translatable("screen.oldstories.character.xp", ClientStatsCache.xp(), ClientStatsCache.xpToNextLevel())
                : Component.translatable("screen.oldstories.character.max_level");
        graphics.drawString(font, Component.translatable("screen.oldstories.character.level", ClientStatsCache.level()),
                x, top + 24, COLOR_TEXT, false);
        graphics.drawString(font, xpText, x + 80, top + 24, COLOR_TEXT, false);

        int points = ClientStatsCache.unspentPoints();
        graphics.drawString(font, Component.translatable("screen.oldstories.character.points", points),
                x, top + 38, points > 0 ? COLOR_POINTS : COLOR_MUTED, false);

        int y = top + ATTRIBUTES_Y;
        RpgAttribute hovered = null;
        for (RpgAttribute attribute : RpgAttribute.values()) {
            boolean active = attribute.isActiveInPrototype();
            int color = active ? COLOR_TEXT : COLOR_MUTED;
            graphics.drawString(font, attribute.shortName(), x, y, active ? COLOR_TITLE : COLOR_MUTED, false);
            graphics.drawString(font, Component.translatable(attribute.translationKey()), x + 30, y, color, false);
            if (!active) {
                graphics.drawString(font, Component.translatable("screen.oldstories.character.soon"),
                        x + 110, y, COLOR_MUTED, false);
            }
            String value = String.valueOf(ClientStatsCache.attribute(attribute));
            graphics.drawString(font, value, left + PANEL_WIDTH - PADDING - 22 - font.width(value), y, color, false);

            if (mouseX >= x && mouseX < left + PANEL_WIDTH - PADDING - 18 && mouseY >= y - 3 && mouseY < y + ROW_HEIGHT - 3) {
                hovered = attribute;
            }
            y += ROW_HEIGHT;
        }

        int derivedY = top + ATTRIBUTES_Y + ROW_HEIGHT * RpgAttribute.values().length + 6;
        graphics.fill(x, derivedY - 4, left + PANEL_WIDTH - PADDING, derivedY - 3, COLOR_PANEL_BORDER);
        drawDerived(graphics, "screen.oldstories.character.max_health",
                minecraft != null && minecraft.player != null ? minecraft.player.getMaxHealth() : 0, x, derivedY);
        drawDerived(graphics, "screen.oldstories.character.max_mana", ClientStatsCache.maxMana(), x, derivedY + 12);
        drawDerived(graphics, "screen.oldstories.character.max_stamina", ClientStatsCache.maxStamina(), x, derivedY + 24);
        float max = Math.max(1F, ClientStatsCache.stat("physical_max"));         // sem arma; a ficha da arma mostra com ela
        float min = max * Math.min(100F, ClientStatsCache.stat("physical_floor")) / 100F;
        graphics.drawString(font, Component.translatable("screen.oldstories.character.physical", oneDecimal(min),
                oneDecimal(max)), x, derivedY + 36, COLOR_TEXT, false);
        graphics.drawString(font, Component.translatable("screen.oldstories.character.crit",
                Math.round(ClientStatsCache.stat("crit_chance")), Math.round(ClientStatsCache.stat("accuracy"))),
                x, derivedY + 48, COLOR_TEXT, false);
        graphics.drawString(font, Component.translatable("screen.oldstories.character.defenses",
                Math.round(ClientStatsCache.stat("defense")), Math.round(ClientStatsCache.stat("resistance"))),
                x, derivedY + 60, COLOR_TEXT, false);

        if (hovered != null) {
            graphics.renderTooltip(font, Component.translatable(hovered.descriptionKey()).withStyle(ChatFormatting.GRAY),
                    mouseX, mouseY);
        }
    }

    /** Um ponto de Força soma um terço de ponto: sem a casa decimal, gastar o ponto não mudaria nada na tela. */
    private static String oneDecimal(float value) {
        return value == Math.round(value) ? String.valueOf(Math.round(value))
                : String.format(java.util.Locale.ROOT, "%.1f", value);
    }

    private void drawDerived(GuiGraphics graphics, String key, float value, int x, int y) {
        graphics.drawString(font, Component.translatable(key, Math.round(value)), x, y, COLOR_TEXT, false);
    }

    @Override
    public boolean isPauseScreen() {
        return false;
    }
}
