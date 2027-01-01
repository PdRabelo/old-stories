package com.oldstories.client.hud;

import java.util.Arrays;

import com.oldstories.OldStories;
import com.oldstories.client.ClientDamageNumbers;
import com.oldstories.client.ClientKeys;
import com.oldstories.client.ClientQuickUse;
import com.oldstories.client.ClientSkillState;
import com.oldstories.client.ClientStatsCache;
import com.oldstories.client.ClientTarget;
import com.oldstories.client.ClientWorkshop;
import com.oldstories.client.FightKeys;
import com.oldstories.client.notebook.NotebookPage;
import com.oldstories.client.render.StatusIconRenderer;
import com.oldstories.client.ui.InterfaceArt;
import com.oldstories.client.ui.InterfaceArt.Align;
import com.oldstories.client.ui.InterfaceLayout;
import com.oldstories.combat.CombatMode;
import com.oldstories.network.SyncSkillStatePayload;
import com.oldstories.player.ClassDefinition;
import com.oldstories.registry.ModEffects;
import com.oldstories.smithing.WorkshopSessions;

import net.minecraft.client.DeltaTracker;
import net.minecraft.client.KeyMapping;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.client.renderer.texture.TextureAtlasSprite;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.item.ItemCooldowns;
import net.minecraft.world.item.ItemStack;

/**
 * A barra ao pé da tela (docs/INTERFACE_COMBATE.md 6): as skills nas teclas de luta, com o cinto ao lado. Construindo ou na
 * oficina, a mesma placa mostra os nove lugares da mão no lugar da hotbar do Minecraft.
 *
 * <p>Cada casa mostra a recarga em número grande, a falta de mana ou fôlego em azul riscado, as cargas em pinos na lateral, e um
 * brilho que passa quando a skill volta. Tecla com duas skills ({@link ClientSkillState#shown}): a casa mostra a que sairia agora, e
 * a outra espera na orelha. A casa acende em dourado, com o ícone do estado, quando a skill que ela mostra aproveita o estado do alvo
 * ({@link ClientTarget#litBy}); dourado aceso não quer dizer mais nada.
 */
public final class SkillBarHud {
    private SkillBarHud() {}

