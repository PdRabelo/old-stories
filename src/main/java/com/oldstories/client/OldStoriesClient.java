package com.oldstories.client;

import com.oldstories.OldStories;

import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.fml.common.Mod;
import net.neoforged.neoforge.client.event.RenderGuiLayerEvent;
import net.neoforged.neoforge.client.gui.VanillaGuiLayers;

/**
 * Parte do mod que só existe no cliente (HUD, teclas, renderização).
 * Nunca é carregada no servidor dedicado.
 */
@Mod(value = OldStories.MODID, dist = Dist.CLIENT)
@EventBusSubscriber(modid = OldStories.MODID, value = Dist.CLIENT)
public class OldStoriesClient {

    /** Esconde a barra de fome vanilla, já que o mod não usa fome. */
    @SubscribeEvent
    static void onRenderGuiLayer(RenderGuiLayerEvent.Pre event) {
        if (event.getName().equals(VanillaGuiLayers.FOOD_LEVEL)) {
            event.setCanceled(true);
        }
    }
}
