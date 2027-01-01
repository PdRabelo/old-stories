package com.oldstories.registry;

import java.util.EnumMap;
import java.util.List;
import java.util.function.Consumer;

import com.oldstories.OldStories;
import com.oldstories.client.render.WornArmorRenderer;

import net.minecraft.core.registries.Registries;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.world.item.ArmorItem;
import net.minecraft.world.item.ArmorMaterial;
import net.minecraft.world.item.component.ItemAttributeModifiers;
import net.minecraft.world.item.crafting.Ingredient;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;
import software.bernie.geckolib.animatable.GeoItem;
import software.bernie.geckolib.animatable.client.GeoRenderProvider;
import software.bernie.geckolib.animatable.instance.AnimatableInstanceCache;
import software.bernie.geckolib.animation.AnimatableManager;
import software.bernie.geckolib.util.GeckoLibUtil;

/**
 * Armadura da forja (docs/REFINO.md 6.3; {@code art/forge/pixel/armor.py}): veste pelo caminho do jogo, no lugar do {@code slot}, e é desenhada
 * em 3D no corpo ({@link WornArmorRenderer}). Não traz número nenhum do Minecraft: defesa, requisito e desgaste são do JSON de equipamento.
 */
public final class WornArmorItem extends ArmorItem implements GeoItem {
    public static final DeferredRegister<ArmorMaterial> MATERIALS = DeferredRegister.create(Registries.ARMOR_MATERIAL, OldStories.MODID);
    /** Um só para todas: só dá o som de vestir. */
    private static final DeferredHolder<ArmorMaterial, ArmorMaterial> FORGED = MATERIALS.register("forged", () -> new ArmorMaterial(
            new EnumMap<>(Type.class), 0, SoundEvents.ARMOR_EQUIP_LEATHER, () -> Ingredient.EMPTY, List.of(), 0F, 0F));

    private final AnimatableInstanceCache cache = GeckoLibUtil.createInstanceCache(this);

    WornArmorItem(String slot, Properties properties) {
        super(FORGED, type(slot), properties);
    }

    private static Type type(String slot) {
        return switch (slot) {
            case "head" -> Type.HELMET;
            case "legs" -> Type.LEGGINGS;
            case "feet" -> Type.BOOTS;
            default -> Type.CHESTPLATE;
        };
    }

    @Override
    public ItemAttributeModifiers getDefaultAttributeModifiers() {
        return ItemAttributeModifiers.EMPTY;
    }

    @Override
    public void createGeoRenderer(Consumer<GeoRenderProvider> consumer) {
        consumer.accept(new WornArmorRenderer.Provider());
    }

    @Override
    public void registerControllers(AnimatableManager.ControllerRegistrar controllers) {}

    @Override
    public AnimatableInstanceCache getAnimatableInstanceCache() {
        return cache;
    }
}
