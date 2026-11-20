package com.oldstories;

import org.slf4j.Logger;

import com.mojang.logging.LogUtils;
import com.oldstories.gameplay.VanillaOverrides;

import net.neoforged.bus.api.IEventBus;
import net.neoforged.fml.ModContainer;
import net.neoforged.fml.common.Mod;
import net.neoforged.neoforge.common.NeoForge;

/**
 * Ponto de entrada do mod. Roda tanto no cliente quanto no servidor dedicado.
 */
@Mod(OldStories.MODID)
public class OldStories {
    public static final String MODID = "oldstories";
    public static final Logger LOGGER = LogUtils.getLogger();

    public OldStories(IEventBus modEventBus, ModContainer modContainer) {
        NeoForge.EVENT_BUS.register(VanillaOverrides.class);
        LOGGER.info("Old Stories carregado");
    }
}
