package com.oldstories.client.render;

import java.util.HashMap;
import java.util.Map;

import javax.annotation.Nullable;

import org.joml.Matrix4f;
import org.joml.Vector3f;

import com.oldstories.entity.GeoRpgMob;
import com.oldstories.fx.FxRandom;

import net.minecraft.client.Minecraft;
import net.minecraft.util.Mth;
import net.minecraft.util.RandomSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.phys.Vec3;
import software.bernie.geckolib.cache.object.GeoQuad;
import software.bernie.geckolib.cache.object.GeoVertex;

/**
 * Pontos da pele de uma entidade (cliente), para a forma {@code body} dos efeitos V2: o fogo do Queimando nasce no
 * corpo de verdade, seja peixe, lobo ou gigante. Uma coluna no meio da hitbox ficava enterrada nos corpos largos.
 *
 * <p>Mob GeckoLib: quem quer os pontos pede ({@link #point}); o {@link GeoRpgMobRenderer} passa cada face desenhada, já
 * na pose do quadro, e uma vez por tick ficam {@link #POINTS} pontos sorteados pela área (mais em cima que embaixo).
 * Só existe enquanto o mob é desenhado; antes do primeiro quadro não há ponto. Os outros (jogador, saqueador, mob do
 * jogo): uma caixa do tamanho do corpo, virada com ele.
 */
public final class BodySkin {
    private static final int POINTS = 24;
    private static final int EXPIRE_TICKS = 40;
    /** Quanto o ponto sai da pele (blocos). */
    private static final float LIFT = 0.03F;
    /** Volume da hitbox do jogador: a medida 1 de {@link #scale}. */
    private static final double HUMAN = 0.6 * 0.6 * 1.8;

    private static final RandomSource RANDOM = RandomSource.create();
    private static final Map<Integer, Pool> POOLS = new HashMap<>();

    /** Um ponto da pele e para onde ela aponta ali. */
    public record Skin(Vec3 pos, Vec3 normal) {}

    /** Os pontos de uma entidade, relativos aos pés dela. */
    static final class Pool {
        private Skin[] points = new Skin[0];
        private Skin[] next = new Skin[POINTS];
        private final Matrix4f inverse = new Matrix4f();
        private double total;
        private long takenAt = Long.MIN_VALUE;
        private long askedAt;

        /** Uma face, com a matriz do quadro: sorteio com reposição por área, sem guardar as faces. */
        void quad(GeoQuad quad, Matrix4f pose) {
            GeoVertex[] v = quad.vertices();
            Matrix4f local = new Matrix4f(inverse).mul(pose);
            Vector3f a = local.transformPosition(new Vector3f(v[0].position()));
            Vector3f u = local.transformPosition(new Vector3f(v[1].position())).sub(a);
            Vector3f w = local.transformPosition(new Vector3f(v[3].position())).sub(a);
            float area = new Vector3f(u).cross(w).length();
            if (area < 1.0E-7F) {
                return;
            }
            Vector3f normal = local.transformDirection(new Vector3f(quad.normal())).normalize();
            double weight = area * (1 + 0.8 * normal.y);
            total += weight;
            for (int i = 0; i < POINTS; i++) {
                if (RANDOM.nextDouble() * total < weight) {
                    Vector3f p = new Vector3f(a).add(new Vector3f(u).mul(RANDOM.nextFloat()))
                            .add(new Vector3f(w).mul(RANDOM.nextFloat())).add(new Vector3f(normal).mul(LIFT));
                    next[i] = new Skin(new Vec3(p), new Vec3(normal));
                }
            }
        }

        void end() {
            if (total > 0) {
                points = next;
            }
        }
    }

    private BodySkin() {}

    private static long now() {
        Minecraft mc = Minecraft.getInstance();
        return mc.level == null ? 0 : mc.level.getGameTime();
    }

    /** O renderer, antes de desenhar: a coleta deste quadro, ou null (ninguém pediu, ou já colheu neste tick). */
    @Nullable
    static Pool begin(int entityId, Matrix4f feet) {
        Pool pool = POOLS.isEmpty() ? null : POOLS.get(entityId);
        long now = now();
        if (pool == null || pool.takenAt == now) {
            return null;
        }
        pool.takenAt = now;
        pool.total = 0;
        pool.next = new Skin[POINTS];
        pool.inverse.set(feet).invert();
        return pool;
    }

    /**
     * Um ponto da pele, no mundo, até {@code top} da altura da hitbox (0 = o corpo todo). Null se o mob ainda não foi
     * desenhado desde o pedido, ou se não há pele ali embaixo (quem flutua não tem perna para sujar).
     */
    @Nullable
    public static Skin point(Entity entity, FxRandom rnd, float top) {
        double a = rnd.nextDouble();
        double b = rnd.nextDouble();
        double c = rnd.nextDouble();
        if (entity instanceof GeoRpgMob) {
            Pool pool = POOLS.computeIfAbsent(entity.getId(), k -> new Pool());
            pool.askedAt = now();
            if (pool.points.length == 0) {
                return null;
            }
            int first = Math.min(POINTS - 1, (int) (a * POINTS));
            for (int i = 0; i < POINTS; i++) {
                Skin s = pool.points[(first + i) % POINTS];
                if (top <= 0 || s.pos.y <= top * entity.getBbHeight()) {
                    return new Skin(entity.position().add(s.pos), s.normal);
                }
            }
            return null;
        }
        float yaw = entity instanceof LivingEntity living ? living.yBodyRot : entity.getYRot();
        Skin s = box(entity.getBbWidth(), entity.getBbHeight(), a, b, c, top);
        return new Skin(entity.position().add(s.pos.yRot(-yaw * Mth.DEG_TO_RAD)), s.normal.yRot(-yaw * Mth.DEG_TO_RAD));
    }

    /** Um ponto dos lados da caixa do corpo (x = lado, z = frente). Corpo em pé é mais largo que fundo (os braços). */
    public static Skin box(double width, double height, double a, double b, double c, float top) {
        boolean upright = height > width * 2.2;
        double x = width * (upright ? 0.68 : 0.5) + LIFT;
        double z = width * (upright ? 0.24 : 0.5) + LIFT;
        double y = height * (top > 0 ? top * (0.2 + 0.8 * c) : 0.12 + 0.8 * c);
        double side = a * (x + z);
        double s = b * 2 - 1;
        boolean back = (a * 1024) % 1 < 0.5;
        int sign = back ? -1 : 1;
        return side < x ? new Skin(new Vec3(s * x, y, sign * z), new Vec3(0, 0, sign))
                : new Skin(new Vec3(sign * x, y, s * z), new Vec3(sign, 0, 0));
    }

    /** Tamanho do corpo perto do de um jogador (1), pelo volume da hitbox: a chama de um peixe é menor. */
    public static float scale(Entity entity) {
        double w = entity.getBbWidth();
        return (float) Mth.clamp(Math.cbrt(w * w * entity.getBbHeight() / HUMAN), 0.45, 1.6);
    }

    /** Uma vez por tick do cliente: tira os pedidos que ninguém renovou. */
    public static void prune() {
        if (!POOLS.isEmpty()) {
            long now = now();
            POOLS.values().removeIf(p -> now - p.askedAt > EXPIRE_TICKS || p.askedAt > now);
        }
    }

    public static void clear() {
        POOLS.clear();
    }
}
