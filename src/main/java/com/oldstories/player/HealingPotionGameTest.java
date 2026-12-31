package com.oldstories.player;

import java.util.UUID;

import com.oldstories.OldStories;
import com.oldstories.combat.CombatMode;
import com.oldstories.gameplay.HealingPotions;
import com.oldstories.gameplay.StackSizes;
import com.oldstories.lab.corpo.BotPlayer;
import com.oldstories.registry.ModEffects;

import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.gametest.framework.GameTest;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.GameType;
import net.neoforged.neoforge.gametest.GameTestHolder;
import net.neoforged.neoforge.gametest.PrefixGameTestTemplate;

@GameTestHolder(OldStories.MODID)
@PrefixGameTestTemplate(false)
public final class HealingPotionGameTest {
    private HealingPotionGameTest() {}

    @GameTest(template = "vazio", timeoutTicks = 80)
    public static void recuperaVidaPeloCinto(GameTestHelper helper) {
        var level = helper.getLevel();
        BotPlayer player = BotPlayer.join(level.getServer(), level, "pocao_teste", UUID.randomUUID());
        try {
            player.setGameMode(GameType.SURVIVAL);
            CombatMode.request(player, true);
            var item = BuiltInRegistries.ITEM.get(ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "potion_life"));
            ItemStack stack = new ItemStack(item, StackSizes.MAX_STACK);
            helper.assertTrue(stack.getMaxStackSize() == StackSizes.MAX_STACK, "a pilha segue o limite do RPG");
            helper.assertTrue(HealingPotions.strength(stack) == 0, "o frasco contém cura de nível I");
            helper.assertTrue(CombatMode.isQuickItem(stack) && Places.accepts(player.getInventory(), Places.QUICK, stack),
                    "o cinto aceita a poção");
            player.getInventory().setItem(Places.QUICK, stack);
            player.getInventory().selected = Places.QUICK;
            float injured = player.getMaxHealth() / 2;
            player.setHealth(injured);
            player.gameMode.useItem(player, level, stack, InteractionHand.MAIN_HAND);
            helper.assertTrue(player.isUsingItem(), "o jogador começa a beber pelo cinto");
            for (int tick = 0; tick < stack.getUseDuration(player); tick++) {
                player.serverNetworkTick();
            }
            helper.assertTrue(player.getInventory().getItem(Places.QUICK).getCount() == StackSizes.MAX_STACK - 1,
                    "beber consome uma poção");
            helper.assertTrue(player.getHealth() > injured && player.hasEffect(ModEffects.MENDING), "a bebida aplica Restauração");
            helper.assertTrue(player.getCooldowns().isOnCooldown(item) && player.getCooldowns().isOnCooldown(Items.POTION),
                    "a recarga é compartilhada entre os frascos");
            helper.succeed();
        } finally {
            level.getServer().getPlayerList().remove(player);
        }
    }
}
