package com.oldstories;

import org.slf4j.Logger;

import com.mojang.logging.LogUtils;
import com.oldstories.effect.StatusVisualEvents;
import com.oldstories.ambient.AmbientEvents;
import com.oldstories.combat.CombatMode;
import com.oldstories.combat.DamagePipeline;
import com.oldstories.command.OldStoriesCommands;
import com.oldstories.data.DataReloadEvents;
import com.oldstories.dialogue.DialogueEvents;
import com.oldstories.gameplay.StackSizes;
import com.oldstories.harvest.HarvestEvents;
import com.oldstories.magic.MagicEvents;
import com.oldstories.quest.QuestEvents;
import com.oldstories.npc.NpcManager;
import com.oldstories.gameplay.VanillaOverrides;
import com.oldstories.mob.MobEvents;
import com.oldstories.network.ModNetwork;
import com.oldstories.player.PlayerStatsEvents;
import com.oldstories.registry.ModAttachments;
import com.oldstories.registry.ModBlocks;
import com.oldstories.registry.ModEffects;
import com.oldstories.registry.ModEntities;
import com.oldstories.registry.ModItems;
import com.oldstories.registry.ModPosters;
import com.oldstories.poster.PosterEvents;
import com.oldstories.contract.ContractEvents;
import com.oldstories.skill.SkillEvents;
import com.oldstories.worldgen.HandEdits;
import com.oldstories.worldgen.WorldgenEvents;
import com.oldstories.worldgen.WorldgenRegistries;
import com.oldstories.zone.RegionEvents;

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

    /** Teto da vida máxima no lugar dos 1024 do vanilla: sem isto a vida de um chefe era cortada calada. */
    private static final double MAX_HEALTH_CAP = 1_000_000;

    private static void raiseHealthCap(net.neoforged.fml.event.lifecycle.FMLCommonSetupEvent event) {
        if (net.minecraft.world.entity.ai.attributes.Attributes.MAX_HEALTH.value()
                instanceof com.oldstories.mixin.RangedAttributeAccessor health) {
            health.oldstories$setMaxValue(MAX_HEALTH_CAP);
        }
    }

    public OldStories(IEventBus modEventBus, ModContainer modContainer) {
        // Registros (eventos do mod)
        ModAttachments.ATTACHMENT_TYPES.register(modEventBus);
        ModEntities.ENTITY_TYPES.register(modEventBus);
        ModEffects.EFFECTS.register(modEventBus);
        ModBlocks.BLOCKS.register(modEventBus);   // antes dos itens: cada bloco registra o item dele
        ModPosters.BLOCK_ENTITIES.register(modEventBus);   // registra também os dois blocos e itens de cartaz
        com.oldstories.registry.ModAnimatedPieces.BLOCK_ENTITIES.register(modEventBus);   // peças animadas (fole)
        com.oldstories.registry.ModAnvils.BLOCK_ENTITIES.register(modEventBus);           // bigorna
        com.oldstories.registry.ModWorkshop.BLOCK_ENTITIES.register(modEventBus);         // braseiro (núcleo)
        com.oldstories.registry.WornArmorItem.MATERIALS.register(modEventBus);             // antes dos itens que o usam
        ModItems.ITEMS.register(modEventBus);
        com.oldstories.registry.ModDataComponents.COMPONENTS.register(modEventBus);
        com.oldstories.equipment.RollLootModifier.MODIFIERS.register(modEventBus);        // todo loot de equipamento sai sorteado
        ModItems.TABS.register(modEventBus);
        WorldgenRegistries.register(modEventBus);
        modEventBus.addListener(ModNetwork::register);
        modEventBus.addListener(ModEntities::registerAttributes);
        modEventBus.addListener(StackSizes::onModifyDefaultComponents);
        modEventBus.addListener(OldStories::raiseHealthCap);

        // Eventos do jogo
        NeoForge.EVENT_BUS.register(VanillaOverrides.class);
        NeoForge.EVENT_BUS.register(com.oldstories.gameplay.HealingPotions.class);
        NeoForge.EVENT_BUS.register(PlayerStatsEvents.class);
        NeoForge.EVENT_BUS.register(SkillEvents.class);
        NeoForge.EVENT_BUS.register(MobEvents.class);
        NeoForge.EVENT_BUS.register(CombatMode.class);
        NeoForge.EVENT_BUS.register(DamagePipeline.class);
        NeoForge.EVENT_BUS.register(com.oldstories.combat.PhysicalAttack.class);          // golpe físico do jogador
        NeoForge.EVENT_BUS.register(com.oldstories.combat.melee.MeleeServer.class);     // corpo a corpo (COMBATE_CORPO_A_CORPO)
        NeoForge.EVENT_BUS.register(com.oldstories.combat.melee.DashServer.class);      // corrida das skills (Investida)
        NeoForge.EVENT_BUS.register(com.oldstories.combat.melee.WindupServer.class);      // golpe carregado (Golpe Esmagador)
        NeoForge.EVENT_BUS.register(com.oldstories.combat.melee.GestureServer.class);     // gesto sem golpe (Brado)
        NeoForge.EVENT_BUS.register(com.oldstories.spell.Taunts.class);                   // provocação (Brado)
        NeoForge.EVENT_BUS.register(com.oldstories.spell.HealthCost.class);               // custo em vida (Golpe de Sangue)
        NeoForge.EVENT_BUS.register(com.oldstories.combat.melee.BossStun.class);          // chefe não atordoa em seguida
        NeoForge.EVENT_BUS.register(com.oldstories.combat.melee.Riposte.class);           // cargas do Revide
        NeoForge.EVENT_BUS.register(com.oldstories.combat.melee.DashCarry.class);         // o sulco que deixa lento
        NeoForge.EVENT_BUS.register(com.oldstories.combat.melee.WarriorStates.class);     // Lâmina Faminta, Último Suspiro...
        NeoForge.EVENT_BUS.register(com.oldstories.combat.melee.HurlServer.class);        // Arremesso
        NeoForge.EVENT_BUS.register(com.oldstories.combat.melee.LeapServer.class);        // Salto Esmagador
        NeoForge.EVENT_BUS.register(com.oldstories.spell.Airborne.class);                 // No ar e Esmagar
        NeoForge.EVENT_BUS.register(com.oldstories.spell.Captures.class);                 // Bolha d'Água
        NeoForge.EVENT_BUS.register(com.oldstories.combat.melee.WeaponEffects.class);   // sangramento
        NeoForge.EVENT_BUS.register(com.oldstories.combat.melee.ShieldBlock.class);     // escudo: o bloqueio do jogo desligado
        NeoForge.EVENT_BUS.register(com.oldstories.equipment.EquipmentEvents.class);      // equipamento e status
        NeoForge.EVENT_BUS.register(DialogueEvents.class);
        NeoForge.EVENT_BUS.register(QuestEvents.class);
        NeoForge.EVENT_BUS.register(NpcManager.class);
        NeoForge.EVENT_BUS.register(MagicEvents.class);
        NeoForge.EVENT_BUS.register(StatusVisualEvents.class);
        NeoForge.EVENT_BUS.register(AmbientEvents.class);
        NeoForge.EVENT_BUS.register(RegionEvents.class);
        NeoForge.EVENT_BUS.register(HarvestEvents.class);
        NeoForge.EVENT_BUS.register(com.oldstories.harvest.HarvestSky.class);
        NeoForge.EVENT_BUS.register(com.oldstories.profession.ProfessionEvents.class);
        NeoForge.EVENT_BUS.register(PosterEvents.class);
        NeoForge.EVENT_BUS.register(com.oldstories.smithing.WorkshopSessions.class);   // modo oficina
        NeoForge.EVENT_BUS.register(com.oldstories.smithing.Rentals.class);            // aluguel de oficina (O7)
        NeoForge.EVENT_BUS.register(com.oldstories.smithing.Sketches.class);           // esboços: envio do que sabe (O8-4)
        NeoForge.EVENT_BUS.register(com.oldstories.smithing.SmithingSessions.class);   // mini-jogos da ferraria
        NeoForge.EVENT_BUS.register(ContractEvents.class);
        NeoForge.EVENT_BUS.register(DataReloadEvents.class);
        NeoForge.EVENT_BUS.register(com.oldstories.data.DataErrorEvents.class);
        NeoForge.EVENT_BUS.register(WorldgenEvents.class);
        NeoForge.EVENT_BUS.register(HandEdits.class);
        NeoForge.EVENT_BUS.addListener(OldStoriesCommands::register);
        // Laboratório de combate (docs/LAB_COMBATE.md): bots, roteiros do corpo e /lab. Parado sem comando (D12).
        NeoForge.EVENT_BUS.register(com.oldstories.lab.LabRunner.class);
        NeoForge.EVENT_BUS.register(com.oldstories.lab.SpeedTest.class);
        NeoForge.EVENT_BUS.register(com.oldstories.lab.luta.LoteRunner.class);
        NeoForge.EVENT_BUS.addListener(com.oldstories.lab.LabCommands::register);

        LOGGER.info("Old Stories carregado");
    }
}
