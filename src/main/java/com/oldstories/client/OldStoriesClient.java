package com.oldstories.client;

import java.util.Set;

import com.oldstories.OldStories;
import com.oldstories.client.hud.StatsHud;

import net.minecraft.resources.ResourceLocation;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.fml.common.Mod;
import net.neoforged.neoforge.client.event.RegisterGuiLayersEvent;
import net.neoforged.neoforge.client.event.RenderGuiLayerEvent;
import net.neoforged.neoforge.client.gui.VanillaGuiLayers;
import net.neoforged.neoforge.common.NeoForge;

/**
 * Parte do mod que só existe no cliente (HUD, teclas, telas).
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

    public OldStoriesClient(IEventBus modEventBus) {
        modEventBus.addListener(OldStoriesClient::registerGuiLayers);
        modEventBus.addListener(ClientKeys::register);
        NeoForge.EVENT_BUS.addListener(OldStoriesClient::onRenderGuiLayer);
        NeoForge.EVENT_BUS.addListener(ClientKeys::onClientTick);
    }

    private static void registerGuiLayers(RegisterGuiLayersEvent event) {
        event.registerAbove(VanillaGuiLayers.HOTBAR, StatsHud.ID, StatsHud::render);
    }

    private static void onRenderGuiLayer(RenderGuiLayerEvent.Pre event) {
        if (HIDDEN_VANILLA_LAYERS.contains(event.getName())) {
            event.setCanceled(true);
        }
    }
}
