package com.oldstories.combat.melee;

import java.util.List;

import net.minecraft.core.Direction;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;

/** As contas do Arremesso que o servidor e o cliente fazem iguais: onde o corpo fica na mão, e onde ele vai cair. */
public final class HurlPath {
    private HurlPath() {}

    /** A altura do mob para que a tabela da pega foi escrita. */
    public static final float MODEL_HEIGHT = 1.9F;
    /** Sem tabela: erguido e deitado sobre a mão esquerda. */
    static final List<List<Float>> OVERHEAD = List.of(List.of(0.1F, 2.1F, -0.3F, -90F));
    private static final float NEAREST = 1.5F;

    /** {@code world} no rumo {@code yaw}: (à frente, para cima, à esquerda). */
    public static Vec3 local(Vec3 world, float yaw) {
        Vec3 f = Vec3.directionFromRotation(0F, yaw);
        return new Vec3(world.x * f.x + world.z * f.z, world.y, world.x * f.z - world.z * f.x);
    }

    public static Vec3 world(Vec3 local, float yaw) {
        Vec3 f = Vec3.directionFromRotation(0F, yaw);
        return new Vec3(f.x * local.x + f.z * local.z, local.y, f.z * local.x - f.x * local.z);
    }

    /**
     * A linha da tabela da pega no instante {@code t}: à frente, para cima, à direita, arfagem, guinada a mais.
     *
     * @param t ticks desde que a mão fechou
     */
    public static float[] row(List<List<Float>> hold, float t) {
        int last = hold.size() - 1;
        int i = Mth.clamp(Mth.floor(t), 0, last);
        List<Float> a = hold.get(i);
        List<Float> b = hold.get(Math.min(last, i + 1));
        float k = Mth.clamp(t - i, 0F, 1F);
        float[] out = new float[5];
        for (int c = 0; c < 5; c++) {
            out[c] = Mth.lerp(k, c < a.size() ? a.get(c) : 0F, c < b.size() ? b.get(c) : 0F);
        }
        return out;
    }

    /**
     * Os pés do mob na mão.
     *
     * @param start  os pés dele quando a mão fechou ({@link #local}, em relação aos do jogador)
     * @param t      ticks desde que a mão fechou
     * @param up     ticks até o alto: daí em diante vale só a tabela
     * @param height a altura do corpo dele
     */
    public static Vec3 held(Vec3 player, float yaw, Vec3 start, List<List<Float>> hold, float t, int up, float height) {
        float[] r = row(hold, t);
        double s = Mth.clamp(t / Math.max(1, up), 0F, 1F);
        s = s * s * (3 - 2 * s);
        Vec3 at = new Vec3(r[0], middle(r[1], height) - height / 2.0, -r[2]);
        return player.add(world(start.lerp(at, s), yaw));
    }

    /** A altura do meio do corpo de um mob de outro tamanho: em pé, sobe com ele; deitado na mão, só a espessura cresce. */
    static double middle(double y, float height) {
        double grown = y <= STANDING ? y : y <= SHOULDER ? STANDING * (SHOULDER - y) / (SHOULDER - STANDING) : y - SHOULDER;
        return y + grown * (height / MODEL_HEIGHT - 1.0);
    }

    private static final double STANDING = MODEL_HEIGHT / 2.0;
    private static final double SHOULDER = 1.4;

    /** Onde o arco da mira aparece: o ponto da queda, ou o pé da parede que há antes dele. */
    public static Vec3 aimed(Player player, float distance) {
        Vec3 to = landing(player, distance);
        Vec3 from = player.position().add(0, 1.2, 0);
        Vec3 flat = to.subtract(player.position()).multiply(1, 0, 1);
        BlockHitResult hit = player.level().clip(new ClipContext(from, from.add(flat), ClipContext.Block.COLLIDER,
                ClipContext.Fluid.NONE, player));
        if (hit.getType() != HitResult.Type.BLOCK || hit.getDirection().getAxis() == Direction.Axis.Y) {
            return to;
        }
        Vec3 at = hit.getLocation().subtract(flat.normalize().scale(0.4));
        double y = WindupServer.ground(player.level(), player, at, 1.0, 6.0);
        return new Vec3(at.x, Double.isNaN(y) ? player.getY() : y, at.z);
    }

    /** Onde ele cai se for jogado agora: o chão da mira, até {@code distance} blocos. */
    public static Vec3 landing(Player player, float distance) {
        Vec3 eye = player.getEyePosition();
        BlockHitResult hit = player.level().clip(new ClipContext(eye, eye.add(player.getLookAngle().scale(distance + 3.0)),
                ClipContext.Block.COLLIDER, ClipContext.Fluid.NONE, player));
        Vec3 dir = Vec3.directionFromRotation(0F, player.getYRot());
        double far = distance;
        if (hit.getType() == HitResult.Type.BLOCK && hit.getDirection() == Direction.UP) {
            far = Mth.clamp(hit.getLocation().subtract(player.position()).horizontalDistance(), NEAREST, distance);
        }
        Vec3 at = player.position().add(dir.scale(far));
        double y = WindupServer.ground(player.level(), player, at, 3.0, 6.0);
        return new Vec3(at.x, Double.isNaN(y) ? player.getY() : y, at.z);
    }

    /** Em quantos ticks o voo cobre {@code blocks} na horizontal. */
    static int flightTicks(double blocks, float speed) {
        return Math.max(4, Mth.ceil(blocks / speed));
    }

    /** O ponto do voo no tick {@code t} de {@code ticks}: a reta mais o arco. Depois do fim segue caindo no mesmo rumo. */
    static Vec3 flight(Vec3 from, Vec3 to, float arc, int t, int ticks) {
        double u = t / (double) ticks;
        return from.lerp(to, u).add(0, arc * 4.0 * u * (1.0 - u), 0);
    }
}
