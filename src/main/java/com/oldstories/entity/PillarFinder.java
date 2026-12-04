package com.oldstories.entity;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.phys.Vec3;

/**
 * Acha pilares para os golpes de pilar do duelista: colunas FINAS de blocos sólidos (pelo menos {@code minHeight} de
 * altura a partir do chão do mob, com pelo menos três dos quatro lados livres, para não confundir com parede) e com
 * dois blocos de ar em cima, onde ele consegue ficar de pé.
 */
public final class PillarFinder {
    /** Altura máxima de pilar que ele sobe. */
    private static final int MAX_HEIGHT = 10;

    public record Pillar(BlockPos base, BlockPos topStand, Vec3 center) {
        /** Onde ficar de pé no alto. */
        public Vec3 top() {
            return Vec3.atBottomCenterOf(topStand);
        }
    }

    private PillarFinder() {
    }

    /** Pilares a até {@code radius} do mob, do mais perto para o mais longe. */
    public static List<Pillar> find(ServerLevel level, Vec3 from, double radius, int minHeight) {
        List<Pillar> out = new ArrayList<>();
        BlockPos origin = BlockPos.containing(from);
        int r = (int) Math.ceil(radius);
        for (int dx = -r; dx <= r; dx++) {
            for (int dz = -r; dz <= r; dz++) {
                if (dx * dx + dz * dz > radius * radius) {
                    continue;
                }
                for (int dy = 0; dy <= 1; dy++) {
                    BlockPos base = origin.offset(dx, dy, dz);
                    Pillar p = column(level, base, minHeight);
                    if (p != null) {
                        out.add(p);
                        break;
                    }
                }
            }
        }
        out.sort(Comparator.comparingDouble(p -> p.center().distanceToSqr(from)));
        return out;
    }

    private static Pillar column(ServerLevel level, BlockPos base, int minHeight) {
        if (!solid(level, base)) {
            return null;
        }
        int height = 0;
        BlockPos p = base;
        while (height < MAX_HEIGHT && solid(level, p)) {
            height++;
            p = p.above();
        }
        if (height < minHeight || height >= MAX_HEIGHT) {
            return null;
        }
        if (solid(level, p) || solid(level, p.above())) {
            return null;
        }
        // fina: no meio da altura, pelo menos 3 lados livres
        BlockPos mid = base.above(height / 2);
        int free = 0;
        for (Direction d : Direction.Plane.HORIZONTAL) {
            if (!solid(level, mid.relative(d))) {
                free++;
            }
        }
        if (free < 3) {
            return null;
        }
        // e não é o alto de um morro: do lado, embaixo, tem chão onde ele pisa
        boolean ground = false;
        for (Direction d : Direction.Plane.HORIZONTAL) {
            BlockPos side = base.relative(d);
            if (!solid(level, side) && solid(level, side.below())) {
                ground = true;
            }
        }
        if (!ground) {
            return null;
        }
        return new Pillar(base, p, Vec3.atCenterOf(base.above(height / 2)));
    }

    private static boolean solid(ServerLevel level, BlockPos pos) {
        return level.getBlockState(pos).isCollisionShapeFullBlock(level, pos);
    }
}
