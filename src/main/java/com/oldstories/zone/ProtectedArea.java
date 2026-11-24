package com.oldstories.zone;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;

import net.minecraft.core.BlockPos;
import net.minecraft.resources.ResourceKey;
import net.minecraft.world.level.Level;

/**
 * Área protegida (ex.: a vila): ninguém quebra, coloca ou modifica blocos dentro dela, exceto GMs no criativo.
 * Portas, baús, NPCs e lojas continuam funcionando.
 * Lida de &lt;mundo&gt;/oldstories/protected_areas/&lt;id&gt;.json. O id é o nome do arquivo.
 *
 *   { "name": "Vila de Pedravale", "dimension": "minecraft:overworld",
 *     "from": [-40, -64, -40], "to": [40, 319, 40] }
 */
public record ProtectedArea(String name, ResourceKey<Level> dimension, BlockPos from, BlockPos to) {

    public static final Codec<ProtectedArea> CODEC = RecordCodecBuilder.create(instance -> instance.group(
            Codec.STRING.fieldOf("name").forGetter(ProtectedArea::name),
            Level.RESOURCE_KEY_CODEC.optionalFieldOf("dimension", Level.OVERWORLD).forGetter(ProtectedArea::dimension),
            BlockPos.CODEC.fieldOf("from").forGetter(ProtectedArea::from),
            BlockPos.CODEC.fieldOf("to").forGetter(ProtectedArea::to)
    ).apply(instance, ProtectedArea::new));

    public boolean contains(ResourceKey<Level> level, BlockPos pos) {
        return level.equals(dimension)
                && pos.getX() >= Math.min(from.getX(), to.getX()) && pos.getX() <= Math.max(from.getX(), to.getX())
                && pos.getY() >= Math.min(from.getY(), to.getY()) && pos.getY() <= Math.max(from.getY(), to.getY())
                && pos.getZ() >= Math.min(from.getZ(), to.getZ()) && pos.getZ() <= Math.max(from.getZ(), to.getZ());
    }
}
