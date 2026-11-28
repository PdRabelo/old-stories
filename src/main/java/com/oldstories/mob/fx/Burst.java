package com.oldstories.mob.fx;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;

import net.minecraft.core.particles.ParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.Mth;
import net.minecraft.util.StringRepresentable;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.phys.Vec3;

/**
 * Uma emissão de partículas descrita no JSON. Serve para telegrafar e para dar peso aos golpes;
 * é usada pelos ataques do mob (campos "effects" e "particles"), pelas habilidades e pelo
 * "ambient" do modelo.
 *
 * <pre>
 * { "particle": { "type": "minecraft:snowflake" },
 *   "count": 14, "offset": [0, 1.4, -1.2], "spread": [0.4, 0.3, 0.4], "speed": 0.05,
 *   "anchor": "mob", "shape": "ring", "radius": 2.5, "tick": 6, "every_ticks": 0 }
 * </pre>
 *
 * <ul>
 * <li>particle: qualquer partícula do jogo, no formato do próprio Minecraft ("type" mais os campos
 *     dela; "minecraft:dust" aceita "color" e "scale").</li>
 * <li>offset: deslocamento <b>relativo ao mob</b>, em blocos: [lado direito, cima, frente]. Gira com
 *     ele, então "na frente da boca" continua na frente da boca.</li>
 * <li>spread: sorteio em volta do ponto (é o delta do comando /particle).</li>
 * <li>speed: velocidade inicial das partículas.</li>
 * <li>anchor: de onde parte o offset — "mob" (pés), "eye" (olhos), "target" (o alvo) ou "ground"
 *     (os pés, ignorando a altura do alvo).</li>
 * <li>shape: "point", "ring" (anel de raio radius), "disc" (disco cheio) ou "column" (coluna que
 *     sobe até spread[1]).</li>
 * <li>tick: em qual tick da animação sai (nas listas com linha de tempo).</li>
 * <li>every_ticks: emissão contínua (ambiente); 0 = uma vez só.</li>
 * </ul>
 */
public record Burst(ParticleOptions particle, int count, Vec3 offset, Vec3 spread, float speed,
                    Anchor anchor, Shape shape, float radius, int tick, int everyTicks) {

    public static final Codec<Burst> CODEC = RecordCodecBuilder.create(instance -> instance.group(
            ParticleTypes.CODEC.fieldOf("particle").forGetter(Burst::particle),
            Codec.intRange(1, 400).optionalFieldOf("count", 8).forGetter(Burst::count),
            Vec3.CODEC.optionalFieldOf("offset", Vec3.ZERO).forGetter(Burst::offset),
            Vec3.CODEC.optionalFieldOf("spread", Vec3.ZERO).forGetter(Burst::spread),
            Codec.FLOAT.optionalFieldOf("speed", 0F).forGetter(Burst::speed),
            Anchor.CODEC.optionalFieldOf("anchor", Anchor.MOB).forGetter(Burst::anchor),
            Shape.CODEC.optionalFieldOf("shape", Shape.POINT).forGetter(Burst::shape),
            Codec.FLOAT.optionalFieldOf("radius", 1F).forGetter(Burst::radius),
            Codec.intRange(0, 400).optionalFieldOf("tick", 0).forGetter(Burst::tick),
            Codec.intRange(0, 400).optionalFieldOf("every_ticks", 0).forGetter(Burst::everyTicks)
    ).apply(instance, Burst::new));

    public enum Anchor implements StringRepresentable {
        MOB("mob"), EYE("eye"), TARGET("target"), GROUND("ground");

        public static final Codec<Anchor> CODEC = StringRepresentable.fromEnum(Anchor::values);
        private final String id;

        Anchor(String id) {
            this.id = id;
        }

        @Override
        public String getSerializedName() {
            return id;
        }
    }

    public enum Shape implements StringRepresentable {
        POINT("point"), RING("ring"), DISC("disc"), COLUMN("column");

        public static final Codec<Shape> CODEC = StringRepresentable.fromEnum(Shape::values);
        private final String id;

        Shape(String id) {
            this.id = id;
        }

        @Override
        public String getSerializedName() {
            return id;
        }
    }

    /** Emite agora, com o offset girado para a direção em que o mob está virado. */
    public void emit(ServerLevel level, Entity source, Entity target) {
        Vec3 base = switch (anchor) {
            case MOB, GROUND -> source.position();
            case EYE -> source.getEyePosition();
            case TARGET -> target == null ? source.position() : target.position();
        };
        if (anchor == Anchor.GROUND) {
            base = new Vec3(base.x, source.getY(), base.z);
        }
        float yaw = source.getYRot() * Mth.DEG_TO_RAD;
        Vec3 forward = new Vec3(-Mth.sin(yaw), 0, Mth.cos(yaw));
        Vec3 right = new Vec3(-Mth.cos(yaw), 0, -Mth.sin(yaw));
        Vec3 at = base.add(right.scale(offset.x)).add(0, offset.y, 0).add(forward.scale(offset.z));
        switch (shape) {
            case POINT -> level.sendParticles(particle, at.x, at.y, at.z, count,
                    spread.x, spread.y, spread.z, speed);
            case RING -> {
                for (int i = 0; i < count; i++) {
                    double angle = 2 * Math.PI * i / count;
                    spawnOne(level, at.add(Math.cos(angle) * radius, 0, Math.sin(angle) * radius));
                }
            }
            case DISC -> {
                for (int i = 0; i < count; i++) {
                    double angle = 2 * Math.PI * level.random.nextDouble();
                    double r = radius * Math.sqrt(level.random.nextDouble());
                    spawnOne(level, at.add(Math.cos(angle) * r, 0, Math.sin(angle) * r));
                }
            }
            case COLUMN -> {
                for (int i = 0; i < count; i++) {
                    double angle = 2 * Math.PI * level.random.nextDouble();
                    double r = radius * Math.sqrt(level.random.nextDouble());
                    double up = spread.y * i / (double) count;
                    spawnOne(level, at.add(Math.cos(angle) * r, up, Math.sin(angle) * r));
                }
            }
        }
    }

    /** Uma partícula só, com a posição já sorteada pela forma (aí o spread vira só jitter). */
    private void spawnOne(ServerLevel level, Vec3 at) {
        level.sendParticles(particle, at.x, at.y, at.z, 1, spread.x, shape == Shape.COLUMN ? 0 : spread.y,
                spread.z, speed);
    }

    /** Emite as emissões da lista cujo "tick" é este. */
    public static void emitAt(Iterable<Burst> bursts, int tick, ServerLevel level, Entity source, Entity target) {
        for (Burst burst : bursts) {
            if (burst.tick() == tick) {
                burst.emit(level, source, target);
            }
        }
    }

    /** Emite as emissões contínuas ("every_ticks") da lista. */
    public static void emitAmbient(Iterable<Burst> bursts, long gameTime, ServerLevel level, Entity source) {
        for (Burst burst : bursts) {
            if (burst.everyTicks() > 0 && gameTime % burst.everyTicks() == 0) {
                burst.emit(level, source, null);
            }
        }
    }
}
