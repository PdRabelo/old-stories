package com.oldstories.client.hud;

import java.util.HashMap;
import java.util.List;
import java.util.Map;

import com.google.common.collect.Ordering;
import com.mojang.blaze3d.platform.GlStateManager;
import com.mojang.blaze3d.systems.RenderSystem;
import com.oldstories.OldStories;
import com.oldstories.client.ClientSkillState;
import com.oldstories.client.ClientStatsCache;
import com.oldstories.client.FightKeys;
import com.oldstories.client.render.StatusIconRenderer;
import com.oldstories.client.screen.DialogueScreen;
import com.oldstories.client.ui.InterfaceArt;
import com.oldstories.client.ui.InterfaceArt.Align;
import com.oldstories.client.ui.InterfaceLayout;
import com.oldstories.network.SyncSkillStatePayload;
import com.oldstories.player.ClassDefinition;

import net.minecraft.client.DeltaTracker;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.client.renderer.texture.TextureAtlasSprite;
import net.minecraft.core.Holder;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.tags.FluidTags;
import net.minecraft.util.Mth;
import net.minecraft.world.effect.MobEffect;
import net.minecraft.world.effect.MobEffectCategory;
import net.minecraft.world.effect.MobEffectInstance;
import net.neoforged.neoforge.client.event.CustomizeGuiOverlayEvent;

/**
 * O corpo do jogador em cima da barra (docs/INTERFACE_COMBATE.md 6): a vida, com o rastro do que acabou de perder e o escudo; à
 * direita, o que a classe gasta (mana ou fôlego); em cima, os estados dele e o ar debaixo d'água. Nível, experiência e pontos moram no
 * caderno.
 */
public final class StatsHud {
    private StatsHud() {}

