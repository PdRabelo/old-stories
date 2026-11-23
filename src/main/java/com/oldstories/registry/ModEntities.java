package com.oldstories.registry;

import java.util.function.Supplier;

import com.oldstories.OldStories;
import com.oldstories.entity.ArcaneProjectile;

import net.minecraft.core.registries.Registries;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.MobCategory;
import net.neoforged.neoforge.registries.DeferredRegister;

/** Tipos de entidade do mod. */
public final class ModEntities {
    private ModEntities() {}

    public static final DeferredRegister<EntityType<?>> ENTITY_TYPES =
            DeferredRegister.create(Registries.ENTITY_TYPE, OldStories.MODID);

    public static final Supplier<EntityType<ArcaneProjectile>> ARCANE_PROJECTILE = ENTITY_TYPES.register(
            "arcane_projectile",
            () -> EntityType.Builder.<ArcaneProjectile>of(ArcaneProjectile::new, MobCategory.MISC)
                    .sized(0.3F, 0.3F)
                    .clientTrackingRange(4)
                    .updateInterval(10)
                    .noSave()
                    .build("arcane_projectile"));
}
