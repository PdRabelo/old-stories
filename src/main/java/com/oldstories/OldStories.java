package com.oldstories;

import org.slf4j.Logger;

import com.mojang.logging.LogUtils;
import com.oldstories.combat.CombatMode;
import com.oldstories.combat.DamagePipeline;
import com.oldstories.command.OldStoriesCommands;
import com.oldstories.data.DataReloadEvents;
import com.oldstories.dialogue.DialogueEvents;
import com.oldstories.gameplay.StackSizes;
import com.oldstories.magic.MagicEvents;
import com.oldstories.quest.QuestEvents;
import com.oldstories.gameplay.VanillaOverrides;
import com.oldstories.mob.MobEvents;
import com.oldstories.network.ModNetwork;
import com.oldstories.player.PlayerStatsEvents;
import com.oldstories.registry.ModAttachments;
import com.oldstories.registry.ModEffects;
import com.oldstories.registry.ModEntities;
import com.oldstories.skill.SkillEvents;
import com.oldstories.zone.ProtectionEvents;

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
        // Registros (eventos do mod)
        ModAttachments.ATTACHMENT_TYPES.register(modEventBus);
        ModEntities.ENTITY_TYPES.register(modEventBus);
        ModEffects.EFFECTS.register(modEventBus);
        modEventBus.addListener(ModNetwork::register);
        modEventBus.addListener(ModEntities::registerAttributes);
        modEventBus.addListener(StackSizes::onModifyDefaultComponents);

        // Eventos do jogo
        NeoForge.EVENT_BUS.register(VanillaOverrides.class);
        NeoForge.EVENT_BUS.register(PlayerStatsEvents.class);
        NeoForge.EVENT_BUS.register(SkillEvents.class);
        NeoForge.EVENT_BUS.register(MobEvents.class);
        NeoForge.EVENT_BUS.register(CombatMode.class);
        NeoForge.EVENT_BUS.register(DamagePipeline.class);
        NeoForge.EVENT_BUS.register(DialogueEvents.class);
        NeoForge.EVENT_BUS.register(QuestEvents.class);
        NeoForge.EVENT_BUS.register(MagicEvents.class);
        NeoForge.EVENT_BUS.register(ProtectionEvents.class);
        NeoForge.EVENT_BUS.register(DataReloadEvents.class);
        NeoForge.EVENT_BUS.addListener(OldStoriesCommands::register);

        LOGGER.info("Old Stories carregado");
    }
}
