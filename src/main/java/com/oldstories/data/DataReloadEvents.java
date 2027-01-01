package com.oldstories.data;

import com.oldstories.story.FactionDefinition;
import com.oldstories.ambient.AmbientEffect;
import com.oldstories.contract.ContractBoard;
import com.oldstories.dialogue.DialogueManager;
import com.oldstories.harvest.HarvestNode;
import com.oldstories.magic.Reaction;
import com.oldstories.mob.MobDefinitions;
import com.oldstories.npc.NpcDefinition;
import com.oldstories.player.ClassDefinition;
import com.oldstories.profession.ProfessionDefinition;
import com.oldstories.quest.QuestManager;
import com.oldstories.shop.ItemValues;
import com.oldstories.shop.ShopManager;
import com.oldstories.skill.Skills;
import com.oldstories.spell.AffectRule;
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
        event.addListener(FactionDefinition.DEFINITIONS.loader());
        event.addListener(DialogueManager.DIALOGUES.loader());
        event.addListener(com.oldstories.smithing.RentalDefinition.RENTALS.loader());   // aluguel de oficina (O7)
        event.addListener(ShopManager.SHOPS.loader());
        event.addListener(ItemValues.TABLES.loader());
        event.addListener(QuestManager.QUESTS.loader());
        event.addListener(ContractBoard.BOARDS.loader());
        event.addListener(Skills.SKILLS.loader());
        event.addListener(com.oldstories.skill.SkillTree.TREES.loader());   // árvores de skill (docs/CLASSES_MAGO.md)
        event.addListener(com.oldstories.skill.CastStyle.STYLES.loader());  // gestos de conjurar
        event.addListener(ClassDefinition.CLASSES.loader());
        event.addListener(Reaction.REACTIONS.loader());
        event.addListener(AffectRule.RULES.loader());
        event.addListener(com.oldstories.spell.SpellRules.RULES.loader());            // No ar
        event.addListener(AmbientEffect.DEFINITIONS.loader());
        event.addListener(RegionType.TYPES.loader());
        event.addListener(HarvestNode.DEFINITIONS.loader());
        event.addListener(ProfessionDefinition.PROFESSIONS.loader());
        event.addListener(com.oldstories.player.CombatRules.RULES.loader());          // números do personagem
        event.addListener(com.oldstories.player.CombatRules.ATTRIBUTES.loader());
        event.addListener(com.oldstories.equipment.EquipmentDefinition.DEFINITIONS.loader());
        event.addListener(com.oldstories.equipment.RefineRules.DEFINITIONS.loader());         // refino (docs/REFINO.md)
        event.addListener(com.oldstories.equipment.RollRules.DEFINITIONS.loader());           // a sorte nos itens (docs/REFINO.md 6.1)
        event.addListener(com.oldstories.combat.melee.WeaponFamily.DEFINITIONS.loader());   // famílias de arma
        event.addListener(com.oldstories.combat.melee.MeleeRules.RULES.loader());           // regras do corpo a corpo
        event.addListener(com.oldstories.smithing.WorkshopConfig.CONFIGS.loader());
        event.addListener(com.oldstories.smithing.SmithMaterial.MATERIALS.loader());
        event.addListener(com.oldstories.smithing.SmithAlloy.ALLOYS.loader());           // liga de receita fixa (O8-3)
        event.addListener(com.oldstories.smithing.SmithRecipe.RECIPES.loader());
        event.addListener(com.oldstories.smithing.QuenchMedium.MEDIA.loader());
        // Zonas e regiões ficam na pasta do mundo, não em datapack; o /reload só pede para relê-las.
        event.addListener((ResourceManagerReloadListener) resourceManager -> {
            SpawnZoneManager.requestReload();
            RegionManager.requestReload();
        });
    }
}