    public static final ResourceLocation ID = ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "skill_bar");

    /** Profundidade: o jogo desenha os itens uns 150 à frente do resto. */
    private static final int OVER_ITEM = 200, LIT = 210, KEY = 220, EAR = 230, OVER_EAR = EAR + OVER_ITEM;

    private static final int VEIL = 0xBE0A090E;
    private static final int VEIL_GLOBAL = 0x640A090E;
    private static final int VEIL_MISSING = 0x70A02020;
    private static final int COLOR_FORGOTTEN = 0xFFB070A0;
    private static final int COLOR_CHARGE = 0xFFC4AAEA;
    private static final int COLOR_CHARGE_EMPTY = 0xFF3A3444;
    private static final int COLOR_REFILL = 0xFF96769C;

    /** Só brilha ao voltar a skill que fez falta: a de recarga curta brilharia o tempo todo. */
    private static final int FLASH_FROM = 40;
    private static final int FLASH_FRAMES = 4;
    private static final double FLASH_FRAME_TICKS = 1.6;
    /** Sem bater nem apanhar por este tempo, a luta acabou. */
    private static final int CALM_TICKS = 200;

    /** Por lugar: a skill e a recarga do último quadro, e quando ela voltou. */
    private static final ResourceLocation[] ICON = new ResourceLocation[ClassDefinition.SKILL_PLACES];
    private static final int[] REMAINING = new int[ClassDefinition.SKILL_PLACES];
    private static final double[] READY_AT = new double[ClassDefinition.SKILL_PLACES];

    static {
        Arrays.fill(READY_AT, Double.NEGATIVE_INFINITY);
    }

    // --- A placa ---

    /** A placa de {@code slots} casas: onde começa, a largura, e onde começa cada casa. A prévia faz a mesma conta. */
    record Plate(int x, int width, int[] slots) {
        static Plate of(int count, int[] groups) {
            int step = InterfaceLayout.number("luta.passo");
            int margin = InterfaceLayout.ints("luta.placa")[2];
            int[] xs = new int[count];
            int x = margin, group = 0, left = groups[0];
            for (int i = 0; i < count; i++) {
                if (left == 0 && group < groups.length - 1) {     // o último grupo fica com as que sobrarem
                    left = groups[++group];
                    x += InterfaceLayout.number("luta.vao");
                }
                xs[i] = x;
                x += step;
                left--;
            }
            int width = xs[count - 1] + InterfaceLayout.number("luta.casa") + margin;
            int start = HudSheet.CENTER - width / 2;
            return new Plate(start, width, Arrays.stream(xs).map(at -> start + at).toArray());
        }

        int right() {
            return x + width;
        }
    }

    /** A placa que está na tela agora. */
    static Plate plate() {
        return ClientKeys.isCombatMode() ? Plate.of(FightKeys.count(), InterfaceLayout.ints("luta.grupos"))
                : Plate.of(9, new int[] {9});
    }

    /** Esta barra está no lugar da hotbar do Minecraft: sempre, menos no criativo sem luta e no espectador. */
    public static boolean isShown(Minecraft mc) {
        return mc.player != null && mc.gameMode != null && !mc.player.isSpectator()
                && (ClientKeys.isCombatMode() || mc.gameMode.canHurtPlayer());
    }

    public static void render(GuiGraphics g, DeltaTracker delta) {
        Minecraft mc = Minecraft.getInstance();
        if (!isShown(mc) || mc.level == null) {
            return;
        }
        double now = mc.level.getGameTime() + delta.getGameTimeDeltaPartialTick(false);
        watchCooldowns(now);
        Plate plate = plate();
        int[] at = InterfaceLayout.ints("luta.placa");
        HudSheet.push(g, HudSheet.BOTTOM);
        InterfaceArt.sprite(g, "luta/placa", plate.x, at[0], plate.width, at[1]);
        if (ClientKeys.isCombatMode()) {
            skills(g, mc, plate, now);
            belt(g, mc, plate);
        } else {
            hands(g, mc, plate);
        }
        waitingPoints(g, mc, plate);
        g.pose().popPose();
    }

    // --- Skills ---

    private static void watchCooldowns(double now) {
        for (int place = 0; place < REMAINING.length; place++) {
            SyncSkillStatePayload.Slot skill = ClientSkillState.skillInSlot(place);
            int remaining = skill == null ? 0 : ClientSkillState.cooldownRemaining(place);
            if (skill != null && skill.icon().equals(ICON[place]) && REMAINING[place] > 0 && remaining == 0
                    && skill.cooldownTicks() >= FLASH_FROM) {
                READY_AT[place] = now;
            }
            ICON[place] = skill == null ? null : skill.icon();
            REMAINING[place] = remaining;
        }
    }

    /** O quadro do brilho de quando a skill do lugar voltou, ou -1. */
    private static int flashFrame(int place, double now) {
        double since = now - READY_AT[place];
        int frame = since < 0 ? FLASH_FRAMES : (int) (since / FLASH_FRAME_TICKS);
        return frame < FLASH_FRAMES ? frame : -1;
    }

    private static void skills(GuiGraphics g, Minecraft mc, Plate plate, double now) {
        int y = InterfaceLayout.number("luta.casas_y");
        for (int key = 0; key < plate.slots.length; key++) {
            skill(g, mc, key, plate.slots[key], y, now);
        }
    }

    private static void skill(GuiGraphics g, Minecraft mc, int key, int x, int y, double now) {
        int size = InterfaceLayout.number("luta.casa");
        boolean shield = FightKeys.yieldsToShield(mc, key);       // o botão direito com escudo na outra mão é o escudo
        int place = ClientSkillState.shown(key);
        SyncSkillStatePayload.Slot skill = shield ? null : ClientSkillState.skillInSlot(place);
        box(g, x, y, size, shield || skill != null);
        if (shield) {
            InterfaceArt.icon(g, mc.player.getOffhandItem(), x + 6, y + 6, 32, false);
            if (mc.player.isBlocking()) {
                over(g, "luta/aperto", x, y, size);
            }
        }
        if (skill != null) {
            boolean forgotten = mc.player.hasEffect(ModEffects.FORGETTING);   // o golpe da sombra do Campeão: o ícone some
            if (!forgotten) {
                InterfaceArt.skill(g, skill.icon(), x + 6, y + 6, 32);
            }
            veils(g, key, place, skill, x, y, size, now);
            if (forgotten) {
                bigSign(g, "?", x, y, size, COLOR_FORGOTTEN);
            } else {
                pair(g, key, place, x, y);
                light(g, mc, place, x, y, size);
            }
        }
        key(g, FightKeys.skill(key), x, y, size);
    }

    /** O que se lê por cima do ícone: falta de mana ou fôlego, recarga, aperto, brilho e cargas. */
    private static void veils(GuiGraphics g, int key, int place, SyncSkillStatePayload.Slot skill, int x, int y, int size, double now) {
        if (ClientStatsCache.mana() < skill.manaCost() || ClientStatsCache.stamina() < skill.staminaCost()) {
            over(g, "luta/sem_mana", x, y, size);
        }
        int remaining = ClientSkillState.cooldownRemaining(place);
        if (remaining > 0) {
            veil(g, x, y, size, ClientSkillState.cooldownFraction(place), VEIL);
            bigSign(g, seconds(remaining), x, y, size, InterfaceArt.LIGHT);
        } else {
            veil(g, x, y, size, ClientSkillState.globalFraction(), VEIL_GLOBAL);
        }
        if (FightKeys.isSkillDown(Minecraft.getInstance(), key) || ClientSkillState.isCastingFrom(place)) {
            over(g, "luta/aperto", x, y, size);
        }
        int frame = flashFrame(place, now);
        g.pose().pushPose();
        g.pose().translate(0, 0, OVER_ITEM);
        if (frame >= 0) {
            InterfaceArt.region(g, "luta/brilho", frame * 38, 0, 38, 38, x + 3, y + 3);
        }
        if (skill.maxCharges() > 1) {
            charges(g, place, skill.maxCharges(), x, y, size);
        }
        g.pose().popPose();
    }

    /** As cargas guardadas, um pino para cada uma, de baixo para cima; o que está enchendo sobe por dentro. */
    private static void charges(GuiGraphics g, int place, int max, int x, int y, int size) {
        int has = ClientSkillState.charges(place);
        for (int i = 0; i < max; i++) {
            int top = y + size - 11 - i * 7;
            g.fill(x + 4, top - 1, x + 10, top + 6, InterfaceArt.NIGHT);
            g.fill(x + 5, top, x + 9, top + 5, i < has ? COLOR_CHARGE : COLOR_CHARGE_EMPTY);
            if (i == has) {
                g.fill(x + 5, top + 5 - Math.round(5 * ClientSkillState.chargeRefill(place)), x + 9, top + 5, COLOR_REFILL);
            }
        }
    }

    /** A outra skill da tecla, na orelha; escura enquanto recarrega. */
    private static void pair(GuiGraphics g, int key, int place, int x, int y) {
        if (!ClientSkillState.hasPair(key)) {
            return;
        }
        int other = place == key ? ClientSkillState.second(key) : key;
        int[] at = InterfaceLayout.ints("luta.orelha");
        int left = x + at[0], top = y + at[1];
        g.pose().pushPose();
        g.pose().translate(0, 0, EAR);
        InterfaceArt.sprite(g, "luta/orelha", left, top);
        InterfaceArt.skill(g, ClientSkillState.skillInSlot(other).icon(), left + 2, top + 2, 16);
        g.pose().popPose();
        if (ClientSkillState.cooldownRemaining(other) > 0) {
            g.pose().pushPose();
            g.pose().translate(0, 0, OVER_EAR);
            int height = Math.round(18 * ClientSkillState.cooldownFraction(other));
            g.fill(left + 1, top + 19 - height, left + 19, top + 19, VEIL);
            g.pose().popPose();
        }
    }

    /** A casa acesa: a skill aproveita o estado do alvo, e o ícone dele está no canto. */
    private static void light(GuiGraphics g, Minecraft mc, int place, int x, int y, int size) {
        ResourceLocation status = ClientTarget.litBy(place);
        if (status == null) {
            return;
        }
        g.pose().pushPose();
        g.pose().translate(0, 0, LIT);
        InterfaceArt.sprite(g, "luta/acesa", x - 8, y - 8, size + 16, size + 16);
        TextureAtlasSprite icon = StatusIconRenderer.icon(mc, status);
        if (icon != null) {
            int[] at = InterfaceLayout.ints("luta.estado");
            g.pose().translate(0, 0, EAR - LIT);
            status(g, "luta/estado", icon, x + at[0], y + at[1]);
        }
        g.pose().popPose();
    }

    /** Um estado na moldurinha de 20. */
    static void status(GuiGraphics g, String frame, TextureAtlasSprite icon, int x, int y) {
        InterfaceArt.sprite(g, frame, x, y);
        InterfaceArt.blend();
        g.blit(x + 2, y + 2, 0, 16, 16, icon);
    }

    // --- Cinto e mãos ---

    private static void belt(GuiGraphics g, Minecraft mc, Plate plate) {
        int[] at = InterfaceLayout.ints("luta.cinto");            // vão até a placa, y, lado, passo
        int width = at[3] * (ClientQuickUse.COUNT - 1) + at[2];
        int x = Math.min(plate.right() + at[0], HudSheet.right() - width - 4);
        for (int i = 0; i < ClientQuickUse.COUNT; i++, x += at[3]) {
            ItemStack stack = ClientQuickUse.stack(mc.player, i);
            boolean usable = CombatMode.isQuickItem(stack);
            box(g, x, at[1], at[2], usable);
            if (usable) {
                item(g, mc.player, stack, x, at[1], at[2]);
            }
            if (i == ClientQuickUse.activeIndex()) {
                over(g, "luta/aperto", x, at[1], at[2]);
            }
            key(g, FightKeys.QUICK[i], x, at[1], at[2]);
        }
    }

    /** Construindo ou na oficina: os nove lugares do Minecraft e, se houver, o da outra mão. */
    private static void hands(GuiGraphics g, Minecraft mc, Plate plate) {
        LocalPlayer player = mc.player;
        int size = InterfaceLayout.number("luta.casa");
        int y = InterfaceLayout.number("luta.casas_y");
        WorkshopSessions.Role[] roles = ClientWorkshop.isActive() ? WorkshopSessions.Role.values() : new WorkshopSessions.Role[0];
        for (int i = 0; i < plate.slots.length; i++) {
            int x = plate.slots[i];
            ItemStack stack = player.getInventory().getItem(i);
            box(g, x, y, size, !stack.isEmpty());
            item(g, player, stack, x, y, size);
            if (i < roles.length && !stack.is(roles[i].tag)) {     // a ferramenta que falta na oficina
                veil(g, x, y, size, 1F, VEIL_MISSING);
            }
            if (ClientWorkshop.isActive() && WorkshopMarker.wants(stack)) {     // o que o próximo clique pede
                g.pose().pushPose();
                g.pose().translate(0, 0, OVER_ITEM);
                InterfaceArt.sprite(g, "luta/acesa", x - 8, y - 8, size + 16, size + 16);       // a moldura fica na beira: o item aparece
                g.pose().popPose();
            }
            if (i == player.getInventory().selected) {
                over(g, "luta/aperto", x, y, size);
            }
            key(g, mc.options.keyHotbarSlots[i], x, y, size);
        }
        if (!player.getOffhandItem().isEmpty()) {
            int[] belt = InterfaceLayout.ints("luta.cinto");
            int x = plate.x - belt[0] - belt[2];
            box(g, x, belt[1], belt[2], true);
            item(g, player, player.getOffhandItem(), x, belt[1], belt[2]);
        }
    }

    private static void item(GuiGraphics g, LocalPlayer player, ItemStack stack, int x, int y, int size) {
        if (stack.isEmpty()) {
            return;
        }
        InterfaceArt.icon(g, stack, x + (size - 32) / 2, y + (size - 32) / 2, 32, false);
        ItemCooldowns cooldowns = player.getCooldowns();
        float left = cooldowns.getCooldownPercent(stack.getItem(), 0F);
        if (left > 0F) {
            veil(g, x, y, size, left, VEIL);
            float perTick = left - cooldowns.getCooldownPercent(stack.getItem(), 1F);   // o jogo só conta a fração
            if (perTick > 0F) {
                bigSign(g, seconds(Math.round(left / perTick)), x, y, size, InterfaceArt.LIGHT);
            }
        }
        if (stack.getCount() > 1) {
            g.pose().pushPose();
            g.pose().translate(0, 0, OVER_ITEM);
            InterfaceArt.outlinedSign(g, String.valueOf(stack.getCount()), x + size - 4, y + 5, InterfaceArt.LIGHT, InterfaceArt.NIGHT, 1,
                    Align.RIGHT);
            g.pose().popPose();
        }
        if (stack.isBarVisible()) {
            g.pose().pushPose();
            g.pose().translate(0, 0, OVER_ITEM);
            g.fill(x + 5, y + size - 14, x + size - 5, y + size - 11, InterfaceArt.NIGHT);
            g.fill(x + 5, y + size - 14, x + 5 + Math.round((size - 10) * stack.getBarWidth() / 13F), y + size - 12,
                    0xFF000000 | stack.getBarColor());
            g.pose().popPose();
        }
    }

    // --- Peças ---

    private static void box(GuiGraphics g, int x, int y, int size, boolean full) {
        InterfaceArt.sprite(g, full ? "luta/casa" : "luta/casa_vazia", x, y, size, size);
    }

    private static void over(GuiGraphics g, String name, int x, int y, int size) {
        g.pose().pushPose();
        g.pose().translate(0, 0, OVER_ITEM);
        InterfaceArt.sprite(g, name, x + 3, y + 3, size - 6, size - 6);
        g.pose().popPose();
    }

    /** O escuro que desce conforme a recarga passa. */
    private static void veil(GuiGraphics g, int x, int y, int size, float fraction, int color) {
        int height = Math.round((size - 6) * Math.min(1F, fraction));
        if (height > 0) {
            g.pose().pushPose();
            g.pose().translate(0, 0, OVER_ITEM);
            g.fill(x + 3, y + size - 3 - height, x + size - 3, y + size - 3, color);
            g.pose().popPose();
        }
    }

    private static void bigSign(GuiGraphics g, String text, int x, int y, int size, int color) {
        g.pose().pushPose();
        g.pose().translate(0, 0, OVER_ITEM);
        InterfaceArt.outlinedSign(g, text, x + size / 2, y + size / 2 - 12, color, InterfaceArt.NIGHT, 2, Align.CENTER);
        g.pose().popPose();
    }

    private static void key(GuiGraphics g, KeyMapping mapping, int x, int y, int size) {
        int fromBottom = InterfaceLayout.number("luta.casa") - size;      // a casa do cinto é um pouco menor
        g.pose().pushPose();
        g.pose().translate(0, 0, KEY);
        InterfaceArt.metalKey(g, mapping, x + size / 2, y + InterfaceLayout.number("luta.tecla_dy") - fromBottom,
                y + InterfaceLayout.number("luta.rato_dy") - fromBottom);
        g.pose().popPose();
    }

    private static String seconds(int ticks) {
        return String.valueOf((int) Math.ceil(ticks / 20.0));
    }

    /** Fora da luta, com ponto para gastar: a tecla do caderno com o lacre do aviso. */
    private static void waitingPoints(GuiGraphics g, Minecraft mc, Plate plate) {
        if (!NotebookPage.anyWaiting() || ClientDamageNumbers.lastHitAge() < CALM_TICKS || StatsHud.sinceHurt() < CALM_TICKS
                || !mc.player.getOffhandItem().isEmpty() && !ClientKeys.isCombatMode()) {
            return;
        }
        int[] at = InterfaceLayout.ints("luta.aviso");
        int x = plate.x - at[0];
        InterfaceArt.metalKey(g, ClientKeys.NOTEBOOK, x, at[1], at[1] - 3);
        InterfaceArt.sprite(g, "caderno/aviso", x + 9, at[1] - 7);
    }

    public static void reset() {
        Arrays.fill(ICON, null);
        Arrays.fill(READY_AT, Double.NEGATIVE_INFINITY);
    }

    /** Para o laboratório: as teclas brilhando agora. */
    public static boolean[] flashing(double now) {
        boolean[] out = new boolean[FightKeys.count()];
        for (int key = 0; key < out.length; key++) {
            out[key] = flashFrame(ClientSkillState.shown(key), now) >= 0;
        }
        return out;
    }
}
