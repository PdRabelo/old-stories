package com.oldstories.zone;

import java.util.List;
import java.util.Optional;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;

import net.minecraft.core.BlockPos;
import net.minecraft.resources.ResourceKey;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.StringRepresentable;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.AABB;

/**
 * Uma zona de spawn: uma caixa no mundo onde certos mobs aparecem e reaparecem.
 * Lida de &lt;mundo&gt;/oldstories/spawn_zones/&lt;id&gt;.json. O id é o nome do arquivo.
 */
public record SpawnZone(
        String name,
        ResourceKey<Level> dimension,
        BlockPos from,
        BlockPos to,
        int maxMobs,
        int respawnSeconds,
        RespawnMode respawnMode,
        int resetAfterSeconds,
        int activationRange,
        int leashRange,
        List<Entry> mobs) {
    /** Coleira padrão: blocos além da borda da zona em que o mob desiste, cura e volta. */
    public static final int DEFAULT_LEASH_RANGE = 32;

    public static final Codec<SpawnZone> CODEC = RecordCodecBuilder.create(instance -> instance.group(
            Codec.STRING.fieldOf("name").forGetter(SpawnZone::name),
            Level.RESOURCE_KEY_CODEC.optionalFieldOf("dimension", Level.OVERWORLD).forGetter(SpawnZone::dimension),
            BlockPos.CODEC.fieldOf("from").forGetter(SpawnZone::from),
            BlockPos.CODEC.fieldOf("to").forGetter(SpawnZone::to),
            Codec.INT.fieldOf("max_mobs").forGetter(SpawnZone::maxMobs),
            Codec.INT.optionalFieldOf("respawn_seconds", 30).forGetter(SpawnZone::respawnSeconds),
            RespawnMode.CODEC.optionalFieldOf("respawn_mode", RespawnMode.INDIVIDUAL).forGetter(SpawnZone::respawnMode),
            Codec.INT.optionalFieldOf("reset_after_seconds", 60).forGetter(SpawnZone::resetAfterSeconds),
            Codec.INT.optionalFieldOf("activation_range", 48).forGetter(SpawnZone::activationRange),
            Codec.INT.optionalFieldOf("leash_range", DEFAULT_LEASH_RANGE).forGetter(SpawnZone::leashRange),
            Entry.CODEC.listOf().fieldOf("mobs").forGetter(SpawnZone::mobs)
    ).apply(instance, SpawnZone::new));

    /**
     * Como os mobs voltam depois de morrer.
     * INDIVIDUAL: cada um volta {@code respawn_seconds} depois da própria morte (áreas de grind).
     * SYNCHRONIZED: quando o último morre, todos voltam juntos depois de {@code respawn_seconds}.
     * Se o grupo for deixado pela metade sem jogadores por perto por {@code reset_after_seconds},
     * o acampamento se reseta: quem sobrou cura e os que faltam voltam juntos.
     */
    public enum RespawnMode implements StringRepresentable {
        INDIVIDUAL("individual"),
        SYNCHRONIZED("synchronized");

        public static final Codec<RespawnMode> CODEC = StringRepresentable.fromEnum(RespawnMode::values);

        private final String id;

        RespawnMode(String id) {
            this.id = id;
        }

        @Override
        public String getSerializedName() {
            return id;
        }
    }

    /**
     * Um mob possível na zona, o peso dele no sorteio e, opcionalmente, quantos dele podem existir
     * ao mesmo tempo (ex.: "max": 1 para o chefe de um acampamento).
     */
    public record Entry(ResourceLocation mob, int weight, Optional<Integer> max) {
        public static final Codec<Entry> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                ResourceLocation.CODEC.fieldOf("mob").forGetter(Entry::mob),
                Codec.INT.optionalFieldOf("weight", 1).forGetter(Entry::weight),
                Codec.INT.optionalFieldOf("max").forGetter(Entry::max)
        ).apply(instance, Entry::new));
    }

    public int minX() {
        return Math.min(from.getX(), to.getX());
    }

    public int maxX() {
        return Math.max(from.getX(), to.getX());
    }

    public int minY() {
        return Math.min(from.getY(), to.getY());
    }

    public int maxY() {
        return Math.max(from.getY(), to.getY());
    }

    public int minZ() {
        return Math.min(from.getZ(), to.getZ());
    }

    public int maxZ() {
        return Math.max(from.getZ(), to.getZ());
    }

    public BlockPos center() {
        return new BlockPos((minX() + maxX()) / 2, (minY() + maxY()) / 2, (minZ() + maxZ()) / 2);
    }

    /** A caixa da zona em coordenadas do mundo (inclui os blocos das bordas). */
    public AABB territory() {
        return new AABB(minX(), minY(), minZ(), maxX() + 1, maxY() + 1, maxZ() + 1);
    }

    /** Distância ao quadrado de um ponto até a caixa (zero se estiver dentro). */
    public double distanceSqrTo(double x, double y, double z) {
        double dx = Math.max(0, Math.max(minX() - x, x - (maxX() + 1)));
        double dy = Math.max(0, Math.max(minY() - y, y - (maxY() + 1)));
        double dz = Math.max(0, Math.max(minZ() - z, z - (maxZ() + 1)));
        return dx * dx + dy * dy + dz * dz;
    }
}
