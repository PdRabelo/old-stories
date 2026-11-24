package com.oldstories.data;

import com.oldstories.dialogue.DialogueManager;
import com.oldstories.magic.MudCombo;
import com.oldstories.mob.MobDefinitions;
import com.oldstories.npc.NpcDefinition;
import com.oldstories.player.ClassDefinition;
import com.oldstories.quest.QuestManager;
import com.oldstories.shop.ItemValues;
import com.oldstories.shop.ShopManager;
import com.oldstories.skill.Skills;
import com.oldstories.zone.RegionManager;
import com.oldstories.zone.RegionType;
import com.oldstories.zone.SpawnZoneManager;

import net.minecraft.server.packs.resources.ResourceManagerReloadListener;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.neoforge.event.AddReloadListenerEvent;

/**
 * Todo o conteúdo em JSON do mod, lido ao iniciar o servidor e a cada /reload.
 * Para um tipo de conteúdo novo: crie um {@link DataDefinitions} e adicione o loader aqui.
 */
public final class DataReloadEvents {
    private DataReloadEvents() {}

    @SubscribeEvent
    public static void onAddReloadListeners(AddReloadListenerEvent event) {
        event.addListener(MobDefinitions.DEFINITIONS.loader());
        event.addListener(NpcDefinition.DEFINITIONS.loader());
        event.addListener(DialogueManager.DIALOGUES.loader());
        event.addListener(ShopManager.SHOPS.loader());
        event.addListener(ItemValues.TABLES.loader());
        event.addListener(QuestManager.QUESTS.loader());
        event.addListener(Skills.SKILLS.loader());
        event.addListener(ClassDefinition.CLASSES.loader());
        event.addListener(MudCombo.CONFIG.loader());
        event.addListener(RegionType.TYPES.loader());
        // Zonas e regiões ficam na pasta do mundo, não em datapack; o /reload só pede para relê-las.
        event.addListener((ResourceManagerReloadListener) resourceManager -> {
            SpawnZoneManager.requestReload();
            RegionManager.requestReload();
        });
    }
}
