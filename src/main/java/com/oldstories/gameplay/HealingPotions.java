package com.oldstories.gameplay;

import com.oldstories.player.CombatRules;
import com.oldstories.OldStories;
import com.oldstories.registry.ModEffects;

import net.minecraft.core.component.DataComponents;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.alchemy.PotionContents;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.neoforge.event.entity.living.LivingEntityUseItemEvent;

/**
 * A poção de cura no tamanho da vida do RPG (docs/BALANCO_COMBATE.md 7 e 8). A do vanilla cura 4 ou 8 pontos na hora,
 * feitos para uma vida de 20; aqui a vida passa de 100 no nível 1 e de 300 no 15. Beber põe a Restauração
 * ({@code effect.MendingEffect}): uma parte grande da vida máxima ({@code potion.heal_percent}, por força da poção) volta
 * aos poucos, em {@code heal_ticks}, e a recarga impede uma fila de garrafas. Não salva de um golpe que já vem: bebe-se
 * antes de precisar, e a vida volta lutando. Beber leva o tempo do vanilla (32 ticks, andando devagar, sem bater): é a janela
 * que o mob pode punir. No modo de combate é um toque só ({@code client.ClientQuickUse}).
 */
public final class HealingPotions {
    private HealingPotions() {}

    /** A força da cura instantânea desta poção (0 = I, 1 = II), ou -1 se ela não cura. */
    public static int strength(ItemStack stack) {
        PotionContents contents = stack.get(DataComponents.POTION_CONTENTS);
        if (contents == null) {
            return -1;
        }
        int best = -1;
        for (MobEffectInstance effect : contents.getAllEffects()) {
            if (effect.is(MobEffects.HEAL)) {
                best = Math.max(best, effect.getAmplifier());
            }
        }
        return best;
    }

    @SubscribeEvent
    public static void onFinish(LivingEntityUseItemEvent.Finish event) {
        if (!(event.getEntity() instanceof ServerPlayer player)) {
            return;
        }
        int strength = strength(event.getItem());
        CombatRules.Potion rules = CombatRules.rules().potion();
        if (strength < 0 || rules.percent(strength) <= 0F) {
            return;
        }
        // os 4 << força pontos na hora são do vanilla: o gole que se sente
        player.addEffect(new MobEffectInstance(ModEffects.MENDING, rules.healTicks(), strength, false, false, true));
        if (rules.cooldownTicks() > 0) {
            player.getCooldowns().addCooldown(event.getItem().getItem(), rules.cooldownTicks());
            var alternative = event.getItem().is(Items.POTION)
                    ? BuiltInRegistries.ITEM.get(ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "potion_life"))
                    : Items.POTION;
            if (alternative != Items.AIR) {
                player.getCooldowns().addCooldown(alternative, rules.cooldownTicks());
            }
        }
    }
}
