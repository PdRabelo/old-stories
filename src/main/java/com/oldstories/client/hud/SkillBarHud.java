package com.oldstories.client.hud;

import com.oldstories.OldStories;
import com.oldstories.client.ClientKeys;
import com.oldstories.client.ClientQuickUse;
import com.oldstories.client.ClientSkillState;
import com.oldstories.client.ClientStatsCache;
import com.oldstories.client.FightKeys;
import com.oldstories.combat.CombatMode;
import com.oldstories.network.SyncSkillStatePayload;
import com.oldstories.player.ClassDefinition;

import net.minecraft.client.DeltaTracker;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.Font;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.item.ItemStack;

/**
 * Barra de skills: no modo de combate, ocupa o lugar da hotbar.
 * Mostra ícone, tecla, recarga (escurece de cima para baixo), falta de mana (tom azul) e, na skill com cargas, o
 * número de cargas e um filete com a próxima enchendo. Ao lado, os itens rápidos (as casas 2 a 5 da hotbar).
 */
public final class SkillBarHud {
    private SkillBarHud() {}

    public static final ResourceLocation ID = ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "skill_bar");

    private static final int SLOT_SIZE = 20;
    private static final int BAR_WIDTH = SLOT_SIZE * ClassDefinition.SKILL_BAR_SIZE + 2;

    private static final int COLOR_BACKGROUND = 0xC0101418;
    private static final int COLOR_BORDER = 0xFF6B5A3A;
    private static final int COLOR_SLOT = 0xFF1E2228;
    private static final int COLOR_COOLDOWN = 0xB0000000;
    private static final int COLOR_NO_MANA = 0x703050FF;
    private static final int COLOR_KEY = 0xFFE8D5A3;
    private static final int COLOR_TEXT = 0xFFFFFFFF;
    private static final int COLOR_CHARGE = 0xFFCBB8F0;

    public static void render(GuiGraphics graphics, DeltaTracker deltaTracker) {
        Minecraft mc = Minecraft.getInstance();
        if (mc.player == null || mc.player.isSpectator() || !ClientKeys.isCombatMode()) {
            return;
        }
        Font font = mc.font;
        int left = graphics.guiWidth() / 2 - BAR_WIDTH / 2;
        int top = graphics.guiHeight() - 22;

        graphics.fill(left, top, left + BAR_WIDTH, top + 22, COLOR_BACKGROUND);
        graphics.renderOutline(left, top, BAR_WIDTH, 22, COLOR_BORDER);

        for (int slot = 0; slot < ClassDefinition.SKILL_BAR_SIZE; slot++) {
            int x = left + 1 + slot * SLOT_SIZE;
            int y = top + 1;
            graphics.fill(x + 1, y + 1, x + SLOT_SIZE - 1, y + SLOT_SIZE - 1, COLOR_SLOT);

            // o botão direito com escudo na outra mão: o lugar mostra o escudo, que é o que ele faz
            if (FightKeys.yieldsToShield(mc, slot)) {
                graphics.renderItem(mc.player.getOffhandItem(), x + 2, y + 2);
                drawKey(graphics, font, slot, x, y);
                continue;
            }
            SyncSkillStatePayload.Slot skill = ClientSkillState.skillInSlot(slot);
            if (skill == null) {
                drawKey(graphics, font, slot, x, y);
                continue;
            }
            // Esquecimento (golpe da sombra do Campeão Caído): o ícone some, fica só um "?"
            if (mc.player.hasEffect(com.oldstories.registry.ModEffects.FORGETTING)) {
                graphics.drawCenteredString(font, "?", x + SLOT_SIZE / 2, y + 6, 0xFFB070A0);
            } else {
                graphics.renderItem(new ItemStack(BuiltInRegistries.ITEM.get(skill.icon())), x + 2, y + 2);
            }

            // Desenha por cima do ícone (itens são desenhados mais "à frente" na tela).
            graphics.pose().pushPose();
            graphics.pose().translate(0, 0, 200);

            if (ClientStatsCache.mana() < skill.manaCost() || ClientStatsCache.stamina() < skill.staminaCost()) {
                graphics.fill(x + 1, y + 1, x + SLOT_SIZE - 1, y + SLOT_SIZE - 1, COLOR_NO_MANA);
            }
            float cooldown = ClientSkillState.cooldownFraction(slot);
            if (cooldown > 0) {
                int height = Math.round((SLOT_SIZE - 2) * cooldown);
                graphics.fill(x + 1, y + SLOT_SIZE - 1 - height, x + SLOT_SIZE - 1, y + SLOT_SIZE - 1, COLOR_COOLDOWN);
            }
            int remaining = ClientSkillState.cooldownRemaining(slot);
            if (remaining > 0) {
                String seconds = String.valueOf((int) Math.ceil(remaining / 20.0));
                graphics.drawCenteredString(font, seconds, x + SLOT_SIZE / 2, y + 6, COLOR_TEXT);
            }
            KeyGlyph.draw(graphics, font, FightKeys.skill(slot), x + 2, y + 1);
            // cargas (docs/CLASSES_MAGO.md 6.1): o número no canto e a carga que está enchendo como um filete
            if (skill.maxCharges() > 1) {
                String count = String.valueOf(ClientSkillState.charges(slot));
                graphics.drawString(font, count, x + SLOT_SIZE - 2 - font.width(count), y + SLOT_SIZE - 9,
                        ClientSkillState.charges(slot) > 0 ? COLOR_TEXT : 0xFFE07060, true);
                float refill = ClientSkillState.chargeRefill(slot);
                if (refill > 0) {
                    graphics.fill(x + 2, y + SLOT_SIZE - 3, x + 2 + Math.round((SLOT_SIZE - 4) * refill),
                            y + SLOT_SIZE - 2, COLOR_CHARGE);
                }
            }

            graphics.pose().popPose();
        }

        renderQuickItems(graphics, mc, font, left + BAR_WIDTH + 6, top);

        Component label = Component.translatable("hud.oldstories.combat_mode",
                ClientKeys.TOGGLE_COMBAT.getTranslatedKeyMessage());
        graphics.drawString(font, label, left - 5 - font.width(label), top + 7, COLOR_KEY, true);
    }

    private static void drawKey(GuiGraphics graphics, Font font, int slot, int x, int y) {
        graphics.pose().pushPose();
        graphics.pose().translate(0, 0, 200);
        KeyGlyph.draw(graphics, font, FightKeys.skill(slot), x + 2, y + 1);
        graphics.pose().popPose();
    }

    /** Os itens rápidos à direita da barra; em tela estreita, sobem para cima das barras de vida e mana. */
    private static void renderQuickItems(GuiGraphics graphics, Minecraft mc, Font font, int left, int top) {
        int width = SLOT_SIZE * ClientQuickUse.COUNT + 2;
        if (left + width > graphics.guiWidth()) {
            left = graphics.guiWidth() - width - 2;
            top -= 60;
        }
        graphics.fill(left, top, left + width, top + 22, COLOR_BACKGROUND);
        graphics.renderOutline(left, top, width, 22, COLOR_BORDER);
        for (int index = 0; index < ClientQuickUse.COUNT; index++) {
            int x = left + 1 + index * SLOT_SIZE;
            int y = top + 1;
            graphics.fill(x + 1, y + 1, x + SLOT_SIZE - 1, y + SLOT_SIZE - 1, COLOR_SLOT);
            ItemStack stack = ClientQuickUse.stack(mc.player, index);
            boolean usable = CombatMode.isQuickItem(stack);
            if (usable) {
                graphics.renderItem(stack, x + 2, y + 2);
                graphics.renderItemDecorations(font, stack, x + 2, y + 2);        // a quantidade e a recarga
            }
            graphics.pose().pushPose();
            graphics.pose().translate(0, 0, 250);
            if (index == ClientQuickUse.activeIndex()) {
                graphics.renderOutline(x, y, SLOT_SIZE, SLOT_SIZE, COLOR_KEY);
            }
            KeyGlyph.draw(graphics, font, FightKeys.QUICK[index], x + 2, y + 1);
            graphics.pose().popPose();
        }
    }
}
