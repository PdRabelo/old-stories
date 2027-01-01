package com.oldstories.equipment;

import java.util.ArrayList;
import java.util.List;

import com.oldstories.player.PlayerStatsManager;
import com.oldstories.player.RpgAttribute;
import com.oldstories.registry.ModDataComponents;
import com.oldstories.smithing.WorkshopConfig;

import net.minecraft.server.level.ServerPlayer;
import net.minecraft.util.RandomSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.item.ItemStack;

/**
 * O sorteio de uma peça (docs/REFINO.md 6.1, regras em {@link RollRules}). O que cai de mob e o que sai de tabela de loot (baú)
 * sorteia qualidade e bônus; na forja a técnica já decidiu a qualidade e a sorte só decide os bônus. Item de quest e de loja
 * não passa por aqui: é comum. Depois de sorteada, a peça guarda os valores dela: mudar a regra não mexe no que já existe.
 */
public final class Rolling {
    private Rolling() {}

    /**
     * Sorteia a peça no lugar. Não faz nada com o que não é equipamento nem com a que já tem estado próprio (refinada, forjada, sorteada).
     *
     * @param least a pior qualidade que pode sair ("" = qualquer uma)
     * @param luck  a Sorte de quem achou
     */
    public static ItemStack roll(ItemStack stack, RandomSource random, String least, int luck) {
        EquipmentDefinition def = EquipmentDefinition.of(stack);
        RollRules rules = RollRules.get();
        if (def == null || rules.line(def).isEmpty() || stack.has(ModDataComponents.EQUIPMENT_STATE.get())) {
            return stack;
        }
        return write(stack, def, quality(rules, random, least, luck), random);
    }

    /** Grava na peça esta qualidade, com bônus sorteados (também apaga o que ela tinha: desgaste, refino e bônus). */
    public static ItemStack write(ItemStack stack, EquipmentDefinition def, String quality, RandomSource random) {
        for (WorkshopConfig.Quality.Tier tier : WorkshopConfig.get().quality().tiers()) {
            if (tier.id().equals(quality)) {
                stack.set(ModDataComponents.EQUIPMENT_STATE.get(),
                        EquipmentState.made(quality, tier.stats(), tier.durability(), bonuses(def, quality, random)));
                return stack;
            }
        }
        return stack;
    }

    private static String quality(RollRules rules, RandomSource random, String least, int luck) {
        int from = rules.rank(least);
        float more = 1F + Math.max(0, luck) * rules.luck() / 100F, total = 0F;
        List<RollRules.Quality> all = rules.qualities();
        for (int i = from; i < all.size(); i++) {
            total += all.get(i).weight() * (i == 0 ? 1F : more);
        }
        float at = random.nextFloat() * total;
        for (int i = from; i < all.size(); i++) {
            at -= all.get(i).weight() * (i == 0 ? 1F : more);
            if (at < 0F) {
                return all.get(i).id();
            }
        }
        return all.get(from).id();
    }

    /** Os bônus de uma peça desta qualidade: cada um no máximo uma vez. */
    public static List<EquipmentState.Bonus> bonuses(EquipmentDefinition def, String quality, RandomSource random) {
        RollRules rules = RollRules.get();
        if (rules.qualities().isEmpty()) {
            return List.of();
        }
        List<RollRules.Range> pool = new ArrayList<>(rules.line(def).map(RollRules.Line::bonuses).orElse(List.of()));
        List<EquipmentState.Bonus> out = new ArrayList<>();
        for (int n = rules.qualities().get(rules.rank(quality)).bonuses(); n > 0 && !pool.isEmpty(); n--) {
            RollRules.Range range = pool.remove(random.nextInt(pool.size()));
            float value = range.min() + range.step() * random.nextInt(range.steps() + 1);
            out.add(new EquipmentState.Bonus(range.stat(), Math.round(value * 100F) / 100F));
        }
        return out;
    }

    /** A Sorte de quem matou ou abriu, ou 0. */
    public static int luckOf(Entity finder) {
        return finder instanceof ServerPlayer player ? PlayerStatsManager.get(player).getAttribute(RpgAttribute.LUCK) : 0;
    }
}
