package com.oldstories.spell;

import java.util.List;
import java.util.Optional;
import java.util.Set;

import javax.annotation.Nullable;

import com.mojang.serialization.Codec;
import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import com.oldstories.fx.FxNet;
import com.oldstories.skill.SkillManager;
import com.oldstories.skill.SkillState;

import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;

/**
 * O teleporte curto das skills (evento {@code blink}, o Piscar). Sempre no plano, na direção das teclas de andar (parado, para
 * a frente): o cliente só manda a direção, a distância é daqui.
 * <pre>
 * { "type": "blink", "distance": 4, "through_mobs": false,
 *   "fx_out": "oldstories:x_out",     solto, onde o corpo estava, virado como o corpo
 *   "fx_path": "oldstories:x_path",   solto, na saída, virado para a chegada; o raio é a distância andada
 *   "fx_in": "oldstories:x_in" }      solto na chegada (preso, nasceria torto: o corpo ainda não andou no cliente)
 * </pre>
 * Anda em passos curtos: sobe degrau de até 1 bloco, passa por cima de buraco, para antes de parede e, sem
 * {@code through_mobs}, antes de mob. Para no último ponto em que o corpo cabe inteiro, sem mob dentro. Se não der para andar
 * {@link #MIN_DISTANCE}, a skill não sai e não cobra.
 */
public final class Blink {
    private Blink() {}

    private static final double STEP = 0.25;
    private static final double MIN_DISTANCE = 1.0;
    private static final double[] CLIMB = {0.0, 0.5, 1.0};

    public record Spec(float distance, boolean throughMobs, Optional<ResourceLocation> fxOut,
                       Optional<ResourceLocation> fxPath, Optional<ResourceLocation> fxIn) {
        public static final MapCodec<Spec> MAP_CODEC = RecordCodecBuilder.mapCodec(i -> i.group(
                Codec.floatRange(1F, 64F).fieldOf("distance").forGetter(Spec::distance),
                Codec.BOOL.optionalFieldOf("through_mobs", false).forGetter(Spec::throughMobs),
                ResourceLocation.CODEC.optionalFieldOf("fx_out").forGetter(Spec::fxOut),
                ResourceLocation.CODEC.optionalFieldOf("fx_path").forGetter(Spec::fxPath),
                ResourceLocation.CODEC.optionalFieldOf("fx_in").forGetter(Spec::fxIn)
        ).apply(i, Spec::new));
    }

    /** A direção no mundo das teclas de andar do último pedido de skill (parado: para onde o corpo olha). */
    private static Vec3 direction(ServerPlayer player) {
        SkillState state = SkillManager.state(player);
        Vec3 ahead = Vec3.directionFromRotation(0F, player.getYRot());
        Vec3 left = new Vec3(ahead.z, 0, -ahead.x);
        Vec3 move = ahead.scale(state.moveForward()).add(left.scale(state.moveLeft()));
        return move.lengthSqr() < 1.0E-4 ? ahead : move.normalize();
    }

    /** Onde o jogador chegaria agora, ou null se não há lugar. */
    @Nullable
    public static Vec3 destination(ServerPlayer player, Spec spec) {
        if (player.isPassenger()) {
            return null;
        }
        Vec3 dir = direction(player);
        Vec3 from = player.position();
        AABB body = player.getBoundingBox().deflate(1.0E-3);
        double x = from.x;
        double y = from.y;
        double z = from.z;
        Vec3 best = null;
        int steps = (int) Math.round(spec.distance() / STEP);
        for (int i = 1; i <= steps; i++) {
            x += dir.x * STEP;
            z += dir.z * STEP;
            Double at = null;
            for (double up : CLIMB) {
                boolean headroom = up == 0 || free(player, body, from, x - dir.x * STEP, y + up, z - dir.z * STEP);
                if (headroom && free(player, body, from, x, y + up, z)) {
                    at = y + up;
                    break;
                }
            }
            if (at == null) {
                break;                                            // parede
            }
            y = at;
            while (y - 0.5 >= from.y - 1.0E-6 && free(player, body, from, x, y - 0.5, z)) {
                y -= 0.5;                                         // depois do degrau, volta ao plano de onde saiu
            }
            boolean crowded = crowded(player, body.move(x - from.x, y - from.y, z - from.z), dir);
            if (crowded && !spec.throughMobs()) {
                break;
            }
            if (!crowded) {
                best = new Vec3(x, y, z);
            }
        }
        return best == null || best.subtract(from).horizontalDistance() < MIN_DISTANCE - 1.0E-3 ? null : best;
    }

    private static boolean free(ServerPlayer player, AABB body, Vec3 from, double x, double y, double z) {
        AABB box = body.move(x - from.x, y - from.y, z - from.z);
        return player.level().hasChunkAt(net.minecraft.core.BlockPos.containing(x, y, z))
                && player.level().getWorldBorder().isWithinBounds(box) && player.level().noBlockCollision(player, box);
    }

    /** Há um corpo aqui? Quem já estava colado atrás não conta: dá para fugir de costas. */
    private static boolean crowded(ServerPlayer player, AABB box, Vec3 dir) {
        for (LivingEntity e : player.level().getEntitiesOfClass(LivingEntity.class, box,
                e -> e != player && e.isAlive() && !e.isSpectator() && e.isPickable())) {
            boolean behind = e.getBoundingBox().intersects(player.getBoundingBox())
                    && (e.getX() - player.getX()) * dir.x + (e.getZ() - player.getZ()) * dir.z <= 0;
            if (!behind) {
                return true;
            }
        }
        return false;
    }

    /** Vai. Falso se o lugar sumiu entre o pedido e agora. */
    static boolean run(ServerPlayer player, Spec spec) {
        Vec3 to = destination(player, spec);
        if (to == null) {
            return false;
        }
        Vec3 from = player.position();
        Vec3 path = to.subtract(from);
        spec.fxOut().ifPresent(fx -> FxNet.play(player.serverLevel(), fx, from,
                Vec3.directionFromRotation(0F, player.getYRot()), 0F, null, player, List.of()));
        spec.fxPath().ifPresent(fx -> FxNet.play(player.serverLevel(), fx,
                from.add(0, player.getBbHeight() * 0.53, 0), path, (float) path.horizontalDistance(), null, player,
                List.of()));
        //  a rotação vai como diferença zero: a câmera do jogador não mexe. A queda acumulada fica (o trecho não conta).
        float fall = player.fallDistance;
        player.connection.teleport(to.x, to.y, to.z, player.getYRot(), player.getXRot(),
                Set.of(net.minecraft.world.entity.RelativeMovement.Y_ROT, net.minecraft.world.entity.RelativeMovement.X_ROT));
        player.fallDistance = fall;
        spec.fxIn().ifPresent(fx -> FxNet.play(player.serverLevel(), fx, to, path, 0F, null, player, List.of()));
        return true;
    }
}
