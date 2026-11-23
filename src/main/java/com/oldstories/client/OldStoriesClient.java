package com.oldstories.client;

import java.util.Set;

import com.oldstories.OldStories;
import com.oldstories.client.hud.QuestTrackerHud;
import com.oldstories.client.hud.SkillBarHud;
import com.oldstories.client.hud.StatsHud;
import com.oldstories.client.render.CombatModeHandRenderer;
import com.oldstories.client.render.DamageNumberRenderer;
import com.oldstories.client.render.TexturedHumanoidRenderer;
import com.oldstories.client.screen.DialogueScreen;
import com.oldstories.client.screen.InventoryCoinsOverlay;
import com.oldstories.client.screen.ShopScreen;
import com.oldstories.network.ClientBridge;
import com.oldstories.combat.CombatMode;
import com.oldstories.registry.ModEntities;

import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.entity.NoopRenderer;
import net.minecraft.resources.ResourceLocation;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.EventPriority;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.fml.common.Mod;
import net.neoforged.neoforge.client.event.ClientPlayerNetworkEvent;
import net.neoforged.neoforge.client.event.EntityRenderersEvent;
import net.neoforged.neoforge.client.event.RegisterGuiLayersEvent;
import net.neoforged.neoforge.client.event.RenderGuiLayerEvent;
import net.neoforged.neoforge.client.gui.VanillaGuiLayers;
import net.neoforged.neoforge.common.NeoForge;

/**
 * Parte do mod que só existe no cliente (HUD, teclas, telas, renderização).
 * Nunca é carregada no servidor dedicado.
 */
@Mod(value = OldStories.MODID, dist = Dist.CLIENT)
public class OldStoriesClient {

    /** Elementos da HUD vanilla substituídos pela HUD do mod. */
    private static final Set<ResourceLocation> HIDDEN_VANILLA_LAYERS = Set.of(
            VanillaGuiLayers.PLAYER_HEALTH,
            VanillaGuiLayers.ARMOR_LEVEL,
            VanillaGuiLayers.FOOD_LEVEL,
            VanillaGuiLayers.EXPERIENCE_BAR,
            VanillaGuiLayers.EXPERIENCE_LEVEL);

    /** Elementos escondidos só no modo de combate (a barra de skills ocupa o lugar da hotbar). */
    private static final Set<ResourceLocation> HIDDEN_IN_COMBAT_MODE = Set.of(
            VanillaGuiLayers.HOTBAR,
            VanillaGuiLayers.SELECTED_ITEM_NAME);

    public OldStoriesClient(IEventBus modEventBus) {
        modEventBus.addListener(OldStoriesClient::registerGuiLayers);
        modEventBus.addListener(OldStoriesClient::registerRenderers);
        modEventBus.addListener(ClientKeys::register);
        NeoForge.EVENT_BUS.addListener(OldStoriesClient::onRenderGuiLayer);
        NeoForge.EVENT_BUS.addListener(OldStoriesClient::onLoggingOut);
        NeoForge.EVENT_BUS.addListener(ClientKeys::onClientTickPre);
        NeoForge.EVENT_BUS.addListener(ClientKeys::onClientTickPost);
        NeoForge.EVENT_BUS.addListener(CombatModeHandRenderer::onRenderHand);
        NeoForge.EVENT_BUS.addListener(EventPriority.LOWEST, CombatModeHandRenderer::onRenderPlayerPre);
        NeoForge.EVENT_BUS.addListener(CombatModeHandRenderer::onRenderPlayerPost);
        NeoForge.EVENT_BUS.addListener(CombatModeHandRenderer::onRenderFrame);
        NeoForge.EVENT_BUS.addListener(DamageNumberRenderer::onRenderLevel);
        NeoForge.EVENT_BUS.addListener(InventoryCoinsOverlay::onRender);

        // Ganchos que o registro de pacotes (lado comum) usa para abrir e fechar telas.
        ClientBridge.openDialogue = payload -> Minecraft.getInstance().setScreen(new DialogueScreen(payload));
        ClientBridge.openShop = payload -> {
            // Depois de um negócio o servidor manda a loja de novo: atualiza a tela aberta.
            if (Minecraft.getInstance().screen instanceof ShopScreen screen) {
                screen.refresh(payload);
            } else {
                Minecraft.getInstance().setScreen(new ShopScreen(payload));
            }
        };
        ClientBridge.closeDialogue = () -> {
            if (Minecraft.getInstance().screen instanceof DialogueScreen screen) {
                screen.closeFromServer();
            }
        };
    }

    private static void registerGuiLayers(RegisterGuiLayersEvent event) {
        event.registerAbove(VanillaGuiLayers.HOTBAR, StatsHud.ID, StatsHud::render);
        event.registerAbove(VanillaGuiLayers.HOTBAR, SkillBarHud.ID, SkillBarHud::render);
        event.registerAbove(VanillaGuiLayers.HOTBAR, QuestTrackerHud.ID, QuestTrackerHud::render);
    }

    /** Projéteis mágicos não têm modelo; o visual vem das partículas. */
    private static void registerRenderers(EntityRenderersEvent.RegisterRenderers event) {
        event.registerEntityRenderer(ModEntities.ARCANE_PROJECTILE.get(), NoopRenderer::new);
        event.registerEntityRenderer(ModEntities.RPG_MOB.get(), TexturedHumanoidRenderer::new);
        event.registerEntityRenderer(ModEntities.NPC.get(), TexturedHumanoidRenderer::new);
    }

    private static void onRenderGuiLayer(RenderGuiLayerEvent.Pre event) {
        if (HIDDEN_VANILLA_LAYERS.contains(event.getName())
                || (ClientKeys.isCombatMode() && HIDDEN_IN_COMBAT_MODE.contains(event.getName()))) {
            event.setCanceled(true);
        }
    }

    /** Ao sair de um mundo ou servidor, limpa os dados guardados no cliente. */
    private static void onLoggingOut(ClientPlayerNetworkEvent.LoggingOut event) {
        ClientStatsCache.reset();
        ClientSkillState.reset();
        CombatMode.resetClient();
        ClientDamageNumbers.reset();
        ClientQuestLog.reset();
    }
}
