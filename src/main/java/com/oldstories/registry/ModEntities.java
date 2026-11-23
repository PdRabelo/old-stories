package com.oldstories.registry;

import java.util.function.Supplier;

import com.oldstories.OldStories;
import com.oldstories.entity.ArcaneProjectile;
import com.oldstories.entity.NpcEntity;
import com.oldstories.entity.RpgMob;

import net.minecraft.core.registries.Registries;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.MobCategory;
import net.neoforged.neoforge.event.entity.EntityAttributeCreationEvent;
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

    /** Mob genérico: atributos, aparência e comportamento vêm do JSON de cada definição. */
    public static final Supplier<EntityType<RpgMob>> RPG_MOB = ENTITY_TYPES.register(
            "rpg_mob",
            () -> EntityType.Builder.<RpgMob>of(RpgMob::new, MobCategory.MONSTER)
                    .sized(0.6F, 1.95F)
                    .clientTrackingRange(8)
                    .noSave()
                    .build("rpg_mob"));

    /** NPC fixo, com diálogo. Fica salvo no mundo. */
    public static final Supplier<EntityType<NpcEntity>> NPC = ENTITY_TYPES.register(
            "npc",
            () -> EntityType.Builder.<NpcEntity>of(NpcEntity::new, MobCategory.MISC)
                    .sized(0.6F, 1.95F)
                    .clientTrackingRange(10)
                    .fireImmune()
                    .build("npc"));

    public static void registerAttributes(EntityAttributeCreationEvent event) {
        event.put(RPG_MOB.get(), RpgMob.createAttributes().build());
        event.put(NPC.get(), NpcEntity.createAttributes().build());
    }
}
