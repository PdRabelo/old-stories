package com.oldstories.lab;

import javax.annotation.Nullable;

import com.oldstories.mob.MobDefinition;
import com.oldstories.mob.MobDefinitions;
import com.oldstories.zone.SpawnZoneManager;

import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.phys.AABB;

/** Põe um mob no laboratório: os do mod pelo mesmo caminho do {@code /oldstories spawn}, os outros pelo tipo. */
public final class LabMobs {
    private LabMobs() {}

    @Nullable
    public static Entity spawn(ServerLevel level, ResourceLocation id, double x, double y, double z, float yaw,
                               boolean noAi) {
        Entity entity;
        MobDefinition definition = MobDefinitions.get(id);
        BlockPos pos = BlockPos.containing(x, y, z);
        if (definition != null) {
            entity = SpawnZoneManager.spawn(level, id, definition, pos, new AABB(pos).inflate(48), 48);
            if (entity == null) {
                return null;
            }
        } else if (BuiltInRegistries.ENTITY_TYPE.containsKey(id)) {
            EntityType<?> type = BuiltInRegistries.ENTITY_TYPE.get(id);
            entity = type.create(level);
            if (entity == null) {
                return null;
            }
            entity.moveTo(x, y, z, yaw, 0F);
            level.addFreshEntity(entity);
        } else {
            return null;
        }
        entity.moveTo(x, y, z, yaw, 0F);
        entity.setYHeadRot(yaw);
        if (entity instanceof Mob mob) {
            mob.setNoAi(noAi);
            mob.setPersistenceRequired();
        }
        return entity;
    }
}
