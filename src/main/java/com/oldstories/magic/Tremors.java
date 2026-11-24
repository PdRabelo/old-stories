package com.oldstories.magic;

import java.util.ArrayList;
import java.util.HashSet;
import java.util.Iterator;
import java.util.List;
import java.util.Set;
import java.util.UUID;

import com.oldstories.entity.NpcEntity;
import com.oldstories.skill.Element;

import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.BlockParticleOption;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.entity.Display;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.decoration.ArmorStand;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;

/**
 * Tremor: uma onda de terra que anda para a frente do conjurador, uma fileira por tick.
 * Cada fileira levanta blocos falsos do próprio chão (block displays), que sobem, param e voltam,
 * e joga para cima os mobs atingidos (cada mob leva dano uma vez por onda).
 * O mundo não é alterado.
 */
public final class Tremors {
    private Tremors() {}

    /** Quanto o bloco sobe acima do chão, e quantos ticks leva subindo, parado e descendo. */
    private static final double RISE_HEIGHT = 0.7;
    private static final int RISE_TICKS = 3;
    private static final int HOLD_TICKS = 5;
    private static final int FALL_TICKS = 4;
    private static final double START_OFFSET = 1.5;

    private static final class Wave {
        final ServerLevel level;
        final UUID owner;
        final Vec3 origin;
        final Vec3 forward;
        final Vec3 side;
        final float damage;
        final int length;
        final int halfWidth;
        final float knockup;
        final Set<UUID> hit = new HashSet<>();
        int row;

        Wave(ServerLevel level, UUID owner, Vec3 origin, Vec3 forward, float damage, int length, int width,
             float knockup) {
            this.level = level;
            this.owner = owner;
            this.origin = origin;
            this.forward = forward;
            this.side = new Vec3(-forward.z, 0, forward.x);
            this.damage = damage;
            this.length = length;
            this.halfWidth = width / 2;
            this.knockup = knockup;
        }
    }

    /** Um bloco falso animado: sobe, para, desce e some. */
    private static final class RisingBlock {
        final Display.BlockDisplay display;
        final double groundY;
        int age;

        RisingBlock(Display.BlockDisplay display, double groundY) {
            this.display = display;
            this.groundY = groundY;
        }
    }

    private static final List<Wave> WAVES = new ArrayList<>();
    private static final List<RisingBlock> BLOCKS = new ArrayList<>();

    public static void start(ServerPlayer player, float damage, int length, int width, float knockup) {
        Vec3 look = player.getLookAngle();
        Vec3 forward = new Vec3(look.x, 0, look.z);
        if (forward.lengthSqr() < 1.0E-4) {
            forward = Vec3.directionFromRotation(0, player.getYRot());
        }
        forward = forward.normalize();
        Vec3 origin = player.position().add(forward.scale(START_OFFSET));
        WAVES.add(new Wave(player.serverLevel(), player.getUUID(), origin, forward, damage, length, width, knockup));
    }

    public static void tick() {
        Iterator<Wave> waves = WAVES.iterator();
        while (waves.hasNext()) {
            Wave wave = waves.next();
            advance(wave);
            if (++wave.row >= wave.length) {
                waves.remove();
            }
        }
        Iterator<RisingBlock> blocks = BLOCKS.iterator();
        while (blocks.hasNext()) {
            RisingBlock block = blocks.next();
            if (animate(block)) {
                block.display.discard();
                blocks.remove();
            }
        }
    }

    /** Levanta a próxima fileira e atinge quem estiver em cima dela. */
    private static void advance(Wave wave) {
        Vec3 rowCenter = wave.origin.add(wave.forward.scale(wave.row));
        BlockPos reference = BlockPos.containing(rowCenter);
        for (int w = -wave.halfWidth; w <= wave.halfWidth; w++) {
            Vec3 point = rowCenter.add(wave.side.scale(w));
            BlockPos column = new BlockPos((int) Math.floor(point.x), reference.getY(), (int) Math.floor(point.z));
            BlockPos ground = BlockDisplays.groundBelow(wave.level, column);
            if (ground == null) {
                continue;
            }
            BlockState visual = BlockDisplays.visualOf(wave.level, ground);
            // Começa escondido dentro do chão; a escala 0,96 evita brilho piscando nas faces.
            Display.BlockDisplay display = BlockDisplays.spawn(wave.level, visual,
                    ground.getX() + 0.02, ground.getY() - 0.02, ground.getZ() + 0.02, 0.96F, 0.96F, 0.96F, 2);
            if (display != null) {
                BLOCKS.add(new RisingBlock(display, ground.getY() - 0.02));
            }
            wave.level.sendParticles(new BlockParticleOption(ParticleTypes.BLOCK, visual),
                    ground.getX() + 0.5, ground.getY() + 1.1, ground.getZ() + 0.5, 6, 0.3, 0.1, 0.3, 0.1);
            hitColumn(wave, ground);
        }
        if (wave.row % 2 == 0) {
            wave.level.playSound(null, rowCenter.x, rowCenter.y, rowCenter.z, SoundEvents.ROOTED_DIRT_BREAK,
                    SoundSource.PLAYERS, 1.0F, 0.6F);
        }
    }

    private static void hitColumn(Wave wave, BlockPos ground) {
        AABB box = new AABB(ground.getX(), ground.getY() + 1, ground.getZ(),
                ground.getX() + 1, ground.getY() + 3, ground.getZ() + 1);
        Player owner = wave.level.getPlayerByUUID(wave.owner);
        for (LivingEntity target : wave.level.getEntitiesOfClass(LivingEntity.class, box,
                e -> e.isAlive() && !(e instanceof Player) && !(e instanceof NpcEntity) && !(e instanceof ArmorStand))) {
            if (!wave.hit.add(target.getUUID())) {
                continue;
            }
            boolean hurt = target.hurt(owner != null
                    ? wave.level.damageSources().indirectMagic(owner, owner)
                    : wave.level.damageSources().magic(), wave.damage);
            if (hurt) {
                Vec3 motion = target.getDeltaMovement();
                target.setDeltaMovement(motion.x + wave.forward.x * 0.2, wave.knockup, motion.z + wave.forward.z * 0.2);
                target.hurtMarked = true;
                Elements.onHit(target, Element.EARTH, 0);
            }
        }
    }

    /** Move o bloco conforme a idade. Retorna true quando a animação acabou. */
    private static boolean animate(RisingBlock block) {
        block.age++;
        double offset;
        if (block.age <= RISE_TICKS) {
            offset = RISE_HEIGHT * block.age / RISE_TICKS;
        } else if (block.age <= RISE_TICKS + HOLD_TICKS) {
            offset = RISE_HEIGHT;
        } else if (block.age <= RISE_TICKS + HOLD_TICKS + FALL_TICKS) {
            int falling = block.age - RISE_TICKS - HOLD_TICKS;
            offset = RISE_HEIGHT * (1 - falling / (double) FALL_TICKS);
        } else {
            return true;
        }
        block.display.setPos(block.display.getX(), block.groundY + offset, block.display.getZ());
        return false;
    }

    /** Servidor parando: apaga tudo. */
    public static void clear() {
        BLOCKS.forEach(block -> block.display.discard());
        BLOCKS.clear();
        WAVES.clear();
    }
}
