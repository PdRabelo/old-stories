package com.oldstories.equipment;

import java.util.function.Supplier;

import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import com.oldstories.OldStories;

import it.unimi.dsi.fastutil.objects.ObjectArrayList;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.storage.loot.LootContext;
import net.minecraft.world.level.storage.loot.parameters.LootContextParams;
import net.minecraft.world.level.storage.loot.predicates.LootItemCondition;
import net.neoforged.neoforge.common.loot.IGlobalLootModifier;
import net.neoforged.neoforge.common.loot.LootModifier;
import net.neoforged.neoforge.registries.DeferredRegister;
import net.neoforged.neoforge.registries.NeoForgeRegistries;

/** Todo equipamento que sai de uma tabela de loot (baú, pesca, bloco) já sai sorteado: quem monta a tabela não precisa lembrar. */
public class RollLootModifier extends LootModifier {
    public static final DeferredRegister<MapCodec<? extends IGlobalLootModifier>> MODIFIERS =
            DeferredRegister.create(NeoForgeRegistries.Keys.GLOBAL_LOOT_MODIFIER_SERIALIZERS, OldStories.MODID);
    public static final Supplier<MapCodec<RollLootModifier>> CODEC = MODIFIERS.register("roll_equipment",
            () -> RecordCodecBuilder.mapCodec(i -> codecStart(i).apply(i, RollLootModifier::new)));

    public RollLootModifier(LootItemCondition[] conditions) {
        super(conditions);
    }

    @Override
    protected ObjectArrayList<ItemStack> doApply(ObjectArrayList<ItemStack> loot, LootContext context) {
        Entity finder = context.getParamOrNull(LootContextParams.LAST_DAMAGE_PLAYER);
        if (finder == null) {
            finder = context.getParamOrNull(LootContextParams.THIS_ENTITY);
        }
        int luck = Rolling.luckOf(finder);
        loot.forEach(stack -> Rolling.roll(stack, context.getRandom(), "", luck));
        return loot;
    }

    @Override
    public MapCodec<? extends IGlobalLootModifier> codec() {
        return CODEC.get();
    }
}
