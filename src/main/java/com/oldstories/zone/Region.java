package com.oldstories.zone;

import java.util.List;
import java.util.Optional;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;

import net.minecraft.core.BlockPos;
import net.minecraft.resources.ResourceKey;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.level.Level;

/**
 * Uma região do mapa (cidade, floresta, ruína...), lida de &lt;mundo&gt;/oldstories/regions/&lt;id&gt;.json:
 *
 *   { "name": "Vila de Pedravale", "type": "oldstories:city", "dimension": "minecraft:overworld",
 *     "from": [-40, -64, -40], "to": [40, 319, 40] }
 *
 * As regras vêm do tipo ({@link RegionType}); "build" e "mob_spawns" no arquivo da região sobrescrevem o tipo.
 * "members" (opcional, nomes de jogador): numa região onde se pode construir, só eles constroem
 * (ex.: um lote com os moradores). Sem "members", qualquer um constrói onde "build" for true.
 * Regiões podem ficar uma dentro da outra (um bairro dentro de uma cidade): vale a menor.
 */
public record Region(String name, ResourceLocation type, ResourceKey<Level> dimension, BlockPos from, BlockPos to,
                     Optional<Boolean> build, Optional<Boolean> mobSpawns, List<String> members) {

    public static final Codec<Region> CODEC = RecordCodecBuilder.create(instance -> instance.group(
            Codec.STRING.fieldOf("name").forGetter(Region::name),
            ResourceLocation.CODEC.optionalFieldOf("type", RegionType.WILD).forGetter(Region::type),
            Level.RESOURCE_KEY_CODEC.optionalFieldOf("dimension", Level.OVERWORLD).forGetter(Region::dimension),
            BlockPos.CODEC.fieldOf("from").forGetter(Region::from),
            BlockPos.CODEC.fieldOf("to").forGetter(Region::to),
            Codec.BOOL.optionalFieldOf("build").forGetter(Region::build),
            Codec.BOOL.optionalFieldOf("mob_spawns").forGetter(Region::mobSpawns),
            Codec.STRING.listOf().optionalFieldOf("members", List.of()).forGetter(Region::members)
    ).apply(instance, Region::new));

    public boolean contains(ResourceKey<Level> level, BlockPos pos) {
        return level.equals(dimension)
                && pos.getX() >= Math.min(from.getX(), to.getX()) && pos.getX() <= Math.max(from.getX(), to.getX())
                && pos.getY() >= Math.min(from.getY(), to.getY()) && pos.getY() <= Math.max(from.getY(), to.getY())
                && pos.getZ() >= Math.min(from.getZ(), to.getZ()) && pos.getZ() <= Math.max(from.getZ(), to.getZ());
    }

    public long volume() {
        return (long) (Math.abs(to.getX() - from.getX()) + 1)
                * (Math.abs(to.getY() - from.getY()) + 1)
                * (Math.abs(to.getZ() - from.getZ()) + 1);
    }

    public boolean allowsBuild() {
        return build.orElseGet(() -> RegionType.get(type).build());
    }

    /** Esse jogador pode construir aqui? (regra da região + lista de moradores, se houver) */
    public boolean allowsBuildFor(String playerName) {
        return allowsBuild() && (members.isEmpty() || members.stream().anyMatch(playerName::equalsIgnoreCase));
    }

    public boolean allowsMobSpawns() {
        return mobSpawns.orElseGet(() -> RegionType.get(type).mobSpawns());
    }
}