    public static final ResourceLocation ID = ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "stats_hud");
    public static final ResourceLocation HURT_ID = ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "low_health");

    private static final ResourceLocation VIGNETTE = ResourceLocation.withDefaultNamespace("textures/misc/vignette.png");

    /** Abaixo desta fração da vida, as beiradas da tela ficam vermelhas: dá para saber sem tirar o olho do alvo. */
    private static final float LOW = 0.35F;
    private static final float LOW_STRENGTH = 0.75F;
    /** O rastro do dano espera e depois escorre, como na barra do chefe. */
    private static final float TRAIL_WAIT = 12F, TRAIL_MIN = 0.008F, TRAIL_EASE = 0.14F;
    /** Quanto a barra anda por tick em direção ao valor. */
    private static final float EASE = 0.45F;

    private static LocalPlayer owner;
    private static double last;
    private static float health, trail, trailWait, resource, low;
    private static double hurtAt = Double.NEGATIVE_INFINITY;
    /** A maior duração vista de cada estado, para o risco do tempo. */
    private static final Map<Holder<MobEffect>, Integer> LONGEST = new HashMap<>();

    /** A HUD do jogador está na tela. */
    public static boolean isShown(Minecraft mc) {
        return SkillBarHud.isShown(mc);
    }

    /** Há quantos ticks o jogador não perde vida. */
    static double sinceHurt() {
        return last - hurtAt;
    }

    // --- Os números, andando ---

    private static void follow(Minecraft mc, double now) {
        LocalPlayer player = mc.player;
        float target = ratio(player.getHealth(), player.getMaxHealth());
        float dt = (float) Mth.clamp(now - last, 0, 4);
        last = now;
        if (player != owner) {                                    // entrou no mundo ou renasceu
            owner = player;
            health = trail = target;
            resource = resourceRatio();
            LONGEST.clear();
        }
        if (target < health - 1.0E-4F) {
            trailWait = TRAIL_WAIT;
            hurtAt = now;
            health = target;                                      // a perda aparece na hora; o que volta sobe andando
        } else {
            health = Math.min(target, health + dt * 0.04F);
        }
        if (trailWait > 0F) {
            trailWait -= dt;
        } else {
            trail -= dt * Math.max(TRAIL_MIN, (trail - health) * TRAIL_EASE);
        }
        trail = Math.max(trail, health);
        resource += (resourceRatio() - resource) * Math.min(1F, dt * EASE);
        float wanted = player.isDeadOrDying() || target >= LOW || mc.gameMode == null || !mc.gameMode.canHurtPlayer() ? 0F
                : 1F - target / LOW;
        low += (wanted - low) * Math.min(1F, dt * 0.2F);
    }

    /** O que a classe gasta: mana, se alguma skill da barra gasta mana; fôlego, se gastam fôlego. */
    static boolean usesMana() {
        boolean stamina = false;
        for (int place = 0; place < ClassDefinition.SKILL_PLACES; place++) {
            SyncSkillStatePayload.Slot skill = ClientSkillState.skillInSlot(place);
            if (skill != null && skill.manaCost() > 0) {
                return true;
            }
            stamina |= skill != null && skill.staminaCost() > 0;
        }
        return !stamina && !FightKeys.canDodge();
    }

    private static float resourceRatio() {
        return usesMana() ? ratio(ClientStatsCache.mana(), ClientStatsCache.maxMana()) : staminaRatio();
    }

    static float staminaRatio() {
        return ratio(ClientStatsCache.stamina(), ClientStatsCache.maxStamina());
    }

    private static float ratio(float value, float max) {
        return max <= 0 ? 0 : Mth.clamp(value / max, 0F, 1F);
    }

    // --- O desenho ---

    public static void render(GuiGraphics g, DeltaTracker delta) {
        Minecraft mc = Minecraft.getInstance();
        if (!isShown(mc) || mc.level == null) {
            return;
        }
        follow(mc, mc.level.getGameTime() + delta.getGameTimeDeltaPartialTick(false));
        LocalPlayer player = mc.player;
        int[] at = InterfaceLayout.ints("luta.barras");           // y, altura, recuo da placa, vão entre as duas
        SkillBarHud.Plate plate = SkillBarHud.plate();
        int width = (plate.width() - 2 * at[2] - at[3]) / 2;
        int left = plate.x() + at[2];
        int right = left + width + at[3];

        HudSheet.push(g, HudSheet.BOTTOM);
        life(g, player, left, at[0], width, at[1]);
        boolean mana = usesMana();
        float value = mana ? ClientStatsCache.mana() : ClientStatsCache.stamina();
        float max = mana ? ClientStatsCache.maxMana() : ClientStatsCache.maxStamina();
        bar(g, right, at[0], width, at[1], resource, mana ? "mana" : "folego", true);
        tip(g, right + width - 4, at[0]);
        number(g, (int) value + " / " + Math.round(max), right + width / 2, at[0]);
        air(g, player, right, width);
        int top = statuses(g, mc, player, left) ? InterfaceLayout.number("luta.estados") : at[0] - 4;
        g.pose().popPose();

        int reserved = HudSheet.toGui(HudSheet.HEIGHT - top) + 3;  // as mensagens do jogo e o coração da montaria sobem
        mc.gui.leftHeight = Math.max(mc.gui.leftHeight, reserved);
        mc.gui.rightHeight = Math.max(mc.gui.rightHeight, reserved);
    }

    private static void life(GuiGraphics g, LocalPlayer player, int x, int y, int w, int h) {
        bar(g, x, y, w, h, health, "vida", false);
        int inner = w - 6;
        int full = Math.round(inner * health);
        InterfaceArt.sprite(g, "luta/barra_rastro", x + 3 + full, y + 3, Math.round(inner * trail) - full, h - 6);
        float shield = ClientSkillState.shield();
        if (shield > 0) {
            // o escudo continua a vida; o que passaria do fim da barra volta por cima dela
            int more = Math.max(2, Math.round(inner * ratio(shield, player.getMaxHealth())));
            InterfaceArt.sprite(g, "luta/barra_escudo", x + 3 + Math.min(full, inner - more), y + 3, more, h - 6);
            InterfaceArt.outlinedSign(g, "+" + (int) Math.ceil(shield), x + w - 7, y + 6, 0xFFDCECF2, InterfaceArt.NIGHT, 1, Align.RIGHT);
        }
        tip(g, x - 6, y);
        int max = Math.round(player.getMaxHealth());
        number(g, Math.min(max, (int) Math.ceil(player.getHealth())) + " / " + max, x + w / 2, y);
    }

    /** A calha de aço com {@code fill} dela cheia; {@code mirrored} enche da direita para a esquerda. */
    static void bar(GuiGraphics g, int x, int y, int w, int h, float fill, String color, boolean mirrored) {
        InterfaceArt.sprite(g, "luta/barra", x, y, w, h);
        int full = Math.round((w - 6) * Mth.clamp(fill, 0F, 1F));
        InterfaceArt.sprite(g, "luta/barra_" + color, mirrored ? x + w - 3 - full : x + 3, y + 3, full, h - 6);
    }

    private static void tip(GuiGraphics g, int x, int y) {
        InterfaceArt.sprite(g, "luta/barra_ponta", x, y - 3);
    }

    private static void number(GuiGraphics g, String text, int cx, int y) {
        InterfaceArt.outlinedSign(g, text, cx, y + 6, InterfaceArt.LIGHT, InterfaceArt.NIGHT, 1, Align.CENTER);
    }

    /** O fôlego debaixo d'água, no lugar das bolhas do Minecraft. */
    private static void air(GuiGraphics g, LocalPlayer player, int x, int width) {
        float air = ratio(player.getAirSupply(), player.getMaxAirSupply());
        if (air < 1F || player.isEyeInFluid(FluidTags.WATER)) {
            int[] at = InterfaceLayout.ints("luta.ar");
            bar(g, x, at[0], width, at[1], air, "escudo", true);
        }
    }

    /** Os estados do jogador, da esquerda para a direita, cada um com o tempo que falta escorrendo embaixo. */
    private static boolean statuses(GuiGraphics g, Minecraft mc, LocalPlayer player, int left) {
        LONGEST.keySet().removeIf(effect -> !player.hasEffect(effect));
        int[] at = InterfaceLayout.ints("luta.estados");
        int x = left;
        List<MobEffectInstance> effects = Ordering.natural().reverse().sortedCopy(player.getActiveEffects());
        for (MobEffectInstance effect : effects) {
            ResourceLocation id = effect.getEffect().unwrapKey().orElseThrow().location();
            TextureAtlasSprite icon = effect.showIcon() ? StatusIconRenderer.icon(mc, id) : null;
            if (icon == null) {
                continue;
            }
            boolean bad = effect.getEffect().value().getCategory() == MobEffectCategory.HARMFUL;
            SkillBarHud.status(g, bad ? "luta/estado_ruim" : "luta/orelha", icon, x, at[0]);
            if (!effect.isInfiniteDuration()) {
                int longest = LONGEST.merge(effect.getEffect(), effect.getDuration(), Math::max);
                g.fill(x, at[0] + 21, x + 20, at[0] + 23, InterfaceArt.NIGHT);
                g.fill(x, at[0] + 21, x + Math.round(20F * effect.getDuration() / longest), at[0] + 23,
                        bad ? InterfaceArt.HURT : InterfaceArt.BRASS);
            }
            x += at[1];
        }
        return x > left;
    }

    /** As beiradas vermelhas da vida baixa: a mesma vinheta com que o jogo avisa da borda do mundo. */
    public static void renderLowHealth(GuiGraphics g, DeltaTracker delta) {
        Minecraft mc = Minecraft.getInstance();
        if (low < 0.01F || mc.options.hideGui || !isShown(mc)) {
            return;
        }
        float strength = low * LOW_STRENGTH + 0.2F * Math.min(1F, low * 5F);
        RenderSystem.disableDepthTest();
        RenderSystem.depthMask(false);
        RenderSystem.enableBlend();
        RenderSystem.blendFuncSeparate(GlStateManager.SourceFactor.ZERO, GlStateManager.DestFactor.ONE_MINUS_SRC_COLOR,
                GlStateManager.SourceFactor.ONE, GlStateManager.DestFactor.ZERO);
        g.setColor(0.25F * strength, strength, strength, 1F);
        g.blit(VIGNETTE, 0, 0, -90, 0F, 0F, g.guiWidth(), g.guiHeight(), g.guiWidth(), g.guiHeight());
        g.setColor(1F, 1F, 1F, 1F);
        RenderSystem.depthMask(true);
        RenderSystem.enableDepthTest();
        RenderSystem.defaultBlendFunc();
        RenderSystem.disableBlend();
    }

    /** O chat fica em cima das barras, sempre na mesma altura; numa conversa, em cima da tira. */
    public static void onChat(CustomizeGuiOverlayEvent.Chat event) {
        if (Minecraft.getInstance().screen instanceof DialogueScreen talk) {
            event.setPosY(Math.min(event.getPosY(), talk.chatFloor()));
        } else if (isShown(Minecraft.getInstance())) {
            int top = InterfaceLayout.number("luta.estados") - 6;
            event.setPosY(Math.min(event.getPosY(), event.getGuiGraphics().guiHeight() - HudSheet.toGui(HudSheet.HEIGHT - top)));
        }
    }

    public static void reset() {
        owner = null;
        low = 0F;
        hurtAt = Double.NEGATIVE_INFINITY;
        LONGEST.clear();
    }
}
