package com.oldstories.registry;

import java.util.function.Supplier;

import com.oldstories.OldStories;
import com.oldstories.entity.GeoRpgMob;
import com.oldstories.entity.SpellProjectile;
import com.oldstories.entity.SpellZone;
import com.oldstories.entity.SwarmDart;
import com.oldstories.entity.NpcEntity;
import com.oldstories.entity.RpgMob;
import com.oldstories.entity.SeatEntity;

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

    public static final Supplier<EntityType<SpellProjectile>> SPELL_PROJECTILE = ENTITY_TYPES.register(
            "spell_projectile",
            () -> EntityType.Builder.<SpellProjectile>of(SpellProjectile::new, MobCategory.MISC)
                    .sized(0.3F, 0.3F)
                    .clientTrackingRange(4)
                    .updateInterval(10)
                    .noSave()
                    .build("spell_projectile"));

    /** Seta do Enxame Rúnico: cada lado calcula o voo; o servidor só decide o acerto. */
    public static final Supplier<EntityType<SwarmDart>> SWARM_DART = ENTITY_TYPES.register(
            "swarm_dart",
            () -> EntityType.Builder.<SwarmDart>of(SwarmDart::new, MobCategory.MISC)
                    .sized(0.2F, 0.2F)
                    .clientTrackingRange(4)
                    .updateInterval(20)
                    .noSave()
                    .noSummon()
                    .build("swarm_dart"));

    /**
     * Zona de skill V2 (furacão, lamaçal, tempestade, telegrafia): só números sincronizados; o cliente desenha.
     * Alcance de 8 chunks: efeito grande se vê de longe. Atualização a cada 2 ticks (o cliente desliza entre elas).
     */
    public static final Supplier<EntityType<SpellZone>> SPELL_ZONE = ENTITY_TYPES.register(
            "spell_zone",
            () -> EntityType.Builder.<SpellZone>of(SpellZone::new, MobCategory.MISC)
                    .sized(0.5F, 0.5F)
                    .clientTrackingRange(8)
                    .updateInterval(2)
                    .noSave()
                    .noSummon()
                    .fireImmune()
                    .build("spell_zone"));

    /** Mob genérico: atributos, aparência e comportamento vêm do JSON de cada definição. */
    public static final Supplier<EntityType<RpgMob>> RPG_MOB = ENTITY_TYPES.register(
            "rpg_mob",
            () -> EntityType.Builder.<RpgMob>of(RpgMob::new, MobCategory.MONSTER)
                    .sized(0.6F, 1.95F)
                    .clientTrackingRange(8)
                    .noSave()
                    .build("rpg_mob"));

    /**
     * Mob genérico com modelo GeckoLib: usado quando o JSON tem "model". A hitbox real vem do JSON;
     * o tamanho daqui só vale até a definição ser aplicada.
     */
    public static final Supplier<EntityType<GeoRpgMob>> GEO_RPG_MOB = ENTITY_TYPES.register(
            "geo_rpg_mob",
            () -> EntityType.Builder.<GeoRpgMob>of(GeoRpgMob::new, MobCategory.MONSTER)
                    .sized(0.6F, 1.95F)
                    .clientTrackingRange(8)
                    .noSave()
                    .build("geo_rpg_mob"));

    /** NPC fixo, com diálogo. Fica salvo no mundo. */
    public static final Supplier<EntityType<NpcEntity>> NPC = ENTITY_TYPES.register(
            "npc",
            () -> EntityType.Builder.<NpcEntity>of(NpcEntity::new, MobCategory.MISC)
                    .sized(0.6F, 1.95F)
                    .clientTrackingRange(10)
                    .fireImmune()
                    .build("npc"));

    /** Assento invisível dos móveis da forja (banco, cadeira): montado pelo jogador, some ao desmontar. */
    public static final Supplier<EntityType<SeatEntity>> SEAT = ENTITY_TYPES.register(
            "seat",
            () -> EntityType.Builder.<SeatEntity>of(SeatEntity::new, MobCategory.MISC)
                    .sized(0.1F, 0.1F)
                    .clientTrackingRange(10)
                    .noSave()
                    .noSummon()
                    .build("seat"));

    public static void registerAttributes(EntityAttributeCreationEvent event) {
        event.put(RPG_MOB.get(), RpgMob.createAttributes().build());
        event.put(GEO_RPG_MOB.get(), RpgMob.createAttributes().build());
        event.put(NPC.get(), NpcEntity.createAttributes().build());
    }
}
